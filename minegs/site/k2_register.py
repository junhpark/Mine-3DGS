"""``minegs ingest k2 register K2_DIR --site SITE.yaml --picked PICKED.csv --out-root DIR``
(docs/PHASE10_CONTRACT.md §13.9 "P10-39", §6.7, §6.11, §7.1, AD-20, TH14, TH15, TH20).

The one door from a K2 cloud to TLS_GLOBAL. The cloud is metric by itself, so its transform is an
SE3 measured on the control tags a person picked in it; nothing is declared, and neither the scale
nor the drift of the scan is corrected. Order of work:

1. The paths are valid UTF-8. ``site.yaml``, the sha256 of ``k2_import.json`` and of the CSV. The
   sensor is the one whose ``k2_import`` pin is K2_DIR, and its ``tags.picked`` pin is the CSV. The
   output id comes from these two sha256s and the pinned ones of the DatumRecord and the
   centerline; an existing ``k2reg_<id>/`` is refused before anything but site.yaml is parsed.
2. Leak check (exit 3): the control CSV of the datum names no check tag, in any column and quoted
   or not. It is read before the digests are compared, because an edit in place would otherwise be
   reported as exit 2 only.
3. The datum pins hold and the DatumRecord is this site's (another split: exit 3). The import set
   is complete and unchanged, and the CSV was picked in its cloud (``picked_in_sha256``).
4. The ``.ctr`` of every control and check tag, from the CSV and from the datum. Photo tags may be
   left out.
5. The Sim3 scale of the control tags is judged first (TH20): a wrong unit also spoils every tag
   diagonal, and the refusal has to name the unit. Then the picked diagonals (TH14), the layout of
   the control tags (TH15, computed again from the datum's CSV) and the reflection test.
6. The SE3 on every control tag. Residuals, leave-one-out residuals, the scale and the drift along
   the axis are recorded and never refuse (AD-20).
7. The cloud goes through that SE3 once, block by block, into ``k2_TLS_GLOBAL.ply``. It gets its
   name after every input was hashed again; ``metric_registration.json`` comes last.

The console shows no coordinate of a tag or point. There is no exit 4: laspy is not needed.
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from minegs.core.errors import ContractError, MinegsError, ProtocolViolation
from minegs.core.frames import SE3
from minegs.core.provenance import sha256_file
from minegs.core.publish import Published, Rehash, publish_set, refuse_existing
from minegs.site import fit as sitefit
from minegs.site import ids
from minegs.site.csvio import read_points_csv, read_survey_csv
from minegs.site.datum import CornerTable, _along, _centerline, _table_points, corner_table
from minegs.site.guard import require_clean
from minegs.site.k2_cloud import iter_ply, ply_block, ply_head, refuse_unwritable_path
from minegs.site.k2_records import (
    MAX_UNIT_DEVIATION,
    SOURCE_PLY,
    TLS_PLY,
    K2ImportRecord,
    K2ImportRef,
    MetricRegistrationRecord,
)
from minegs.site.load import LoadedSite, PickedPin, load_site, verify_pins
from minegs.site.paths import refuse_visual_tree
from minegs.site.records import (
    DATUM_THRESHOLDS,
    DatumRecord,
    current_provenance,
    load_set,
    record_bytes,
    record_path,
)
from minegs.site.validate import check_pinned_datum

RECORD_FILE = MetricRegistrationRecord.RECORD_FILE
PREFIX = MetricRegistrationRecord.PREFIX

#: Every fixed console and refusal text; each is checked by the AD-25 guard where it is used.
TEMPLATES: dict[str, str] = {
    "head": "sensor {sensor}: import {k2_id}, unit m: {kind} ({note})",
    "control": "  control {tag}: chainage {ch:.6g} m, residual {res:.6g} m, leave-one-out {loo:.6g} m",
    "check": "  check {tag}: chainage {ch:.6g} m, residual {res:.6g} m",
    "unused": (
        "  picked and not used: {names} (a tag outside the control and check lists, or a corner "
        "without its diagonal partner)"
    ),
    "scale": (
        "  sim3 scale {scale:.9g}, |s - 1| {dev:.6g} (limit {limit:.2f}); recorded, not applied"
    ),
    "drift": (
        "  drift along the axis {slope:+.4g} mm/m, standard error {se:.3g} mm/m; positive: the K2 "
        "cloud is longer than the TLS; not corrected"
    ),
    "layout": (
        "  layout of the control .ctr: n_control {n}, sigma_m {s1:.6g} {s2:.6g} {s3:.6g}, s2/s1 "
        "{r21:.6g}, s3/s1 {r31:.6g}, coverage {cov:.6g}: pass"
    ),
    "reflection": (
        "  reflection test: rms proper {proper:.6g} m, rms reflect {reflect:.6g} m: proper"
    ),
    "wrote": "ingest k2 register: wrote {directory}",
    # refusals
    "missing_pins": (
        "{site}: ingest k2 register needs these pinned in site.yaml, and they are not: {missing} "
        "(docs/PHASE10_CONTRACT.md §6.1 pin order)"
    ),
    "sensor": (
        "{site}: {n} sensors pin this K2 import (k2_import record_sha256 {sha}); exactly one "
        "xgrids_k2 sensor has to"
    ),
    "no_picked_pin": (
        "{site}: sensor {sensor!r} has no artifacts.tags.picked. Pin the CSV there with its "
        'sha256 and picked_in_sha256; the key needs schema_version "1.1"'
    ),
    "other_csv": (
        "--picked {path} has sha256 {got}, but artifacts.tags.picked of sensor {sensor!r} pins "
        "{want}"
    ),
    "leak": (
        "check_tag_in_control: {path} holds {tags}, check tag(s) of the split in site.yaml: a "
        "registration fitted to it leaks them. The CSV was edited, or the split changed after the "
        "datum was made; run `minegs site datum-check` for this split "
        "(docs/PHASE10_CONTRACT.md §7.2)"
    ),
    "picked_binding": (
        "artifacts.tags.picked of sensor {sensor!r}: picked_in_sha256 {picked_in} is not the "
        "sha256 of {ply} in {directory} ({cloud}); corners picked in another cloud have no known "
        "frame (docs/PHASE10_CONTRACT.md §6.7)"
    ),
    "csv_ids": (
        "{path}: its rows are {got}, not the tags of the split ({want}); the pinned datum is not "
        "one `site datum-check` made"
    ),
    "no_ctr": (
        "the picked CSV has no complete diagonal (c0+c2 or c1+c3) of control tag(s) {tags}; every "
        "control tag is needed and none is dropped"
    ),
    "no_scale": (
        "unit check: no scale can be measured from the picked control tags; their coordinates are "
        "too large for one, or all the same (TH20)"
    ),
    "unit": (
        "unit check: the picked control tags and the datum give the Sim3 scale {scale:.9g}, "
        "|s - 1| {dev:.6g} > {limit:.2f} (TH20). The cloud was imported as metres on the evidence "
        "{kind} ({note}); is it in mm, cm, ft or inch, are its axes mirrored, or were tags mixed "
        "up in the CSV? minegs converts no unit: export the cloud in metres, import it and pick "
        "the tags again"
    ),
    "missing_check": (
        "the picked CSV has no check tag(s) {tags}; every check tag is needed and none is dropped"
    ),
    "mirror": (
        "mirror: a reflection fits the control tags better than the proper fit (rms {reflect:.6g} "
        "m against {proper:.6g} m): the K2 axes are mirrored, or tags were mixed up"
    ),
    "refused": "ingest k2 register refused ({n} rule(s) failed): {problems}",
}


def _t(key: str, **values: Any) -> str:
    template = TEMPLATES[key]
    require_clean([template], f"ingest k2 register template {key!r}")
    return template.format(**values)


# ---------------------------------------------------------------- what is bound to what


def _sensor(loaded: LoadedSite, import_sha: str, picked: str, picked_sha: str) -> tuple[str, str]:
    """The id of the sensor that pins the import, and the cloud its CSV was picked in."""
    rows = [
        s
        for s in loaded.site.sensors
        if s.artifacts.k2_import is not None and s.artifacts.k2_import.record_sha256 == import_sha
    ]
    if len(rows) != 1:
        raise ContractError(_t("sensor", site=loaded.path, n=len(rows), sha=import_sha))
    sensor, tags = rows[0].sensor_id, rows[0].artifacts.tags
    if not isinstance(tags, PickedPin):
        raise ContractError(_t("no_picked_pin", site=loaded.path, sensor=sensor))
    if tags.picked.sha256 != picked_sha:
        raise ContractError(
            _t("other_csv", path=picked, got=picked_sha, sensor=sensor, want=tags.picked.sha256)
        )
    return sensor, tags.picked.picked_in_sha256


def _refuse_leak(loaded: LoadedSite, control_csv: Path) -> None:
    """Exit 3 when the control CSV names a check tag, whatever its digest is.

    A program may save the CSV with quoted ids or with its columns in another order, so a tag id is
    looked for anywhere in the text (minegs' own CSV has a ``T<n>`` nowhere else). A file that is
    missing or unreadable is left to the pin check.
    """
    try:
        text = control_csv.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return
    named = set(re.findall(r"(?<![0-9A-Za-z])T[0-9]+", text))
    leaked = [t for t in ids.sorted_tag_ids(loaded.site.split.check) if t in named]
    if leaked:
        raise ProtocolViolation(_t("leak", path=control_csv, tags=", ".join(leaked)))


def _datum_ctr(path: Path, tags: list[str]) -> dict[str, np.ndarray]:
    """``{tag: .ctr}`` of a datum CSV, refused unless its rows are exactly *tags*."""
    rows = read_points_csv(path, frame="TLS_GLOBAL", kind="ctr")
    if list(rows) != [f"{t}.{ids.CTR}" for t in tags]:
        raise ContractError(
            _t("csv_ids", path=path, got=", ".join(rows), want=", ".join(tags) or "none")
        )
    return dict(zip(tags, map(np.array, rows.values()), strict=True))


# ---------------------------------------------------------------- the numbers


def _scale(k2: np.ndarray, tls: np.ndarray, import_ref: K2ImportRef) -> sitefit.Sim3Diag:
    """The scale between the control tags, refused beyond TH20."""
    try:
        sim3 = sitefit.sim3_scale(k2, tls)
    except (MinegsError, np.linalg.LinAlgError):
        raise ContractError(_t("no_scale")) from None
    if not sim3.deviation <= MAX_UNIT_DEVIATION:
        evidence = import_ref.unit_evidence
        raise ContractError(
            _t(
                "unit",
                scale=sim3.scale,
                dev=sim3.deviation,
                limit=MAX_UNIT_DEVIATION,
                kind=evidence.kind,
                note=evidence.note,
            )
        )
    return sim3


def _drift(chainage: np.ndarray, error: np.ndarray) -> tuple[float, float]:
    """The slope of *error* on *chainage* (least squares with a constant), and its standard error."""
    s = chainage - chainage.mean()
    slope = float(s @ error / (s @ s))
    rest = error - error.mean() - slope * s
    return slope, math.sqrt(float(rest @ rest) / (len(s) - 2) / float(s @ s))


@dataclass(frozen=True)
class _Measured:
    T: SE3
    #: The fields of the record that hold what was measured.
    fields: dict[str, Any]
    lines: list[str]


def _measure(
    table: CornerTable,
    tls: dict[str, np.ndarray],
    control: list[str],
    centerline: Any,
    import_ref: K2ImportRef,
) -> _Measured:
    """Steps 5 and 6. *tls* has the control tags first, then the check tags."""
    tags = list(tls)
    n = len(control)
    k2 = {t: c.ctr for t, c in table.tags.items() if c.ctr is not None}
    lacking = [t for t in control if t not in k2]
    if lacking:
        raise ContractError(_t("no_ctr", tags=", ".join(lacking)))
    src = np.array([k2[t] for t in control])
    dst = np.array(list(tls.values()))
    sim3 = _scale(src, dst[:n], import_ref)

    along = _along(centerline, dst)
    lay = sitefit.layout(dst[:n], along.chainage[:n], along.length)
    reflection = sitefit.reflection_test(src, dst[:n])
    problems = [*table.problems]
    if table.missing:
        problems.append(_t("missing_check", tags=", ".join(table.missing)))
    problems += lay.problems()
    # On a flat layout, which is refused already, the reflection fits as well as the proper fit.
    if lay.verdict == "pass" and reflection.verdict == "mirror":
        problems.append(_t("mirror", reflect=reflection.rms_reflect, proper=reflection.rms_proper))
    if problems:
        raise ContractError(_t("refused", n=len(problems), problems="; ".join(problems)))

    T = sitefit.fit_se3(src, dst[:n])
    loo = sitefit.loo_residuals(src, dst[:n])
    error = T.apply(np.array([k2[t] for t in tags])) - dst
    slope, se = _drift(
        along.chainage, np.einsum("ij,ij->i", error, centerline.tangent_at(along.chainage))
    )
    rows: list[dict[str, Any]] = [
        {"tag_id": t, "chainage_m": float(ch), "residual_m": float(r)}
        for t, ch, r in zip(tags, along.chainage, np.linalg.norm(error, axis=1), strict=True)
    ]
    for row, v in zip(rows[:n], loo, strict=True):
        row["loo_residual_m"] = float(v)
    control_rows, check_rows = (
        sorted(part, key=lambda r: r["chainage_m"]) for part in (rows[:n], rows[n:])
    )
    layout = {
        "n_control": lay.n_control,
        "sigma_m": lay.sigma_m,
        "s2_s1": lay.s2_s1,
        "s3_s1": lay.s3_s1,
        "coverage": lay.coverage,
        "chainage_m": {r["tag_id"]: r["chainage_m"] for r in rows[:n]},
        "lateral_m": {t: float(v) for t, v in zip(control, along.lateral[:n], strict=True)},
        "verdict": lay.verdict,
        "reasons": lay.reasons,
    }
    fields = {
        "T": T.matrix().tolist(),
        "control": control_rows,
        "check": check_rows,
        "along_axis_drift_slope_mm_per_m": 1000.0 * slope,
        "along_axis_drift_slope_se_mm_per_m": 1000.0 * se,
        "sim3_diag": {"scale": sim3.scale},
        "reflection_test": {
            "rms_proper": reflection.rms_proper,
            "rms_reflect": reflection.rms_reflect,
            "verdict": reflection.verdict,
        },
        "gates": {
            "layout": layout,
            "reflection": reflection.verdict,
            "unit_sanity_abs_s_minus_1": sim3.deviation,
        },
    }
    lines = [
        _t(
            "control",
            tag=r["tag_id"],
            ch=r["chainage_m"],
            res=r["residual_m"],
            loo=r["loo_residual_m"],
        )
        for r in control_rows
    ]
    lines += [
        _t("check", tag=r["tag_id"], ch=r["chainage_m"], res=r["residual_m"]) for r in check_rows
    ]
    unused = [*table.unused_corners, *table.unused_rows]
    if unused:
        lines.append(_t("unused", names=", ".join(unused)))
    s1, s2, s3 = lay.sigma_m
    lines += [
        _t("scale", scale=sim3.scale, dev=sim3.deviation, limit=MAX_UNIT_DEVIATION),
        _t("drift", slope=1000.0 * slope, se=1000.0 * se),
        _t(
            "layout",
            n=n,
            s1=s1,
            s2=s2,
            s3=s3,
            r21=lay.s2_s1,
            r31=lay.s3_s1,
            cov=lay.coverage,
        ),
        _t("reflection", proper=reflection.rms_proper, reflect=reflection.rms_reflect),
    ]
    return _Measured(T, fields, lines)


# ---------------------------------------------------------------- the command


@dataclass(frozen=True)
class K2RegisterResult:
    k2reg_id: str
    lines: list[str]
    published: Published


def register_cloud(
    k2_dir: str, site_path: str | Path, picked: str, out_root: str | Path
) -> K2RegisterResult:
    """Register the import *k2_dir* with the corners of *picked*; publish ``k2reg_<id>/`` under
    *out_root*. ``publish_set`` maps the failure of a write itself, so an ``OSError`` here is a
    read."""
    try:
        return _register_cloud(k2_dir, site_path, picked, out_root)
    except OSError as e:
        raise ContractError(f"an input cannot be read ({e}); nothing was written") from None


def _register_cloud(
    k2_dir: str, site_path: str | Path, picked: str, out_root: str | Path
) -> K2RegisterResult:
    # 1. the inputs, the sensor and the output id
    for path, what in ((k2_dir, "K2_DIR"), (picked, "--picked"), (out_root, "--out-root")):
        refuse_unwritable_path(path, what)
    loaded = load_site(site_path)
    site = loaded.site
    refuse_visual_tree(k2_dir, "the K2 import")
    refuse_visual_tree(picked, "the picked CSV")
    import_path = record_path(k2_dir, K2ImportRecord)
    import_sha, picked_sha = sha256_file(import_path), sha256_file(picked)
    pins = {p.where: p for p in loaded.pins()}
    missing = [w for w in ("datum.centerline", "datum.record") if w not in pins]
    if missing:
        raise ContractError(_t("missing_pins", site=loaded.path, missing=", ".join(missing)))
    datum, centerline = pins["datum.record"], pins["datum.centerline"]
    sensor_id, picked_in = _sensor(loaded, import_sha, picked, picked_sha)
    prov = current_provenance()
    k2reg_id = ids.output_id(
        PREFIX,
        [import_sha, picked_sha, datum.sha256, centerline.sha256],
        {
            "sensor_id": sensor_id,
            "split_sha256": site.split_sha256(),
            "tag_spec_sha256": site.tag_spec_sha256(),
            "picked_in_sha256": picked_in,
        },
        provenance=prov,
    )
    refuse_existing(out_root, PREFIX, k2reg_id, RECORD_FILE)

    # 2. and 3. the leak check, the datum and the import
    control_csv, check_csv = (
        datum.path / name for name in (DatumRecord.CONTROL_CSV, DatumRecord.CHECK_CSV)
    )
    _refuse_leak(loaded, control_csv)
    where = [w for w in pins if w.startswith("datum.")]
    verified = {v.pin.where: v for v in verify_pins(loaded, only=where)}
    datum_shas = check_pinned_datum(loaded, verified).member_shas()
    imported = load_set(k2_dir, K2ImportRecord)
    import_ref = K2ImportRef.of(imported)
    if picked_in != import_ref.cloud_sha256:
        raise ContractError(
            _t(
                "picked_binding",
                sensor=sensor_id,
                picked_in=picked_in,
                ply=SOURCE_PLY,
                directory=k2_dir,
                cloud=import_ref.cloud_sha256,
            )
        )

    # 4. to 6. the tags and the fit
    control = ids.sorted_tag_ids(site.split.control)
    check = ids.sorted_tag_ids(site.split.check)
    corners = read_survey_csv(picked, what="picked CSV (K2)")
    table = corner_table(
        _table_points(corners, list(site.tags.ids), f"{picked}: picked CSV (K2)"),
        [*control, *check],
        site.tags.side_of,
        max_diag_m=DATUM_THRESHOLDS["picked_max_diag_err_m"],
        max_mid_m=DATUM_THRESHOLDS["picked_max_midpoint_m"],
        what="picked",
    )
    measured = _measure(
        table,
        {**_datum_ctr(control_csv, control), **_datum_ctr(check_csv, check)},
        control,
        _centerline(centerline.path),
        import_ref,
    )

    # 7. the moved cloud and the record
    n_points = imported.record.n_points
    source = imported.directory / SOURCE_PLY

    def cloud() -> Iterator[bytes]:
        yield ply_head("TLS_GLOBAL", n_points)
        for xyz, rgb in iter_ply(source, "SOURCE", n_points):
            yield ply_block(measured.T.apply(xyz), rgb)

    inputs = [
        ("k2_import", k2_dir, import_sha),
        ("picked", picked, picked_sha),
        ("datum", datum.raw, datum.sha256),
        ("centerline", centerline.raw, centerline.sha256),
    ]

    def make(published: list[tuple[str, str]], method: str) -> bytes:
        return record_bytes(
            MetricRegistrationRecord(
                **measured.fields,
                k2reg_id=k2reg_id,
                created_at=datetime.now(timezone.utc).isoformat(),
                inputs=[{"role": r, "path_as_given": p, "sha256": s} for r, p, s in inputs],
                sensor_id=sensor_id,
                source_frame="SOURCE",
                target_frame="TLS_GLOBAL",
                model="SE3",
                tag_origin="picked_by_human",
                datum_record_sha256=datum.sha256,
                split_sha256=site.split_sha256(),
                k2_import=import_ref,
                members=[{"name": n, "sha256": s} for n, s in published],
                publish_method=method,
                provenance=prov,
            )
        )

    published = publish_set(
        out_root,
        PREFIX,
        k2reg_id,
        [(TLS_PLY, cloud)],
        RECORD_FILE,
        make,
        [
            Rehash(import_path, import_sha, "the K2 import record"),
            Rehash(source, import_ref.cloud_sha256, "the K2 cloud"),
            Rehash(Path(picked), picked_sha, "the picked CSV"),
            Rehash(datum.path / DatumRecord.RECORD_FILE, datum.sha256, "datum.record"),
            Rehash(control_csv, datum_shas[DatumRecord.CONTROL_CSV], "datum.record"),
            Rehash(check_csv, datum_shas[DatumRecord.CHECK_CSV], "datum.record"),
            Rehash(centerline.path, centerline.sha256, "datum.centerline"),
        ],
    )
    evidence = import_ref.unit_evidence
    head = _t(
        "head",
        sensor=sensor_id,
        k2_id=imported.record.k2_id,
        kind=evidence.kind,
        note=evidence.note,
    )
    wrote = _t("wrote", directory=published.directory)
    return K2RegisterResult(k2reg_id, [head, *measured.lines, wrote], published)


__all__ = ["TEMPLATES", "K2RegisterResult", "register_cloud"]
