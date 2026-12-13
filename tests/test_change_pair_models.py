"""Phase 7 C1: change-pair record models and their self-consistency rules (docs/PHASE7_CONTRACT.md §4).

Pure: no dataset, no file. The fixture pair is ``tests/change_pair_scene.py``.
"""

from __future__ import annotations

import math
import statistics
import typing
from datetime import date, datetime

import numpy as np
import pytest
from minegs.core.errors import ContractError
from minegs.eval.change.pair import (
    CHECK_CLASS,
    IO_CHECKS,
    PAIR_CHECK_ORDER,
    ChangeJudgement,
    ChangePairRecord,
    ChangeThresholds,
    CheckName,
    EpochSide,
    FrameGateThresholds,
    GateVerdict,
    NearestNeighbourStats,
    RangeResult,
    SignificanceRecord,
    StabilityEvidence,
    StationDelta,
    canonical_capture,
    capture_order,
    derive_maturity,
    parse_capture_date,
    parse_spec,
    parse_thresholds,
    refusal_line,
    significance_record,
    stability_summary,
)
from minegs.eval.protocol import Claim, Protocol
from pydantic import ValidationError

from change_pair_scene import (
    CALIBRATION,
    CODE,
    make_datum,
    make_range,
    make_record,
    make_side,
    make_stability,
    make_stations,
    make_thresholds,
    product_pair,
    side_dict,
    spec_dict,
    with_overrides,
)

# ---------------------------------------------------------------------------- vocabulary


def test_check_names_are_closed_and_in_section_6_order():
    """Every check name of §6/§7 is in the closed Literal, once, and steps 4-21 keep §6 order."""
    assert set(typing.get_args(CheckName)) == {n for _, n in IO_CHECKS} | set(PAIR_CHECK_ORDER)
    assert [n for _, n in IO_CHECKS] == [
        "output_write_once",
        "spec_file",
        "thresholds_file",
        "build_config_verified",
        "section_record",
        "run_binding",
        "e2e_report_binding",
    ]
    assert list(PAIR_CHECK_ORDER) == [
        "epoch_declared",
        "epoch_ids_distinct",
        "dataset_distinct",
        "raw_assets_disjoint",
        "spec_expectations",
        "source_admissible",
        "axis_common",
        "axis_input_witness",
        "grid_identical",
        "spec_ranges",
        "distinct_runs",
        "chunked",
        "capture_order",
        "epoch_protocol",
        "slab_containment",
        "section_evidence",
        "coverage_complete",
        "stability_declared",
        "frame_gate",
        "significance_gate",
        "calibration_excluded",
        "method_identity",
        "real_execution",
    ]
    assert {n for n, c in CHECK_CLASS.items() if c == "E"} == {
        "axis_input_witness",
        "section_evidence",
        "coverage_complete",
    }
    assert {n for n, c in CHECK_CLASS.items() if c == "N"} == {"chunked"}


# ---------------------------------------------------------------------------- spec (§4.1, step 2)


def test_spec_parses():
    spec = parse_spec(spec_dict())
    assert spec.change_ranges[0].range_m == (10.0, 14.0)
    assert spec.thresholds is None


@pytest.mark.parametrize(
    "over",
    [
        {"surprise": 1},
        {"epoch_a.run_dir": "/x"},
        {
            "change_ranges": [
                {
                    "range_id": "R1",
                    "range_m": [10, 14],
                    "intent": "excavation",
                    "expected_direction": "increase",
                    "extra": 1,
                }
            ]
        },
        {"datum_declaration.signed_by": "me"},
    ],
    ids=["top-level", "epoch-input", "change-range", "datum-declaration"],
)
def test_spec_refuses_unknown_keys(over):
    with pytest.raises(ContractError, match=r"check spec_file \(U\)"):
        parse_spec(with_overrides(spec_dict(), over))


@pytest.mark.parametrize(
    "missing", ["spec_id", "declared_at", "epoch_b", "change_ranges", "datum_declaration"]
)
def test_spec_refuses_missing_required_field(missing):
    d = spec_dict()
    del d[missing]
    with pytest.raises(ContractError, match=r"check spec_file \(U\)"):
        parse_spec(d)


def test_spec_refuses_missing_epoch_input_field():
    d = spec_dict()
    del d["epoch_a"]["sections"]
    with pytest.raises(ContractError, match="spec_file"):
        parse_spec(d)


