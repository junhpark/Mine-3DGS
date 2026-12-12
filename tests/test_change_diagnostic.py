"""Phase 7 C1 — the diagnostic `eval change` hardened in place (docs/PHASE7_CONTRACT.md §8.3).

One regression test per §8.3 item, named ``test_8_3_<item>_...``. `eval change` stays what §8.2
says it is: dataset-free, permanently ``geometry_diagnostic``, bare input accepted, the same file
accepted twice. These tests pin what it now refuses, what it reports as null instead of zero, and
what it says it did not check.

Only names that already existed before C1 are imported at module level, so each test fails on
its own on the parent commit rather than all of them failing at collection.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest
from minegs.cli.main import app
from minegs.core.errors import ContractError
from minegs.core.provenance import ProvenanceRecord
from minegs.eval.change import ChangeReport, diff_sections
from minegs.eval.sections import SectionRecord
from minegs.eval.sections.models import SectionSource
from minegs.eval.sections.sections import Section, SectionSeries
from minegs.eval.volume.coverage import plan_integration, segmented_integral
from pydantic import ValidationError
from typer.testing import CliRunner

runner = CliRunner()

AXIS = "centerline:design:centerline.csv"
SHA_1 = "1" * 64
SHA_2 = "2" * 64


def _series(
    chainages: list[float],
    areas: list[float | None],
    *,
    interval_m: float = 1.0,
    thickness_m: float = 0.5,
    angle_bins: int = 4,
    frame: str = "TLS_GLOBAL",
) -> SectionSeries:
    """A hand-made series: ``None`` is a station nothing was observed at."""
    sections = [
        Section(
            chainage_m=float(s),
            area_m2=a,
            valid=a is not None,
            n_points=0 if a is None else 100,
            empty_bins=angle_bins if a is None else 0,
            radii_m=[None] * angle_bins if a is None else [1.0] * angle_bins,
            center=[float(s), 0.0, 0.0],
            tangent=[1.0, 0.0, 0.0],
        )
        for s, a in zip(chainages, areas, strict=True)
    ]
    return SectionSeries(
        frame=frame,
        interval_m=interval_m,
        thickness_m=thickness_m,
        angle_bins=angle_bins,
        start_chainage_m=float(chainages[0]),
        end_chainage_m=float(chainages[-1]),
        sections=sections,
    )


def _bare(path: Path, series: SectionSeries) -> Path:
    path.write_text(series.model_dump_json(), encoding="utf-8")
    return path


def _record(path: Path, series: SectionSeries, *, axis: str = AXIS, sha: str = SHA_1) -> Path:
    rec = SectionRecord(
        section_id=f"sections_{path.stem}",
        dataset_id="ds",
        dataset_hash="h" * 64,
        source=SectionSource(kind="raw_cloud", point_sha256="p" * 64, point_path="cloud.ply"),
        reference_axis=axis,
        reference_axis_sha256=sha,
        series=series,
        provenance=ProvenanceRecord(),
    )
    rec.save(path)
    return path


def _change(*argv: str | Path):
    return runner.invoke(app, ["eval", "change", *(str(a) for a in argv)])


def _flat(r) -> str:
    """CLI output with rich's line wrapping undone, so a message can be matched whole."""
    return " ".join(r.output.split())


FLAT_A = [10.0, 10.0, 10.0, 10.0, 10.0]
FLAT_B = [12.0, 12.0, 12.0, 12.0, 12.0]
FIVE = [0.0, 1.0, 2.0, 3.0, 4.0]


# ---------------------------------------------------------------- §8.3-1 claim


def test_8_3_1_a_report_read_back_with_change_volume_is_a_validation_error():
    """`claim: Literal["geometry_diagnostic"]`: a report can no longer be loaded as a claim."""
    rep = diff_sections(_series(FIVE, FLAT_A), _series(FIVE, FLAT_B), "ep1", "ep2", "cl")
    data = rep.model_dump(mode="json")
    assert data["claim"] == "geometry_diagnostic"

    with pytest.raises(ValidationError, match="geometry_diagnostic"):
        ChangeReport.model_validate({**data, "claim": "change_volume"})
    with pytest.raises(ValidationError):
        ChangeReport.model_validate_json(json.dumps({**data, "claim": "change_volume"}))

    # a report written before §4.5 (no axis_checked/thickness_m/angle_bins/frame) still loads
    old = {k: v for k, v in data.items() if k not in {"axis_checked", "thickness_m", "angle_bins"}}
    old.pop("frame", None)
    assert ChangeReport.model_validate(old).claim == "geometry_diagnostic"


