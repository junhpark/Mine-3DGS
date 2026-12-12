"""Fixture epoch pair for the pure Phase 7 judgement tests (docs/PHASE7_CONTRACT.md §9, §10 표 테스트).

Nothing here touches disk or a real dataset. The two ``EpochSide``s are written the way
``load_epoch`` (C2) will fill them and go through the model's own validation; the per-epoch
``Judgement``s are built with the same model ``judge(manifest)`` returns, in the shape it returns
for a ``geometry_holdout`` dataset. Every digest and id is a synthetic label.

The baseline pair passes every check that its inputs decide: holdout [8, 26] m covers the change
range [10, 14] and the stability range [20, 24] slab by slab (t = 0.5 m), the datum support
[32, 38] m is outside all of them, both runs are the same pinned clean method and both flags are
true. Whether the *gates* pass is the caller's choice of ``GateVerdict``:

* :func:`granting_pair` injects frozen, passed frame and significance verdicts. That is the only
  way the ``change_volume`` branch is reached, and it exists only in these pure tests (AD-1, §9);
  such a judgement is never assembled into a ``ChangePairRecord``.
* :func:`product_pair` uses the product-path verdicts (no thresholds; significance never frozen).
"""

from __future__ import annotations

import copy
import dataclasses
from typing import Any

from minegs.core.provenance import ProvenanceRecord
from minegs.eval.change.pair import (
    Calibration,
    ChangePairRecord,
    ChangePairSpec,
    ChangeThresholds,
    DatumCheck,
    DatumDeclaration,
    DatumSampling,
    EpochGrid,
    EpochSide,
    FrameGateThresholds,
    GateVerdict,
    JudgeInputs,
    NearestNeighbourStats,
    PairGrid,
    RangeResult,
    SamplingSide,
    StabilityEvidence,
    StationDelta,
    ValidityRule,
    declaration_sha256,
    derive_axis,
    derive_claim,
    derive_execution,
    derive_maturity,
    derive_order_basis,
    enforce_outcome,
    frame_gate_of,
    judge_change,
    observed_sign_of,
    sign_consistent_of,
    significance_gate_verdict,
    stability_summary,
)
from minegs.eval.protocol import Claim, Judgement, Protocol
from minegs.eval.volume.coverage import CoverageReport, subtract_intervals, total_length

INTERVAL_M = 1.0
THICKNESS_M = 0.5
ANGLE_BINS = 72
CHAINAGES: tuple[float, ...] = tuple(float(s) for s in range(41))  # 0..40 m
HOLDOUT = (8.0, 26.0)
CHANGE = (10.0, 14.0)
STABILITY = (20.0, 24.0)
SUPPORT = (32.0, 38.0)
DECLARATION = {"statement": "both scans registered to the same survey control (synthetic)"}
CODE = "0123456789abcdef0123456789abcdef01234567"
DIGEST = "sha256:" + "1" * 64

#: Test-only frozen verdicts: the injection AD-1/§9 allows in pure judge_change tests only.
FROZEN_PASS = GateVerdict(frozen=True, passed=True, reasons=[])


def set_path(d: Any, dotted: str, value: Any) -> None:
    """Set ``a.b.0.c`` in nested dicts/lists (a numeric part indexes a list)."""
    keys: list[Any] = [int(k) if k.isdigit() else k for k in dotted.split(".")]
    for k in keys[:-1]:
        d = d[k]
    d[keys[-1]] = value


def with_overrides(base: dict[str, Any], over: dict[str, Any]) -> dict[str, Any]:
    d = copy.deepcopy(base)
    for k, v in over.items():
        set_path(d, k, v)
    return d


def translation(t: tuple[float, float, float]) -> list[list[float]]:
    return [
        [1.0, 0.0, 0.0, t[0]],
        [0.0, 1.0, 0.0, t[1]],
        [0.0, 0.0, 1.0, t[2]],
        [0.0, 0.0, 0.0, 1.0],
    ]


