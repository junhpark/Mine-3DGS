"""Phase 7 C3: the G1 structure gate — G1a, G1b, G1c (docs/PHASE7_CONTRACT.md §10, §11).

G1 is the synthetic, CI-run structure gate of the epoch-pair evaluator. It is not validation
(invariant 12), not G2 and not G3. What it shows is arithmetic and binding:

* **G1a** — on ``raw_cloud`` sections cut from the synthetic TLS scan (``--diagnostic`` path, no
  run), range ΔV equals the n-gon discrete truth the generator states for a known wall patch,
  to a tolerance derived here from float64 resolution at ``SOURCE_OFFSET`` magnitude; stability
  ΔA is 0 to the same derivation; moving B's LOCAL origin changes no raw-cloud number; a pair
  without a patch differences to 0; with default noise only structure and a recorded stability
  spread are asserted (no recovery bound: that would need a k nobody has defined, §5.6).
* **G1b** — the datum check sees a wrongly declared frame: B declares a lateral
  ``explicit_transform`` its scan does not have; B→A median and p90 grow (comparison only), a
  test-only frame gate refuses it, and an axis file given in the SOURCE frame changes B's axis
  bytes and is refused (U).
* **G1c** — the claim chain on the e2e surface pair (stand-in trainer, ``TunnelDepthRenderer``):
  steps 6 and 10-15 pass, the claim is refused (frame and significance gates undecidable,
  ``real_execution`` false), and ``check_change_record`` takes the written record and refuses a
  tampered copy. Not G2, not recovery evidence: no ΔV of that pair is asserted.

Every pair runs through the CLI (``minegs eval change-pair SPEC --out DIR [--diagnostic]``, §6).
Assertion order follows §9 판정 단언 규칙 (instruction §5.1): the ``--diagnostic`` record first —
the target check's status and every other E/P/N status against the base fixture — and the exit
code of the run without ``--diagnostic`` after that. The raw_cloud pairs exit 2 without it (step
14 ``section_evidence`` is always refused for a ``raw_cloud`` record, §5.4-6).

**Synthetic-only assumption (§10).** Both staging trees of every pair here are generated in the
same SOURCE frame (``SOURCE_OFFSET`` and a seed-independent centerline), and the builds declare
that frame TLS_GLOBAL. That is a property of the generator, not frame evidence about any real
survey pair. The spec's datum declaration states it, and through it the record's notes (C2
record assembly, PO 확인 5); G1a and G1c assert that note.

The G1a/G1b epochs (``tests/change_pair_epochs.py``) are built by the real builder from staging
trees with curvature 0, grade 0, noise 0, radius 2.5 m, sections on 72 angle bins, both with the
explicit Matterport-like ``R_e57cam_from_cam`` and one supplied TLS_GLOBAL axis file. Their init
clouds are built with ``initialization.voxel_m: null`` and a ``max_points`` above the init count,
so the LOCAL-origin variant's datum statistics can be compared at all (§10 G1a 변형 (c)); the
datum statistics of the base pair are only asserted finite.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from types import SimpleNamespace
from typing import NamedTuple

import numpy as np
import pytest
from minegs.cli import eval_cmd
from minegs.cli.main import app
from minegs.core.centerline import Centerline
from minegs.core.errors import ContractError
from minegs.core.manifest import Manifest
from minegs.core.synthetic_staging import FULL_TURN, SOURCE_OFFSET, WallChange
from minegs.eval.change.pair import ChangePairRecord, check_change_record
from minegs.eval.change.pair_measure import read_init_points
from typer.testing import CliRunner

import change_pair_epochs as ep

runner = CliRunner()

# ============================================================================ the G1a scene

#: §10 G1a: curvature 0, grade 0, noise 0, radius 2.5 m. The axis vertices are then
#: ``SOURCE_OFFSET`` + whole metres, exact in the 4-decimal CSV.
G1A_SCENE = {"curvature_deg_per_m": 0.0, "grade": 0.0, "noise_m": 0.0, "radius_m": 2.5}
#: The same geometry with the generator's default noise (§10 G1a 변형 (기본 noise)).
NOISE_SCENE = {k: v for k, v in G1A_SCENE.items() if k != "noise_m"}
RADIUS_M = G1A_SCENE["radius_m"]
INTERVAL_M = ep.GRID["interval_m"]
THICKNESS_M = ep.GRID["thickness_m"]
ANGLE_BINS = ep.GRID["angle_bins"]
#: The section cutter's angle-bin edges (``extract_sections``: ``np.linspace(0, 2π, n + 1)``),
#: the θ a sector's bounds must sit on for its n-gon truth to be exact (§10).
BIN_EDGES = np.linspace(0, 2 * np.pi, ANGLE_BINS + 1)

#: Excavation over the full circle, bounds at the station midpoints 24|25 and 27|28: stations 25,
#: 26 and 27 move out by 0.25 m; 24 and 28 (inside the change range) do not.
CIRCLE = WallChange(24.5, 27.5, 0.0, FULL_TURN, 0.25)
#: Convergence of the crown sector θ ∈ [π/4, 3π/4) (18 bins, bounds on bin edges 9 and 27),
#: bounds at the station midpoints 29|30 and 30|31: station 30 moves in by 0.125 m.
SECTOR = WallChange(29.5, 30.5, float(BIN_EDGES[9]), float(BIN_EDGES[27]), -0.125)
PATCHES = (CIRCLE, SECTOR)
#: One change range per patch, each with an unchanged station at both ends (§10 G1a).
CHANGE_RANGES = [
    {
        "range_id": "excavation",
        "range_m": [24.0, 28.0],
        "intent": "excavation",
        "expected_direction": "increase",
    },
    {
        "range_id": "crown",
        "range_m": [29.0, 31.0],
        "intent": "convergence",
        "expected_direction": "decrease",
    },
]
#: No voxel thinning and a cap above the init count (about 1.9e5 points here): every leak-free
#: point of the training scans is an init point, so two builds of one tree hold the same set.
G1A_INIT = {"voxel_m": None, "max_points": 1_000_000, "sparse_max_points": 20_000}

#: B's source frame: the identity *declared as a transform*, so G1b's wrong build differs from
#: the right one by the matrix alone.
RIGHT_FRAME = ep.PLAN_B.source_frame
#: G1b: a lateral (horizontal, across the straight axis) translation B declares but its scan,
#: generated in the shared SOURCE frame, does not have.
LATERAL_OFFSET_M = 0.25
WRONG_T = np.eye(4)
WRONG_T[1, 3] = LATERAL_OFFSET_M
WRONG_FRAME = {
    "mode": "explicit_transform",
    "T_tls_from_source": WRONG_T.tolist(),
    "note": "G1b: a 0.25 m lateral offset the scan does not have (deliberately wrong)",
}
#: TEST-ONLY frame gate values for G1b (§10: test-only thresholds live in test code, never in the
#: product tree; ``tests/test_phase3_gate.py`` precedent). Not a PO freeze and not a proposal.
#: Half the known lateral offset: a mis-declaration of ``d`` moves most of the side wall by about
#: ``d`` along its normal, so the B→A p90 of the wrong build is near ``d``; the right build's p90
#: is the sampling spacing (a few cm). The same values are given to both builds, so the test is
#: about the offset and not about where the threshold sits. The point minimum is the C2 test
#: gate's (``change_pair_epochs.TEST_FRAME_GATE``), which both supports exceed many times over.
G1B_FRAME_GATE = {
    "datum_max_p90_m": LATERAL_OFFSET_M / 2,
    "datum_max_rmse_m": LATERAL_OFFSET_M / 2,
    "datum_min_points_per_epoch": ep.TEST_FRAME_GATE["datum_min_points_per_epoch"],
}


def _plan(seed: int, dataset_id: str, epoch_id: str, date: str, frame: dict, scene: dict):
    return ep.EpochPlan(seed, dataset_id, epoch_id, date, dict(frame), dict(scene))


PLAN_A1 = _plan(0, "g1a_ep1", "ep1", "2026-01-01", ep.PLAN_A.source_frame, G1A_SCENE)
PLAN_B1 = _plan(
    1, "g1a_ep2", "ep2", "2026-03-01", RIGHT_FRAME, {**G1A_SCENE, "wall_changes": PATCHES}
)

#: Steps 6 and 10-15 of §6: what the surface base must pass before it is a base (§9 기준 fixture).
STEPS_6_AND_10_TO_15 = (
    "axis_common",
    "axis_input_witness",
    "chunked",
    "capture_order",
    "epoch_protocol",
    "slab_containment",
    "section_evidence",
    "coverage_complete",
)
RUN_DEPENDENT = ("chunked", "method_identity", "real_execution")
DECLARATION_NOTE = (
    "datum declaration (recorded and digested, not evidence, §5.2): " + ep.DECLARATION["statement"]
)


# ============================================================================ helpers


def invoke(spec: Path, out: Path, *, diagnostic: bool):
    argv = ["eval", "change-pair", str(spec), "--out", str(out)]
    if diagnostic:
        argv.append("--diagnostic")
    return runner.invoke(app, argv)


def flat(text: str) -> str:
    """Rich wraps console lines and folds long paths: compare without any whitespace."""
    return "".join(text.split())


def says(result, text: str) -> bool:
    return flat(text) in flat(result.output)


def statuses(rec: ChangePairRecord) -> dict[str, str]:
    return {c.name: c.status for c in rec.judgement.checks}


def check(rec: ChangePairRecord, name: str):
    return next(c for c in rec.judgement.checks if c.name == name)


def write_pair_spec(root: Path, a: dict, b: dict, **kw) -> Path:
    """The spec beside the data, its paths relative to the spec file's directory (§4.1)."""
    return ep.write_spec(root / "spec" / "pair.json", ep.spec_dict(a, b, **kw))