@pytest.mark.parametrize(
    "over",
    [
        {
            "change_ranges": [
                {
                    "range_id": "R1",
                    "range_m": [14, 10],
                    "intent": "excavation",
                    "expected_direction": "increase",
                }
            ]
        },
        {
            "change_ranges": [
                {
                    "range_id": "R1",
                    "range_m": [12, 12],
                    "intent": "excavation",
                    "expected_direction": "increase",
                }
            ]
        },
        {"stability_ranges_m": [[24.0, 20.0]]},
        {"datum_support_ranges_m": [[38.0, 38.0]]},
    ],
    ids=["change-reversed", "change-empty", "stability-reversed", "support-empty"],
)
def test_spec_refuses_lo_not_below_hi(over):
    with pytest.raises(ContractError, match="lo < hi"):
        parse_spec(with_overrides(spec_dict(), over))


@pytest.mark.parametrize(
    "field, value",
    [("intent", "excavaton"), ("expected_direction", "up")],
)
def test_spec_refuses_values_outside_the_closed_vocabulary(field, value):
    d = spec_dict()
    d["change_ranges"][0][field] = value
    with pytest.raises(ContractError, match="spec_file"):
        parse_spec(d)


def test_spec_refuses_a_repeated_change_range_id():
    """PO decision 2026-12-12 (§4.1): a repeated ``range_id`` is a ``spec_file`` refusal (U)."""
    d = spec_dict()
    first = dict(d["change_ranges"][0])
    other = first | {"range_m": [first["range_m"][1] + 4.0, first["range_m"][1] + 6.0]}
    d["change_ranges"] = [first, other]
    with pytest.raises(
        ContractError, match=r"(?s)check spec_file \(U\).*must be unique; repeated: 'R1'"
    ):
        parse_spec(d)
    d["change_ranges"] = [first, other | {"range_id": first["range_id"] + "b"}]
    assert [r.range_id for r in parse_spec(d).change_ranges] == [
        first["range_id"],
        first["range_id"] + "b",
    ]


def _with_bound(where: str, bound: object, slot: int) -> dict:
    """``spec_dict()`` with one range bound (``slot`` 0 = lo, 1 = hi) replaced by *bound*."""
    d = spec_dict()
    if where == "change":
        r = list(d["change_ranges"][0]["range_m"])
        r[slot] = bound
        d["change_ranges"][0]["range_m"] = r
    else:
        key = {"stability": "stability_ranges_m", "datum support": "datum_support_ranges_m"}[where]
        r = list(d[key][0])
        r[slot] = bound
        d[key] = [r, *d[key][1:]]
    return d


# Each bound but nan keeps lo < hi as the number it used to read as, so before the decision the
# spec parsed: true as lo 1.0, false as lo 0.0, "99" as hi 99.0, inf as hi, -inf as lo. nan was
# already refused at spec_file (lo < hi is false), by another message.
_NOT_FINITE_NUMBERS = [
    (True, 0, "true"),
    (False, 0, "false"),
    ("99", 1, "a string"),
    (float("inf"), 1, "inf"),
    (float("-inf"), 0, "-inf"),
    (float("nan"), 1, "nan"),
    # a library caller's numpy boolean: pydantic's strict float alone would read it as 1.0
    (np.bool_(True), 0, "numpy bool"),
]


@pytest.mark.parametrize("where", ["change", "stability", "datum support"])
@pytest.mark.parametrize(
    "bound, slot",
    [(b, s) for b, s, _ in _NOT_FINITE_NUMBERS],
    ids=[i for *_, i in _NOT_FINITE_NUMBERS],
)
def test_spec_refuses_a_range_bound_that_is_not_a_finite_number(where, bound, slot):
    """PO decision 2026-12-13 (§4.1): a change, stability or datum support range bound is a
    finite number. A boolean, a string and an infinite bound are ``spec_file`` refusals (U).

    Before the decision ``true`` read as 1.0, ``"24"`` as 24.0, and an infinite bound passed step
    2 (an infinite datum support bound was written to the record as ``-Infinity``)."""
    d = _with_bound(where, bound, slot)
    with pytest.raises(
        ContractError,
        match=r"(?s)check spec_file \(U\).*(finite number|valid number|boolean is not a range bound)",
    ):
        parse_spec(d)


@pytest.mark.parametrize("where", ["change", "stability", "datum support"])
def test_spec_keeps_an_integer_range_bound_as_a_number(where):
    """An integer is a finite number: ``[20, 24]`` reads as ``(20.0, 24.0)``."""
    spec = parse_spec(_with_bound(where, -1_000_000, 0))
    got = {
        "change": spec.change_ranges[0].range_m,
        "stability": spec.stability_ranges_m[0],
        "datum support": spec.datum_support_ranges_m[0],
    }[where]
    assert got[0] == -1_000_000.0 and isinstance(got[0], float)