def compute_dict(role: str) -> dict[str, Any]:
    return {
        "run_id": f"run_{role}",
        "run_dir": f"/synthetic/runs/run_{role}",
        "runner": "local",
        "image": f"minegs/train@{DIGEST}",
        "docker_digest": DIGEST,
        "git_commit": CODE,
        "status": "succeeded",
        "backend": {"name": "gsplat", "version": "1.5.3"},
        "profile": {"name": "light", "max_steps": 1000},
        "expected_trainer_config_sha256": "e" * 64,
        "max_steps": 1000,
        "depth_supervision_used": False,
        "chunk": None,
        "chunk_id": None,
        "remote_provider_execution": None,
        "artifact_sync_verified_reported": None,
        "depth_manifest_id": f"depth_{role}",
        "renderer": {"name": "minegs_render", "version": "1"},
    }


def side_dict(role: str) -> dict[str, Any]:
    first = role == "a"
    date = "2026-01-01" if first else "2026-03-01"
    return {
        "role": role,
        "dataset_dir": f"/synthetic/ds_{role}",
        "dataset_id": "tunnel_ep1" if first else "tunnel_ep2",
        "dataset_hash": ("a" if first else "b") * 64,
        "capture_epoch": {"id": "ep1" if first else "ep2", "date": date},
        "capture_parsed": date,
        "source": "tls",
        "scale_basis": "tls_pose",
        "scale_factor": 1.0,
        "config_hash": ("c" if first else "d") * 64,
        "source_frame_mode": "explicit_identity",
        "T_tls_from_source": None,
        "T_tls_from_local": translation(
            (4012300.0, 300100.0, 120.0) if first else (4012300.5, 300100.0, 120.0)
        ),
        "raw_asset_sha256": [f"raw_{role}_e57", f"raw_{role}_scan"],
        "shared_inputs": {
            "centerline_input_sha256": "c1" * 32,
            "camera_convention_sha256": "cc" * 32,
        },
        "holdout_ranges_m": [list(HOLDOUT)],
        "section_id": f"sec_{role}",
        "section_source": {
            "kind": "surface",
            "surface_id": f"surf_{role}",
            "run_id": f"run_{role}",
            "depth_source": "minegs_render",
            "point_sha256": f"pts_{role}",
            "point_path": f"/synthetic/surf_{role}/points.ply",
        },
        "reference_axis": "centerline:design:centerline.csv",
        "reference_axis_sha256": "ax" * 32,
        "claim_evidence_refusal": None,
        "max_point_gap_m": 0.1,
        "reference_section_id": None,
        "reference_point_sha256": None,
        "compute": compute_dict(role),
        "execution": {
            "real_gpu_training": True,
            "real_renderer_execution": True,
            "e2e_report_sha256": "r" * 64,
        },
    }


def raw_cloud_overrides(role: str) -> dict[str, Any]:
    """A ``raw_cloud`` section: no run can be named, so compute is null and evidence refused."""
    return {
        "section_source": {
            "kind": "raw_cloud",
            "point_sha256": f"raw_pts_{role}",
            "point_path": f"/synthetic/raw_{role}.ply",
        },
        "compute": None,
        "claim_evidence_refusal": "raw_cloud sections are diagnostic and cannot carry a claim",
        "execution": {
            "real_gpu_training": False,
            "real_renderer_execution": False,
            "e2e_report_sha256": None,
        },
    }


def make_side(role: str, **over: Any) -> EpochSide:
    return EpochSide.model_validate(with_overrides(side_dict(role), over))


def holdout_judgement(holdout: list[tuple[float, float]] | None = None) -> Judgement:
    """What ``judge()`` returns for a TLS dataset with an excluded holdout and metric scale."""
    return Judgement(
        protocols=[Protocol.GEOMETRY_HOLDOUT],
        claims=[Claim.GEOMETRY_DIAGNOSTIC, Claim.GEOMETRY_ACCURACY, Claim.VOLUME_ACCURACY],
        holdout_ranges_m=list(holdout or [HOLDOUT]),
        reasons=["holdout chainage excluded from init"],
    )


def reconstruction_judgement(holdout: list[tuple[float, float]] | None = None) -> Judgement:
    """``judge()`` for a holdout declared with ``points_excluded=false``: reconstruction only."""
    return Judgement(
        protocols=[Protocol.RECONSTRUCTION],
        claims=[Claim.GEOMETRY_DIAGNOSTIC],
        holdout_ranges_m=list(holdout or [HOLDOUT]),
        refusals=["geometry_holdout.points_excluded=false -> holdout geometry present in init"],
    )