def diagnostic_run(root: Path, spec: Path) -> SimpleNamespace:
    """The CLI with --diagnostic into ``root/diag``: exit 0 and the one record it wrote."""
    out = root / "diag"
    result = invoke(spec, out, diagnostic=True)
    assert result.exit_code == 0, result.output
    assert sorted(p.name for p in out.iterdir()) == [eval_cmd.CHANGE_PAIR_FILE]
    record = ChangePairRecord.load(out / eval_cmd.CHANGE_PAIR_FILE)
    return SimpleNamespace(spec=spec, out=out, result=result, record=record)


def raw_pair_run(root: Path, a: ep.EpochBuild, b: ep.EpochBuild, **kw) -> SimpleNamespace:
    """A raw_cloud pair over the G1a change ranges, through the CLI with --diagnostic."""
    spec = write_pair_spec(
        root, ep.epoch_input(a, "raw"), ep.epoch_input(b, "raw"), change_ranges=CHANGE_RANGES, **kw
    )
    return diagnostic_run(root, spec)


def refused_without_diagnostic(root: Path, spec: Path, exit_code: int):
    """The same spec without --diagnostic into a fresh ``root/claim``: *exit_code*, no file."""
    out = root / "claim"
    r = invoke(spec, out, diagnostic=False)
    assert r.exit_code == exit_code, r.output
    assert not out.exists()
    return r


def origin_of(epoch: ep.EpochBuild) -> np.ndarray:
    """``T_tls_from_local.t`` of *epoch*'s manifest, float64 as stored."""
    m = Manifest.load_dataset(epoch.dataset_dir, strict_layout=False)
    return np.asarray(m.T_tls_from_local.t, dtype=np.float64)


def init_build_stats(epoch: ep.EpochBuild) -> dict:
    """The builder's own init-cloud counts for *epoch*: the top-level ``initialization`` block of
    ``build_config.json`` (points read from the init groups' scans, points removed by the
    holdout, points written). The pair evaluator never reads that block (it is outside
    ``config_hash``, §9 frame); this test reads it only as the builder's account of what it
    kept."""
    data = json.loads((epoch.dataset_dir / "build_config.json").read_text(encoding="utf-8"))
    return data["initialization"]


class Float64Bounds(NamedTuple):
    #: bound on one bin radius's error (m)
    d_rho: float
    #: bound on one station's ΔA error (m²)
    dA: float
    #: float64 unit roundoff
    u: float