def test_spec_refuses_no_change_range_and_empty_declaration():
    with pytest.raises(ContractError, match="spec_file"):
        parse_spec(with_overrides(spec_dict(), {"change_ranges": []}))
    with pytest.raises(ContractError, match="spec_file"):
        parse_spec(with_overrides(spec_dict(), {"datum_declaration.statement": ""}))
    with pytest.raises(ContractError, match="spec_file"):
        parse_spec(["not", "a", "mapping"])


# ---------------------------------------------------------------------------- thresholds (§4.2)


def _thresholds_dict(**frame):
    d = make_thresholds().model_dump(mode="json")
    if frame:
        d["frame_gate"] = frame
    return d


def test_thresholds_parse_complete_set():
    t = parse_thresholds(_thresholds_dict())
    assert t.frame_gate.datum_min_points_per_epoch == 100
    assert t.significance is None


@pytest.mark.parametrize(
    "frame, named",
    [
        ({}, ["datum_max_p90_m", "datum_max_rmse_m", "datum_min_points_per_epoch"]),
        ({"datum_max_p90_m": 0.05}, ["datum_max_rmse_m", "datum_min_points_per_epoch"]),
        (
            {"datum_max_p90_m": 0.05, "datum_max_rmse": 0.05, "datum_min_points_per_epoch": 100},
            ["datum_max_rmse_m", "datum_max_rmse"],
        ),
    ],
    ids=["empty", "partial", "misspelt"],
)
def test_thresholds_refuse_incomplete_frame_gate_by_name(frame, named):
    d = _thresholds_dict()
    d["frame_gate"] = frame
    with pytest.raises(ContractError, match=r"check thresholds_file \(U\)") as e:
        parse_thresholds(d)
    for name in named:
        assert name in str(e.value)
    with pytest.raises(ContractError, match="frame_gate"):
        ChangeThresholds.model_validate(d)


#: The complete frame gate, for the cases that add one more key to it.
FRAME_GATE_COMPLETE = {
    "datum_max_p90_m": 0.05,
    "datum_max_rmse_m": 0.05,
    "datum_min_points_per_epoch": 100,
}


@pytest.mark.parametrize(
    "extra, named",
    [
        ({5: 1}, "5"),
        ({None: 1}, "None"),
        ({5: 1, "typo_m": 2}, "typo_m"),
        ({date(2026, 12, 1): 1}, "datetime.date(2026, 12, 1)"),
    ],
    ids=["int key", "null key", "int and string keys", "date key"],
)
def test_thresholds_refuse_a_frame_gate_key_that_is_not_a_string_by_name(extra, named):
    """§4.2 / §7 ``thresholds_file``: a YAML mapping key need not be a string (``5: 1``,
    ``~: 1``, ``2026-12-01: 1``). Such a key is an unknown frame gate name and is refused by
    name as the ``thresholds_file`` ContractError (U, exit 2). Hostile review C4 A2: it was a
    ``TypeError`` (exit 1) from sorting or joining the key as a string."""
    d = _thresholds_dict()
    d["frame_gate"] = {**FRAME_GATE_COMPLETE, **extra}
    with pytest.raises(ContractError, match=r"check thresholds_file \(U\)") as e:
        parse_thresholds(d)
    assert "unknown" in str(e.value) and named in str(e.value)
    # a frame gate that holds only such a key misses all three names as well
    d["frame_gate"] = {5: 1}
    with pytest.raises(ContractError, match=r"check thresholds_file \(U\).*missing"):
        parse_thresholds(d)


def test_thresholds_refuse_null_frame_gate():
    d = _thresholds_dict()
    d["frame_gate"] = None
    with pytest.raises(ContractError, match="frame_gate"):
        parse_thresholds(d)


def test_thresholds_significance_non_null_is_a_contract_error():
    """§4.2/§5.6: the rule's shape is undefined in Phase 7; any value is refused, not ignored."""
    with pytest.raises(ContractError, match="significance must be null"):
        ChangeThresholds(
            schema_version="1.0",
            thresholds_id="t",
            frame_gate=FrameGateThresholds(
                datum_max_p90_m=0.05, datum_max_rmse_m=0.05, datum_min_points_per_epoch=100
            ),
            significance={"k": 2.0},
            calibration=CALIBRATION,
            decision_ref="x",
            frozen_at="2026-12-01",
        )
    d = _thresholds_dict()
    d["significance"] = {"rule": "z-test", "k": 2}
    with pytest.raises(ContractError, match=r"thresholds_file.*significance must be null"):
        parse_thresholds(d)
    # Nested in a record, the same refusal surfaces rather than a silently dropped field.
    rec = make_record(product_pair(), make_thresholds()).model_dump(mode="json")
    rec["thresholds"]["significance"] = {"k": 2}
    with pytest.raises(ContractError, match="significance must be null"):
        ChangePairRecord.model_validate(rec)