def spec_dict() -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "spec_id": "pair_synthetic",
        "declared_at": "2026-12-01T00:00:00+00:00",
        "epoch_a": {
            "dataset_dir": "/synthetic/ds_a",
            "expected_dataset_id": "tunnel_ep1",
            "expected_epoch_id": "ep1",
            "sections": "/synthetic/sec_a.json",
        },
        "epoch_b": {
            "dataset_dir": "/synthetic/ds_b",
            "expected_dataset_id": "tunnel_ep2",
            "expected_epoch_id": "ep2",
            "sections": "/synthetic/sec_b.json",
        },
        "change_ranges": [
            {
                "range_id": "R1",
                "range_m": list(CHANGE),
                "intent": "excavation",
                "expected_direction": "increase",
            }
        ],
        "stability_ranges_m": [list(STABILITY)],
        "datum_support_ranges_m": [list(SUPPORT)],
        "datum_declaration": dict(DECLARATION),
        "thresholds": None,
    }


def make_spec(**over: Any) -> ChangePairSpec:
    return ChangePairSpec.model_validate(with_overrides(spec_dict(), over))


def grid(**over: Any) -> EpochGrid:
    base = {
        "interval_m": INTERVAL_M,
        "thickness_m": THICKNESS_M,
        "angle_bins": ANGLE_BINS,
        "frame": "TLS_GLOBAL",
        "chainages_m": CHAINAGES,
    }
    base.update(over)
    return EpochGrid(**base)


def _role_of(s: float, spec: ChangePairSpec) -> tuple[str, str | None]:
    for r in spec.change_ranges:
        if r.range_m[0] <= s <= r.range_m[1]:
            return "change", r.range_id
    for lo, hi in spec.stability_ranges_m:
        if lo <= s <= hi:
            return "stability", None
    return "other", None


def make_stations(spec: ChangePairSpec, invalid_a: tuple[float, ...] = ()) -> list[StationDelta]:
    out = []
    for s in CHAINAGES:
        role, rid = _role_of(s, spec)
        area_a = None if s in invalid_a else 12.0 + 0.01 * s
        area_b = 12.0 + 0.01 * s + (0.5 if role == "change" else 0.001 * ((int(s) % 3) - 1))
        out.append(
            StationDelta(
                chainage_m=s,
                area_a_m2=area_a,
                area_b_m2=area_b,
                delta_area_m2=None if area_a is None else area_b - area_a,
                valid_a=area_a is not None,
                valid_b=True,
                empty_bins_a=0,
                empty_bins_b=0,
                role=role,
                range_id=rid,
            )
        )
    return out


def coverage(
    rng: tuple[float, float], missing: list[tuple[float, float]] | None = None
) -> CoverageReport:
    req = [(float(rng[0]), float(rng[1]))]
    miss = list(missing or [])
    covered = subtract_intervals(req, miss)
    return CoverageReport(
        requested_intervals_m=req,
        integrated_intervals_m=covered,
        missing_intervals_m=miss,
        requested_length_m=total_length(req),
        covered_length_m=total_length(covered),
        coverage_fraction=total_length(covered) / total_length(req),
    )


def make_range(
    range_id: str = "R1",
    rng: tuple[float, float] = CHANGE,
    *,
    missing_a: list[tuple[float, float]] | None = None,
    missing_b: list[tuple[float, float]] | None = None,
    differenced: list[tuple[float, float]] | None = None,
    intent: str = "excavation",
    direction: str = "increase",
) -> RangeResult:
    """One change range result; ``missing_a``/``missing_b`` are each epoch's coverage gaps."""
    diff = [rng] if differenced is None else differenced
    dv = 2.0 if diff else None
    sign = observed_sign_of(dv)
    return RangeResult(
        range_id=range_id,
        range_m=rng,
        intent=intent,
        expected_direction=direction,
        coverage_a=coverage(rng, missing_a),
        coverage_b=coverage(rng, missing_b),
        volume_a_m3=50.0 if diff else None,
        volume_b_m3=52.0,
        delta_volume_m3=dv,
        differenced_intervals_m=diff,
        missing_intervals_m=[*(missing_a or []), *(missing_b or [])],
        interpolated_bin_fraction_a=0.0,
        interpolated_bin_fraction_b=0.0,
        observed_sign=sign,
        sign_consistent=sign_consistent_of(direction, sign),
    )


