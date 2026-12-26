"""``minegs site datum-check SITE.yaml [--out-root DIR]`` (docs/PHASE10_CONTRACT.md §6.6–§6.9, §7.1,
§8.1, §8.3, AD-5, AD-8, AD-13, AD-14, AD-22, TH12–TH19, TH24; P10-1, P10-2).

The datum binds the site's control and check tags to TLS_GLOBAL, the frame the 0C ``e57_pinhole``
dataset declares. Order of work (D20; §8.1: an existing output is refused once the sha256s that
decide the output id are known, before any input is parsed or anything is computed):

1. ``site.yaml`` is read by :func:`minegs.site.load.load_site` (every SiteRecord rule). The datum
   inputs must all be pinned: ``datum.e57_dataset``, ``datum.reference_cloud``, ``datum.e57_tags``
   (a TLS_GLOBAL tag set, or ``datum.e57_tags.picked``), ``datum.centerline`` and, with basis
   survey, ``datum.survey``. Every missing pin is named in one refusal (before M1b this is the
   expected pilot result, §1.5).
2. The output id's inputs are the sha256s of those files, read as bytes and not parsed: the survey
   or picked CSV, the centerline CSV, the dataset's ``manifest.json`` and the record JSON of the
   reference cloud and of the E57 tag set (a directory without its record is incomplete, 미완료,
   and refused). Its parameters are the basis, ``split_sha256``, ``tag_spec_sha256``, the E57
   side's form and the survey declaration (D3). The site.yaml sha256 is not one of them, so a new
   description or a new sensor pin keeps the datum (P10-T47). Then ``datum_<id>/`` is refused when
   anything is there.
3. The pins are verified (``verify_pins``, the datum inputs only) and the inputs consumed
   (:mod:`minegs.site.consume`): the 0C dataset (``tls_global_definition``), the reference cloud
   of that dataset, and the E57 tag set in TLS_GLOBAL from that dataset or the picked CSV bound to
   the reference cloud's ``reference_TLS_GLOBAL.ply`` (``picked_in_sha256``, §6.7).
4. The survey CSV (§6.6; NEU becomes ENU, ``projected_grid`` coordinates become ground ones by
   ``c + (p − c)/k`` with ``c`` the mean of the survey rows) and the picked CSV give every split tag
   ``.ctr`` as the midpoint of its complete diagonal(s): TH13 (survey: 15 mm, midpoints 10 mm) or
   TH14 (picked: 40 mm, 40 mm). The E57 tag set gives the accepted tags; TH12 holds their sides
   within 20 mm of the declared side. Every split tag must be on both sides: a missing or rejected
   one is refused by name, never intersected away (P10-T43).
5. Basis survey: SE3 survey → TLS_GLOBAL on the control ``.ctr`` (Umeyama without scale, no
   RANSAC, nothing dropped; :mod:`minegs.site.fit`), every control tag's leave-one-out residual
   < 0.10 m, the reflection test (a better reflection names mirrored axes, X=북/Y=동), the Sim(3)
   diagnostic ``|s − 1| ≤ 0.01`` (unit or grid scale) and the check-tag residuals (the
   Matterport check error). Basis e57: the control and check ``.ctr`` are the E57 ones and
   ``target_ranges_m`` is the union of ``[ch − 0.5, ch + 0.5]`` over the control chainages
   (TH18, AD-8).
6. The layout of the control ``.ctr`` (AD-5/TH15) and the centerline rule (TH19, every split tag
   within 10 m, else ``centerline_not_in_tag_frame``) are measured on the E57 side, which is in
   TLS_GLOBAL by its record whatever the fit (M1a reading; a rigid fit changes no σ).
7. Every computed number is printed (``emit`` gets each line as it is made). Any refusal is one
   exit-2 message naming every failed rule. Without ``--out-root`` nothing is written. With it and
   every rule passing, ``targets_TLS_GLOBAL_control.csv``, ``targets_TLS_GLOBAL_check.csv`` and
   ``pnp_points_TLS_GLOBAL.csv`` (AD-22: surveyed corners moved by the SE3, the E57 tag set's
   triangulated corners, or the picked corners; never ``.ctr``, never an invented corner) are
   published, then ``datum.json``, after every input was hashed again (P10-T119).

There is no exit 3 and no exit 4: the command is numpy only. site.yaml free text (``frame_label``,
the picked CSV's ``tool`` and ``operator``) is recorded verbatim where §6.9 names it and never
printed.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

import numpy as np

from minegs.core.errors import ContractError
from minegs.core.provenance import sha256_file
from minegs.core.publish import Published, Rehash, publish_set, refuse_existing
from minegs.site import fit as sitefit
from minegs.site import ids
from minegs.site.consume import (
    BUILD_CONFIG_FILE,
    MANIFEST_FILE,
    E57Dataset,
    E57TagSet,
    ReferenceCloud,
    check_e57_tagset,
    check_reference_cloud,
    open_e57_dataset,
)
from minegs.site.csvio import points_csv_bytes, read_survey_csv
from minegs.site.guard import require_clean
from minegs.site.load import LoadedSite, PickedPin, SitePin, load_site, verify_pins
from minegs.site.records import (
    DATUM_THRESHOLDS,
    DatumRecord,
    InputRef,
    ReferenceCloudRecord,
    TagSetRecord,
    current_provenance,
    record_bytes,
    record_path,
)

RECORD_FILE = DatumRecord.RECORD_FILE
PREFIX = DatumRecord.PREFIX
TH = DATUM_THRESHOLDS
#: The two diagonals of a tag and their corners (§6.6: every split tag needs one complete one).
DIAGONALS: tuple[tuple[str, str, str], ...] = (("c0c2", "c0", "c2"), ("c1c3", "c1", "c3"))
_SQRT2 = math.sqrt(2.0)

Origin = Literal["survey", "e57_triangulated", "picked_by_human"]

#: Every fixed console and refusal text of ``site datum-check``; each is checked by the AD-25
#: guard where it is used (a hit is a bug: ``AssertionError``). ``{}`` take minegs' numbers,
#: codes and digests and the user's paths and ids verbatim, never site.yaml free text.
TEMPLATES: dict[str, str] = {
    "head": "site datum-check {site} (basis {basis})",
    "id": "  datum id {datum_id}; out-root {out}",
    "read_only": "none (read only; nothing is written)",
    "dataset": (
        "  e57 dataset {dataset_id}: camera_mode {camera_mode}, source_frame {mode}, manifest "
        "sha256 {sha}"
    ),
    "reference": (
        "  reference cloud {ref_id}: {n_full} points (reference_TLS_GLOBAL.ply), {n_reg} points "
        "(reference_TLS_GLOBAL_reg.ply), frame TLS_GLOBAL"
    ),
    "e57_triangulated": (
        "  e57 side: tag set {tagset_id} (frame TLS_GLOBAL, triangulated), {n_acc} accepted, "
        "{n_rej} rejected"
    ),
    "e57_picked": (
        "  e57 side: picked CSV ({n_rows} rows, picked in reference_TLS_GLOBAL.ply sha256 {sha}), "
        "origin picked_by_human, frame TLS_GLOBAL"
    ),
    "e57_tag": "    {tag}: side error {err:+.4g} mm (limit {limit:g} mm) {state}",
    "e57_missing": "    {tag}: not on the E57 side",
    "e57_rejected": "    {tag}: rejected on the E57 side ({reasons})",
    "survey": (
        "  survey: {n_rows} rows, axis_order {axis}{swap}, coordinate_kind {kind}, k {k}, unit m"
    ),
    "swap": " (columns x and y swapped to ENU)",
    "corner_tag": (
        "    {tag}: diagonals {diags}; length error {errs} (limit {limit:g} mm); midpoint "
        "disagreement {mid} (limit {mid_limit:g} mm); .ctr {ctr}"
    ),
    "corner_missing": "    {tag}: no surveyed corner",
    "corner_unused": "    {pid}: surveyed without its diagonal partner; not used",
    "row_unused": "    {n} rows name tags outside the split; not used: {tags}",
    "fit": (
        "  fit SE3 survey -> TLS_GLOBAL on {n} control .ctr (Umeyama, no scale, no RANSAC): "
        "rms {rms:.6g} m, max {max:.6g} m"
    ),
    "fit_tag": "    {tag}: residual {res:.6g} m, leave-one-out {loo:.6g} m (limit < {limit:g} m)",
    "check_tag": "    check {tag}: {res:.6g} m (survey vs E57 .ctr after the SE3)",
    "sim3": (
        "  sim3 diagnostic: scale {scale:.9g}, |s - 1| {dev:.6g} (limit {limit:g}), rms {rms:.6g} m"
    ),
    "reflection": (
        "  reflection test: rms proper {proper:.6g} m, rms reflect {reflect:.6g} m: {verdict}"
    ),
    "layout": (
        "  layout of the control .ctr: n_control {n}, sigma_m {s1:.6g} {s2:.6g} {s3:.6g}, s2/s1 "
        "{r21} (limit {l21:g}), s3/s1 {r31} (limit {l31:g}), sigma3 {s3:.6g} m (limit {ls3:g} m), "
        "coverage {cov:.6g} (limit {lcov:g}): {verdict}"
    ),
    "layout_tag": "    {tag}: chainage {ch:.6g} m, lateral {lat:+.6g} m",
    "centerline": (
        "  centerline: length {length:.6g} m; largest distance of a split tag .ctr "
        "{dmax:.6g} m (limit {limit:g} m)"
    ),
    "centerline_tag": "    {tag}: {dist:.6g} m from the centerline, chainage {ch:.6g} m",
    "ranges": "  target_ranges_m {ranges}",
    "pnp": "  pnp points: {n_rows} corners of {n_tags} tags (origin {origin}); no .ctr row",
    "template": "  register command template: {template}",
    "pass_read_only": "site datum-check: pass; no --out-root, so nothing was written",
    "pass_wrote": "site datum-check: pass; wrote {directory}",
    # refusals
    "missing_pins": (
        "{site}: datum-check needs these datum inputs pinned in site.yaml, and they are not: "
        "{missing}. The E57 side (datum.e57_tags, datum.reference_cloud) is made by M1b's "
        "`ingest tags triangulate --e57-dataset` and `site reference-cloud`, or picked by a "
        "person in that reference cloud (docs/PHASE10_CONTRACT.md §1.5, §6.1 pin order)"
    ),
    "refused": (
        "{site}: datum-check refused ({n} rule(s) failed; every computed number is printed "
        "above): {problems}"
    ),
    "no_input_file": "{where}: no file at {path}",
    "no_dataset_manifest": "{where}: {path} has no {name}",
    "changed": "{where}: {path} changed while it was read (sha256 {a} then {b})",
    "outside_tags": (
        "{what}: rows {pids} name tags that are not in site.yaml tags.ids; fix the ids or the "
        "tag list"
    ),
    "missing_tags": (
        "missing_split_tag: {side} has no {tags}; every split tag is needed on both sides and "
        "none is dropped (docs/PHASE10_CONTRACT.md §6.9, §8.3)"
    ),
    "rejected_tags": (
        "missing_split_tag: the E57 tag set rejected {tags}; every split tag is needed on both "
        "sides and none is dropped (P10-T43)"
    ),
    "no_diagonal": (
        "no_complete_diagonal: {what} {tag} has corners {corners} but no complete diagonal "
        "(c0+c2 or c1+c3)"
    ),
    "diag_length": (
        "diagonal_length_mismatch: {what} {tag} {diag} is {d:.6g} m, the declared side gives "
        "{want:.6g} m (error {err:+.4g} mm, limit {limit:g} mm): a corner is mis-numbered (an "
        "adjacent corner named as its diagonal partner?) or mis-measured"
    ),
    "diag_mid": (
        "diagonal_midpoint_mismatch: {what} {tag}: the midpoints of c0c2 and c1c3 are "
        "{mid:.4g} mm apart (limit {limit:g} mm)"
    ),
    "side": (
        "e57_side_length: {tags} (limit {limit:g} mm; TH12): the E57 tag sides differ from the "
        "declared side in site.yaml"
    ),
    "loo": (
        "loo_residual: {tags} (limit < {limit:g} m; TH16): a control tag's survey or E57 position "
        "is off; nothing is dropped"
    ),
    "mirror": (
        "axis_order: the reflection fits better than the proper fit (rms {reflect:.6g} m against "
        "{proper:.6g} m): the survey axes look mirrored, e.g. X=북/Y=동 (NEU) declared as ENU; "
        "check datum.survey.axis_order (TH16)"
    ),
    "scale": (
        "unit_or_grid_scale: |s_sim3 - 1| = {dev:.6g} > {limit:g} (scale {scale:.9g}): the survey "
        "is not in metres on the ground (feet or mm, or projected_grid coordinates without their "
        "combined_scale_factor; TH16)"
    ),
    "grid_k": (
        "grid_scale_out_of_range: datum.survey.combined_scale_factor {k!r} is not in the open "
        "interval ({lo:g}, {hi:g}) a projected_grid declaration needs (TH16)"
    ),
    "layout_refused": "{problem}",
    "centerline_refused": (
        "centerline_not_in_tag_frame: {tags} (limit {limit:g} m; TH19): the centerline is not in "
        "the tags' frame TLS_GLOBAL"
    ),
    "picked_binding": (
        "datum.e57_tags.picked: picked_in_sha256 {picked_in} is not the sha256 of the bound "
        "reference cloud's reference_TLS_GLOBAL.ply ({full}); points picked in another cloud "
        "have no known frame (docs/PHASE10_CONTRACT.md §6.7, P10-T48)"
    ),
    "centerline_unreadable": "datum.centerline {path}: not a centerline CSV ({error})",
}


def _t(key: str, **values: Any) -> str:
    template = TEMPLATES[key]
    require_clean([template], f"site datum-check template {key!r}")
    return template.format(**values)


# ---------------------------------------------------------------- the inputs and the output id


@dataclass(frozen=True)
class _Input:
    where: str
    role: str
    pin: SitePin
    #: The file whose bytes give the sha256 (the record JSON of a directory pin).
    path: Path
    sha256: str


def _required(loaded: LoadedSite) -> list[str]:
    d = loaded.site.datum
    missing = []
    if d.e57_dataset is None:
        missing.append("datum.e57_dataset (the 0C e57_pinhole dataset that defines TLS_GLOBAL)")
    if d.reference_cloud is None:
        missing.append("datum.reference_cloud")
    if d.e57_tags is None:
        missing.append("datum.e57_tags (a TLS_GLOBAL tag set, or datum.e57_tags.picked)")
    if d.basis == "survey" and d.survey is None:
        missing.append("datum.survey (basis survey)")
    if d.centerline is None:
        missing.append("datum.centerline")
    return missing


def _inputs(loaded: LoadedSite) -> list[_Input]:
    """The datum inputs and the sha256 of their bytes (no file is parsed here; §8.1)."""
    pins = {p.where: p for p in loaded.pins()}
    d = loaded.site.datum
    tags_where = "datum.e57_tags.picked" if isinstance(d.e57_tags, PickedPin) else "datum.e57_tags"
    wanted = [
        ("datum.e57_dataset", "e57_dataset"),
        ("datum.reference_cloud", "reference_cloud"),
        (tags_where, "picked" if tags_where.endswith("picked") else "e57_tags"),
    ]
    if d.basis == "survey":
        wanted.append(("datum.survey", "survey"))
    wanted.append(("datum.centerline", "centerline"))
    out = []
    for where, role in wanted:
        pin = pins[where]
        if role == "e57_dataset":
            path = pin.path / MANIFEST_FILE
            if not path.is_file():
                raise ContractError(
                    _t("no_dataset_manifest", where=where, path=pin.path, name=MANIFEST_FILE)
                )
        elif role == "reference_cloud":
            path = record_path(pin.path, ReferenceCloudRecord)
        elif role == "e57_tags":
            path = record_path(pin.path, TagSetRecord)
        else:
            path = pin.path
            if not path.is_file():
                raise ContractError(_t("no_input_file", where=where, path=path))
        out.append(_Input(where, role, pin, path, sha256_file(path)))
    return out


def _parameters(loaded: LoadedSite) -> dict[str, Any]:
    site = loaded.site
    d = site.datum
    survey = None
    if d.basis == "survey" and d.survey is not None:
        s = d.survey
        survey = {
            "axis_order": s.axis_order,
            "coordinate_kind": s.coordinate_kind,
            "combined_scale_factor": None
            if s.combined_scale_factor is None
            else float(s.combined_scale_factor),
            "unit": s.unit,
            "frame_label": s.frame_label,
            "sigma_m": None if s.sigma_m is None else float(s.sigma_m),
        }
    picked = d.e57_tags.picked if isinstance(d.e57_tags, PickedPin) else None
    return {
        "basis": d.basis,
        "split_sha256": site.split_sha256(),
        "tag_spec_sha256": site.tag_spec_sha256(),
        "e57_tags": "picked_by_human" if picked is not None else "triangulated",
        "picked_in_sha256": None if picked is None else picked.picked_in_sha256,
        "survey": survey,
    }


# ---------------------------------------------------------------- corner tables (§6.6, §6.7)


@dataclass
class CornerTag:
    """One split tag of a survey or picked CSV."""

    tag_id: str
    corners: dict[str, np.ndarray]
    diagonals: list[str] = field(default_factory=list)
    diag_err_m: dict[str, float] = field(default_factory=dict)
    midpoint_m: float | None = None
    ctr: np.ndarray | None = None

    def used_corners(self) -> list[str]:
        used = {c for name, a, b in DIAGONALS if name in self.diagonals for c in (a, b)}
        return [c for c in ids.CORNERS if c in used]


@dataclass
class CornerTable:
    tags: dict[str, CornerTag]
    missing: list[str]
    problems: list[str]
    unused_corners: list[str]
    unused_rows: list[str]


def corner_table(
    points: dict[str, np.ndarray],
    split_tags: list[str],
    side_of: Callable[[str], float],
    *,
    max_diag_m: float,
    max_mid_m: float,
    what: str,
) -> CornerTable:
    """Every split tag's diagonals and ``.ctr`` (the midpoint, or the mean of both midpoints)."""
    tags: dict[str, CornerTag] = {}
    missing: list[str] = []
    problems: list[str] = []
    unused_corners: list[str] = []
    for tag in split_tags:
        corners = {c: points[f"{tag}.{c}"] for c in ids.CORNERS if f"{tag}.{c}" in points}
        if not corners:
            missing.append(tag)
            continue
        ct = CornerTag(tag, corners)
        mids = []
        want = side_of(tag) * _SQRT2
        for name, a, b in DIAGONALS:
            if a in corners and b in corners:
                ct.diagonals.append(name)
                d = float(np.linalg.norm(corners[a] - corners[b]))
                ct.diag_err_m[name] = d - want
                mids.append((corners[a] + corners[b]) / 2.0)
                if abs(d - want) > max_diag_m:
                    problems.append(
                        _t(
                            "diag_length",
                            what=what,
                            tag=tag,
                            diag=name,
                            d=d,
                            want=want,
                            err=1000 * (d - want),
                            limit=1000 * max_diag_m,
                        )
                    )
        if not mids:
            problems.append(_t("no_diagonal", what=what, tag=tag, corners=",".join(corners)))
        else:
            if len(mids) == 2:
                ct.midpoint_m = float(np.linalg.norm(mids[0] - mids[1]))
                if ct.midpoint_m > max_mid_m:
                    problems.append(
                        _t(
                            "diag_mid",
                            what=what,
                            tag=tag,
                            mid=1000 * ct.midpoint_m,
                            limit=1000 * max_mid_m,
                        )
                    )
            ct.ctr = np.mean(mids, axis=0)
        used = set(ct.used_corners())
        unused_corners += [f"{tag}.{c}" for c in corners if c not in used]
        tags[tag] = ct
    split = set(split_tags)
    unused_rows = sorted(
        {pid.split(".")[0] for pid in points if pid.split(".")[0] not in split},
        key=ids.tag_number,
    )
    return CornerTable(tags, missing, problems, unused_corners, unused_rows)