@pytest.mark.parametrize(
    "name, value",
    [
        ("datum_max_p90_m", 0.0),
        ("datum_max_rmse_m", -0.01),
        ("datum_max_p90_m", float("inf")),
        ("datum_max_p90_m", True),
        ("datum_max_rmse_m", "0.05"),
        ("datum_min_points_per_epoch", 0),
        ("datum_min_points_per_epoch", 10.0),
    ],
)
def test_thresholds_refuse_values_that_are_not_limits(name, value):
    frame = {"datum_max_p90_m": 0.05, "datum_max_rmse_m": 0.05, "datum_min_points_per_epoch": 100}
    frame[name] = value
    with pytest.raises(ContractError, match="thresholds_file"):
        parse_thresholds(_thresholds_dict(**frame))


def test_thresholds_calibration_needs_a_pair():
    d = _thresholds_dict()
    d["calibration"]["raw_asset_sha256"] = []
    with pytest.raises(ContractError, match="thresholds_file"):
        parse_thresholds(d)
    d = _thresholds_dict()
    del d["calibration"]
    with pytest.raises(ContractError, match="thresholds_file"):
        parse_thresholds(d)


# ---------------------------------------------------------------------------- capture dates (§5.1-6)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("2026-01-01", date(2026, 1, 1)),
        ("2026-01-01T08:30:00", datetime(2026, 1, 1, 8, 30)),
        ("2026-01-01 08:30", datetime(2026, 1, 1, 8, 30)),
        ("2026-01-01T08:30:00.123", datetime(2026, 1, 1, 8, 30, 0, 123000)),
        ("2026-01-01T08:30:00Z", datetime.fromisoformat("2026-01-01T08:30:00+00:00")),
        ("2026-01-01T08:30:00+09:00", datetime.fromisoformat("2026-01-01T08:30:00+09:00")),
        # 1-6 fraction digits (ISO 8601 / RFC 3339 time-secfrac), right-padded exactly
        ("2026-01-01T08:30:00.1", datetime(2026, 1, 1, 8, 30, 0, 100000)),
        ("2026-01-01T08:30:00.1234", datetime(2026, 1, 1, 8, 30, 0, 123400)),
        ("2026-01-01T08:30:00.123456", datetime(2026, 1, 1, 8, 30, 0, 123456)),
        (
            "2026-03-01T10:00:00.5+00:00",
            datetime.fromisoformat("2026-03-01T10:00:00.500000+00:00"),
        ),
        # reduced precision: hour only
        ("2026-03-01T10", datetime(2026, 3, 1, 10)),
        ("2026-03-01T10Z", datetime.fromisoformat("2026-03-01T10:00:00+00:00")),
    ],
)
def test_capture_date_parses_iso_forms(text, expected):
    assert parse_capture_date(text) == expected
    assert canonical_capture(text) == expected.isoformat()


@pytest.mark.parametrize(
    "text",
    [
        None,
        "yesterday",
        " 2026-01-01",
        "20260101",
        "2026-02-30",
        "2026-01-01T25:00:00",
        "2026-01-01T08:30:00.1234567",  # more than 6 fraction digits
        "2026-01-01T08:30:00.",
        "2026-01-01T08:30:00,5",  # comma decimal sign: outside the accepted grammar
        "2026-01-01T08:30:00+0900",  # basic-format offset with an extended-format time
        "2026-01-01T8:30",
        "2026-01-01T",
    ],
)
def test_capture_date_unparseable_is_none_not_a_guess(text):
    assert parse_capture_date(text) is None


@pytest.mark.parametrize(
    "a, b, verdict",
    [
        ("2026-01-01", "2026-03-01", "ordered"),
        ("2026-03-01", "2026-01-01", "reversed"),
        (None, "2026-03-01", "undecidable"),
        ("yesterday", "2026-03-01", "undecidable"),
        ("2026-01-01", "2026-01-01", "undecidable"),
        ("2026-01-01", "2026-01-01T23:00:00+09:00", "undecidable"),  # date-only: same calendar day
        ("2026-01-01T08:00:00", "2026-03-01T08:00:00+09:00", "undecidable"),  # naive vs aware
        ("2026-01-01T08:00:00+09:00", "2026-01-01T10:00:00+09:00", "ordered"),  # same day, aware
        ("2026-01-01T08:00:00", "2026-01-01T10:00:00", "ordered"),  # same day, naive
        ("2026-01-01T10:00:00+09:00", "2026-01-01T02:00:00Z", "ordered"),  # 01:00Z before 02:00Z
        ("2026-01-01T03:00:00Z", "2026-01-01T10:00:00+09:00", "reversed"),  # 03:00Z after 01:00Z
        # a later A written with a 1-digit fraction or as hour-only is reversed (U), not undecidable
        ("2026-03-01T10:00:00.5+00:00", "2026-01-01", "reversed"),
        ("2026-03-01T10", "2026-01-01", "reversed"),
    ],
)
def test_capture_order(a, b, verdict):
    assert capture_order(a, b)[0] == verdict