def make_stability(
    stations: list[StationDelta],
    ranges: list[tuple[float, float]] | None = None,
    *,
    missing_a: list[tuple[float, float]] | None = None,
    missing_b: list[tuple[float, float]] | None = None,
) -> StabilityEvidence:
    """Stability evidence over *ranges*; ``missing_a``/``missing_b`` are each epoch's gaps."""
    ranges = [STABILITY] if ranges is None else ranges
    deltas = [
        s.delta_area_m2 for s in stations if s.role == "stability" and s.delta_area_m2 is not None
    ]
    n, mean, std, mx = stability_summary(deltas)
    return StabilityEvidence(
        ranges_m=ranges,
        coverage_a=[coverage(r, missing_a) for r in ranges],
        coverage_b=[coverage(r, missing_b) for r in ranges],
        n_stations=n,
        delta_area_m2=deltas,
        mean_m2=mean,
        std_m2=std,
        max_abs_m2=mx,
        delta_volume_m3_per_range=[0.0004 for _ in ranges],
        delta_volume_per_m_m2=[0.0001 for _ in ranges],
    )


def nn(n: int, p90: float = 0.009, rmse: float = 0.006) -> NearestNeighbourStats:
    if n == 0:
        return NearestNeighbourStats(n=0)
    return NearestNeighbourStats(
        n=n, median_m=0.004, p90_m=p90, p95_m=p90 * 1.2, max_m=0.03, rmse_m=rmse
    )


def make_datum(
    support: list[tuple[float, float]] | None = None,
    *,
    n_a: int = 500,
    n_b: int = 480,
    p90: float = 0.009,
    rmse: float = 0.006,
    gate: GateVerdict | None = None,
    statement: str | None = None,
) -> DatumCheck:
    support = [SUPPORT] if support is None else support
    decl = DatumDeclaration(
        **(DECLARATION | ({} if statement is None else {"statement": statement}))
    )
    if not support:
        n_a = n_b = 0
    return DatumCheck(
        declaration=decl,
        declaration_sha256=declaration_sha256(decl),
        support_ranges_m=support,
        t_localA_from_localB_m=(0.5, 0.0, 0.0),
        sampling=DatumSampling(
            a=SamplingSide(
                voxel_m=0.02, max_points=200000, n_points=90000, init_points_sha256="ia" * 32
            ),
            b=SamplingSide(
                voxel_m=0.02, max_points=200000, n_points=91000, init_points_sha256="ib" * 32
            ),
        ),
        n_support_points_a=n_a,
        n_support_points_b=n_b,
        b_to_a=nn(n_b if n_a else 0, p90, rmse),
        a_to_b=nn(n_a if n_b else 0, p90, rmse),
        self_spacing_median_m_a=0.02 if n_a > 1 else None,
        self_spacing_median_m_b=0.02 if n_b > 1 else None,
        gate=gate
        or GateVerdict(frozen=False, passed=False, reasons=["no frozen frame thresholds"]),
    )


CALIBRATION = Calibration(
    change_ids=["pilot_pair_synthetic"],
    dataset_hashes=["f" * 64],
    raw_asset_sha256=["raw_pilot_e57"],
)


def make_thresholds(**frame: Any) -> ChangeThresholds:
    """Test-only thresholds (never a product file, §4.2; precedent tests/test_phase3_gate.py)."""
    fg = {"datum_max_p90_m": 0.05, "datum_max_rmse_m": 0.05, "datum_min_points_per_epoch": 100}
    fg.update(frame)
    return ChangeThresholds(
        schema_version="1.0",
        thresholds_id="test_only_thresholds",
        frame_gate=FrameGateThresholds(**fg),
        significance=None,
        calibration=CALIBRATION,
        decision_ref="test-only values; not a PO freeze",
        frozen_at="2026-12-01",
    )