def _table_points(table: Any, tag_ids: list[str], what: str) -> dict[str, np.ndarray]:
    outside = [pid for pid in table.points if pid.split(".")[0] not in set(tag_ids)]
    if outside:
        raise ContractError(_t("outside_tags", what=what, pids=", ".join(outside[:12])))
    return {pid: np.asarray(xyz, dtype=np.float64) for pid, xyz in table.points.items()}


def _survey_ground(points: dict[str, np.ndarray], pin: Any) -> dict[str, np.ndarray]:
    """§6.6: NEU → ENU (x and y swapped), then ``c + (p − c)/k`` for projected_grid."""
    if pin.axis_order == "NEU":
        points = {pid: p[[1, 0, 2]] for pid, p in points.items()}
    if pin.coordinate_kind == "projected_grid":
        k = float(pin.combined_scale_factor)
        c = np.mean(list(points.values()), axis=0)
        points = {pid: c + (p - c) / k for pid, p in points.items()}
    return points


# ---------------------------------------------------------------- E57 side


@dataclass
class E57Side:
    origin: Literal["triangulated", "picked_by_human"]
    ctr: dict[str, np.ndarray]
    corners: dict[str, dict[str, np.ndarray]]
    side_err_mm: dict[str, float]
    missing: list[str]
    rejected: dict[str, list[str]]
    problems: list[str]
    lines: list[str]
    tagset: E57TagSet | None = None
    picked_table: CornerTable | None = None