# ---------------------------------------------------------------- §8.3-2 null, not zero


def test_8_3_2_no_differenced_span_is_null_not_zero_and_the_console_never_prints_a_number(
    tmp_path,
):
    """Two common stations, no adjacent pair valid in both epochs: no volume, not 0 m³.

    Before C1 this was ``delta_volume_m3 = 0.0`` and the console line said ``ΔV = +0.00``; a
    ``None`` in that format string would have been a ``TypeError`` (exit 1).
    """
    a = _series([0.0, 1.0, 2.0], [10.0, None, 10.0])
    b = _series([0.0, 1.0, 2.0], [11.0, 11.0, 11.0])

    rep = diff_sections(a, b, "ep1", "ep2", "cl")
    assert rep.delta_volume_m3 is None
    assert rep.differenced_intervals_m == []
    assert rep.missing_intervals_m == [(0.0, 2.0)]

    out = tmp_path / "c.json"
    r = _change(_bare(tmp_path / "a.json", a), _bare(tmp_path / "b.json", b), "--out", out)
    assert r.exit_code == 0, r.output
    assert json.loads(out.read_text(encoding="utf-8"))["delta_volume_m3"] is None
    assert "ΔV = n/a" in _flat(r)
    assert "+0.00" not in r.output and "0.00 m³" not in r.output


# ---------------------------------------------------------------- §8.3-3 one rounding


def test_8_3_3_stations_are_paired_on_one_rounding_and_ambiguity_is_refused(tmp_path):
    """Pairing is one `np.intersect1d(..., return_indices=True)` over one rounding.

    Before C1, `np.round` built the common set and Python's `round` built the lookup; they round
    12.0000005 differently (12.0 vs 12.000001), so that input was a `KeyError` (exit 1). And a
    series holding two stations with one key (1.0 and 1.0000001, or a duplicate) paired one of
    them silently (exit 0). Every boundary input now ends in a normal difference or a
    `ContractError`.
    """
    # (a) the rounding boundary: a normal difference, not a KeyError. Exact: ΔA is 12 - 10 = 2
    # at every station and the trapezoid of a constant is that constant times each step.
    s = [12.0000005, 13.0000005, 14.0000005]
    a, b = _series(s, [10.0, 10.0, 10.0]), _series(s, [12.0, 12.0, 12.0])
    rep = diff_sections(a, b, "ep1", "ep2", "cl")
    assert rep.chainage_m == s
    assert rep.delta_volume_m3 == 2.0 * (s[1] - s[0]) + 2.0 * (s[2] - s[1])
    r = _change(_bare(tmp_path / "a.json", a), _bare(tmp_path / "b.json", b))
    assert r.exit_code == 0, r.output

    # a sweep across k + 0.0000005, which holds every k where np.round and round disagree
    # (2, 3, 9, 10, 11, 12, ...): each one is a normal difference over the whole series
    for k in range(0, 40):
        sk = [k + 0.0000005, k + 1.0000005, k + 2.0000005]
        rk = diff_sections(_series(sk, [1.0] * 3), _series(sk, [2.0] * 3), "ep1", "ep2", "cl")
        assert rk.differenced_intervals_m == [(sk[0], sk[2])], k
        assert rk.delta_volume_m3 == (sk[1] - sk[0]) + (sk[2] - sk[1]), k

    # (b) two stations of one series sharing a key: refused, naming the epoch
    one_key = _series([0.0, 1.0, 1.0000001, 2.0], [10.0, 10.0, 99.0, 10.0])
    plain = _series([0.0, 1.0, 2.0], [12.0, 12.0, 12.0])
    with pytest.raises(ContractError, match="pairing key"):
        diff_sections(one_key, plain, "ep1", "ep2", "cl")
    with pytest.raises(ContractError, match=r"'ep2'.*pairing key"):
        diff_sections(plain, one_key, "ep1", "ep2", "cl")
    r = _change(_bare(tmp_path / "k.json", one_key), _bare(tmp_path / "p.json", plain))
    assert r.exit_code == 2, r.output
    assert "pairing key" in _flat(r)

    # (c) the gap rule's own duplicate-station refusal (`_stations`, within EPS_M) applies too
    dup = _series([0.0, 1.0, 1.0, 2.0], [10.0, 10.0, 99.0, 10.0])
    r = _change(_bare(tmp_path / "d.json", dup), _bare(tmp_path / "p2.json", plain))
    assert r.exit_code == 2, r.output
    assert "two sections share chainage 1 m" in _flat(r)


