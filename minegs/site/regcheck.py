"""``minegs site register-check SITE.yaml --sensor ID [--out-root DIR]`` and the one library that
checks a sensor's registration (docs/PHASE10_CONTRACT.md §6.10, §7.1, §8.4, AD-8, AD-9, AD-16,
AD-17, TH15, TH17; P10-18, P10-25; P10-T53–P10-T62).

``eval register`` records a transform and not which tags carried it. The fit is therefore made
again here from the same two CSVs, and everything Phase 10 says about the registration comes from
that fit. M3 and M4 call :func:`verify_site` and :func:`check_sensor` and put
:attr:`SensorCheck.block` into their records; they add no rule of their own (AD-9).

Order of work:

1. ``site.yaml`` is read. The sensor is one ``eval register`` registers (theta360, iphone), and it
   pins its tag set and its registration, the site its DatumRecord.
2. The output id comes from the pinned sha256s of ``datum.json``, ``tags.json`` and
   ``registration.json``, the sensor id and ``split_sha256``. ``regchk_<id>/`` is refused when
   anything is there, before any of those files is opened (§8.1). Step 4 holds each file to its pin.
3. Leak check (exit 3): the control CSV of the datum names no check tag, in any column and quoted
   or not. It is read before the digests are compared, because a CSV edited in place would
   otherwise be reported as exit 2 only.
4. Every datum pin and the two pins of the sensor hold (another sensor's broken pin does not
   matter here), the DatumRecord is still the datum of this site.yaml (split: exit 3) and its two
   CSVs name exactly the control and the check tags of the split.
5. The registration was fitted to the control CSV of this datum (else exit 3). Then its bindings
   (SfM model, reference cloud, basis, target ranges), ICP and the RANSAC fallback.
6. The fit of ``eval register`` again, with its defaults. Over every tag point of the sensor the
   recorded matrix and the new one agree within 1e-9 m (TH17), and so does the recorded scale.
7. The control tags that fit used, not those of the split, pass the layout rule (TH15) and the
   reflection test (AD-16). A control tag RANSAC dropped is listed and accepted (P10-18); it is
   never a check tag. A control tag the sensor did not see is named on the console.
8. The registration's own claim follows from its own evidence (``check_registration``).

Every failed rule of the steps 5 to 8 is in one refusal, after every number was printed; nothing
is written then. The claim fields are copied and never required (AD-17), and no count of
``registration.json`` is read as a number of tags. There is no exit 4: numpy only.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from pydantic import ValidationError

from minegs.core.errors import ContractError, ProtocolViolation
from minegs.core.frames import Sim3
from minegs.core.provenance import sha256_file
from minegs.core.publish import Published, Rehash, publish_set, refuse_existing
from minegs.eval.register.initial_alignment import (
    align_correspondences,
    load_targets_csv,
    match_by_id,
)
from minegs.eval.register.models import (
    REGISTRATION_FILE,
    RegistrationRecord,
    check_registration,
    load_registration,
)
from minegs.eval.register.sim3 import umeyama
from minegs.site import fit as sitefit
from minegs.site import ids
from minegs.site.consume import check_tagset_csvs
from minegs.site.csvio import read_points_csv
from minegs.site.datum import _Along, _along, _centerline, _fmt_xyz, _ratio
from minegs.site.guard import require_clean
from minegs.site.load import LoadedSite, SitePin, VerifiedPin, load_site, verify_pins
from minegs.site.records import (
    MAX_REDERIVE_DIFF_M,
    CheckedRegistration,
    DatumRecord,
    InputRef,
    LoadedSet,
    RegisterCheck,
    TagRegistrationCheckRecord,
    TagSetRecord,
    current_provenance,
    record_bytes,
)
from minegs.site.validate import check_pinned_datum

RECORD_FILE = TagRegistrationCheckRecord.RECORD_FILE
PREFIX = TagRegistrationCheckRecord.PREFIX
SFM_CSV = "targets_SFM_INTERNAL.csv"
#: The initial fit of ``eval register`` with its own defaults (AD-9).
FIT: dict[str, Any] = {"with_scale": True, "inlier_m": 0.1, "seed": 0, "ransac_iters": 200}
#: AD-8: the ``--basis`` that belongs to each basis of the datum.
BASIS = {"survey": "known_target", "e57": "sim3_to_tls"}

#: Every fixed console and refusal text; each is checked by the AD-25 guard where it is used.
TEMPLATES: dict[str, str] = {
    "head": "site register-check {site}, sensor {sensor}",
    "id": "  regchk id {regchk_id}; out-root {out}",
    "read_only": "none (read only; nothing is written)",
    "datum": "  datum {datum_id}: basis {basis}, {n_control} control and {n_check} check tags",
    "registration": (
        "  registration {registration_id}: basis {basis}, SfM {sfm_id}; claim_allowed {allowed} "
        "with {n} refusal sentence(s), copied and not required"
    ),
    "seen": "  {role} tags in the SfM tag set {tagset_id}: {n} of {n_all}; not there: {missing}",
    "fit": (
        "  fit SFM_INTERNAL -> TLS_GLOBAL made again: scale {scale:.9g}, {n_used} of {n} control "
        "tags used (within {limit:g} m), fell back to every tag: {fell_back}"
    ),
    "difference": (
        "  registration.json against that fit, the largest move of one of {n} tag points: "
        "T_tls_from_sfm {diff:.6g} m, scale {recorded:.9g} {scale_diff:.6g} m (limit {limit:g} m)"
    ),
    "excluded": (
        "    {tag}: dropped by RANSAC, residual {res:.6g} m, chainage {ch:.6g} m, {side}; not a "
        "check tag"
    ),
    "control": (
        "    {tag}: residual {res:.6g} m, leave-one-out {loo}, at {xyz}, chainage {ch:.6g} m, "
        "{side}"
    ),
    "layout": (
        "  layout of the {n} control tags used: sigma_m {s1:.6g} {s2:.6g} {s3:.6g}, s2/s1 {r21}, "
        "s3/s1 {r31}, coverage {cov:.6g}: {verdict}"
    ),
    "reflection": (
        "  reflection test at the fitted scale: rms proper {proper:.6g} m, rms reflect "
        "{reflect:.6g} m: {verdict}"
    ),
    "check": (
        "    check {tag}: error {err:.6g} m ({dx:+.6f}, {dy:+.6f}, {dz:+.6f}), at {xyz}, chainage "
        "{ch:.6g} m, {side}"
    ),
    "pass_read_only": "site register-check: pass; no --out-root, so nothing was written",
    "pass_wrote": "site register-check: pass; wrote {directory}",
    # refusals
    "e57_kind": (
        "sensor {sensor!r} is the matterport_e57 reference: it has no registration, its dataset is "
        "bound to the datum (docs/PHASE10_CONTRACT.md AD-11)"
    ),
    "k2_kind": (
        "sensor {sensor!r} is an xgrids_k2: `eval register` never registers it, `ingest k2 "
        "register` (stage M2) binds it (docs/PHASE10_CONTRACT.md AD-11)"
    ),
    "missing_pins": (
        "{site}: register-check of sensor {sensor!r} needs these pinned in site.yaml, and they are "
        "not: {missing} (docs/PHASE10_CONTRACT.md §6.1 pin order)"
    ),
    "leak": (
        "check_tag_in_support: {path} holds {tags}, check tag(s) of the split in site.yaml: a "
        "registration fitted to it leaks them. The CSV was edited, or the split changed after the "
        "datum was made; run `minegs site datum-check` for this split and register again "
        "(docs/PHASE10_CONTRACT.md §7.2, P10-T53)"
    ),
    "csv_ids": (
        "{path}: its rows are {got}, not the {role} tags of the split ({want}); the pinned datum "
        "is not one `site datum-check` made"
    ),
    "too_large": "{path}: its coordinates are too large to compute with; nothing was written",
    "support": (
        "support_not_datum_control: the registration of sensor {sensor!r} was fitted to a target "
        "CSV with sha256 {got}, not to the control CSV of the pinned datum ({want}): check tags "
        "may have been in the fit. Register with --targets-tls {path} (docs/PHASE10_CONTRACT.md "
        "§8.4, P10-T53)"
    ),
    "tagset": (
        "{where}: the tag set {tagset_id} is in frame {frame} (pose source {kind}) with {n} "
        "accepted tag(s); a registration is checked with the SFM_INTERNAL tag set of its sensor "
        "(`ingest tags triangulate --sfm`) and at least one accepted tag"
    ),
    "words": "registration.json: {error}",
    "refused": (
        "{site}: register-check refused sensor {sensor!r} ({n} rule(s) failed; every computed "
        "number is printed above): {problems}"
    ),
    "model": (
        "registration_model_mismatch: the registration is of SfM model {got}, the tag set of "
        "{want}: the tags were not triangulated in the registered model"
    ),
    "reference": (
        "reference_mismatch: reference_sha256 is {got}, not the datum's registration reference "
        "{want}; give `eval register` its reference_TLS_GLOBAL_reg.ply"
    ),
    "basis": "basis_mismatch: basis {got}, a datum of basis {datum} needs {want} (AD-8)",
    "ranges": (
        "target_ranges_mismatch: the target ranges are {got}, the datum gives {want}; use its "
        "register command template (AD-8)"
    ),
    "icp": (
        "icp_used: the registration used ICP or records an ICP target (icp_support); Phase 10 takes "
        "the fit to the tags only (P10-25)"
    ),
    "fallback": (
        "ransac_fallback: {which} found no three control tags that agree and used every tag "
        "(P10-T59)"
    ),
    "too_few": (
        "too_few_control_tags: the sensor has {n} control tag(s) of the split ({tags}), no fit "
        "can be made; at least {limit}"
    ),
    "matrix": (
        "rederive_mismatch: T_tls_from_sfm in registration.json is not a finite 4 x 4 matrix with "
        "last row 0 0 0 1"
    ),
    "rederive": (
        "rederive_mismatch: the fit made again from the two CSVs moves a tag point by {diff:.6g} m "
        "against T_tls_from_sfm of registration.json (limit {limit:g} m, TH17): the tag set or the "
        "record changed after the registration"
    ),
    "scale": (
        "rederive_mismatch: scale {recorded!r} of registration.json is not the scale of the fit "
        "({scale!r}): it would move a tag point by {diff:.6g} m (limit {limit:g} m, TH17)"
    ),
    "layout_refused": "the control tags the fit used: {problem}",
    "mirror": (
        "mirror: a reflection fits the control tags used better than the proper fit (rms "
        "{reflect:.6g} m against {proper:.6g} m): the SfM model is a mirror image (AD-16)"
    ),
    "claim": "registration_inconsistent: {error}",
}


def _t(key: str, **values: Any) -> str:
    template = TEMPLATES[key]
    require_clean([template], f"site register-check template {key!r}")
    return template.format(**values)


# ---------------------------------------------------------------- what the sensors share


@dataclass(frozen=True)
class _SensorPins:
    datum: SitePin
    tags: SitePin
    registration: SitePin

    def shas(self) -> list[str]:
        return [self.datum.sha256, self.tags.sha256, self.registration.sha256]


def _sensor_pins(loaded: LoadedSite, sensor_id: str) -> _SensorPins:
    """The three pins the check of *sensor_id* reads; every missing one is named."""
    kind = loaded.site.sensor(sensor_id).kind
    if kind == "matterport_e57":
        raise ContractError(_t("e57_kind", sensor=sensor_id))
    if kind == "xgrids_k2":
        raise ContractError(_t("k2_kind", sensor=sensor_id))
    i = [s.sensor_id for s in loaded.site.sensors].index(sensor_id)
    pins = {p.where: p for p in loaded.pins()}
    wanted = [
        "datum.record",
        f"sensors[{i}].artifacts.tags",
        f"sensors[{i}].artifacts.registration",
    ]
    missing = [w for w in wanted if w not in pins]
    if missing:
        raise ContractError(
            _t("missing_pins", site=loaded.path, sensor=sensor_id, missing=", ".join(missing))
        )
    return _SensorPins(*(pins[w] for w in wanted))


@dataclass(frozen=True)
class SiteInputs:
    """The verified datum of a site and the verified pins of the sensors to check."""

    loaded: LoadedSite
    verified: dict[str, VerifiedPin]
    datum: LoadedSet[DatumRecord]
    #: ``T<n>.ctr`` → TLS_GLOBAL, as ``eval register`` reads the two CSVs.
    control: dict[str, np.ndarray]
    check: dict[str, np.ndarray]
    centerline: Any
    centerline_path: Path


def _refuse_leak(loaded: LoadedSite, datum: Path) -> None:
    """Exit 3 when the control CSV names a check tag, whatever its digest is (P10-T53).

    ``eval register`` finds the ids by column name and through quotes, so a tag id is looked for
    anywhere in the text (minegs' own CSV has a ``T<n>`` nowhere else). A file that is missing or
    unreadable is left to the pin check.
    """
    path = datum / DatumRecord.CONTROL_CSV
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return
    named = set(re.findall(r"(?<![0-9A-Za-z])T[0-9]+", text))
    leaked = [t for t in ids.sorted_tag_ids(loaded.site.split.check) if t in named]
    if leaked:
        raise ProtocolViolation(_t("leak", path=path, tags=", ".join(leaked)))


def _points(path: Path) -> dict[str, np.ndarray]:
    """The points of a target CSV as ``eval register`` reads them. Where their squares overflow no
    fit, distance or chainage exists (the SVD of the fit may not even end), so they are refused."""
    points = load_targets_csv(path)
    with np.errstate(over="ignore"):
        if not np.isfinite(np.square(list(points.values())).sum()):
            raise ContractError(_t("too_large", path=path))
    return points


def _datum_points(directory: Path, name: str, role: str, tags: list[str]) -> dict[str, np.ndarray]:
    """One datum CSV, refused unless its rows are exactly the split's *role* tags: a row that is
    gone would otherwise be a tag nobody misses."""
    path = directory / name
    got = list(read_points_csv(path, frame="TLS_GLOBAL", kind="ctr"))
    want = [f"{t}.{ids.CTR}" for t in ids.sorted_tag_ids(tags)]
    if got != want:
        raise ContractError(
            _t("csv_ids", path=path, got=", ".join(got), role=role, want=", ".join(want))
        )
    return _points(path)


def verify_site(loaded: LoadedSite, sensor_ids: Sequence[str]) -> SiteInputs:
    """Steps 3 and 4: the leak check, the pins the checks of *sensor_ids* read, and the datum."""
    pins = [_sensor_pins(loaded, s) for s in sensor_ids]
    where = {p.where: p for p in loaded.pins()}
    datum_dir = where["datum.record"].path
    _refuse_leak(loaded, datum_dir)
    only = {w for w in where if w.startswith("datum.")}
    only |= {w for p in pins for w in (p.tags.where, p.registration.where)}
    verified = {v.pin.where: v for v in verify_pins(loaded, only=only)}
    check_pinned_datum(loaded, verified)
    split = loaded.site.split
    centerline_path = where["datum.centerline"].path
    return SiteInputs(
        loaded=loaded,
        verified=verified,
        datum=verified["datum.record"].loaded,
        control=_datum_points(datum_dir, DatumRecord.CONTROL_CSV, "control", split.control),
        check=_datum_points(datum_dir, DatumRecord.CHECK_CSV, "check", split.check),
        centerline=_centerline(centerline_path),
        centerline_path=centerline_path,
    )


# ---------------------------------------------------------------- one sensor


@dataclass(frozen=True)
class SensorCheck:
    """A registration that passed. ``inputs`` and ``rehash`` are for the record that embeds
    ``block``: the check CSV and the centerline are bound by ``datum.json`` and hashed again too."""

    block: RegisterCheck
    T: Sim3
    inputs: list[InputRef]
    rehash: list[Rehash]


def _load_registration(pin: SitePin) -> RegistrationRecord:
    rec, directory = load_registration(pin.path)
    if sha256_file(directory / REGISTRATION_FILE) != pin.sha256:
        raise ContractError(f"{pin.where}: {pin.path} changed while it was read")
    return rec


def _binding_problems(reg: RegistrationRecord, tags: TagSetRecord, datum: DatumRecord) -> list[str]:
    problems = []
    if reg.sfm_model_sha256 != tags.pose_source.model_sha256:
        problems.append(_t("model", got=reg.sfm_model_sha256, want=tags.pose_source.model_sha256))
    if reg.reference_sha256 != datum.reference_cloud.reg_sha256:
        problems.append(
            _t("reference", got=reg.reference_sha256, want=datum.reference_cloud.reg_sha256)
        )
    if reg.basis != BASIS[datum.basis]:
        problems.append(_t("basis", got=reg.basis, datum=datum.basis, want=BASIS[datum.basis]))
    ranges = None
    if datum.target_ranges_m is not None:
        ranges = [tuple(map(float, r.split(":"))) for r in datum.target_ranges_m.split(",")]
    if reg.initial_support.ranges_m != ranges:
        problems.append(_t("ranges", got=reg.initial_support.ranges_m, want=ranges))
    if reg.icp.used or reg.icp_support is not None:
        problems.append(_t("icp"))
    if reg.ransac_fallback_used:
        problems.append(_t("fallback", which="the registration"))
    return problems


def _recorded_matrix(reg: RegistrationRecord) -> np.ndarray | None:
    """The recorded 4 x 4 as it is written, or None. ``Sim3.from_matrix`` would hide a bad last
    row and raise on a damaged rotation."""
    if [len(row) for row in reg.T_tls_from_sfm] != [4, 4, 4, 4]:
        return None
    M = np.array(reg.T_tls_from_sfm, dtype=np.float64)
    return M if np.isfinite(M).all() and M[3].tolist() == [0.0, 0.0, 0.0, 1.0] else None


def _loo(src: np.ndarray, dst: np.ndarray) -> list[float]:
    """Each point's residual under the similarity fitted without it (``fit.loo_residuals`` has no
    scale). Recorded, never a gate."""
    out = []
    for i in range(len(src)):
        keep = np.arange(len(src)) != i
        out.append(float(np.linalg.norm(umeyama(src[keep], dst[keep]).apply(src[i]) - dst[i])))
    return out


def _place(along: _Along, i: int) -> dict[str, Any]:
    """Where the datum has the tag, so that every sensor's row of one tag says the same. ``left``
    is the side of the centerline seen towards increasing chainage, for a ceiling tag too."""
    return {
        "chainage_m": float(along.chainage[i]),
        "wall_side": "left" if along.lateral[i] >= 0 else "right",
    }


def _xyz(p: np.ndarray) -> tuple[float, float, float]:
    return (float(p[0]), float(p[1]), float(p[2]))


def _open(
    inputs: SiteInputs, sensor_id: str, pins: _SensorPins
) -> tuple[RegistrationRecord, LoadedSet[TagSetRecord]]:
    """The registration, fitted to this datum's control CSV (exit 3), and the sensor's tag set."""
    reg = _load_registration(pins.registration)
    control_sha = inputs.datum.record.outputs.control_csv_sha256
    if reg.initial_support.sha256 != control_sha:
        raise ProtocolViolation(
            _t(
                "support",
                sensor=sensor_id,
                got=reg.initial_support.sha256,
                want=control_sha,
                path=inputs.datum.directory / DatumRecord.CONTROL_CSV,
            )
        )
    tagset: LoadedSet[TagSetRecord] = inputs.verified[pins.tags.where].loaded
    tags = tagset.record
    if tags.frame != "SFM_INTERNAL" or not tags.outputs:
        raise ContractError(
            _t(
                "tagset",
                where=pins.tags.where,
                tagset_id=tags.tagset_id,
                frame=tags.frame,
                kind=tags.pose_source.kind,
                n=sum(t.status == "accepted" for t in tags.tags),
            )
        )
    check_tagset_csvs(tagset, pins.tags.where)
    return reg, tagset


def _compare_recorded(
    reg: RegistrationRecord, T: Sim3, points: np.ndarray, say: Callable[[str], None]
) -> tuple[float | None, list[str]]:
    """TH17: how far the recorded matrix, and the recorded scale, move a tag point against *T*."""
    recorded = _recorded_matrix(reg)
    if recorded is None:
        return None, [_t("matrix")]
    D = recorded - T.matrix()
    diff = float(np.linalg.norm(points @ D[:3, :3].T + D[:3, 3], axis=1).max())
    scale_diff = abs(reg.scale - T.s) * float(np.linalg.norm(points, axis=1).max())
    limit = MAX_REDERIVE_DIFF_M
    say(
        _t(
            "difference",
            n=len(points),
            diff=diff,
            recorded=reg.scale,
            scale_diff=scale_diff,
            limit=limit,
        )
    )
    problems = []
    if not diff <= limit:
        problems.append(_t("rederive", diff=diff, limit=limit))
    if not scale_diff <= limit:
        problems.append(_t("scale", recorded=reg.scale, scale=T.s, diff=scale_diff, limit=limit))
    return diff, problems


def _check_rows(
    inputs: SiteInputs, sfm: dict[str, np.ndarray], T: Sim3, say: Callable[[str], None]
) -> list[dict[str, Any]]:
    """The error of every check tag the sensor has: its point after *T* minus the datum's."""
    seen = [k for k in inputs.check if k in sfm]
    if not seen:
        return []
    truth = np.array([inputs.check[k] for k in seen])
    got = T.apply(np.array([sfm[k] for k in seen]))
    along = _along(inputs.centerline, truth)
    rows = []
    for i, k in enumerate(seen):
        error = got[i] - truth[i]
        row = {
            "id": k,
            "error_m": float(np.linalg.norm(error)),
            "error_xyz_m": _xyz(error),
            "xyz": _xyz(got[i]),
            **_place(along, i),
        }
        rows.append(row)
        say(
            _t(
                "check",
                tag=k,
                err=row["error_m"],
                dx=error[0],
                dy=error[1],
                dz=error[2],
                xyz=_fmt_xyz(got[i]),
                ch=row["chainage_m"],
                side=row["wall_side"],
            )
        )
    return rows