def _triangulated_side(tagset: E57TagSet, split_tags: list[str], side_of: Any) -> E57Side:
    tags = tagset.tags()
    side = E57Side("triangulated", {}, {}, {}, [], {}, [], [], tagset=tagset)
    over: list[str] = []
    for tag in split_tags:
        t = tags.get(tag)
        if t is None:
            side.missing.append(tag)
            side.lines.append(_t("e57_missing", tag=tag))
            continue
        if t.status != "accepted" or t.ctr is None or t.corners is None or t.side_lengths_m is None:
            side.rejected[tag] = list(t.reasons)
            side.lines.append(_t("e57_rejected", tag=tag, reasons=",".join(t.reasons)))
            continue
        declared = side_of(tag)
        sides = [getattr(t.side_lengths_m, k) for k in ("c0c1", "c1c2", "c2c3", "c3c0")]
        worst = max((s - declared for s in sides), key=abs)
        err_mm = 1000.0 * worst
        side.side_err_mm[tag] = err_mm
        bad = abs(err_mm) > TH["max_side_err_mm"]
        if bad:
            over.append(f"{tag} {err_mm:+.4g} mm")
        side.lines.append(
            _t(
                "e57_tag",
                tag=tag,
                err=err_mm,
                limit=TH["max_side_err_mm"],
                state="over" if bad else "ok",
            )
        )
        side.ctr[tag] = np.asarray(t.ctr, dtype=np.float64)
        side.corners[tag] = {
            c: np.asarray(getattr(t.corners, c), dtype=np.float64) for c in ids.CORNERS
        }
    if over:
        side.problems.append(_t("side", tags=", ".join(over), limit=TH["max_side_err_mm"]))
    if side.rejected:
        side.problems.append(
            _t(
                "rejected_tags",
                tags=", ".join(f"{k} ({','.join(v)})" for k, v in side.rejected.items()),
            )
        )
    return side