def g1a_float64_bounds(rho_max: float, angle_bins: int) -> Float64Bounds:
    """The G1a tolerance (§10 G1a 1, instruction §5.3), derived from float64 resolution at
    ``SOURCE_OFFSET`` magnitude: the bound on one bin radius's error, on one station's ΔA error
    and the unit roundoff, from which a test bounds a range ΔV (``g1a_volume_bound``).

    It holds for the G1a scene only: curvature 0, grade 0, noise 0, sections on the dataset axis
    whose bytes are the supplied file's (asserted first), and no interpolated bin (``empty_bins``
    0, asserted first).
    """
    n = angle_bins
    eps = float(np.finfo(np.float64).eps)
    u = eps / 2  # unit roundoff: one correctly rounded float64 operation is off by ≤ u·|result|

    # (1) Which value's ulp. e64 is the float64 spacing at the largest SOURCE_OFFSET component,
    #     3961420 m (2**-31 m ≈ 4.66e-10 m). Every wall coordinate is that offset plus at most
    #     rho_max, which stays inside the same binade [2**21, 2**22), so a rounding there is
    #     ≤ e64/2.
    e64 = float(np.spacing(np.max(np.abs(SOURCE_OFFSET))))

    # (2) How many operations at that magnitude reach a point's radius: one per coordinate.
    #     With curvature 0 and grade 0 the axis vertices are SOURCE_OFFSET + whole metres
    #     (exact), the tangent is (1, 0, 0), y = up × t = (0, 1, 0) and z = t × y = (0, 0, 1)
    #     exactly, so ``sample_wall``'s frame is the identity and a point is
    #     ``origin + (0, ρcosθ, ρsinθ)``: the einsum against the identity is exact, the origin's
    #     y and z are exact vertex values, and the one rounding is the sum (≤ e64/2 per
    #     coordinate). Noise 0 adds an exact 0; the f8 PLY is exact. The cutter's frame at a
    #     station (an integer chainage, so a vertex) is the identity too, and its
    #     ``p @ I + (−t)`` is exact by Sterbenz (p and t within a factor 2 of each other). So the
    #     in-section (y, z) vector is off by ≤ e64/2 in each coordinate, ≤ (√2/2)·e64 in length.
    #     At radius scale: cos and sin ≤ 1 ulp (2u) each, ρ·cos and ρ·sin one rounding (u)
    #     each, hypot ≤ 1 ulp (2u), the median's mean of two middle values one rounding (u):
    #     ≤ 8u = 4·eps relative to rho_max.
    d_rho = (math.sqrt(2) / 2) * e64 + 4 * eps * rho_max

    # (3) Why that multiple, from radius to area. A bin's radius is the median of its points'
    #     radii, so it is within d_rho of the true radius (a median of values each within d of r
    #     is within d of r). ``polygon_area`` is ½·sin(2π/n)·Σ ρ_k·ρ_{k+1}, so moving every bin
    #     radius by ≤ d moves an area by ≤ ½·sin(2π/n)·Σ (ρ_k·d + d·ρ_{k+1} + d²)
    #     = n·sin(2π/n)·(rho_max·d + d²/2): the factor n·sin(2π/n) (≈ 2π) is that sensitivity.
    sens = n * math.sin(2 * math.pi / n)
    radius_term = sens * (rho_max * d_rho + d_rho**2 / 2)

    # (4) ``polygon_area``'s own float64 arithmetic: two n-term dot products whose terms are each
    #     ≤ rho_max². Recursive summation is off by ≤ n·u relative to Σ|terms| (γ_n); each term
    #     carries ≤ 7 roundings (cos 2u, sin 2u, ρ·cos u, ρ·sin u, the product u) plus the error
    #     of its two bin-centre angles (linspace step, k·step and the centre's halving: ≤ 3
    #     roundings at 2π, ≤ 19u rad each, entering cos·sin as ≤ 38u); the difference of the
    #     two sums is one more rounding and the halving is exact. So ≤ (n + 46)·u on 2·n·rho_max².
    area_rounding = (n + 46) * u * 2 * n * rho_max**2

    # (5) ΔA = area_B − area_A: two areas each off by (3) + (4); the subtraction is one rounding
    #     on |ΔA| ≤ 2·π·rho_max² (each n-gon area is below the circumscribed circle's).
    dA = 2 * (radius_term + area_rounding) + u * 2 * math.pi * rho_max**2
    return Float64Bounds(d_rho=d_rho, dA=dA, u=u)


def g1a_volume_bound(
    dA: float, u: float, range_length_m: float, n_stations: int, truth_area_m2: float
) -> float:
    """The bound on a range ΔV's error from the per-station bound *dA* (``g1a_float64_bounds``).

    ΔV is the trapezoid Σ h·(ΔA_i + ΔA_{i+1})/2 over the range's stations (h = 1 m exactly,
    whole-metre chainage): with every ΔA off by ≤ dA the sum moves by ≤ range_length·dA. Its own
    arithmetic is ≤ (n_stations + 1)·u relative to Σ|terms| ≤ range_length·(|ΔA_truth| + dA)
    (one rounding per pair sum, γ over the summation; ×h and /2 are exact). The truth's closed
    form (``KnownChange.discrete_volume_m3``: 2π/n, sin, the products, ×L) is ≤ 8u relative.
    """
    truth_volume = abs(truth_area_m2) * range_length_m
    return (
        range_length_m * dA
        + (n_stations + 1) * u * range_length_m * (abs(truth_area_m2) + dA)
        + 8 * u * truth_volume
    )


def stations_in(rec: ChangePairRecord, role: str, range_id: str | None = None) -> list:
    return [
        s for s in rec.stations if s.role == role and (range_id is None or s.range_id == range_id)
    ]


def assert_no_interpolated_bin(rec: ChangePairRecord) -> None:
    """§10 G1a 0: every change and stability station is valid with no empty bin in both epochs
    (an empty bin is interpolated, ``extract_sections``, and the n-gon truth no longer holds)."""
    measured = [s for s in rec.stations if s.role in ("change", "stability")]
    assert measured, "the record has no change or stability station"
    for s in measured:
        assert (s.valid_a, s.valid_b) == (True, True), s.chainage_m
        assert (s.empty_bins_a, s.empty_bins_b) == (0, 0), s.chainage_m


# ============================================================================ fixtures


@pytest.fixture(scope="module")
def g1a(tmp_path_factory) -> SimpleNamespace:
    """The G1a pair: A (seed 0, ep1, 2026-01-01) and B (seed 1, ep2, 2026-03-01, the patches),
    raw-cloud only, through the CLI with --diagnostic."""
    f = tmp_path_factory
    a = ep.raw_epoch(f, "g1a_a", PLAN_A1, initialization=G1A_INIT)
    b = ep.raw_epoch(f, "g1a_b", PLAN_B1, initialization=G1A_INIT)
    run = raw_pair_run(f.mktemp("g1a_base"), a, b)
    return SimpleNamespace(a=a, b=b, axis=ep.shared_centerline(f, G1A_SCENE), **run.__dict__)