# ---------------------------------------------------------------------------- EpochSide (§4.3)


def test_epoch_side_baseline_and_closed_source():
    assert make_side("a").compute is not None
    for over in (
        {"source": "video"},
        {"scale_basis": "sim3_to_tls"},
        {"source_frame_mode": "guess"},
    ):
        with pytest.raises(ValidationError):
            make_side("a", **over)


def test_epoch_side_capture_parsed_follows_the_date():
    with pytest.raises(ValidationError, match="capture_parsed"):
        make_side("a", capture_parsed="2026-01-02")
    side = make_side("a", **{"capture_epoch.date": "yesterday", "capture_parsed": None})
    assert side.capture_parsed is None


def test_epoch_side_run_less_invariants():
    """§5.4-6/§4.3: no run ⇒ no flags, no e2e digest, and the claim evidence is refused."""
    raw = side_dict("a") | {
        "section_source": {"kind": "raw_cloud", "point_sha256": "p", "point_path": "/x.ply"},
        "compute": None,
        "claim_evidence_refusal": "raw_cloud",
        "execution": {
            "real_gpu_training": False,
            "real_renderer_execution": False,
            "e2e_report_sha256": None,
        },
    }
    EpochSide.model_validate(raw)
    for bad in (
        {
            "execution": {
                "real_gpu_training": True,
                "real_renderer_execution": False,
                "e2e_report_sha256": None,
            }
        },
        {
            "execution": {
                "real_gpu_training": False,
                "real_renderer_execution": False,
                "e2e_report_sha256": "r",
            }
        },
        {"claim_evidence_refusal": None},
    ):
        with pytest.raises(ValidationError, match="compute=null"):
            EpochSide.model_validate(raw | bad)
    with pytest.raises(ValidationError, match="only through a surface"):
        EpochSide.model_validate(raw | {"compute": side_dict("a")["compute"]})


def test_epoch_side_compute_is_the_surfaces_run():
    with pytest.raises(ValidationError, match="run_id"):
        make_side("a", **{"compute.run_id": "run_other"})


def test_epoch_side_reference_fields_come_together():
    with pytest.raises(ValidationError, match="reference_section_id"):
        make_side("a", reference_section_id="ref_a")
    make_side("a", reference_section_id="ref_a", reference_point_sha256="rp_a")


# ---------------------------------------------------------------------------- blocks


def test_gate_verdict_cannot_pass_unfrozen():
    with pytest.raises(ValidationError, match="undecidable"):
        GateVerdict(frozen=False, passed=True)
    GateVerdict(frozen=True, passed=False, reasons=["x"])


def test_nearest_neighbour_stats_null_iff_empty():
    NearestNeighbourStats(n=0)
    with pytest.raises(ValidationError, match="n = 0"):
        NearestNeighbourStats(n=0, p90_m=0.0)
    with pytest.raises(ValidationError, match="null is not a 0"):
        NearestNeighbourStats(n=5, median_m=0.1, p90_m=0.1, p95_m=0.1, max_m=0.1)


def test_datum_check_consistency():
    dc = make_datum()
    d = dc.model_dump(mode="json")
    with pytest.raises(ValidationError, match="declaration_sha256"):
        type(dc).model_validate(d | {"declaration_sha256": "0" * 64})
    with pytest.raises(ValidationError, match="unobservable"):
        type(dc).model_validate(d | {"unobservable": ["nothing"]})
    with pytest.raises(ValidationError, match="empty datum support"):
        type(dc).model_validate(d | {"support_ranges_m": []})


def _station(**over):
    base = {
        "chainage_m": 1.0,
        "area_a_m2": 10.0,
        "area_b_m2": 10.5,
        "delta_area_m2": 0.5,
        "valid_a": True,
        "valid_b": True,
        "empty_bins_a": 0,
        "empty_bins_b": 0,
        "role": "other",
        "range_id": None,
    }
    return StationDelta.model_validate(base | over)