def _picked_side(
    pin: SitePin, picked: Any, ref: ReferenceCloud, site: Any, split_tags: list[str]
) -> E57Side:
    full = ref.record.full.sha256
    if picked.picked_in_sha256 != full:
        raise ContractError(_t("picked_binding", picked_in=picked.picked_in_sha256, full=full))
    table = read_survey_csv(pin.path, what="picked CSV (datum.e57_tags.picked)")
    pts = _table_points(table, list(site.tags.ids), "datum.e57_tags.picked")
    ct = corner_table(
        pts,
        split_tags,
        site.tags.side_of,
        max_diag_m=TH["picked_max_diag_err_m"],
        max_mid_m=TH["picked_max_midpoint_m"],
        what="picked",
    )
    side = E57Side("picked_by_human", {}, {}, {}, list(ct.missing), {}, list(ct.problems), [])
    side.picked_table = ct
    side.lines.append(_t("e57_picked", n_rows=table.n_rows, sha=full))
    side.lines += _corner_lines(ct, TH["picked_max_diag_err_m"], TH["picked_max_midpoint_m"])
    for tag, t in ct.tags.items():
        if t.ctr is not None:
            side.ctr[tag] = t.ctr
            side.corners[tag] = {c: t.corners[c] for c in t.used_corners()}
    return side