# ---------------------------------------------------------------- §8.3-4 grid parameters


@pytest.mark.parametrize(
    ("b_kw", "message"),
    [
        ({"thickness_m": 3.0}, "slab thickness differs"),
        ({"angle_bins": 8}, "angle bins differ"),
        ({"frame": "LOCAL_METRIC"}, "frames differ"),
    ],
    ids=["thickness_0.5_vs_3.0", "bins_4_vs_8", "frame_TLS_GLOBAL_vs_LOCAL_METRIC"],
)
def test_8_3_4_thickness_bins_or_frame_that_differ_are_refused(tmp_path, b_kw, message):
    """Before C1 only `interval_m` was compared; these all produced a ΔV (exit 0)."""
    a = _series(FIVE, FLAT_A)
    b = _series(FIVE, FLAT_B, **b_kw)
    with pytest.raises(ContractError, match=message):
        diff_sections(a, b, "ep1", "ep2", "cl")
    r = _change(_bare(tmp_path / "a.json", a), _bare(tmp_path / "b.json", b))
    assert r.exit_code == 2, r.output
    assert message in _flat(r)


def test_8_3_4_a_nan_grid_parameter_is_a_difference_not_a_match():
    """Fail closed: ``abs(nan - x) > eps`` is False, so a NaN interval or thickness used to pass
    the equality check (and a NaN ``max_step`` switches the gap cut off in ``finite_runs``)."""
    for field in ("interval_m", "thickness_m"):
        a = _series(FIVE, FLAT_A, **{field: math.nan})
        b = _series(FIVE, FLAT_B, **{field: math.nan})
        with pytest.raises(ContractError, match="differ"):
            diff_sections(a, b, "ep1", "ep2", "cl")


# ---------------------------------------------------------------- §8.3-5 axis digest


def test_8_3_5_two_records_with_one_axis_string_and_two_digests_are_refused(tmp_path):
    """The string alone named the axis; the digest says which polyline it was."""
    a = _record(tmp_path / "a.json", _series(FIVE, FLAT_A), sha=SHA_1)
    b = _record(tmp_path / "b.json", _series(FIVE, FLAT_B), sha=SHA_2)
    r = _change(a, b)
    assert r.exit_code == 2, r.output
    assert "different axis files" in _flat(r)

    # same string, same digest: checked and accepted
    same, out = _record(tmp_path / "s.json", _series(FIVE, FLAT_B), sha=SHA_1), tmp_path / "c.json"
    r = _change(a, same, "--out", out)
    assert r.exit_code == 0, r.output
    rep = json.loads(out.read_text(encoding="utf-8"))
    assert rep["axis_checked"] is True and rep["reference_axis"] == AXIS


# ---------------------------------------------------------------- §8.3-6 bare input


def test_8_3_6_a_bare_input_leaves_the_axis_unchecked_and_borrows_neither_axis(tmp_path):
    """Record + bare: exit 0, `axis_checked=False`, and the record's axis is not reported.

    Before C1 the report carried the record's axis as if it applied to both, and two bare
    series were reported as cut along "centerline".
    """
    rec = _record(tmp_path / "r.json", _series(FIVE, FLAT_A))
    bare = _bare(tmp_path / "b.json", _series(FIVE, FLAT_B))
    for first, second in ((rec, bare), (bare, rec), (bare, bare)):
        out = tmp_path / f"c_{first.stem}_{second.stem}.json"
        r = _change(first, second, "--out", out)
        assert r.exit_code == 0, r.output
        rep = json.loads(out.read_text(encoding="utf-8"))
        assert rep["axis_checked"] is False
        assert rep["reference_axis"] == "unchecked"
        assert AXIS not in rep["reference_axis"] and rep["reference_axis"] != "centerline"
        assert "reference axis NOT checked" in _flat(r)


# ---------------------------------------------------------------- §8.3-7 labels


def test_8_3_7_the_same_epoch_label_is_refused_and_the_same_file_is_not(tmp_path):
    """Two labels are what makes it a difference between epochs; one file twice is allowed."""
    a = _bare(tmp_path / "a.json", _series(FIVE, FLAT_A))
    b = _bare(tmp_path / "b.json", _series(FIVE, FLAT_B))
    r = _change(a, b, "--epoch-a", "x", "--epoch-b", "x")
    assert r.exit_code == 2, r.output
    assert "both epochs are labelled 'x'" in _flat(r)
    with pytest.raises(ContractError, match="labelled"):
        diff_sections(_series(FIVE, FLAT_A), _series(FIVE, FLAT_B), "ep1", "ep1", "cl")

    # §8.2: the same file under two labels stays accepted
    r = _change(a, a, "--epoch-a", "x", "--epoch-b", "y")
    assert r.exit_code == 0, r.output