def test_station_delta_null_is_not_zero():
    _station()
    _station(area_a_m2=None, valid_a=False, delta_area_m2=None)
    with pytest.raises(ValidationError, match="null is not 0"):
        _station(area_a_m2=None, valid_a=False, delta_area_m2=0.0)
    with pytest.raises(ValidationError, match="area_b - area_a"):
        _station(delta_area_m2=0.4)
    with pytest.raises(ValidationError, match="iff it is valid"):
        _station(valid_a=False)
    with pytest.raises(ValidationError, match="range_id"):
        _station(range_id="R1")
    with pytest.raises(ValidationError, match="range_id"):
        _station(role="change")


def test_range_result_null_not_zero_and_report_fields():
    r = make_range().model_dump(mode="json")
    with pytest.raises(ValidationError, match="null-not-zero"):
        RangeResult.model_validate(
            r | {"delta_volume_m3": None, "observed_sign": None, "sign_consistent": None}
        )
    with pytest.raises(ValidationError, match="null-not-zero"):
        RangeResult.model_validate(
            r
            | {
                "differenced_intervals_m": [],
                "delta_volume_m3": 0.0,
                "observed_sign": "0",
                "sign_consistent": False,
            }
        )
    with pytest.raises(ValidationError, match="observed_sign"):
        RangeResult.model_validate(r | {"observed_sign": "-"})
    with pytest.raises(ValidationError, match="sign_consistent"):
        RangeResult.model_validate(r | {"sign_consistent": False})
    with pytest.raises(ValidationError):
        RangeResult.model_validate(r | {"significance_verdict": {"passed": True}})
    none = make_range(direction="none")
    assert none.observed_sign == "+" and none.sign_consistent is None
    empty = make_range(differenced=[], missing_a=[(10.0, 14.0)])
    assert empty.delta_volume_m3 is None and empty.observed_sign is None


def test_stability_summary_follows_the_raw_values():
    st = make_stability(make_stations(product_pair().spec))
    assert st.n_stations == 5 and st.std_m2 is not None
    d = st.model_dump(mode="json")
    with pytest.raises(ValidationError, match="does not follow"):
        StabilityEvidence.model_validate(d | {"mean_m2": d["mean_m2"] + 1.0})
    with pytest.raises(ValidationError, match="does not follow"):
        StabilityEvidence.model_validate(d | {"delta_area_m2": [*d["delta_area_m2"][:-1], 1.0]})
    with pytest.raises(ValidationError, match="one coverage"):
        StabilityEvidence.model_validate(d | {"coverage_b": []})
    one = StabilityEvidence.model_validate(
        d
        | {
            "delta_area_m2": [0.25],
            "n_stations": 1,
            "mean_m2": 0.25,
            "std_m2": None,
            "max_abs_m2": 0.25,
        }
    )
    assert one.std_m2 is None  # ddof=1 needs two stations


def test_stability_std_is_the_sample_standard_deviation():
    """§4.3/§5.6: ``std_m2`` is ddof=1. Hostile review C4 B-M16: the writer, the validator and
    ``check_change_record`` share ``stability_summary``, so only an independent value pins it.

    [0, 1]: mean 0.5, squared deviations 0.25 + 0.25 = 0.5, divided by n − 1 = 1 is 0.5, so the
    std is √0.5 (ddof=0 would divide by n = 2 and give 0.5). [0, 1, 0.25, −0.5]: mean 0.1875,
    squared deviations sum to 1.171875, divided by 3 is 0.390625 = 0.625² (ddof=0: √0.29296875).
    Every value on the way is dyadic, so both are exact; ``statistics.stdev`` agrees.
    """
    assert stability_summary([0.0, 1.0]) == (2, 0.5, math.sqrt(0.5), 1.0)
    four = [0.0, 1.0, 0.25, -0.5]
    assert stability_summary(four) == (4, 0.1875, 0.625, 1.0)
    assert stability_summary(four)[2] == statistics.stdev(four)


# ---------------------------------------------------------------------------- judgement and record


def _judgement_dict():
    return product_pair().judge().model_dump(mode="json")


def test_change_judgement_needs_the_complete_sequence():
    d = _judgement_dict()
    with pytest.raises(ValidationError, match="exactly the §6 sequence"):
        ChangeJudgement.model_validate(d | {"checks": d["checks"][:-1]})
    swapped = list(d["checks"])
    swapped[11], swapped[12] = swapped[12], swapped[11]
    with pytest.raises(ValidationError, match="exactly the §6 sequence"):
        ChangeJudgement.model_validate(d | {"checks": swapped})