def _fmt_xyz(p: np.ndarray | None) -> str:
    if p is None:
        return "undefined"
    return "(" + ", ".join(f"{float(v):.6f}" for v in p) + ")"


def _corner_lines(ct: CornerTable, max_diag_m: float, max_mid_m: float) -> list[str]:
    lines = []
    for tag in ct.missing:
        lines.append(_t("corner_missing", tag=tag))
    for tag, t in ct.tags.items():
        errs = ", ".join(f"{k} {1000 * v:+.4g} mm" for k, v in t.diag_err_m.items()) or "none"
        mid = "one diagonal" if t.midpoint_m is None else f"{1000 * t.midpoint_m:.4g} mm"
        lines.append(
            _t(
                "corner_tag",
                tag=tag,
                diags=",".join(t.diagonals) or "none",
                errs=errs,
                limit=1000 * max_diag_m,
                mid=mid,
                mid_limit=1000 * max_mid_m,
                ctr=_fmt_xyz(t.ctr),
            )
        )
    for pid in ct.unused_corners:
        lines.append(_t("corner_unused", pid=pid))
    if ct.unused_rows:
        lines.append(_t("row_unused", n=len(ct.unused_rows), tags=",".join(ct.unused_rows)))
    return lines


# ---------------------------------------------------------------- centerline


@dataclass(frozen=True)
class _Along:
    chainage: np.ndarray
    distance: np.ndarray
    lateral: np.ndarray
    length: float


def _centerline(path: Path) -> Any:
    from minegs.core.centerline import Centerline

    try:
        return Centerline.from_csv(path, frame="TLS_GLOBAL", source="design")
    except ContractError as e:
        raise ContractError(_t("centerline_unreadable", path=path, error=e)) from None
    except (ValueError, IndexError, KeyError) as e:  # a bare float() or a missing column
        raise ContractError(_t("centerline_unreadable", path=path, error=e)) from None


def _along(cl: Any, points: np.ndarray) -> _Along:
    s, r = cl.project(points)
    R, origin = cl.frames_at(s)
    lateral = np.einsum("ij,ij->i", points - origin, R[:, :, 1])
    return _Along(np.asarray(s), np.asarray(r), lateral, float(cl.length))


def target_ranges(chainages: list[float], half_width_m: float) -> str:
    """D21 / AD-8: the union of ``[ch − w, ch + w]``, merged and ascending, as ``lo:hi,...``."""
    spans = sorted((float(c) - half_width_m, float(c) + half_width_m) for c in chainages)
    merged: list[list[float]] = []
    for lo, hi in spans:
        if merged and lo <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], hi)
        else:
            merged.append([lo, hi])
    return ",".join(f"{lo!r}:{hi!r}" for lo, hi in merged)


def register_template(basis: str, datum_id: str, ranges: str | None) -> str:
    """§6.9 / §7.1 / AD-32: the ``eval register`` command for one sensor (no ICP or gate flags)."""
    parts = [
        f"minegs eval register SFM_DIR SITE_DIR/out/registration/SENSOR_ID_{datum_id}/",
        "--basis known_target" if basis == "survey" else "--basis sim3_to_tls",
        "--targets TAG_DIR/targets_SFM_INTERNAL.csv",
        "--targets-tls DATUM_DIR/targets_TLS_GLOBAL_control.csv",
    ]
    if basis == "e57":
        parts.append(f"--target-ranges-m {ranges}")
    parts.append("--reference-ply REF_DIR/reference_TLS_GLOBAL_reg.ply")
    return " ".join(parts)


# ---------------------------------------------------------------- the command


@dataclass(frozen=True)
class DatumResult:
    datum_id: str
    lines: list[str]
    published: Published | None
    record: DatumRecord | None


def _ratio(v: float | None) -> str:
    return "undefined" if v is None else f"{v:.6g}"


def datum_check(
    site_path: str | Path,
    out_root: str | Path | None = None,
    *,
    emit: Callable[[str], None] | None = None,
) -> DatumResult:
    """Check the datum of *site_path*; publish ``datum_<id>/`` under *out_root* when it passes.

    An input that is there but cannot be read is exit 2, never a traceback (§7.2), like ``tags
    triangulate``: nothing is written (every write of ``publish_set`` already maps its own
    ``OSError`` and removes what it wrote, so an ``OSError`` here is a read).
    """
    try:
        return _datum_check(site_path, out_root, emit)
    except OSError as e:
        raise ContractError(
            f"{site_path}: an input cannot be read ({e}); nothing was written"
        ) from None