@pytest.fixture(scope="module")
def moved_origin(g1a, tmp_path_factory) -> SimpleNamespace:
    """B rebuilt with its LOCAL origin moved off the station-centroid default by (13, 7, 0) mm —
    the contract's probe offset (§10 G1a 변형) — via ``origin_policy: explicit``; the pair
    (A, B') through the CLI with --diagnostic."""
    f = tmp_path_factory
    origin = (origin_of(g1a.b) + np.array([0.013, 0.007, 0.0])).tolist()
    plan = _plan(
        1,
        "g1a_ep2_origin",
        "ep2",
        "2026-03-01",
        RIGHT_FRAME,
        {**G1A_SCENE, "wall_changes": PATCHES},
    )
    b2 = ep.raw_epoch(
        f,
        "g1a_b_origin",
        plan,
        initialization=G1A_INIT,
        local_metric={"origin_policy": "explicit", "origin_tls": origin},
    )
    run = raw_pair_run(f.mktemp("g1a_origin"), g1a.a, b2)
    return SimpleNamespace(b=b2, origin=origin, **run.__dict__)


@pytest.fixture(scope="module")
def g1b_wrong(g1a, tmp_path_factory) -> SimpleNamespace:
    """B's tree (in A's SOURCE frame) built with the wrong lateral ``explicit_transform``; its raw
    cloud is written in that declared TLS frame, so the whole epoch is consistently wrong. The
    axis file is the TLS_GLOBAL one, so the axis bytes do not change."""
    f = tmp_path_factory
    plan = _plan(
        1, "g1b_ep2_wrong", "ep2", "2026-03-01", WRONG_FRAME, {**G1A_SCENE, "wall_changes": PATCHES}
    )
    b = ep.raw_epoch(
        f, "g1b_b_wrong", plan, tls_from_source=WRONG_T.tolist(), initialization=G1A_INIT
    )
    run = raw_pair_run(f.mktemp("g1b_wrong"), g1a.a, b)
    return SimpleNamespace(b=b, **run.__dict__)


@pytest.fixture(scope="module")
def g1c(tmp_path_factory) -> SimpleNamespace:
    """The e2e surface pair (``Workflow.execute``, stand-in trainer, ``TunnelDepthRenderer`` bound
    late to each dataset's LOCAL origin; ``change_pair_epochs.epoch_pair``) with both e2e reports
    in the spec, through the CLI with --diagnostic."""
    pair = ep.epoch_pair(tmp_path_factory)
    root = tmp_path_factory.mktemp("g1c")
    spec = write_pair_spec(
        root, ep.epoch_input(pair.a, "surface"), ep.epoch_input(pair.b, "surface")
    )
    run = diagnostic_run(root, spec)
    return SimpleNamespace(pair=pair, root=root, **run.__dict__)


# ============================================================================ G1a


def test_g1a_fixture_layout_is_the_one_section_10_asks_for(g1a):
    """§10 G1a 조건: the scene, the patch layout and the declared ranges, checked rather than
    assumed — patch bounds at station midpoints, thickness < interval, an unchanged station at both
    ends of each change range, a sector on bin boundaries, a holdout covering every change and
    stability slab, and a datum support outside the holdout."""
    spec_a, spec_b = g1a.a.staging.spec, g1a.b.staging.spec
    for s in (spec_a, spec_b):
        assert (s.curvature_deg_per_m, s.grade, s.noise_m, s.radius_m) == (0.0, 0.0, 0.0, 2.5)
    assert (spec_a.seed, spec_b.seed) == (0, 1)
    assert spec_a.wall_changes == () and spec_b.wall_changes == PATCHES
    assert ANGLE_BINS == 72 and THICKNESS_M < INTERVAL_M
    assert (g1a.a.plan.date, g1a.b.plan.date) == ("2026-01-01", "2026-03-01")
    known = g1a.b.staging.known_change
    assert [k.change for k in known] == list(PATCHES)
    assert known[0].change.full_circle and not known[1].change.full_circle
    assert known[1].on_bin_boundaries(ANGLE_BINS)
    for k, rng in zip(known, CHANGE_RANGES, strict=True):
        lo, hi = rng["range_m"]
        c = k.change
        for bound in (c.s_lo, c.s_hi):  # a station midpoint, so no slab straddles a bound
            assert (bound - INTERVAL_M / 2) % INTERVAL_M == 0.0
        # the stations just outside the patch (s_lo - interval/2, s_hi + interval/2) are
        # unchanged and lie inside the range: one unchanged station at each end
        assert lo <= c.s_lo - INTERVAL_M / 2 and c.s_hi + INTERVAL_M / 2 <= hi
    slab = THICKNESS_M / 2
    (hlo, hhi) = ep.HOLDOUT_M
    for lo, hi in [r["range_m"] for r in CHANGE_RANGES] + [list(ep.STABILITY_M)]:
        assert hlo <= lo - slab and hi + slab <= hhi
    slo, shi = ep.SUPPORT_M
    assert shi < hlo or slo > hhi