def test_change_judgement_claims_follow_the_checks():
    d = _judgement_dict()
    with pytest.raises(ValidationError, match="claims"):
        ChangeJudgement.model_validate(d | {"claims": [Claim.CHANGE_VOLUME.value]})
    with pytest.raises(ValidationError, match="protocols"):
        ChangeJudgement.model_validate(d | {"protocols": [Protocol.CHANGE.value]})
    with pytest.raises(ValidationError, match="refusals"):
        ChangeJudgement.model_validate(d | {"refusals": d["refusals"][1:]})
    checks = [dict(c) for c in d["checks"]]
    checks[0]["status"] = "refused"
    with pytest.raises(ValidationError, match="every U check"):
        ChangeJudgement.model_validate(d | {"checks": checks})


def test_a_record_whose_spec_holds_an_infinite_bound_does_not_load():
    """PO decision 2026-12-13 (§4.1, §12.2 "C4 이후"): ``ChangePairRecord.spec`` is the same
    model, so a record written before the decision with an infinite datum support bound (the C4
    A7 ``-Infinity``) is refused on load instead of being read back. Before the decision it
    loaded."""
    import json

    rec = make_record(product_pair())
    lo, hi = rec.spec.datum_support_ranges_m[0]

    def swap(o):
        if isinstance(o, dict):
            return {k: swap(v) for k, v in o.items()}
        if isinstance(o, list):
            return [float("-inf"), hi] if o == [lo, hi] else [swap(v) for v in o]
        return o

    text = json.dumps(swap(rec.model_dump(mode="json")))
    assert "-Infinity" in text
    with pytest.raises(ValidationError, match="finite number"):
        ChangePairRecord.model_validate_json(text)


def test_record_round_trips_and_carries_the_derived_lines():
    rec = make_record(product_pair())
    again = ChangePairRecord.model_validate_json(rec.model_dump_json())
    assert again.model_dump(mode="json") == rec.model_dump(mode="json")
    assert rec.claim == "geometry_diagnostic"
    assert rec.order_basis == "capture_time"
    assert rec.maturity == (
        "Phase 7 G1 only; frame thresholds NOT SUPPLIED; significance NOT DETERMINED; "
        "change_volume NOT GRANTABLE in Phase 7; G2/G3 PENDING; NOT VALIDATED"
    )
    with_t = make_record(product_pair(), make_thresholds())
    assert with_t.maturity == derive_maturity("test_only_thresholds")
    assert "SUPPLIED test_only_thresholds (freeze not verifiable by code)" in with_t.maturity
    assert rec.significance.rule is None and rec.significance.gate.frozen is False


def test_record_refuses_change_volume_unless_every_check_passes():
    """§4.3 claim validator: claim ⇔ CHANGE_VOLUME ∈ claims ⇔ every check passes."""
    d = make_record(product_pair()).model_dump(mode="json")
    with pytest.raises(ValidationError, match="does not follow from the judgement"):
        ChangePairRecord.model_validate(d | {"claim": "change_volume"})
    j = dict(d["judgement"])
    with pytest.raises(ValidationError, match="claims"):
        ChangePairRecord.model_validate(
            d | {"claim": "change_volume", "judgement": j | {"claims": [Claim.CHANGE_VOLUME.value]}}
        )
    with pytest.raises(ValidationError):
        ChangePairRecord.model_validate(d | {"claim": "change"})


def _all_pass_change_volume(rec, *, significance_gate=None):
    """A record dump edited so that every check passes and the claim is change_volume.

    The judgement and claim stay self-consistent (claim ⇔ claims ⇔ every check passes), so what
    stands between this dict and a loaded record is the record's gate rules: the claim
    validator's gate clause and the stored-gate self-consistency rules (PO review of PR #21).
    """
    d = rec.model_dump(mode="json")
    for c in d["judgement"]["checks"]:
        c["status"] = "pass"
    d["judgement"]["refusals"] = []
    d["judgement"]["protocols"] = [Protocol.CHANGE.value]
    d["judgement"]["claims"] = [Claim.CHANGE_VOLUME.value]
    d["claim"] = "change_volume"
    if significance_gate is not None:
        d["significance"]["gate"] = significance_gate
    return d


def test_record_change_volume_needs_both_stored_gates_frozen_and_passed():
    """§4.3 claim validator, AD-1: ``change_volume`` loads only when every check passes *and* both
    stored gate verdicts (``datum_check.gate``, ``significance.gate``) are frozen and passed.
    """
    with_t = make_record(product_pair(), make_thresholds())
    assert with_t.datum_check.gate.frozen and with_t.datum_check.gate.passed
    assert not with_t.significance.gate.frozen
    # significance gate as the product path stores it: not frozen
    with pytest.raises(ValidationError, match="gates frozen and passed"):
        ChangePairRecord.model_validate(_all_pass_change_volume(with_t))


