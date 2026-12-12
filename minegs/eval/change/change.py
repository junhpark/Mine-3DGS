"""Epoch differencing (§11 change): ΔA(s) over the common chainage range -> ΔV. Diagnostic only.

``diff_sections`` is arithmetic over two section series. What it checks, and nothing more:

* the two epoch **labels** differ (caller strings — not the manifests' ``capture_epoch`` ids);
* ``interval_m``, ``thickness_m``, ``angle_bins`` and the series ``frame`` are equal;
* each series has no duplicate station (the gap rule's own ``_stations`` check) and no two
  stations sharing a pairing key, so pairing never picks one of them silently;
* at least two stations are common to both series.

``diff_section_inputs`` adds the one axis check possible without a dataset: when *both* inputs are
``SectionRecord`` artifacts, their ``reference_axis`` strings and ``reference_axis_sha256`` must be
equal (``axis_checked=True``). A bare series on either side means the axis is not checked at all
(``axis_checked=False``, ``reference_axis="unchecked"``); neither side's axis is borrowed.

It does **not** establish the pair conditions of the epoch-pair evaluator
(docs/PHASE7_CONTRACT.md §1, §6, §7; ``UNCHECKED_PAIR_CONDITIONS`` below): epoch identity
(``epoch_declared``, ``epoch_ids_distinct``, ``dataset_distinct``, ``raw_assets_disjoint``,
``spec_expectations``, ``capture_order``), coordinate frame and metric scale basis
(``build_config_verified``, ``source_admissible``, ``frame_gate``), a common reference axis
(``section_record``, ``axis_common``, ``axis_input_witness``, ``grid_identical``), overlapping
leak-free evaluated chainage (``spec_ranges``, ``epoch_protocol``, ``slab_containment``,
``coverage_complete``), evidence and identity (``section_evidence``, ``distinct_runs``,
``run_binding``, ``e2e_report_binding``), computation (``chunked``, ``method_identity``,
``real_execution``) and significance (``stability_declared``, ``significance_gate``,
``calibration_excluded``). Those belong to the pair evaluator ``minegs eval change-pair``, the
claim path (its CLI is not implemented yet). This result is permanently ``geometry_diagnostic``.

ΔV is integrated with the same gap rule every chainage integral in the project uses
(``minegs/eval/volume/coverage.py``: ``_stations`` decides which station is an observation,
``segmented_integral``/``finite_runs`` cut at every unobserved station and at every step wider
than ``interval_m``). One integrator: the epoch-pair kernel
(``minegs/eval/change/pair_measure.py``) uses these same helpers (docs/PHASE7_CONTRACT.md §5.5,
§8.3-8).
"""

from __future__ import annotations

from typing import Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field

from minegs.core.errors import ContractError
from minegs.eval.sections.sections import SectionSeries
from minegs.eval.volume.coverage import (
    EPS_M,
    Interval,
    _stations,
    segmented_integral,
    subtract_intervals,
)

__all__ = [
    "UNCHECKED_AXIS",
    "UNCHECKED_PAIR_CONDITIONS",
    "ChangeReport",
    "common_reference_axis",
    "diff_section_inputs",
    "diff_sections",
]

#: ``ChangeReport.reference_axis`` when the axis was not checked (a bare series on either side).
#: Not an axis string (``centerline:<source>:<file>``), so it cannot be mistaken for one.
UNCHECKED_AXIS = "unchecked"

#: Decimal places of the key a station is paired on. One rounding, used once for both series.
_KEY_DECIMALS = 6

#: The epoch-pair conditions (check names of docs/PHASE7_CONTRACT.md §6, §7) this diagnostic does
#: not establish, grouped as the console notice prints them. ``output_write_once``, ``spec_file``
#: and ``thresholds_file`` are about the pair evaluator's own files, not about the pair.
UNCHECKED_PAIR_CONDITIONS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "epoch identity",
        (
            "epoch_declared",
            "epoch_ids_distinct",
            "dataset_distinct",
            "raw_assets_disjoint",
            "spec_expectations",
            "capture_order",
        ),
    ),
    ("frame and scale basis", ("build_config_verified", "source_admissible", "frame_gate")),
    (
        "reference axis and grid",
        ("section_record", "axis_common", "axis_input_witness", "grid_identical"),
    ),
    (
        "evaluated chainage and leakage",
        ("spec_ranges", "epoch_protocol", "slab_containment", "coverage_complete"),
    ),
    (
        "evidence and identity",
        ("section_evidence", "distinct_runs", "run_binding", "e2e_report_binding"),
    ),
    ("computation", ("chunked", "method_identity", "real_execution")),
    ("significance", ("stability_declared", "significance_gate", "calibration_excluded")),
)