# ---------------------------------------------------------------- §8.3-8 one gap rule


def test_8_3_8_the_difference_cuts_where_the_shared_gap_rule_cuts_each_epoch():
    """One gap rule (`_stations` + `finite_runs`/`segmented_integral`), as `plan_integration`.

    Two ways `diff_sections` used to read a series by itself:

    * validity by `isnan`. A section that says ``valid`` with an infinite area is no observation
      to the gap rule (`plan_integration` lists it missing, `finite_runs` cuts there), but it
      came out as an infinite ΔA counted among the valid sections — and the artifact was not
      strict JSON;
    * the integral ran over the rounded pairing key, so stations exactly one interval apart
      could sit 1.000001 m apart and be cut as a gap that neither epoch's own integral has.

    Both epochs here are complete or gapped exactly where `plan_integration` says, so the
    difference must be integrated exactly over the spans the two epochs' integrals share.
    """
    six = [0.0, 1.0, 2.0, 3.0, 4.0, 5.0]
    a = _series(six, [10.0, 10.0, math.inf, 10.0, 10.0, 10.0])
    b = _series(six, [12.0] * 6)
    rep = diff_sections(a, b, "ep1", "ep2", "cl")

    (_, cov_a), (_, cov_b) = plan_integration(a), plan_integration(b)
    assert cov_a.missing_chainages_m == [2.0] and cov_b.missing_chainages_m == []
    assert [s for s, d in zip(rep.chainage_m, rep.delta_area_m2, strict=True) if d is None] == [2.0]
    assert rep.valid_section_count == 5 and rep.missing_section_count == 1
    assert rep.differenced_intervals_m == cov_a.integrated_intervals_m == [(0.0, 1.0), (3.0, 5.0)]
    assert rep.delta_volume_m3 == 2.0 * 1.0 + 2.0 * 2.0  # exact: constant ΔA = 2 over 1 m + 2 m
    json.dumps(rep.model_dump(mode="json"), allow_nan=False)  # no Infinity in the artifact

    # a grid on half-micrometres: every step is one interval, and each epoch integrates it whole
    s = [k + 0.0000005 for k in range(5)]
    a, b = _series(s, [10.0] * 5), _series(s, [12.0] * 5)
    rep = diff_sections(a, b, "ep1", "ep2", "cl")
    (_, cov_a), (_, cov_b) = plan_integration(a), plan_integration(b)
    assert cov_a.integrated_intervals_m == cov_b.integrated_intervals_m == [(s[0], s[-1])]
    assert rep.differenced_intervals_m == cov_a.integrated_intervals_m
    d = np.array([np.nan if v is None else v for v in rep.delta_area_m2])
    assert (rep.delta_volume_m3, rep.differenced_intervals_m) == segmented_integral(
        np.array(s), d, max_step=a.interval_m
    )


# ---------------------------------------------------------------- §8.3-9 the notice

#: Every epoch-pair condition `eval change` does not establish, written out here from the check
#: names of docs/PHASE7_CONTRACT.md §6/§7 independently of the product's own list. Left out:
#: `output_write_once`, `spec_file`, `thresholds_file` (the pair evaluator's own files).
PAIR_CONDITIONS = (
    "epoch_declared",
    "epoch_ids_distinct",
    "dataset_distinct",
    "raw_assets_disjoint",
    "spec_expectations",
    "capture_order",
    "build_config_verified",
    "source_admissible",
    "frame_gate",
    "section_record",
    "axis_common",
    "axis_input_witness",
    "grid_identical",
    "spec_ranges",
    "epoch_protocol",
    "slab_containment",
    "coverage_complete",
    "section_evidence",
    "distinct_runs",
    "run_binding",
    "e2e_report_binding",
    "chunked",
    "method_identity",
    "real_execution",
    "stability_declared",
    "significance_gate",
    "calibration_excluded",
)