FROZEN_PASS_JSON = {"frozen": True, "passed": True, "reasons": []}


@pytest.mark.parametrize(
    "thresholds, significance, rule, fragment",
    [
        # the PO review's forged record: every check passes, claim change_volume, frame gate
        # derived from supplied thresholds, significance gate edited to frozen+passed
        (True, FROZEN_PASS_JSON, None, "frozen significance gate needs the rule"),
        # the same with a rule name filled in: Phase 7 has no rule to name (§5.6)
        (True, FROZEN_PASS_JSON, "z-test k=2", r"significance\.rule is null in Phase 7"),
        # frozen but not passed
        (True, {"frozen": True, "passed": False, "reasons": ["x"]}, None, "needs the rule"),
        # no thresholds (frame gate not frozen), significance frozen+passed
        (False, FROZEN_PASS_JSON, None, "frozen significance gate needs the rule"),
    ],
    ids=["forged-significance", "forged-with-rule", "frozen-not-passed", "no-thresholds"],
)
def test_record_with_a_frozen_significance_gate_does_not_load(
    thresholds, significance, rule, fragment
):
    """PO review of PR #21 (§12.2 C1): a ``change_volume`` record cannot be built in Phase 7, even
    by editing JSON. ``SignificanceRecord`` refuses a frozen gate without a rule, and
    ``ChangePairRecord`` refuses any rule (§5.6), so no record holds a frozen significance gate
    and the claim validator's gate clause cannot be met. The granted branch stays in the pure
    ``judge_change`` table tests (``ChangeJudgement``, AD-1)."""
    rec = make_record(product_pair(), make_thresholds() if thresholds else None)
    d = _all_pass_change_volume(rec, significance_gate=significance)
    d["significance"]["rule"] = rule
    with pytest.raises(ValidationError, match=fragment):
        ChangePairRecord.model_validate(d)


def test_significance_record_refuses_a_frozen_gate_without_a_rule():
    with pytest.raises(ValidationError, match="needs the rule"):
        SignificanceRecord(rule=None, gate=GateVerdict(**FROZEN_PASS_JSON))
    assert significance_record().gate.frozen is False and significance_record().rule is None


@pytest.mark.parametrize(
    "thresholds, gate",
    [
        (False, {"frozen": True, "passed": False, "reasons": ["edited"]}),
        (False, FROZEN_PASS_JSON),
        (True, {"frozen": False, "passed": False, "reasons": ["edited"]}),
    ],
    ids=["no-thresholds-frozen-failed", "no-thresholds-frozen-passed", "thresholds-not-frozen"],
)
def test_record_frame_gate_is_frozen_exactly_when_thresholds_are_supplied(thresholds, gate):
    """PO review of PR #21 (§12.2 C1): ``datum_check.gate.frozen == (thresholds is not None)``
    (§4.3 GateVerdict: ``frozen`` says a threshold with values was supplied)."""
    rec = make_record(product_pair(), make_thresholds() if thresholds else None)
    d = rec.model_dump(mode="json")
    d["datum_check"]["gate"] = gate
    with pytest.raises(ValidationError, match="frozen is True exactly when thresholds"):
        ChangePairRecord.model_validate(d)


def test_record_derived_fields_cannot_be_edited():
    d = make_record(product_pair()).model_dump(mode="json")
    with pytest.raises(ValidationError, match="maturity"):
        ChangePairRecord.model_validate(
            d | {"maturity": d["maturity"].replace("NOT VALIDATED", "")}
        )
    with pytest.raises(ValidationError, match="order_basis"):
        ChangePairRecord.model_validate(d | {"order_basis": "caller"})
    with pytest.raises(ValidationError, match="role"):
        ChangePairRecord.model_validate(d | {"epoch_a": d["epoch_b"], "epoch_b": d["epoch_a"]})
    with pytest.raises(ValidationError, match="all set or all null"):
        ChangePairRecord.model_validate(d | {"thresholds_sha256": "7" * 64})
    with pytest.raises(ValidationError):
        ChangePairRecord.model_validate(d | {"sign_convention": "delta = a - b"})


def test_refusal_line_and_maturity_text():
    j = product_pair().judge()
    c = j.check("frame_gate")
    assert refusal_line(c) == "frame_gate (undecidable): no frozen frame thresholds"
    assert derive_maturity(None).endswith("NOT VALIDATED")
    assert CODE in make_record(product_pair()).grid.validity_rule.code_commit