def test_g1a_a_raw_cloud_pair_recovers_the_n_gon_discrete_truth(g1a, tmp_path):
    """§10 G1a, asserted in the contract's order on the CLI's --diagnostic record:

    0. raw digests disjoint; the supplied axis file and each dataset's ``centerline.csv`` are the
       same bytes; every change and stability station has ``empty_bins`` 0 in both epochs —
       all before any volume;
    1. each change range's ΔV is the n-gon discrete truth (``KnownChange.discrete_volume_m3``) to
       the float64 tolerance derived in ``g1a_float64_bounds``;
    2. every stability station's ΔA is 0 to the same derivation;
    3. the datum check's statistics are finite in both directions;
    4. the claim is ``geometry_diagnostic``; the refusals name ``raw_cloud``, the missing frame
       thresholds and the missing significance rule; ``chunked``, ``method_identity`` and
       ``real_execution`` are refused because neither epoch reaches a run. Without
       --diagnostic the pair is exit 2 at ``section_evidence``.

    Synthetic-only: both trees share the generator's SOURCE frame (§10); the record's notes carry
    the spec's declaration of it.
    """
    rec = g1a.record

    # ---- 0. preconditions, before any ΔV
    assert set(rec.epoch_a.raw_asset_sha256).isdisjoint(rec.epoch_b.raw_asset_sha256)
    assert check(rec, "raw_assets_disjoint").status == "pass"
    axis_bytes = g1a.axis.read_bytes()
    for epoch in (g1a.a, g1a.b):
        assert (epoch.dataset_dir / "centerline.csv").read_bytes() == axis_bytes
    assert check(rec, "axis_common").status == "pass"
    assert check(rec, "axis_input_witness").status == "pass"
    assert_no_interpolated_bin(rec)

    # ---- 1. range ΔV = n-gon discrete truth.
    # Tolerance (derivation in g1a_float64_bounds): the ulp of max|SOURCE_OFFSET| (2**-31 m),
    # one rounding of it per wall coordinate (the generator's origin + R·local; the cutter's
    # subtraction is exact), so ≤ (√2/2)·ulp on a radius; ×n·sin(2π/n)·rho_max per area, ×2
    # epochs per ΔA, ×range length per ΔV; plus the float64 arithmetic of polygon_area, the
    # trapezoid and the truth's closed form, each bounded by its count of roundings.
    rho_max = RADIUS_M + max(0.0, *(p.delta_r_m for p in PATCHES))
    _, dA, u = g1a_float64_bounds(rho_max, ANGLE_BINS)
    by_id = {r.range_id: r for r in rec.change_ranges}
    for known, declared in zip(g1a.b.staging.known_change, CHANGE_RANGES, strict=True):
        r = by_id[declared["range_id"]]
        lo, hi = declared["range_m"]
        n_st = len(stations_in(rec, "change", declared["range_id"]))
        assert n_st == round((hi - lo) / INTERVAL_M) + 1
        truth = known.discrete_volume_m3(ANGLE_BINS)
        tol = g1a_volume_bound(dA, u, hi - lo, n_st, known.discrete_area_m2(ANGLE_BINS))
        assert r.delta_volume_m3 is not None
        assert abs(r.delta_volume_m3 - truth) <= tol, (r.range_id, r.delta_volume_m3, truth, tol)
        # the discrete truth and not the continuous one: the bound tells the two apart
        assert abs(r.delta_volume_m3 - known.continuous_volume_m3) > tol
        assert r.observed_sign == ("+" if known.change.delta_r_m > 0 else "-")
        assert r.sign_consistent is True
        cov = (r.coverage_a.complete, r.coverage_b.complete)
        assert cov == (True, True) and r.missing_intervals_m == []

    # ---- 2. stability ΔA = 0, same derivation (truth 0 at every stability station)
    stab = stations_in(rec, "stability")
    assert [s.chainage_m for s in stab] == [32.0, 33.0, 34.0, 35.0, 36.0]
    for s in stab:
        assert s.delta_area_m2 is not None and abs(s.delta_area_m2) <= dA, (s.chainage_m, dA)
    assert rec.stability is not None and rec.stability.delta_area_m2 == [
        s.delta_area_m2 for s in stab
    ]

    # ---- 3. datum statistics finite both ways
    dc = rec.datum_check
    for direction in (dc.b_to_a, dc.a_to_b):
        assert direction.n > 0
        values = (direction.median_m, direction.p90_m, direction.p95_m, direction.max_m)
        assert all(v is not None and math.isfinite(v) for v in (*values, direction.rmse_m))
    assert dc.n_support_points_a > 0 and dc.n_support_points_b > 0

    # ---- 4. claim and refusals
    assert rec.claim == "geometry_diagnostic"
    assert rec.epoch_a.compute is None and rec.epoch_b.compute is None
    assert rec.execution.real_execution is False
    evidence = check(rec, "section_evidence")
    assert evidence.status == "refused" and "raw_cloud" in evidence.reason
    assert (check(rec, "frame_gate").status, check(rec, "frame_gate").reason) == (
        "undecidable",
        "no frozen frame thresholds",
    )
    significance = check(rec, "significance_gate")
    assert significance.status == "undecidable"
    assert significance.reason.startswith("significance rule NOT DETERMINED in Phase 7")
    for name in RUN_DEPENDENT:
        c = check(rec, name)
        assert c.status == "refused" and "reaches no run (compute=null" in c.reason
    for name in ("section_evidence", "frame_gate", "significance_gate", *RUN_DEPENDENT):
        assert any(line.startswith(f"{name} (") for line in rec.judgement.refusals)
    assert DECLARATION_NOTE in rec.notes
    r = refused_without_diagnostic(tmp_path, g1a.spec, 2)
    assert says(r, "refused at check section_evidence (E)")


def test_g1a_the_radial_delta_puts_each_known_patch_on_its_own_bins(g1a):
    """The θ origin through the whole chain (§10: the generator and the cutter measure θ in the
    same ``Centerline.frame_at`` (y, z) plane; the C2 record left "radial Δr on a known change"
    to C3, for want of a materialized one). A rotated or mirrored θ origin leaves every n-gon ΔA,
    and so every ΔV, unchanged; the diagnostic radial Δr does not (radial about the axis, not
    wall-normal; not claim or gate evidence). At every station both epochs observed it is the
    patch's Δr on exactly the bins the patch covers — all 72 for the full circle, bins 9-26 for
    the crown sector — and 0 on every other bin and station.
    """
    rec = g1a.record
    rd = rec.diagnostics.radial_delta
    assert rd is not None
    assert rec.diagnostics.radial_delta_label == "radial about the axis, not wall-normal"
    rho_max = RADIUS_M + max(0.0, *(p.delta_r_m for p in PATCHES))
    # Tolerance: step (2) of g1a_float64_bounds puts each bin radius within d_rho of its true
    # radius (the ulp of max|SOURCE_OFFSET| once per wall coordinate, (√2/2)·ulp in length, plus
    # ≤ 8u relative at radius scale); a difference of two such radii is within 2·d_rho, and the
    # subtraction is one more rounding, ≤ u·rho_max.
    d_rho, _, u = g1a_float64_bounds(rho_max, ANGLE_BINS)
    tol = 2 * d_rho + u * rho_max
    covered = {
        p: [
            k
            for k in range(ANGLE_BINS)
            if p.theta_lo <= BIN_EDGES[k] and BIN_EDGES[k + 1] <= p.theta_hi
        ]
        for p in PATCHES
    }
    assert len(covered[CIRCLE]) == ANGLE_BINS and covered[SECTOR] == list(range(9, 27))
    seen = set()
    for row in rd.per_station:
        s = row["chainage_m"]
        truth = np.zeros(ANGLE_BINS)
        for p in PATCHES:
            if p.s_lo < s < p.s_hi:
                truth[covered[p]] = p.delta_r_m
                seen.add(s)
        for k, dr in enumerate(row["delta_r_m"]):
            if dr is not None:
                assert abs(dr - truth[k]) <= tol, (s, k, dr, truth[k], tol)
    assert seen == {25.0, 26.0, 27.0, 30.0}
    # every change and stability station is in the comparison with all its bins
    by_s = {row["chainage_m"]: row for row in rd.per_station}
    for st in rec.stations:
        if st.role in ("change", "stability"):
            assert by_s[st.chainage_m]["bins_compared"] == ANGLE_BINS