class ChangeReport(BaseModel):
    model_config = ConfigDict(extra="forbid")
    epoch_a: str
    epoch_b: str
    start_chainage_m: float
    end_chainage_m: float
    section_interval_m: float
    chainage_m: list[float]
    delta_area_m2: list[float | None]
    #: positive = b larger than a (excavation). ``None`` when no span was differenced: no two
    #: adjacent stations observed in both epochs means no volume, which is not a volume of 0.
    delta_volume_m3: float | None
    valid_section_count: int
    missing_section_count: int
    #: The axis both section records declare, when ``axis_checked``; ``UNCHECKED_AXIS`` when a
    #: bare series made the check impossible. A library caller of ``diff_sections`` supplies its
    #: own label and the report says ``axis_checked=False``.
    reference_axis: str
    #: The chainage spans ΔV was actually integrated over, and the spans inside the common range
    #: that neither epoch covered. ΔV is the sum over the first list and says nothing about the
    #: second (Phase 1C).
    differenced_intervals_m: list[Interval] = Field(default_factory=list)
    missing_intervals_m: list[Interval] = Field(default_factory=list)
    # never "change_volume": that claim belongs to the Phase 7 epoch-pair evaluator, and a report
    # read back with it is refused (docs/PHASE7_CONTRACT.md §4.5, §8.3-1)
    claim: Literal["geometry_diagnostic"] = "geometry_diagnostic"
    #: True only when both inputs were section records whose axis string and digest agree.
    axis_checked: bool = False
    thickness_m: float | None = None
    angle_bins: int | None = None
    frame: str | None = None


def common_reference_axis(rec_a, rec_b) -> tuple[str, bool]:
    """``(reference_axis, axis_checked)`` for two section inputs, refusing two different axes.

    Chainage is only the same quantity in both epochs if both were cut along the same axis.
    Subtracting areas indexed on two different polylines is not a change, it is a coordinate
    difference. Without a dataset the only evidence is what the two records say about
    themselves: the axis string and the digest of the axis file. A bare series says nothing,
    so with one on either side nothing is checked and nothing is borrowed from the other side.
    """
    if rec_a is None or rec_b is None:
        return UNCHECKED_AXIS, False
    axes = {rec_a.reference_axis, rec_b.reference_axis}
    if len(axes) > 1:
        raise ContractError(
            f"these section series were cut along different reference axes ({sorted(axes)}); "
            "their chainages do not refer to the same stations, so differencing them "
            "measures the axes, not the change"
        )
    if rec_a.reference_axis_sha256 != rec_b.reference_axis_sha256:
        raise ContractError(
            f"both section records name the reference axis {rec_a.reference_axis!r}, but they "
            f"were cut against different axis files (reference_axis_sha256 "
            f"{rec_a.reference_axis_sha256[:12]} vs {rec_b.reference_axis_sha256[:12]}); the "
            "same file name on two polylines renumbers every station"
        )
    return rec_a.reference_axis, True


def diff_section_inputs(
    rec_a, a: SectionSeries, rec_b, b: SectionSeries, epoch_a: str, epoch_b: str
) -> ChangeReport:
    """``diff_sections`` over two ``load_section_input`` results, with the record axis check."""
    axis, checked = common_reference_axis(rec_a, rec_b)
    return _diff(a, b, epoch_a, epoch_b, axis, axis_checked=checked)


def diff_sections(
    a: SectionSeries, b: SectionSeries, epoch_a: str, epoch_b: str, reference_axis: str
) -> ChangeReport:
    """ΔA, ΔV of two series. *reference_axis* is the caller's label; nothing checks it here."""
    return _diff(a, b, epoch_a, epoch_b, reference_axis, axis_checked=False)