def test_8_3_9_the_notice_names_every_unchecked_pair_condition_and_the_pair_evaluator(tmp_path):
    """Even two records whose axis agrees leave every pair condition to `eval change-pair`."""
    a = _record(tmp_path / "a.json", _series(FIVE, FLAT_A))
    b = _record(tmp_path / "b.json", _series(FIVE, FLAT_B))
    r = _change(a, b)
    assert r.exit_code == 0, r.output
    text = _flat(r)
    assert "minegs eval change-pair" in text and "claim path" in text
    missing = [name for name in PAIR_CONDITIONS if name not in text]
    assert missing == []


# ---------------------------------------------------------------- PO decision 2026-12-13 (C4 A8)


@pytest.mark.parametrize(
    "name",
    [
        "change_pair.json",
        "Change_Pair.JSON",
        "change_pair.json.",
        "change_pair.json ",
        "change_pair.json::$DATA",
    ],
    ids=["exact", "case", "trailing-dot", "trailing-space", "ntfs-stream"],
)
def test_eval_change_refuses_the_change_pair_record_name_and_leaves_the_record(tmp_path, name):
    """`eval change --out` never takes the change-pair record's name (docs/PHASE7_CONTRACT.md
    §12.2, PO decision 2026-12-13): a ContractError (exit 2) before either input is read, and an
    existing record keeps its bytes. Case, Windows' trailing dots and spaces and an NTFS stream
    suffix are spelling (the recorded interpretation).

    Before the decision the report was written there through ``dump_json`` (exit 0)."""
    a = _record(tmp_path / "a.json", _series(FIVE, FLAT_A))
    b = _record(tmp_path / "b.json", _series(FIVE, FLAT_B))
    record = tmp_path / "pair" / "change_pair.json"
    record.parent.mkdir()
    record.write_bytes(b'{"written": "once"}\n')
    out = record.parent / name
    r = _change(a, b, "--out", out)
    assert r.exit_code == 2, r.output
    assert "is the change-pair record's file name" in _flat(r)
    assert record.read_bytes() == b'{"written": "once"}\n'
    assert sorted(p.name for p in record.parent.iterdir()) == ["change_pair.json"]
    # refused before the inputs are read (a missing input is not what stops it), and nothing is
    # made on the way: not even --out's parent directory
    r = _change(tmp_path / "missing_a.json", b, "--out", tmp_path / "other" / "deeper" / name)
    assert r.exit_code == 2 and "is the change-pair record's file name" in _flat(r), r.output
    assert not (tmp_path / "other").exists()


@pytest.mark.parametrize("shape", ["direct", "chain", "dangling", "relative", "named"])
def test_eval_change_refuses_a_link_that_resolves_to_the_change_pair_record(tmp_path, shape):
    """A link named otherwise still writes the record's file, so the name it resolves to (through
    a chain of links, or to a record not written yet) is read too; and a link that is itself
    named change_pair.json is refused by that name, whatever it points to."""
    a = _record(tmp_path / "a.json", _series(FIVE, FLAT_A))
    b = _record(tmp_path / "b.json", _series(FIVE, FLAT_B))
    pair = tmp_path / "pair"
    pair.mkdir()
    record = pair / "change_pair.json"
    if shape != "dangling":
        record.write_bytes(b"{}\n")
    link = tmp_path / "report.json"
    other = tmp_path / "other.json"
    try:
        if shape == "named":
            other.write_bytes(b"[]\n")
            link = pair / "named" / "change_pair.json"
            link.parent.mkdir()
            link.symlink_to(other)
        elif shape == "chain":
            (tmp_path / "hop.json").symlink_to(record)
            link.symlink_to(tmp_path / "hop.json")
        elif shape == "relative":
            link.symlink_to(Path("pair") / "change_pair.json")
        else:
            link.symlink_to(record)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks are not available here")
    r = _change(a, b, "--out", link)
    assert r.exit_code == 2 and "is the change-pair record's file name" in _flat(r), r.output
    if shape == "dangling":
        assert not record.exists()
    else:
        assert record.read_bytes() == b"{}\n"
    if shape == "named":
        assert other.read_bytes() == b"[]\n"


@pytest.mark.parametrize("name", ["c.json", "change_pair.json.bak", "my_change_pair.json"])
def test_eval_change_still_writes_any_other_name(tmp_path, name):
    """Only the record's own name is refused."""
    a = _record(tmp_path / "a.json", _series(FIVE, FLAT_A))
    b = _record(tmp_path / "b.json", _series(FIVE, FLAT_B))
    out = tmp_path / name
    r = _change(a, b, "--out", out)
    assert r.exit_code == 0, r.output
    assert json.loads(out.read_text(encoding="utf-8"))["claim"] == "geometry_diagnostic"
