"""The 360 preconditions of ``tags triangulate --sfm`` (docs/PHASE10_CONTRACT.md §8.2, TH7–TH10,
§13.6 TH10 record of 2026-12-20, Q3 (a), Q49 (a), Q51 (a); P10-T17–T20, P10-T125, P10-T126).

A ``video360`` frame set is triangulated only when its SfM model kept the ring rig: every
quantity below is judged from ``images.txt``/``cameras.txt`` (inside ``model_sha256``) and the
frame set's CropRecords, never from ``frames.txt``, ``rigs.txt`` or ``rig_config.json``
(P10-T20). A crop is *registered* when ``images.txt`` names it.

* **TH7 K match.** Over every registered crop, ``|K_model / K_crop − 1|`` for each of fx, fy,
  cx, cy (SIMPLE_PINHOLE: fx = fy = f); limit 1e-6 (``crop_intrinsics_drift``).
* **TH8 view-stream completeness.** For each view (CropRecord ``view``, in order of first
  appearance), its registered crops / the registered crops of the most-registered view; a view
  with none counts as 0; limit ≥ 0.90 (``view_stream_incomplete``).
* **TH9 same-panorama centre spread.** For each registered panorama (CropRecord
  ``parent_frame``, in order of first appearance), ``max_i |C_i − mean|`` over its registered
  crops' centres, divided by the median distance between consecutive registered panoramas'
  mean centres (scale-free in SFM_INTERNAL); ``p50/p95/max`` over panoramas, judged on the max;
  limit 0.05 (``rig_inconsistent``). With fewer than two registered panoramas, or a median step
  of 0, the spread is undefined (null) and the set is refused (fail closed).
* **TH10 rotation disagreement** (formula of 2026-12-20, Q3 (a)). For each crop
  ``R_wp,i = R_world_from_cam_i · R_cam_i_from_pano``, ``R_cam_i_from_pano`` built from the
  CropRecord's yaw and pitch exactly as the rig config is (``CropView.R_scanner_from_cam``,
  ``minegs/ingest/video/rig.py``); the reference is the panorama's first registered crop in
  CropRecord order and the panorama's disagreement is ``max_i ∠(R_wp,ref, R_wp,i)``;
  ``rot_disagreement_deg {p50, p95, max}`` is the distribution over panoramas (``numpy.percentile``,
  linear), judged on the max; limit 0.5° (``rig_inconsistent``). The largest pairwise angle per
  panorama is recorded as a diagnostic only.

Panoramas with no registered crop are listed by name (``unregistered_parents``), never dropped.

The judgement runs before any detection is processed. :meth:`Preconditions360.one_line` is the
one console line with every measured value, printed whether the set passes or not (Q51 (a));
:meth:`Preconditions360.refusal_message` is the one exit-2 message carrying every measured
value and its limit, not only the first that failed (Q49 (a)).
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from minegs.core.errors import ContractError
from minegs.site.guard import require_clean
from minegs.site.records import TAGSET_THRESHOLDS
from minegs.tags.colmap_text import TextModel, intrinsics

MAX_K_DEVIATION: float = TAGSET_THRESHOLDS["max_k_deviation"]
MIN_COMPLETENESS: float = TAGSET_THRESHOLDS["min_view_completeness"]
MAX_SPREAD: float = TAGSET_THRESHOLDS["max_parent_spread"]
MAX_ROT_DEG: float = TAGSET_THRESHOLDS["max_rot_disagreement_deg"]
#: How many names a refusal lists for one quantity; the count is always given.
_SHOWN = 20

#: Every text template of this module; checked by the AD-25 guard where it is used.
TEMPLATES: dict[str, str] = {
    "line": (
        "360 preconditions (TH7-TH10): TH7 max |K/K_crop - 1| {th7} (limit {lim7}); "
        "TH8 min view completeness {th8} (limit {lim8}); TH9 max panorama centre spread {th9} "
        "(limit {lim9}); TH10 rot_disagreement_deg p50 {p50} p95 {p95} max {p100} "
        "(limit {lim10}); registered {n_reg}/{n_crops} crops, {n_par_reg}/{n_par} panoramas; "
        "{verdict}"
    ),
    "refusal": (
        "360 preconditions refused ({reasons}): TH7 max |K/K_crop - 1| = {th7} (limit {lim7}"
        "{at7}); TH8 min view completeness = {th8} (limit {lim8}{at8}); TH9 max panorama "
        "centre spread = {th9} (limit {lim9}, median step {step}{at9}); TH10 rot_disagreement_deg "
        "p50 {p50} p95 {p95} max {p100} (limit {lim10}{at10}); registered {n_reg}/{n_crops} "
        "crops, {n_par_reg}/{n_par} panoramas{unreg}. The judgement reads images.txt, "
        "cameras.txt and the crop records only; nothing was written (docs/PHASE10_CONTRACT.md "
        "§8.2, TH7-TH10)"
    ),
    "worst_k": ", at {image} {param}",
    "worst_view": ", view {view} {n_reg}/{n_max}",
    "over": "; over the limit: {names}",
    "more": " (+{n} more)",
    "unregistered": "; unregistered panoramas: {names}",
    "undefined": "undefined ({reason})",
}

#: Why a value is null (reason codes, also the record's ``null_reasons`` wording).
UNDEFINED_TEXT: dict[str, str] = {
    "no_registered_crop": "no crop is registered",
    "fewer_than_two_registered_parents": "fewer than two registered panoramas",
    "zero_median_step": "the registered panoramas share one centre",
}


def _t(key: str, **values: Any) -> str:
    template = TEMPLATES[key]
    require_clean([template], "tags triangulate 360 preconditions")
    return template.format(**values)


def _num(v: float | None, reason: str | None = None) -> str:
    if v is None:
        return _t("undefined", reason=UNDEFINED_TEXT.get(reason or "", reason or "undefined"))
    return f"{v:.6g}"


def _angle_deg(Ra: np.ndarray, Rb: np.ndarray) -> float:
    """The rotation angle (degrees) of ``Raᵀ Rb``, accurate near 0 (atan2 of sin and cos)."""
    R = Ra.T @ Rb
    s = 0.5 * math.sqrt(
        (R[2, 1] - R[1, 2]) ** 2 + (R[0, 2] - R[2, 0]) ** 2 + (R[1, 0] - R[0, 1]) ** 2
    )
    c = 0.5 * (float(np.trace(R)) - 1.0)
    return math.degrees(math.atan2(s, c))


def r_pano_from_cam(yaw_deg: float, pitch_deg: float) -> np.ndarray:
    """``R_scanner_from_cam`` of a crop cut at (yaw, pitch), exactly as the rig config builds it
    (``minegs/ingest/video/rig.py`` ``rig_config_from_crops``)."""
    from minegs.ingest.common.equirect import CropView, RingCropSpec

    return CropView("crop", yaw_deg, pitch_deg, RingCropSpec()).R_scanner_from_cam


def _percentiles(values: Sequence[float]) -> tuple[float, float, float]:
    a = np.asarray(values, dtype=float)
    p50, p95 = np.percentile(a, [50.0, 95.0])
    return float(p50), float(p95), float(a.max())


@dataclass(frozen=True)
class Parent:
    """One registered panorama: its mean crop centre and its pano frame (the reference crop's)."""

    name: str
    centre: np.ndarray
    R_world_from_pano: np.ndarray


@dataclass
class Preconditions360:
    """The measured TH7–TH10 values of one 360 frame set and its SfM model."""

    n_crops: int
    n_parents: int
    registered: list[str]
    k_check: list[dict[str, Any]]
    th7_max: float | None
    th7_at: tuple[str, str] | None
    completeness: dict[str, tuple[int, int]]
    th8_min: float | None
    th8_at: str | None
    spread: dict[str, float | None]
    spread_by_parent: dict[str, float]
    th9_reason: str | None
    rot: dict[str, float] | None
    rot_by_parent: dict[str, float]
    rot_pairwise_max: dict[str, float]
    pano_convention: dict[str, Any]
    unregistered_parents: list[str]
    parents: dict[str, Parent] = field(default_factory=dict)

    # ---------------------------------------------------------- verdict

    @property
    def reasons(self) -> list[str]:
        """The reason codes of every failed (or undefined) quantity, TH7 → TH10."""
        out: list[str] = []
        if self.th7_max is None or self.th7_max > MAX_K_DEVIATION:
            out.append("crop_intrinsics_drift")
        if self.th8_min is None or self.th8_min < MIN_COMPLETENESS:
            out.append("view_stream_incomplete")
        th9 = self.spread["max"]
        th10 = None if self.rot is None else self.rot["max"]
        if th9 is None or th9 > MAX_SPREAD or th10 is None or th10 > MAX_ROT_DEG:
            out.append("rig_inconsistent")
        return out

    @property
    def passed(self) -> bool:
        return not self.reasons

    # ---------------------------------------------------------- console

    def _values(self) -> dict[str, str]:
        rot = self.rot or {}
        no_rot = None if self.rot is not None else "no_registered_crop"
        return {
            "th7": _num(self.th7_max, "no_registered_crop"),
            "th8": _num(self.th8_min, "no_registered_crop"),
            "th9": _num(self.spread["max"], self.th9_reason),
            "step": _num(self.spread["median_step"], self.th9_reason),
            "p50": _num(rot.get("p50"), no_rot),
            "p95": _num(rot.get("p95"), no_rot),
            "p100": _num(rot.get("max"), no_rot),
            "lim7": f"{MAX_K_DEVIATION:g}",
            "lim8": f"{MIN_COMPLETENESS:g}",
            "lim9": f"{MAX_SPREAD:g}",
            "lim10": f"{MAX_ROT_DEG:g}",
            "n_reg": str(len(self.registered)),
            "n_crops": str(self.n_crops),
            "n_par_reg": str(len(self.parents)),
            "n_par": str(self.n_parents),
        }

    def one_line(self) -> str:
        """Q51 (a): every measured TH7–TH10 value on one line, pass or not."""
        return _t("line", verdict="pass" if self.passed else "refused", **self._values())

    def refusal_message(self) -> str:
        """Q49 (a): one message with every measured value and limit (exit 2, no record)."""
        at7 = (
            "" if self.th7_at is None else _t("worst_k", image=self.th7_at[0], param=self.th7_at[1])
        )
        at8 = ""
        if self.th8_at is not None:
            n_reg, n_max = self.completeness[self.th8_at]
            at8 = _t("worst_view", view=self.th8_at, n_reg=n_reg, n_max=n_max)
        over9 = [p for p, v in self.spread_by_parent.items() if v > MAX_SPREAD]
        over10 = [p for p, v in self.rot_by_parent.items() if v > MAX_ROT_DEG]
        return _t(
            "refusal",
            reasons=", ".join(self.reasons),
            at7=at7,
            at8=at8,
            at9=self._names("over", [f"{p} {self.spread_by_parent[p]:.6g}" for p in over9]),
            at10=self._names("over", [f"{p} {self.rot_by_parent[p]:.6g}" for p in over10]),
            unreg=self._names("unregistered", self.unregistered_parents),
            **self._values(),
        )

    @staticmethod
    def _names(key: str, names: Sequence[str]) -> str:
        if not names:
            return ""
        shown = ", ".join(names[:_SHOWN])
        if len(names) > _SHOWN:
            shown += _t("more", n=len(names) - _SHOWN)
        return _t(key, names=shown)

    # ---------------------------------------------------------- record

    def record_block(self) -> dict[str, Any]:
        """§6.4 ``preconditions.360`` of a passing set (a refused set has no record)."""
        if not self.passed or self.rot is None:
            raise AssertionError("only a passing 360 judgement is written into a record")
        return {
            "k_check": self.k_check,
            "completeness": {v: [n, m] for v, (n, m) in self.completeness.items()},
            "spread": dict(self.spread),
            "rot_disagreement_deg": dict(self.rot),
            "rot_pairwise_max_deg": dict(self.rot_pairwise_max),
            "pano_convention": self.pano_convention,
            "unregistered_parents": list(self.unregistered_parents),
            "verdict": "pass",
        }


def rig_preconditions(
    crops: Sequence[Any], model: TextModel, pano_convention: dict[str, Any]
) -> Preconditions360:
    """TH7–TH10 of the CropRecords *crops* against *model* (cameras.txt + images.txt only).

    *pano_convention* is the frame set's convention, copied verbatim into the record. Every
    image of *model* must be one of the crops (the caller binds the model to the frame set).
    """
    if not crops:
        raise ContractError("a 360 frame set without crop records has no rig to check")
    by_name = model.by_name()
    names = [c.name for c in crops]
    if len(set(names)) != len(names):
        raise ContractError("the frame set names a crop twice in its crop records")
    stray = sorted(set(by_name) - set(names))
    if stray:
        raise ContractError(
            f"the SfM model registers {len(stray)} image(s) the frame set has no crop record for "
            f"(e.g. {stray[:3]}); it is not a reconstruction of this 360 frame set"
        )
    registered = [c for c in crops if c.name in by_name]

    # TH7
    k_check: list[dict[str, Any]] = []
    th7_max: float | None = None
    th7_at: tuple[str, str] | None = None
    for c in registered:
        image = by_name[c.name]
        model_k = intrinsics(model.cameras[image.camera_id])
        row: dict[str, Any] = {"image": c.name}
        for param, got, want in zip(
            ("fx", "fy", "cx", "cy"), model_k, (c.fx, c.fy, c.cx, c.cy), strict=True
        ):
            if want == 0 or not math.isfinite(want):
                raise ContractError(f"crop record {c.name}: {param} is {want}, not a crop K")
            dev = abs(got / want - 1.0)
            row[param] = dev
            if th7_max is None or dev > th7_max:
                th7_max, th7_at = dev, (c.name, param)
        k_check.append(row)

    # TH8
    views: dict[str, int] = {}
    for c in crops:
        views.setdefault(c.view, 0)
    for c in registered:
        views[c.view] += 1
    n_max = max(views.values())
    completeness = {v: (n, n_max) for v, n in views.items()} if n_max else {}
    th8_min: float | None = None
    th8_at: str | None = None
    for v, (n, top) in completeness.items():
        ratio = n / top
        if th8_min is None or ratio < th8_min:
            th8_min, th8_at = ratio, v

    # Registered panoramas, in CropRecord order of first appearance.
    order: list[str] = []
    members: dict[str, list[Any]] = {}
    for c in crops:
        if c.parent_frame not in members:
            order.append(c.parent_frame)
            members[c.parent_frame] = []
        if c.name in by_name:
            members[c.parent_frame].append(c)
    unregistered = [p for p in order if not members[p]]
    parents: dict[str, Parent] = {}
    deviation: dict[str, float] = {}
    rot_by_parent: dict[str, float] = {}
    pairwise: dict[str, float] = {}
    for p in order:
        own = members[p]
        if not own:
            continue
        centres = np.array([by_name[c.name].center for c in own])
        mean = centres.mean(axis=0)
        deviation[p] = float(np.max(np.linalg.norm(centres - mean, axis=1)))
        r_wp = [
            by_name[c.name].world_from_cam.R @ r_pano_from_cam(c.yaw_deg, c.pitch_deg).T
            for c in own
        ]
        rot_by_parent[p] = max(_angle_deg(r_wp[0], r) for r in r_wp)
        pairwise[p] = max(
            (_angle_deg(a, b) for i, a in enumerate(r_wp) for b in r_wp[i + 1 :]), default=0.0
        )
        parents[p] = Parent(p, mean, r_wp[0])

    # TH9
    spread: dict[str, float | None] = dict.fromkeys(("p50", "p95", "max", "median_step"))
    spread_by_parent: dict[str, float] = {}
    th9_reason: str | None = None
    if not parents:
        th9_reason = "no_registered_crop"
    elif len(parents) < 2:
        th9_reason = "fewer_than_two_registered_parents"
    else:
        means = [parents[p].centre for p in parents]
        steps = [float(np.linalg.norm(b - a)) for a, b in itertools.pairwise(means)]
        step = float(np.median(steps))
        if not step > 0 or not math.isfinite(step):
            th9_reason = "zero_median_step"
        else:
            spread_by_parent = {p: deviation[p] / step for p in parents}
            p50, p95, top = _percentiles(list(spread_by_parent.values()))
            spread = {"p50": p50, "p95": p95, "max": top, "median_step": step}

    # TH10
    rot: dict[str, float] | None = None
    if rot_by_parent:
        p50, p95, top = _percentiles(list(rot_by_parent.values()))
        rot = {"p50": p50, "p95": p95, "max": top}

    return Preconditions360(
        n_crops=len(crops),
        n_parents=len(order),
        registered=[c.name for c in registered],
        k_check=k_check,
        th7_max=th7_max,
        th7_at=th7_at,
        completeness=completeness,
        th8_min=th8_min,
        th8_at=th8_at,
        spread=spread,
        spread_by_parent=spread_by_parent,
        th9_reason=th9_reason,
        rot=rot,
        rot_by_parent=rot_by_parent,
        rot_pairwise_max=pairwise,
        pano_convention=dict(pano_convention),
        unregistered_parents=unregistered,
        parents=parents,
    )


__all__ = [
    "MAX_K_DEVIATION",
    "MAX_ROT_DEG",
    "MAX_SPREAD",
    "MIN_COMPLETENESS",
    "TEMPLATES",
    "Parent",
    "Preconditions360",
    "r_pano_from_cam",
    "rig_preconditions",
]