def test_g1a_moving_b_local_origin_changes_no_raw_cloud_number(g1a, moved_origin):
    """§10 G1a 변형 (LOCAL 원점): B rebuilt with ``local_metric: {origin_policy: explicit,
    origin_tls}`` 13 mm and 7 mm off its default origin.

    (a) the raw-cloud measurements (stations, change ranges, stability) are byte for byte those
        of the base pair — sections are cut in TLS_GLOBAL from a TLS_GLOBAL f8 cloud, so no LOCAL
        origin enters them;
    (b) the recorded ``t_localA_from_localB_m`` is exactly the float64 ``t_B − t_A`` of the two
        manifests;
    (c) the datum statistics move by float32 rounding of the LOCAL init points only (tolerance
        derived below). This holds because both builds use ``voxel_m: null`` and keep every
        leak-free point they read, below ``max_points`` (asserted from the builder's own counts):
        the two init clouds are the same TLS points. With a voxel
        grid it would not hold — the grid is anchored at the LOCAL origin (§10) — and nothing is
        asserted about that case.
    """
    base, var = g1a.record, moved_origin.record
    assert var.claim == "geometry_diagnostic" and statuses(var) == statuses(base)
    assert not np.array_equal(origin_of(moved_origin.b), origin_of(g1a.b))

    # (a) raw-cloud numbers: byte-identical JSON
    def dumped(rec):
        return json.dumps(
            [
                [s.model_dump(mode="json") for s in rec.stations],
                [r.model_dump(mode="json") for r in rec.change_ranges],
                rec.stability.model_dump(mode="json"),
            ]
        )

    assert dumped(var) == dumped(base)

    # (b) the conditioning translation is the float64 difference of the manifests' origins
    t_a, t_b2 = origin_of(g1a.a), origin_of(moved_origin.b)
    assert var.datum_check.t_localA_from_localB_m == tuple(float(v) for v in t_b2 - t_a)

    # (c) preconditions: no voxel thinning and no subsample in A or in either B build, the same
    #     init count, A's init cloud the same file in both pairs. ``n_points`` is counted after
    #     the builder's cap, and the cap keeps exactly ``max_points`` points, so
    #     ``n_points <= max_points`` would hold by construction and shows nothing. What shows that
    #     no point was dropped: the builder's own counts put every leak-free point it read into
    #     the init cloud, and that count is strictly below the cap.
    for rec in (base, var):
        assert rec.datum_check.sampling.a == base.datum_check.sampling.a
    for epoch, side in (
        (g1a.a, base.datum_check.sampling.a),
        (g1a.b, base.datum_check.sampling.b),
        (moved_origin.b, var.datum_check.sampling.b),
    ):
        stats = init_build_stats(epoch)
        assert side.voxel_m is None and side.n_points < side.max_points
        assert stats["points_out"] == stats["points_read"] - stats["points_removed_by_holdout"]
        assert stats["points_out"] == side.n_points
    assert var.datum_check.sampling.b.n_points == base.datum_check.sampling.b.n_points
    xb = read_init_points(g1a.b.dataset_dir / "init_points.ply")
    xb2 = read_init_points(moved_origin.b.dataset_dir / "init_points.ply")
    t_b = origin_of(g1a.b)

    # Tolerance. Which value's ulp: the float32 spacing at the largest |coordinate| of each B
    # build's LOCAL init cloud (init_points.ply stores LOCAL f4). How many operations: each init
    # point is f32(TLS − o) with TLS − o exact in float64 (Sterbenz: the scan coordinate and the
    # origin are the same survey magnitude), so one f4 rounding per coordinate, ≤ spacing32/2;
    # conditioning into A's LOCAL frame adds t = o − o_A (exact, (b)) with one float64 rounding,
    # ≤ spacing64(max|x| + |t|)/2. The same TLS point therefore sits, in the two pairs, ≤
    # (spacing32_B + spacing32_B')/2 + spacing64 apart per coordinate, ×√3 in length. Why that
    # multiple carries to the statistics: a nearest-neighbour distance is 1-Lipschitz in the
    # query point and in the reference set (A is unchanged), an order statistic, a linear
    # percentile, the max and the rmse of values each moved by ≤ δ move by ≤ δ. The float64
    # arithmetic of the distances and statistics (difference, squares, sum, sqrt; percentile
    # interpolation; the rmse's mean, γ_n over n distances) adds ≤ (n + 8)·u relative.
    s32 = float(np.spacing(np.float32(np.abs(xb).max())))
    s32_moved = float(np.spacing(np.float32(np.abs(xb2).max())))
    t_mag = max(np.abs(t_b - t_a).max(), np.abs(t_b2 - t_a).max())
    s64 = float(np.spacing(max(np.abs(xb).max(), np.abs(xb2).max()) + t_mag))
    delta = math.sqrt(3) * ((s32 + s32_moved) / 2 + s64)
    u = float(np.finfo(np.float64).eps) / 2

    # The same support set in both pairs. Support membership is the chainage of x + t on the
    # TLS axis (Centerline.project, closed [lo, hi]); projecting onto the straight axis is
    # 1-Lipschitz, so the two copies of a point land ≤ δ apart in chainage, plus the projection's
    # own float64 arithmetic at survey magnitude in each build (x + t, p − a, the dot product,
    # the division and s + u·Δs: ≤ 4 roundings, ≤ 4·spacing64(max|SOURCE_OFFSET|) per build).
    # No B point within that margin of a support bound means every point is on the same side.
    axis = Centerline.from_csv(g1a.axis)
    s_b, _ = axis.project(xb + t_b)
    margin = delta + 8 * float(np.spacing(np.max(np.abs(SOURCE_OFFSET))))
    for bound in np.ravel(ep.SUPPORT_M):
        assert np.abs(s_b - bound).min() > margin
    for name in ("n_support_points_a", "n_support_points_b"):
        assert getattr(var.datum_check, name) == getattr(base.datum_check, name)
    for direction in ("b_to_a", "a_to_b"):
        x, y = getattr(base.datum_check, direction), getattr(var.datum_check, direction)
        assert x.n == y.n > 0
        for stat in ("median_m", "p90_m", "p95_m", "max_m", "rmse_m"):
            vx, vy = getattr(x, stat), getattr(y, stat)
            tol = delta + (x.n + 8) * u * max(vx, vy)
            assert abs(vx - vy) <= tol, (direction, stat, vx, vy, tol)
    assert var.datum_check.self_spacing_median_m_a == base.datum_check.self_spacing_median_m_a