def _datum_check(
    site_path: str | Path,
    out_root: str | Path | None,
    emit: Callable[[str], None] | None,
) -> DatumResult:
    lines: list[str] = []

    def say(line: str) -> None:
        lines.append(line)
        if emit is not None:
            emit(line)

    loaded = load_site(site_path)
    site = loaded.site
    dblock = site.datum
    missing = _required(loaded)
    if missing:
        raise ContractError(_t("missing_pins", site=loaded.path, missing="; ".join(missing)))

    # 2. the output id from the input bytes, then the early refusal (§8.1)
    inputs = _inputs(loaded)
    prov = current_provenance()
    datum_id = ids.output_id(
        PREFIX, [i.sha256 for i in inputs], _parameters(loaded), provenance=prov
    )
    if out_root is not None:
        refuse_existing(out_root, PREFIX, datum_id, RECORD_FILE)
    say(_t("head", site=loaded.path, basis=dblock.basis))
    say(
        _t(
            "id",
            datum_id=datum_id,
            out=out_root if out_root is not None else _t("read_only"),
        )
    )

    # 3. pins and the consumed records
    by_where = {i.where: i for i in inputs}
    verified = {v.pin.where: v for v in verify_pins(loaded, only=set(by_where))}
    for i in inputs:
        now = verified[i.where].pin.sha256
        if now != i.sha256:
            raise ContractError(_t("changed", where=i.where, path=i.path, a=i.sha256, b=now))
    ds_in = by_where["datum.e57_dataset"]
    dataset = open_e57_dataset(ds_in.pin.path, ds_in.sha256)
    say(
        _t(
            "dataset",
            dataset_id=dataset.dataset_id,
            camera_mode=dataset.camera_mode,
            mode=dataset.source_frame_mode,
            sha=dataset.manifest_sha256,
        )
    )
    ref = check_reference_cloud(verified["datum.reference_cloud"].loaded, dataset)
    say(
        _t(
            "reference",
            ref_id=ref.record.ref_id,
            n_full=ref.record.full.n_points,
            n_reg=ref.record.reg_subsample.n_points,
        )
    )

    split = site.split
    split_tags = ids.sorted_tag_ids([*split.control, *split.check, *split.photo])
    control = ids.sorted_tag_ids(split.control)
    check = ids.sorted_tag_ids(split.check)
    problems: list[str] = []

    # 4a. the E57 side
    if isinstance(dblock.e57_tags, PickedPin):
        pin = by_where["datum.e57_tags.picked"].pin
        e57 = _picked_side(pin, dblock.e57_tags.picked, ref, site, split_tags)
    else:
        tagset = check_e57_tagset(verified["datum.e57_tags"].loaded, dataset)
        rec = tagset.record
        n_acc = sum(t.status == "accepted" for t in rec.tags)
        say(
            _t(
                "e57_triangulated",
                tagset_id=rec.tagset_id,
                n_acc=n_acc,
                n_rej=len(rec.tags) - n_acc,
            )
        )
        e57 = _triangulated_side(tagset, split_tags, site.tags.side_of)
    for line in e57.lines:
        say(line)
    problems += e57.problems
    if e57.missing:
        problems.append(_t("missing_tags", side="the E57 side", tags=", ".join(e57.missing)))

    # 4b. the survey side
    survey_table: CornerTable | None = None
    survey_info: dict[str, Any] | None = None
    if dblock.basis == "survey":
        spin = dblock.survey
        s_in = by_where["datum.survey"]
        table = read_survey_csv(s_in.pin.path, what="survey CSV (datum.survey)")
        pts = _survey_ground(_table_points(table, list(site.tags.ids), "datum.survey"), spin)
        survey_table = corner_table(
            pts,
            split_tags,
            site.tags.side_of,
            max_diag_m=TH["survey_max_diag_err_m"],
            max_mid_m=TH["survey_max_midpoint_m"],
            what="survey",
        )
        k = None if spin.combined_scale_factor is None else float(spin.combined_scale_factor)
        say(
            _t(
                "survey",
                n_rows=table.n_rows,
                axis=spin.axis_order,
                swap=_t("swap") if spin.axis_order == "NEU" else "",
                kind=spin.coordinate_kind,
                k="none" if k is None else repr(k),
            )
        )
        for line in _corner_lines(
            survey_table, TH["survey_max_diag_err_m"], TH["survey_max_midpoint_m"]
        ):
            say(line)
        problems += survey_table.problems
        if survey_table.missing:
            problems.append(
                _t("missing_tags", side="the survey", tags=", ".join(survey_table.missing))
            )
        lo, hi = TH["grid_k_open_interval"]
        if spin.coordinate_kind == "projected_grid" and not (k is not None and lo < k < hi):
            problems.append(_t("grid_k", k=k, lo=lo, hi=hi))
        survey_info = {"n_rows": table.n_rows, "k": k}

    complete = not e57.missing and not e57.rejected and set(e57.ctr) >= set(split_tags)
    if survey_table is not None:
        complete = complete and all(
            survey_table.tags.get(t) is not None and survey_table.tags[t].ctr is not None
            for t in split_tags
        )
    if not complete:
        raise ContractError(
            _t("refused", site=loaded.path, n=len(problems), problems="; ".join(problems))
        )

    # 5. the fit (basis survey)
    fit_block: dict[str, Any] | None = None
    T = None
    if survey_table is not None:
        P = np.array([survey_table.tags[t].ctr for t in control])
        Q = np.array([e57.ctr[t] for t in control])
        fit = sitefit.se3_fit(P, Q)
        T = fit.T
        loo = sitefit.loo_residuals(P, Q)
        refl = sitefit.reflection_test(P, Q)
        sim3 = sitefit.sim3_scale(P, Q)
        say(_t("fit", n=len(control), rms=fit.rms_m, max=fit.max_m))
        for t, r, lo in zip(control, fit.residual_m, loo, strict=True):
            say(_t("fit_tag", tag=t, res=float(r), loo=float(lo), limit=TH["max_loo_m"]))
        check_res = {
            t: float(np.linalg.norm(T.apply(survey_table.tags[t].ctr) - e57.ctr[t])) for t in check
        }
        for t, r in check_res.items():
            say(_t("check_tag", tag=t, res=r))
        say(
            _t(
                "sim3",
                scale=sim3.scale,
                dev=sim3.deviation,
                limit=TH["max_scale_deviation"],
                rms=sim3.rms_m,
            )
        )
        say(
            _t(
                "reflection",
                proper=refl.rms_proper,
                reflect=refl.rms_reflect,
                verdict=refl.verdict,
            )
        )
        bad_loo = [
            f"{t} {float(v):.6g} m"
            for t, v in zip(control, loo, strict=True)
            if v >= TH["max_loo_m"]
        ]
        if bad_loo:
            problems.append(_t("loo", tags=", ".join(bad_loo), limit=TH["max_loo_m"]))
        if refl.verdict == "mirror":
            problems.append(_t("mirror", reflect=refl.rms_reflect, proper=refl.rms_proper))
        if sim3.deviation > TH["max_scale_deviation"]:
            problems.append(
                _t("scale", dev=sim3.deviation, limit=TH["max_scale_deviation"], scale=sim3.scale)
            )
        fit_block = {
            "model": "SE3",
            "T_tls_from_survey": tuple(tuple(float(v) for v in row) for row in T.matrix()),
            "control_residual_m": {
                t: float(r) for t, r in zip(control, fit.residual_m, strict=True)
            },
            "loo_residual_m": {t: float(v) for t, v in zip(control, loo, strict=True)},
            "rms_m": fit.rms_m,
            "max_m": fit.max_m,
            "check_residual_m": check_res,
            "sim3_diag": {"scale": sim3.scale, "rms_m": sim3.rms_m},
            "reflection_test": {
                "rms_proper": refl.rms_proper,
                "rms_reflect": refl.rms_reflect,
                "verdict": refl.verdict,
            },
        }

    # 6. layout and centerline on the E57 side (TLS_GLOBAL)
    cl_in = by_where["datum.centerline"]
    cl = _centerline(cl_in.pin.path)
    control_pts = np.array([e57.ctr[t] for t in control])
    along_c = _along(cl, control_pts)
    lay = sitefit.layout(control_pts, along_c.chainage, along_c.length)
    s1, s2, s3 = lay.sigma_m
    say(
        _t(
            "layout",
            n=lay.n_control,
            s1=s1,
            s2=s2,
            s3=s3,
            r21=_ratio(lay.s2_s1),
            l21=sitefit.MIN_S2_S1,
            r31=_ratio(lay.s3_s1),
            l31=sitefit.MIN_S3_S1,
            ls3=sitefit.MIN_SIGMA3_M,
            cov=lay.coverage,
            lcov=sitefit.MIN_COVERAGE,
            verdict=lay.verdict if not lay.reasons else f"refused ({','.join(lay.reasons)})",
        )
    )
    for t, ch, lat in zip(control, along_c.chainage, along_c.lateral, strict=True):
        say(_t("layout_tag", tag=t, ch=float(ch), lat=float(lat)))
    for problem in lay.problems():
        problems.append(_t("layout_refused", problem=problem))
    all_pts = np.array([e57.ctr[t] for t in split_tags])
    along_all = _along(cl, all_pts)
    dmax = float(along_all.distance.max())
    say(
        _t(
            "centerline",
            length=along_all.length,
            dmax=dmax,
            limit=TH["max_centerline_distance_m"],
        )
    )
    far = []
    for t, dist, ch in zip(split_tags, along_all.distance, along_all.chainage, strict=True):
        say(_t("centerline_tag", tag=t, dist=float(dist), ch=float(ch)))
        if dist > TH["max_centerline_distance_m"]:
            far.append(f"{t} {float(dist):.6g} m")
    if far:
        problems.append(
            _t("centerline_refused", tags=", ".join(far), limit=TH["max_centerline_distance_m"])
        )

    ranges = None
    if dblock.basis == "e57":
        ranges = target_ranges([float(c) for c in along_c.chainage], TH["target_half_width_m"])
        say(_t("ranges", ranges=ranges))

    # 7. outputs (computed whether or not they are written)
    if dblock.basis == "survey":
        assert survey_table is not None and T is not None
        ctr_out = {t: T.apply(survey_table.tags[t].ctr) for t in split_tags}
        pnp_origin: Origin = "survey"
        pnp_corners = {
            t: {
                c: T.apply(survey_table.tags[t].corners[c])
                for c in survey_table.tags[t].used_corners()
            }
            for t in split_tags
        }
    else:
        ctr_out = {t: e57.ctr[t] for t in split_tags}
        pnp_origin = "e57_triangulated" if e57.origin == "triangulated" else "picked_by_human"
        pnp_corners = {t: dict(e57.corners[t]) for t in split_tags}
    pnp_rows = {f"{t}.{c}": xyz for t, cs in pnp_corners.items() for c, xyz in cs.items()}
    say(_t("pnp", n_rows=len(pnp_rows), n_tags=len(pnp_corners), origin=pnp_origin))
    template = register_template(dblock.basis, datum_id, ranges)
    say(_t("template", template=template))

    if problems:
        raise ContractError(
            _t("refused", site=loaded.path, n=len(problems), problems="; ".join(problems))
        )
    if out_root is None:
        say(_t("pass_read_only"))
        return DatumResult(datum_id=datum_id, lines=lines, published=None, record=None)

    members = [
        (
            DatumRecord.CONTROL_CSV,
            points_csv_bytes({f"{t}.ctr": ctr_out[t] for t in control}, "TLS_GLOBAL", "ctr"),
        ),
        (
            DatumRecord.CHECK_CSV,
            points_csv_bytes({f"{t}.ctr": ctr_out[t] for t in check}, "TLS_GLOBAL", "ctr"),
        ),
        (DatumRecord.PNP_CSV, points_csv_bytes(pnp_rows, "TLS_GLOBAL", "corner")),
    ]
    rehash = _rehash(inputs, dataset, ref, e57)
    input_refs = _input_refs(inputs, dataset)
    body = _body(
        loaded,
        datum_id=datum_id,
        dataset=dataset,
        ref=ref,
        e57=e57,
        survey_table=survey_table,
        survey_info=survey_info,
        fit_block=fit_block,
        lay=lay,
        along_c=along_c,
        control=control,
        ranges=ranges,
        pnp_corners=pnp_corners,
        pnp_origin=pnp_origin,
        template=template,
        inputs=inputs,
    )
    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    built: dict[str, DatumRecord] = {}

    def make(published: list[tuple[str, str]], method: str) -> bytes:
        shas = dict(published)
        record = DatumRecord(
            **body,
            datum_id=datum_id,
            created_at=created_at,
            inputs=input_refs,
            members=[{"name": n, "sha256": s} for n, s in published],
            publish_method=method,
            provenance=prov,
            outputs={
                "control_csv_sha256": shas[DatumRecord.CONTROL_CSV],
                "check_csv_sha256": shas[DatumRecord.CHECK_CSV],
                "pnp_points_csv_sha256": shas[DatumRecord.PNP_CSV],
            },
        )
        built["record"] = record
        return record_bytes(record)

    published = publish_set(out_root, PREFIX, datum_id, members, RECORD_FILE, make, rehash)
    say(_t("pass_wrote", directory=published.directory))
    return DatumResult(datum_id=datum_id, lines=lines, published=published, record=built["record"])