def _keyed(series: SectionSeries, label: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Chainages, pairing keys and areas of one series, ascending; ambiguity is refused.

    ``_stations`` is the gap rule's own reading of a series: sorted, duplicates (within
    ``EPS_M``) refused, a non-finite area is no observation. A series can pass it and still
    hold two stations that round to the same key (1.0 and 1.0000001); pairing would then keep
    one of them and drop the other without a word, so that is refused as well.
    """
    try:
        s, area = _stations(series)
    except ContractError as e:
        raise ContractError(f"epoch {label!r}: {e}") from None
    key = np.round(s, _KEY_DECIMALS)
    # rounding is monotone, so equal keys of an ascending series are neighbours
    clash = np.flatnonzero(np.diff(key) == 0.0)
    if clash.size:
        i = int(clash[0])
        raise ContractError(
            f"epoch {label!r}: stations {float(s[i])!r} m and {float(s[i + 1])!r} m share the "
            f"pairing key {float(key[i]):.{_KEY_DECIMALS}f} m, so pairing them with the other "
            "epoch would keep one and silently drop the other"
        )
    return s, key, area


def _diff(
    a: SectionSeries,
    b: SectionSeries,
    epoch_a: str,
    epoch_b: str,
    reference_axis: str,
    *,
    axis_checked: bool,
) -> ChangeReport:
    if epoch_a == epoch_b:
        raise ContractError(
            f"both epochs are labelled {epoch_a!r}; a difference between two epochs needs two "
            "labels (the same file under two labels is accepted)"
        )
    # written as "not equal within EPS_M" so that a NaN parameter is a difference, not a pass
    if not abs(a.interval_m - b.interval_m) <= EPS_M:
        raise ContractError(
            f"section intervals differ between epochs ({a.interval_m:g} m vs {b.interval_m:g} m)"
        )
    if not abs(a.thickness_m - b.thickness_m) <= EPS_M:
        raise ContractError(
            f"section slab thickness differs between epochs ({a.thickness_m:g} m vs "
            f"{b.thickness_m:g} m); the areas sample different lengths of tunnel"
        )
    if a.angle_bins != b.angle_bins:
        raise ContractError(
            f"section angle bins differ between epochs ({a.angle_bins} vs {b.angle_bins}); the "
            "areas are polygons of different resolution"
        )
    if a.frame != b.frame:
        raise ContractError(
            f"section series frames differ between epochs ({a.frame!r} vs {b.frame!r}); the "
            "sections were cut in different coordinate frames"
        )
    sa, ka, area_a = _keyed(a, epoch_a)
    sb, kb, area_b = _keyed(b, epoch_b)
    # One rounding, one pairing: the key only decides which stations are the same station.
    _, ia, ib = np.intersect1d(ka, kb, return_indices=True)
    if len(ia) < 2:
        raise ContractError("epochs share fewer than 2 section chainages")
    # The station itself stays where the series put it. Integrating over the rounded key would
    # move every station by up to half a micrometre, and a step of interval + 1e-6 between two
    # keys is a gap to ``finite_runs`` that neither series has (``plan_integration`` on either
    # one sees the real step). The mean of the two paired chainages is symmetric in the epochs
    # and, for two series cut on the same grid, exactly that grid.
    s = (sa[ia] + sb[ib]) / 2.0
    # NaN wherever either epoch has no observation (``_stations`` already made every unusable
    # area NaN), so the difference is observed exactly where both epochs are.
    d = area_b[ib] - area_a[ia]
    observed = np.isfinite(d)
    delta: list[float | None] = [
        float(v) if ok else None for v, ok in zip(d, observed, strict=True)
    ]
    # Gap-safe, for the same reason ``integrate_sections`` is (Phase 1C): a station missing from
    # either epoch means nobody measured that span twice, and a trapezoid across it would report
    # a difference over tunnel neither epoch observed.
    # ``max_step`` is what makes a station that only one epoch has count as a gap: the
    # intersection above drops it, leaving its neighbours adjacent and the trapezoid running
    # straight across a span one of the two epochs never measured.
    dv, spans = segmented_integral(s, np.where(observed, d, np.nan), max_step=a.interval_m)
    return ChangeReport(
        epoch_a=epoch_a,
        epoch_b=epoch_b,
        start_chainage_m=float(s[0]),
        end_chainage_m=float(s[-1]),
        section_interval_m=a.interval_m,
        chainage_m=[float(v) for v in s],
        delta_area_m2=delta,
        # no differenced span is no volume: null, not 0.0 (docs/PHASE7_CONTRACT.md §8.3-2)
        delta_volume_m3=dv if spans else None,
        valid_section_count=int(observed.sum()),
        missing_section_count=int((~observed).sum()),
        reference_axis=reference_axis,
        differenced_intervals_m=spans,
        missing_intervals_m=subtract_intervals([(float(s[0]), float(s[-1]))], spans),
        axis_checked=axis_checked,
        thickness_m=a.thickness_m,
        angle_bins=a.angle_bins,
        frame=a.frame,
    )