def test_g1a_a_pair_without_a_patch_differences_to_zero_within_the_derived_bound(
    g1a, tmp_path_factory
):
    """§10 G1a 변형 (patch 없는 쌍): B's seed without the patches. The seeds differ, so the samples
    differ and ΔV is not exactly 0; |ΔV| stays within the same float64 derivation (truth 0)."""
    f = tmp_path_factory
    plan = _plan(1, "g1a_ep2_flat", "ep2", "2026-03-01", RIGHT_FRAME, G1A_SCENE)
    flat_b = ep.raw_epoch(f, "g1a_b_flat", plan, initialization=G1A_INIT)
    assert flat_b.staging.known_change == ()
    rec = raw_pair_run(f.mktemp("g1a_flat"), g1a.a, flat_b).record
    assert rec.claim == "geometry_diagnostic" and statuses(rec) == statuses(g1a.record)
    assert_no_interpolated_bin(rec)
    # Tolerance: g1a_float64_bounds / g1a_volume_bound with truth 0 — the ulp of
    # max|SOURCE_OFFSET|, one rounding per wall coordinate, the n·sin(2π/n)·rho_max area
    # sensitivity, two epochs, the range length; rho_max is the unpatched radius.
    _, dA, u = g1a_float64_bounds(RADIUS_M, ANGLE_BINS)
    for r, declared in zip(rec.change_ranges, CHANGE_RANGES, strict=True):
        lo, hi = declared["range_m"]
        n_st = len(stations_in(rec, "change", declared["range_id"]))
        tol = g1a_volume_bound(dA, u, hi - lo, n_st, 0.0)
        assert r.delta_volume_m3 is not None and abs(r.delta_volume_m3) <= tol, (r, tol)


def test_g1a_with_default_noise_only_structure_and_a_nonzero_stability_spread_are_asserted(
    g1a, tmp_path_factory
):
    """§10 G1a 변형 (기본 noise): the G1a pair with the generator's default noise. Asserted: the
    record's structure (same checks and statuses as the noiseless pair, a ΔV per change range, the
    stability evidence) and that a non-zero stability spread is recorded. No recovery bound: a
    bound would need a k, and the contract defines none (§5.6)."""
    f = tmp_path_factory
    a = ep.raw_epoch(
        f,
        "g1a_a_noise",
        _plan(0, "g1a_ep1_noise", "ep1", "2026-01-01", ep.PLAN_A.source_frame, NOISE_SCENE),
        initialization=G1A_INIT,
    )
    b = ep.raw_epoch(
        f,
        "g1a_b_noise",
        _plan(
            1,
            "g1a_ep2_noise",
            "ep2",
            "2026-03-01",
            RIGHT_FRAME,
            {**NOISE_SCENE, "wall_changes": PATCHES},
        ),
        initialization=G1A_INIT,
    )
    assert a.staging.spec.noise_m > 0 and b.staging.spec.noise_m == a.staging.spec.noise_m
    rec = raw_pair_run(f.mktemp("g1a_noise"), a, b).record
    assert rec.claim == "geometry_diagnostic"
    assert statuses(rec) == statuses(g1a.record)
    assert [r.range_id for r in rec.change_ranges] == [r["range_id"] for r in CHANGE_RANGES]
    assert all(r.delta_volume_m3 is not None for r in rec.change_ranges)
    stab = rec.stability
    assert stab is not None and stab.n_stations == 5 == len(stab.delta_area_m2)
    assert stab.std_m2 is not None and stab.std_m2 != 0.0
    assert stab.max_abs_m2 is not None and stab.max_abs_m2 > 0.0


# ============================================================================ G1b


def test_g1b_a_wrongly_declared_lateral_offset_raises_the_b_to_a_median_and_p90(g1a, g1b_wrong):
    """§10 G1b: B's scan is really in A's frame (the shared SOURCE frame), but B declares a 0.25 m
    lateral ``explicit_transform``. The axis file is TLS_GLOBAL, so its bytes do not change and
    the axis checks pass; the datum check, which compares the two hash-bound init clouds, sees
    the offset: B→A median and p90 are larger than for the correctly declared build. A comparison
    only — no threshold is implied by it."""
    right, wrong = g1a.record, g1b_wrong.record
    axis_bytes = g1a.axis.read_bytes()
    assert (g1b_wrong.b.dataset_dir / "centerline.csv").read_bytes() == axis_bytes
    assert statuses(wrong) == statuses(right)  # no threshold supplied: frame_gate undecidable
    assert wrong.epoch_b.source_frame_mode == right.epoch_b.source_frame_mode
    assert wrong.epoch_b.T_tls_from_source != right.epoch_b.T_tls_from_source
    assert wrong.datum_check.b_to_a.median_m > right.datum_check.b_to_a.median_m
    assert wrong.datum_check.b_to_a.p90_m > right.datum_check.b_to_a.p90_m


def test_g1b_a_test_only_frame_gate_refuses_the_wrong_declaration(g1a, g1b_wrong, tmp_path):
    """§10 G1b: with the test-only ``G1B_FRAME_GATE`` (test code only, not a freeze) the frame gate
    refuses the wrongly declared pair and passes the correctly declared one.

    §9 order on the raw_cloud base: the --diagnostic records first — the right pair (base) differs
    from the threshold-less G1a record only where thresholds speak (``frame_gate`` pass,
    ``calibration_excluded`` pass: the test calibration names no epoch here); the wrong pair
    differs from that base in ``frame_gate`` alone (refused). The significance gate stays
    undecidable and unfrozen (product path, §9 record). Then the exit without --diagnostic: 2,
    ``section_evidence`` (step 14 comes before step 17).
    """
    thresholds = ep.write_thresholds(
        tmp_path / "thr" / "thresholds.json", frame_gate=G1B_FRAME_GATE
    )
    right = raw_pair_run(tmp_path / "right", g1a.a, g1a.b, thresholds=str(thresholds))
    wrong = raw_pair_run(tmp_path / "wrong", g1a.a, g1b_wrong.b, thresholds=str(thresholds))
    base = right.record
    assert statuses(base) == {
        **statuses(g1a.record),
        "frame_gate": "pass",
        "calibration_excluded": "pass",
    }
    assert statuses(wrong.record) == {**statuses(base), "frame_gate": "refused"}
    reason = check(wrong.record, "frame_gate").reason
    assert "datum_max_p90_m" in reason and "datum_max_rmse_m" in reason
    for rec in (base, wrong.record):
        assert rec.datum_check.gate.frozen is True
        assert rec.significance.gate.frozen is False
        assert check(rec, "significance_gate").status == "undecidable"
        assert rec.claim == "geometry_diagnostic"
    assert base.datum_check.gate.passed is True and wrong.record.datum_check.gate.passed is False
    r = refused_without_diagnostic(tmp_path / "wrong", wrong.spec, 2)
    assert says(r, "refused at check section_evidence (E)")
    assert says(r, "frame_gate (refused)")