def check_sensor(inputs: SiteInputs, sensor_id: str, say: Callable[[str], None]) -> SensorCheck:
    """Steps 5 to 8 for one sensor of *inputs*; *say* gets each number as it is computed."""
    datum = inputs.datum.record
    pins = _sensor_pins(inputs.loaded, sensor_id)
    reg, tagset = _open(inputs, sensor_id, pins)
    tags = tagset.record
    sfm = _points(tagset.directory / SFM_CSV)
    say(
        _t(
            "datum",
            datum_id=datum.datum_id,
            basis=datum.basis,
            n_control=len(inputs.control),
            n_check=len(inputs.check),
        )
    )
    say(
        _t(
            "registration",
            registration_id=reg.registration_id,
            basis=reg.basis,
            sfm_id=reg.sfm_id,
            allowed=reg.claim_allowed,
            n=len(reg.claim_refusals),
        )
    )
    for role, points in (("control", inputs.control), ("check", inputs.check)):
        missing = [k for k in points if k not in sfm]
        say(
            _t(
                "seen",
                role=role,
                tagset_id=tags.tagset_id,
                n=len(points) - len(missing),
                n_all=len(points),
                missing=", ".join(missing) or "none",
            )
        )

    problems = _binding_problems(reg, tags, datum)
    common = [k for k in inputs.control if k in sfm]
    if len(common) < 3:
        problems.append(
            _t(
                "too_few",
                n=len(common),
                tags=", ".join(common) or "none",
                limit=sitefit.MIN_CONTROL,
            )
        )
        raise _refused(inputs, sensor_id, problems)

    # 6. the fit of `eval register` made again: match_by_id's order decides the RANSAC draws
    src, dst, names = match_by_id(sfm, inputs.control)
    T, mask, fell_back = align_correspondences(src, dst, **FIT)
    say(
        _t(
            "fit",
            scale=T.s,
            n_used=int(mask.sum()),
            n=len(names),
            limit=FIT["inlier_m"],
            fell_back=fell_back,
        )
    )
    if fell_back:
        problems.append(_t("fallback", which="the fit made again"))
    diff, differs = _compare_recorded(reg, T, np.array(list(sfm.values())), say)
    problems += differs

    # 7. the control tags that fit used
    moved = T.apply(src)
    residual = np.linalg.norm(moved - dst, axis=1)
    along = _along(inputs.centerline, dst)
    order = sorted(range(len(names)), key=lambda i: ids.point_sort_key(names[i]))
    used = [i for i in order if mask[i]]
    excluded = []
    for i in order:
        if mask[i]:
            continue
        row = {"id": names[i], "residual_m": float(residual[i]), **_place(along, i)}
        excluded.append(row)
        say(
            _t(
                "excluded",
                tag=row["id"],
                res=row["residual_m"],
                ch=row["chainage_m"],
                side=row["wall_side"],
            )
        )
    loo = _loo(src[used], dst[used]) if len(used) > 3 else [None] * len(used)
    control = []
    for i, without in zip(used, loo, strict=True):
        row = {
            "id": names[i],
            "residual_m": float(residual[i]),
            "xyz": _xyz(moved[i]),
            **_place(along, i),
        }
        control.append(row)
        say(
            _t(
                "control",
                tag=row["id"],
                res=row["residual_m"],
                loo="undefined" if without is None else f"{without:.6g} m",
                xyz=_fmt_xyz(moved[i]),
                ch=row["chainage_m"],
                side=row["wall_side"],
            )
        )
    lay = sitefit.layout(dst[used], along.chainage[used], along.length)
    s1, s2, s3 = lay.sigma_m
    say(
        _t(
            "layout",
            n=lay.n_control,
            s1=s1,
            s2=s2,
            s3=s3,
            r21=_ratio(lay.s2_s1),
            r31=_ratio(lay.s3_s1),
            cov=lay.coverage,
            verdict=lay.verdict if not lay.reasons else f"refused ({','.join(lay.reasons)})",
        )
    )
    problems += [_t("layout_refused", problem=p) for p in lay.problems()]
    refl = sitefit.reflection_test(T.s * src[used], dst[used])
    say(
        _t(
            "reflection",
            proper=refl.rms_proper,
            reflect=refl.rms_reflect,
            verdict=refl.verdict,
        )
    )
    # On tags in one plane both fits are equal up to rounding; such a layout is refused as such.
    flat = {"too_few_control_tags", "near_collinear", "near_coplanar"} & set(lay.reasons)
    if refl.verdict == "mirror" and not flat:
        problems.append(_t("mirror", reflect=refl.rms_reflect, proper=refl.rms_proper))
    check = _check_rows(inputs, sfm, T, say)

    # 8. last, so that a rule above names its own reason (the model was compared in step 5)
    try:
        check_registration(reg, reg.sfm_model_sha256)
    except ContractError as e:
        problems.append(_t("claim", error=e))
    if problems:
        raise _refused(inputs, sensor_id, problems)

    block = RegisterCheck(
        sensor_id=sensor_id,
        registration=_registration_block(reg, pins.registration.sha256),
        bindings={
            "datum_record_sha256": inputs.datum.record_sha256,
            "split_sha256": datum.split_sha256,
            "tags_json_sha256": tagset.record_sha256,
            "sfm_csv_sha256": tags.member_shas()[SFM_CSV],
            "control_csv_sha256": datum.outputs.control_csv_sha256,
        },
        rederive={
            "max_point_diff_m": diff,
            "inlier_mask": {names[i]: bool(mask[i]) for i in order},
            "fell_back": fell_back,
        },
        support={
            "declared": list(inputs.control),
            "used": [names[i] for i in used],
            "excluded_by_ransac": excluded,
            "layout": {
                "sigma_m": lay.sigma_m,
                "s2_s1": lay.s2_s1,
                "s3_s1": lay.s3_s1,
                "coverage": lay.coverage,
                "verdict": lay.verdict,
            },
        },
        reflection_test={
            "rms_proper": refl.rms_proper,
            "rms_reflect": refl.rms_reflect,
            "verdict": refl.verdict,
        },
        residuals={
            "control": control,
            "control_loo_m": {names[i]: v for i, v in zip(used, loo, strict=True)},
            "check": check,
        },
        scale=T.s,
        status="ok",
    )
    refs, rehash = _files(inputs, pins, tagset)
    return SensorCheck(block, T, refs, rehash)