@dataclasses.dataclass(frozen=True)
class Pair:
    """All ``judge_change`` inputs. ``but(...)`` swaps any of them."""

    side_a: EpochSide
    side_b: EpochSide
    judgement_a: Judgement
    judgement_b: Judgement
    spec: ChangePairSpec
    grid_a: EpochGrid
    grid_b: EpochGrid
    stations: tuple[StationDelta, ...]
    change_ranges: tuple[RangeResult, ...]
    stability: StabilityEvidence | None
    datum_check: DatumCheck
    calibration: Calibration | None
    frame_gate: GateVerdict
    significance_gate: GateVerdict

    def but(self, **changes: Any) -> Pair:
        return dataclasses.replace(self, **changes)

    def judge(self):
        return judge_change(
            self.side_a,
            self.side_b,
            judgement_a=self.judgement_a,
            judgement_b=self.judgement_b,
            spec=self.spec,
            grid_a=self.grid_a,
            grid_b=self.grid_b,
            stations=self.stations,
            change_ranges=self.change_ranges,
            stability=self.stability,
            datum_check=self.datum_check,
            calibration=self.calibration,
            frame_gate=self.frame_gate,
            significance_gate=self.significance_gate,
        )

    def inputs(self) -> JudgeInputs:
        return JudgeInputs(
            side_a=self.side_a,
            side_b=self.side_b,
            judgement_a=self.judgement_a,
            judgement_b=self.judgement_b,
            spec=self.spec,
            grid_a=self.grid_a,
            grid_b=self.grid_b,
            stations=self.stations,
            change_ranges=self.change_ranges,
            stability=self.stability,
            datum_check=self.datum_check,
        )


def granting_pair() -> Pair:
    """Every input-decided check passes and both gates are injected frozen+passed (test only)."""
    spec = make_spec()
    stations = make_stations(spec)
    return Pair(
        side_a=make_side("a"),
        side_b=make_side("b"),
        judgement_a=holdout_judgement(),
        judgement_b=holdout_judgement(),
        spec=spec,
        grid_a=grid(),
        grid_b=grid(),
        stations=tuple(stations),
        change_ranges=(make_range(),),
        stability=make_stability(stations),
        datum_check=make_datum(gate=FROZEN_PASS),
        calibration=CALIBRATION,
        frame_gate=FROZEN_PASS,
        significance_gate=FROZEN_PASS,
    )


def product_pair() -> Pair:
    """The same pair with the product-path verdicts: no thresholds, significance never frozen."""
    p = granting_pair()
    dc = make_datum()
    return p.but(
        datum_check=dc,
        calibration=None,
        frame_gate=frame_gate_of(dc, None),
        significance_gate=significance_gate_verdict(),
    )


def make_record(pair: Pair, thresholds: ChangeThresholds | None = None) -> ChangePairRecord:
    """Assemble a record the way the product path will: verdicts from ``judge_product`` only."""
    spec = pair.spec
    if thresholds is not None:
        spec = ChangePairSpec.model_validate(
            {**spec.model_dump(mode="json"), "thresholds": "/synthetic/thresholds.yaml"}
        )
        pair = pair.but(spec=spec)
    product = pair.inputs().judge_product(thresholds)
    enforce_outcome(product.judgement, diagnostic=True)
    datum = pair.datum_check.model_copy(update={"gate": product.frame_gate})
    datum = DatumCheck.model_validate(datum.model_dump(mode="json"))
    st = pair.stations
    return ChangePairRecord(
        schema_version="1.0",
        change_id="change_20261212_abcdef",
        spec=spec,
        spec_sha256="5" * 64,
        thresholds=thresholds,
        thresholds_sha256=None if thresholds is None else "7" * 64,
        epoch_a=pair.side_a,
        epoch_b=pair.side_b,
        order_basis=derive_order_basis(product.judgement),
        axis=derive_axis(pair.side_a, pair.side_b),
        grid=PairGrid(
            interval_m=pair.grid_a.interval_m,
            thickness_m=pair.grid_a.thickness_m,
            angle_bins=pair.grid_a.angle_bins,
            station_count=len(st),
            first_station_m=st[0].chainage_m,
            last_station_m=st[-1].chainage_m,
            validity_rule=ValidityRule(
                min_points=20, max_missing_bins=ANGLE_BINS // 10, code_commit=CODE
            ),
        ),
        stations=list(st),
        change_ranges=list(pair.change_ranges),
        stability=pair.stability,
        datum_check=datum,
        significance=product.significance,
        judgement=product.judgement,
        claim=derive_claim(product.judgement),
        execution=derive_execution(pair.side_a, pair.side_b),
        maturity=derive_maturity(thresholds.thresholds_id if thresholds else None),
        notes=[
            "synthetic fixture: both epochs share one SOURCE frame by construction (not frame evidence)"
        ],
        provenance=ProvenanceRecord(
            git_commit=CODE, config_hash="0" * 64, parent_ids=["tunnel_ep1", "tunnel_ep2"]
        ),
    )