def _rehash(
    inputs: list[_Input], dataset: E57Dataset, ref: ReferenceCloud, e57: E57Side
) -> list[Rehash]:
    out = [Rehash(i.path, i.sha256, i.where) for i in inputs]
    out.append(Rehash(dataset.build_config_path, dataset.build_config_sha256, "datum.e57_dataset"))
    rec = ref.record
    out.append(Rehash(ref.full_path, rec.full.sha256, "datum.reference_cloud"))
    out.append(Rehash(ref.reg_path, rec.reg_subsample.sha256, "datum.reference_cloud"))
    if e57.tagset is not None:
        shas = e57.tagset.record.member_shas()
        for p in e57.tagset.member_paths():
            out.append(Rehash(p, shas[p.name], "datum.e57_tags"))
    return out


def _input_refs(inputs: list[_Input], dataset: E57Dataset) -> list[InputRef]:
    out = []
    for i in inputs:
        out.append(InputRef(role=i.role, path_as_given=i.pin.raw, sha256=i.sha256))
        if i.role == "e57_dataset":
            out.append(
                InputRef(
                    role="build_config",
                    path_as_given=f"{i.pin.raw.rstrip('/')}/{BUILD_CONFIG_FILE}",
                    sha256=dataset.build_config_sha256,
                )
            )
    return out