def _refused(inputs: SiteInputs, sensor_id: str, problems: list[str]) -> ContractError:
    return ContractError(
        _t(
            "refused",
            site=inputs.loaded.path,
            sensor=sensor_id,
            n=len(problems),
            problems="; ".join(problems),
        )
    )


def _registration_block(reg: RegistrationRecord, sha256: str) -> CheckedRegistration:
    support = reg.initial_support
    try:
        return CheckedRegistration(
            record_sha256=sha256,
            registration_id=reg.registration_id,
            basis=reg.basis,
            sfm_id=reg.sfm_id,
            sfm_model_sha256=reg.sfm_model_sha256,
            initial_support={
                "sha256": support.sha256,
                "n_points": support.n_points,
                "ranges_m": support.ranges_m,
                "null_reasons": {} if support.ranges_m else {"ranges_m": "basis_known_target"},
            },
            icp_used=reg.icp.used,
            ransac_fallback_used=reg.ransac_fallback_used,
            reference_sha256=reg.reference_sha256,
            claim_allowed=reg.claim_allowed,
            claim_refusals=reg.claim_refusals,
        )
    except ValidationError as e:  # a value Phase 3 reads and register_sfm never writes
        raise ContractError(_t("words", error=e)) from None


def _files(
    inputs: SiteInputs, pins: _SensorPins, tagset: LoadedSet[TagSetRecord]
) -> tuple[list[InputRef], list[Rehash]]:
    """The five files the check is bound to (§6.1 pin order) and everything to hash again."""
    datum = inputs.datum
    outputs = datum.record.outputs
    sfm_csv_sha = tagset.record.member_shas()[SFM_CSV]
    csv = DatumRecord.CONTROL_CSV
    bound = [
        ("datum", pins.datum.raw, datum.directory / DatumRecord.RECORD_FILE, pins.datum.sha256),
        ("tags", pins.tags.raw, tagset.directory / TagSetRecord.RECORD_FILE, pins.tags.sha256),
        (
            "registration",
            pins.registration.raw,
            pins.registration.path / REGISTRATION_FILE,
            pins.registration.sha256,
        ),
        (
            "sfm_targets",
            f"{pins.tags.raw.rstrip('/')}/{SFM_CSV}",
            tagset.directory / SFM_CSV,
            sfm_csv_sha,
        ),
        (
            "control_targets",
            f"{pins.datum.raw.rstrip('/')}/{csv}",
            datum.directory / csv,
            outputs.control_csv_sha256,
        ),
    ]
    refs = [InputRef(role=role, path_as_given=raw, sha256=sha) for role, raw, _, sha in bound]
    rehash = [Rehash(path, sha, role) for role, _, path, sha in bound]
    check_csv = datum.directory / DatumRecord.CHECK_CSV
    rehash.append(Rehash(check_csv, outputs.check_csv_sha256, "check targets"))
    rehash.append(Rehash(inputs.centerline_path, datum.record.centerline.sha256, "centerline"))
    return refs, rehash