def test_g1b_an_axis_file_given_in_the_source_frame_is_refused_at_axis_common(
    g1a, tmp_path_factory, tmp_path
):
    """§10 G1b: the same axis file declared in the SOURCE frame of the wrongly declared build is
    moved by that build's ``T_tls_from_source``, so B's ``centerline.csv`` bytes differ from A's
    and the pair is refused at ``axis_common`` (U): exit 2 and no record, --diagnostic included."""
    plan = _plan(
        1,
        "g1b_ep2_source_axis",
        "ep2",
        "2026-03-01",
        WRONG_FRAME,
        {**G1A_SCENE, "wall_changes": PATCHES},
    )
    b = ep.raw_epoch(
        tmp_path_factory,
        "g1b_b_source_axis",
        plan,
        centerline={"file": str(g1a.axis), "frame": "SOURCE"},
        tls_from_source=WRONG_T.tolist(),
        initialization=G1A_INIT,
    )
    assert (b.dataset_dir / "centerline.csv").read_bytes() != g1a.axis.read_bytes()
    spec = write_pair_spec(
        tmp_path,
        ep.epoch_input(g1a.a, "raw"),
        ep.epoch_input(b, "raw"),
        change_ranges=CHANGE_RANGES,
    )
    for diagnostic in (True, False):
        out = tmp_path / f"out_{diagnostic}"
        r = invoke(spec, out, diagnostic=diagnostic)
        assert r.exit_code == 2, r.output
        assert says(r, "refused at check axis_common (U)")
        assert not out.exists()


# ============================================================================ G1c


def test_g1c_the_e2e_surface_pair_chains_every_check_and_grants_no_claim(g1c, tmp_path):
    """§10 G1c — not G2, not recovery evidence. The e2e surface pair (stand-in trainer,
    ``TunnelDepthRenderer``) with each epoch's e2e report in the spec, run through the CLI.

    The --diagnostic record passes steps 6 and 10-15 (the §9 surface base); the claim is refused:
    ``frame_gate`` and ``significance_gate`` undecidable, ``real_execution`` false (the reports
    say no real renderer ran: the renderer was swapped in). Without --diagnostic: exit 3 and no
    record. No ΔV of this pair is asserted: the trainer and the renderer are stand-ins.

    Synthetic-only: both trees share the generator's SOURCE frame (§10); the record's notes carry
    the spec's declaration of it.
    """
    rec = g1c.record
    for role in ("epoch_a", "epoch_b"):
        assert getattr(rec.spec, role).e2e_report is not None
        side = getattr(rec, role)
        assert side.section_source.kind == "surface"
        assert side.compute is not None  # the run was reached and bound
        assert side.execution.e2e_report_sha256 is not None
        assert side.execution.real_renderer_execution is False
    st = statuses(rec)
    assert {n: st[n] for n in STEPS_6_AND_10_TO_15} == dict.fromkeys(STEPS_6_AND_10_TO_15, "pass")
    assert rec.claim == "geometry_diagnostic"
    assert st["frame_gate"] == "undecidable" and st["significance_gate"] == "undecidable"
    assert st["real_execution"] == "refused" and rec.execution.real_execution is False
    for line in ("frame_gate (undecidable)", "significance_gate (undecidable)", "real_execution"):
        assert any(r.startswith(line) for r in rec.judgement.refusals), line
    assert DECLARATION_NOTE in rec.notes
    r = refused_without_diagnostic(tmp_path, g1c.spec, 3)
    assert says(r, "refused at check frame_gate (P)")
    for line in ("frame_gate (undecidable)", "significance_gate (undecidable)", "real_execution"):
        assert says(r, line)


def _tampered_copy(src: Path, dst_dir: Path, edit) -> ChangePairRecord:
    """A copy of the written record with one field edited (the original file is not touched)."""
    data = json.loads(src.read_text(encoding="utf-8"))
    edit(data)
    dst_dir.mkdir(parents=True)
    dst = dst_dir / eval_cmd.CHANGE_PAIR_FILE
    dst.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return ChangePairRecord.load(dst)


def test_g1c_check_change_record_accepts_the_written_record_and_refuses_a_tampered_copy(
    g1c, tmp_path
):
    """§10 G1c: ``check_change_record`` re-opens every artifact the written record rests on
    (datasets, sections, surfaces, runs, e2e reports) and accepts it; a copy with one measured
    value edited (consistently, so the model still loads) and a copy forged to say a real renderer
    ran are each refused. Not G2, not recovery evidence."""
    target = g1c.out / eval_cmd.CHANGE_PAIR_FILE
    before = target.read_bytes()
    check_change_record(ChangePairRecord.load(target))

    def edit_station(data):
        k = next(
            i
            for i, s in enumerate(data["stations"])
            if s["role"] == "change" and s["delta_area_m2"] is not None
        )
        s = data["stations"][k]
        s["area_b_m2"] = s["area_b_m2"] + 0.001
        s["delta_area_m2"] = s["area_b_m2"] - s["area_a_m2"]

    def forge_renderer(data):
        data["epoch_b"]["execution"]["real_renderer_execution"] = True

    for name, edit, where in (
        ("station", edit_station, "stations"),
        ("renderer", forge_renderer, "epoch_b.execution.real_renderer_execution"),
    ):
        copy = _tampered_copy(target, tmp_path / name, edit)
        with pytest.raises(ContractError) as exc:
            check_change_record(copy)
        assert where in str(exc.value), (name, str(exc.value))
    assert target.read_bytes() == before