def _body(
    loaded: LoadedSite,
    *,
    datum_id: str,
    dataset: E57Dataset,
    ref: ReferenceCloud,
    e57: E57Side,
    survey_table: CornerTable | None,
    survey_info: dict[str, Any] | None,
    fit_block: dict[str, Any] | None,
    lay: sitefit.LayoutResult,
    along_c: _Along,
    control: list[str],
    ranges: str | None,
    pnp_corners: dict[str, dict[str, np.ndarray]],
    pnp_origin: Origin,
    template: str,
    inputs: list[_Input],
) -> dict[str, Any]:
    site = loaded.site
    dblock = site.datum
    split = {k: ids.sorted_tag_ids(v) for k, v in site.split.as_dict().items()}
    by_where = {i.where: i for i in inputs}
    null_reasons: dict[str, str] = {}
    if e57.origin == "triangulated":
        e57_tags: dict[str, Any] = {
            "origin": "triangulated",
            "tags_json_sha256": by_where["datum.e57_tags"].sha256,
            "picked": None,
            "side_err_mm": dict(e57.side_err_mm),
            "null_reasons": {"picked": "origin_triangulated"},
        }
    else:
        picked = dblock.e57_tags.picked  # type: ignore[union-attr]
        e57_tags = {
            "origin": "picked_by_human",
            "tags_json_sha256": None,
            "picked": {
                "sha256": by_where["datum.e57_tags.picked"].sha256,
                "picked_in_sha256": picked.picked_in_sha256,
            },
            "side_err_mm": {},
            "null_reasons": {"tags_json_sha256": "origin_picked_by_human"},
        }
    survey = None
    if survey_table is not None and survey_info is not None:
        spin = dblock.survey
        per_tag = {}
        for t, ct in survey_table.tags.items():
            entry: dict[str, Any] = {
                "diagonals_used": list(ct.diagonals),
                "diag_length_err_m": dict(ct.diag_err_m),
                "midpoint_disagreement_m": ct.midpoint_m,
            }
            if ct.midpoint_m is None:
                entry["null_reasons"] = {"midpoint_disagreement_m": "one_diagonal"}
            per_tag[t] = entry
        reasons = {}
        if survey_info["k"] is None:
            reasons["k"] = "local_ground"
        if spin.frame_label is None:
            reasons["frame_label"] = "not_declared"
        survey = {
            "file": spin.file,
            "sha256": by_where["datum.survey"].sha256,
            "n_rows": survey_info["n_rows"],
            "axis_order": spin.axis_order,
            "coordinate_kind": spin.coordinate_kind,
            "k": survey_info["k"],
            "frame_label": spin.frame_label,
            "per_tag": per_tag,
            "null_reasons": reasons,
        }
    else:
        null_reasons["survey"] = "basis_e57"
    if fit_block is None:
        null_reasons["fit"] = "basis_e57"
    if ranges is None:
        null_reasons["target_ranges_m"] = "basis_survey"
    s1, s2, s3 = lay.sigma_m
    layout = {
        "n_control": lay.n_control,
        "sigma_m": (s1, s2, s3),
        "s2_s1": lay.s2_s1,
        "s3_s1": lay.s3_s1,
        "coverage": lay.coverage,
        "chainage_m": {t: float(c) for t, c in zip(control, along_c.chainage, strict=True)},
        "lateral_m": {t: float(v) for t, v in zip(control, along_c.lateral, strict=True)},
        "verdict": lay.verdict,
        "reasons": list(lay.reasons),
    }
    return {
        "basis": dblock.basis,
        "frame": "TLS_GLOBAL",
        "split": split,
        "split_sha256": site.split_sha256(),
        "tag_spec": site.tag_spec(),
        "tag_spec_sha256": site.tag_spec_sha256(),
        "tls_global_definition": dataset.definition(),
        "e57_tags": e57_tags,
        "survey": survey,
        "fit": fit_block,
        "layout": layout,
        "target_ranges_m": ranges,
        "centerline": {"sha256": by_where["datum.centerline"].sha256},
        "reference_cloud": ref.ref(),
        "pnp_points": {
            "per_tag": {
                t: {"corners": list(cs), "origin": pnp_origin} for t, cs in pnp_corners.items()
            }
        },
        "register_command_template": template,
        "null_reasons": null_reasons,
    }


__all__ = [
    "DIAGONALS",
    "TEMPLATES",
    "CornerTable",
    "CornerTag",
    "DatumResult",
    "corner_table",
    "datum_check",
    "register_template",
    "target_ranges",
]