# ---------------------------------------------------------------- the command


@dataclass(frozen=True)
class RegisterCheckResult:
    regchk_id: str
    lines: list[str]
    check: SensorCheck
    published: Published | None


def register_check(
    site_path: str | Path,
    sensor_id: str,
    out_root: str | Path | None = None,
    *,
    emit: Callable[[str], None] | None = None,
) -> RegisterCheckResult:
    """Check the registration of *sensor_id*; publish ``regchk_<id>/`` under *out_root* when it
    passes. An input that is there but cannot be read is exit 2, never a traceback (§7.2)."""
    try:
        return _register_check(site_path, sensor_id, out_root, emit)
    except OSError as e:
        raise ContractError(
            f"{site_path}: an input cannot be read ({e}); nothing was written"
        ) from None


def _register_check(
    site_path: str | Path,
    sensor_id: str,
    out_root: str | Path | None,
    emit: Callable[[str], None] | None,
) -> RegisterCheckResult:
    lines: list[str] = []

    def say(line: str) -> None:
        lines.append(line)
        if emit is not None:
            emit(line)

    loaded = load_site(site_path)
    pins = _sensor_pins(loaded, sensor_id)
    prov = current_provenance()
    regchk_id = ids.output_id(
        PREFIX,
        pins.shas(),
        {"sensor_id": sensor_id, "split_sha256": loaded.site.split_sha256()},
        provenance=prov,
    )
    if out_root is not None:
        refuse_existing(out_root, PREFIX, regchk_id, RECORD_FILE)
    say(_t("head", site=loaded.path, sensor=sensor_id))
    say(
        _t(
            "id",
            regchk_id=regchk_id,
            out=out_root if out_root is not None else _t("read_only"),
        )
    )
    check = check_sensor(verify_site(loaded, [sensor_id]), sensor_id, say)
    if out_root is None:
        say(_t("pass_read_only"))
        return RegisterCheckResult(regchk_id, lines, check, None)

    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")

    def make(published: list[tuple[str, str]], method: str) -> bytes:
        return record_bytes(
            TagRegistrationCheckRecord(
                **check.block.model_dump(),
                regchk_id=regchk_id,
                created_at=created_at,
                inputs=check.inputs,
                members=[],
                publish_method=method,
                provenance=prov,
            )
        )

    published = publish_set(out_root, PREFIX, regchk_id, [], RECORD_FILE, make, check.rehash)
    say(_t("pass_wrote", directory=published.directory))
    return RegisterCheckResult(regchk_id, lines, check, published)


__all__ = [
    "BASIS",
    "FIT",
    "TEMPLATES",
    "RegisterCheckResult",
    "SensorCheck",
    "SiteInputs",
    "check_sensor",
    "register_check",
    "verify_site",
]
