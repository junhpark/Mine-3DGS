"""The Phase 7 epoch-pair evaluation as one library call, and the artifact half of its re-check.

:func:`evaluate_change_pair` runs docs/PHASE7_CONTRACT.md §6 steps 2-21 and returns the
:class:`ChangePairRecord` (§4.3). It writes nothing: step 1 (the write-once output) and writing
the file are the CLI's (C3). In order:

* step 2 — :func:`~minegs.eval.change.pair_load.load_spec_file`: the spec, the thresholds file it
  names, both digests (recorded only), the spec's paths resolved against the spec file;
* steps 3-6 — :func:`~minegs.eval.change.pair_load.load_pair`: epoch A, epoch B, the pair's
  identity, admissibility and axis (U), then both :class:`EpochSide`\\ s;
* the measurements, from what was just loaded and nothing else —
  :func:`~minegs.eval.change.pair_measure.require_common_grid` first (a claim or reference series
  whose grid is not identical is refused as ``grid_identical``, step 7, before any step-8 rule),
  then :func:`~minegs.eval.change.pair_measure.measure_pair` over the two section series,
  :func:`~minegs.eval.change.pair_measure.measure_datum_check` over the two hash-bound
  ``init_points.ply`` and :func:`~minegs.eval.change.pair_measure.measure_diagnostics`;
* steps 7-21 — :meth:`JudgeInputs.judge_product`, the only place a product path turns inputs
  into a judgement: the frame verdict and the calibration list come from the supplied thresholds,
  the significance verdict is never frozen (§5.6). No caller supplies a verdict;
* :func:`~minegs.eval.change.pair.enforce_outcome` — the §6 class table: the exception, or (with
  ``diagnostic``) a ``geometry_diagnostic`` record.

The record stores the spec with its paths resolved to absolute ones (§4.1), so the record alone
locates every artifact it rests on: :func:`reopen_record` loads the pair again from
``record.spec`` (never the spec or thresholds *files*, §4.3), recomputes every measurement with
the same functions, and refuses the record when a re-opened artifact or a recomputed value is not
what it stores. :func:`minegs.eval.change.pair.check_change_record` puts that in front of the
conclusions' re-derivation.
"""

from __future__ import annotations

import inspect
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel

from minegs.core.config import config_hash
from minegs.core.errors import ContractError
from minegs.core.provenance import make_id, stamp
from minegs.eval.change.pair import (
    NO_FROZEN_FRAME_THRESHOLDS,
    SIGN_CONVENTION,
    ChangeJudgement,
    ChangePairRecord,
    ChangePairSpec,
    ChangeThresholds,
    DatumCheck,
    DatumSampling,
    EpochGrid,
    EpochSide,
    JudgeInputs,
    PairGrid,
    ProductJudgement,
    StationDelta,
    ValidityRule,
    derive_axis,
    derive_claim,
    derive_execution,
    derive_maturity,
    derive_order_basis,
    enforce_outcome,
)
from minegs.eval.change.pair_load import LoadedPair, load_pair, load_spec_file
from minegs.eval.change.pair_measure import (
    measure_datum_check,
    measure_diagnostics,
    measure_pair,
    read_init_points,
    require_common_grid,
)
from minegs.eval.sections.sections import extract_sections

__all__ = [
    "NOTE_PHRASES",
    "Reopened",
    "check_derived_lines",
    "derive_grid",
    "derive_notes",
    "derive_parents",
    "evaluate_change_pair",
    "provenance_config",
    "reopen_record",
    "validity_rule",
]

#: The fixed phrases C1 put at the head of three refusal reasons so a record's notes can say them
#: (§4.3 notes, §5.3 "axis not common", §5.4 "evaluated over training chainage", §7 "no frozen
#: frame thresholds"). A check refused for another reason (``frame_gate`` refused structurally,
#: say) adds no note; its refusal line is in ``judgement.refusals`` either way.
NOTE_PHRASES: dict[str, str] = {
    "axis_input_witness": "axis not common",
    "slab_containment": "evaluated over training chainage",
    "frame_gate": NO_FROZEN_FRAME_THRESHOLDS,
}


# --------------------------------------------------------------------------------------------
# Derived record lines
# --------------------------------------------------------------------------------------------


def validity_rule(angle_bins: int, code_commit: str) -> ValidityRule:
    """§5.3: the section validity rule the sections were cut under, recorded with the commit.

    Read from ``extract_sections``'s own defaults (``build_section_record`` passes neither), so
    the record says what the code does rather than a copy of it: ``min_points`` as given, and
    ``max_missing_bins`` as ``angle_bins // 10`` when its default is ``None``. Never a threshold.
    """
    params = inspect.signature(extract_sections).parameters
    max_missing = params["max_missing_bins"].default
    return ValidityRule(
        min_points=int(params["min_points"].default),
        max_missing_bins=angle_bins // 10 if max_missing is None else int(max_missing),
        code_commit=code_commit,
    )


def derive_grid(grid: EpochGrid, stations: tuple[StationDelta, ...], code_commit: str) -> PairGrid:
    """§4.3 ``grid``: the common grid (step 7 made the two epochs' grids one) and its stations."""
    if not stations:
        raise ContractError("the common grid has no station; there is nothing to difference")
    return PairGrid(
        interval_m=grid.interval_m,
        thickness_m=grid.thickness_m,
        angle_bins=grid.angle_bins,
        station_count=len(stations),
        first_station_m=float(stations[0].chainage_m),
        last_station_m=float(stations[-1].chainage_m),
        validity_rule=validity_rule(grid.angle_bins, code_commit),
    )


def derive_notes(
    judgement: ChangeJudgement, loader_notes: tuple[str, ...], spec: ChangePairSpec
) -> list[str]:
    """§4.3 ``notes``, derived — so ``check_change_record`` can derive them again.

    The loader's notes first (an epoch that reaches no run and whose e2e report was therefore not
    read, §4.3; an unreadable ``remote.json``), then the reason of each check refused with one of
    :data:`NOTE_PHRASES`, then the operator's datum declaration — the one place a spec says in
    words what was assumed (§10: a synthetic pair states its shared SOURCE frame there). It is a
    declaration, not evidence (§5.2), and the note says so.
    """
    notes = list(loader_notes)
    for c in judgement.checks:
        phrase = NOTE_PHRASES.get(c.name)
        if phrase is not None and c.status != "pass" and c.reason.startswith(phrase):
            notes.append(f"{c.name} ({c.status}): {c.reason}")
    notes.append(
        "datum declaration (recorded and digested, not evidence, §5.2): "
        + spec.datum_declaration.statement
    )
    return notes


def derive_parents(side_a: EpochSide, side_b: EpochSide) -> list[str]:
    """§4.3 ``provenance.parents``: dataset, run, surface, section of A then of B, empty ones out.

    The run and surface ids are those the section record names (its lineage), present for a
    ``surface`` record and null for a ``raw_cloud`` one.
    """
    out: list[str] = []
    for s in (side_a, side_b):
        for v in (s.dataset_id, s.section_source.run_id, s.section_source.surface_id, s.section_id):
            if v:
                out.append(v)
    return out


def provenance_config(spec: ChangePairSpec, thresholds: ChangeThresholds | None) -> dict[str, Any]:
    """§4.3 ``stamp(config={spec, thresholds})``: the stored spec (absolute paths) and thresholds."""
    return {
        "spec": spec.model_dump(mode="json"),
        "thresholds": None if thresholds is None else thresholds.model_dump(mode="json"),
    }


# --------------------------------------------------------------------------------------------
# The measured inputs (shared by the evaluation and the re-check)
# --------------------------------------------------------------------------------------------


def _sampling(pair: LoadedPair) -> DatumSampling:
    missing = [le.side.role for le in (pair.a, pair.b) if le.sampling is None]
    if missing:
        raise ContractError(
            f"epoch {', '.join(missing)}: the manifest records no initialization.n_points, so the "
            "datum check's sampling lower bound (§4.3 DatumCheck.sampling, §5.2) cannot be stated"
        )
    assert pair.a.sampling is not None and pair.b.sampling is not None
    return DatumSampling(a=pair.a.sampling, b=pair.b.sampling)


def _measured_inputs(pair: LoadedPair, thresholds: ChangeThresholds | None) -> JudgeInputs:
    """The ``judge_change`` inputs from a loaded pair: §5.5/§5.6 measurements and the §5.2 check.

    Each epoch's series is the one its section record carries (re-checked against its dataset at
    step 3), each init cloud the ``init_points.ply`` inside its re-derived dataset hash, and the
    support axis the dataset's own TLS_GLOBAL axis — the same bytes in both epochs, as step 6
    established.
    """
    spec = pair.spec
    m = measure_pair(pair.a.series, pair.b.series, spec)
    datum = measure_datum_check(
        read_init_points(pair.a.init_points_path),
        read_init_points(pair.b.init_points_path),
        T_tls_from_local_a=pair.a.T_tls_from_local,
        T_tls_from_local_b=pair.b.T_tls_from_local,
        axis=pair.a.centerline,
        support_ranges_m=spec.datum_support_ranges_m,
        declaration=spec.datum_declaration,
        sampling=_sampling(pair),
        thresholds=thresholds,
    )
    return JudgeInputs(
        side_a=pair.a.side,
        side_b=pair.b.side,
        judgement_a=pair.a.judgement,
        judgement_b=pair.b.judgement,
        spec=spec,
        grid_a=pair.a.grid,
        grid_b=pair.b.grid,
        stations=m.stations,
        change_ranges=m.change_ranges,
        stability=m.stability,
        datum_check=datum,
    )


def _with_gate(datum: DatumCheck, product: ProductJudgement) -> DatumCheck:
    """The datum check with the product path's frame verdict in ``gate`` (§4.3)."""
    data = datum.model_dump(mode="json")
    data["gate"] = product.frame_gate.model_dump(mode="json")
    return DatumCheck.model_validate(data)


# --------------------------------------------------------------------------------------------
# §6 steps 2-21
# --------------------------------------------------------------------------------------------


def evaluate_change_pair(spec_path: str | Path, *, diagnostic: bool) -> ChangePairRecord:
    """Evaluate the pair *spec_path* declares (§6 steps 2-21) and return its record.

    A failed U check raises ``ContractError`` with no record, ``diagnostic`` or not (§6). Once
    every U check passed, ``enforce_outcome`` decides: without ``diagnostic`` the first refused
    E/P/N check in §6 order raises ``ContractError``/``ProtocolViolation``/
    ``NotYetImplementedError``; with it the ``geometry_diagnostic`` record comes back — unless no
    declared change range has a single differenced segment, which is a ``ContractError`` and no
    record even then (§5.5). Every record of the product path is ``geometry_diagnostic``: the
    significance gate is never frozen in Phase 7 (AD-1). Nothing is written.
    """
    loaded = load_spec_file(spec_path)  # step 2
    pair = load_pair(loaded.spec, None)  # steps 3-6; the spec's paths are already absolute
    # step 7 for the claim and reference series, before measure_pair's step-8 empty-range rule
    require_common_grid(
        pair.a.series, pair.b.series, pair.a.reference_series, pair.b.reference_series
    )
    inputs = _measured_inputs(pair, loaded.thresholds)  # step 7's grid rule holds here (U)
    diagnostics = measure_diagnostics(  # reference series on the pair's grid (§5.5 (a), U)
        pair.a.series,
        pair.b.series,
        inputs.change_ranges,
        pair.a.reference_series,
        pair.b.reference_series,
    )
    product = inputs.judge_product(loaded.thresholds)  # steps 7-21; the one verdict path
    enforce_outcome(product.judgement, diagnostic=diagnostic)

    judgement = product.judgement
    side_a, side_b = inputs.side_a, inputs.side_b
    thresholds = loaded.thresholds
    provenance = stamp(
        config=provenance_config(loaded.spec, thresholds),
        parents=derive_parents(side_a, side_b),
    )
    return ChangePairRecord(
        schema_version=ChangePairRecord.SCHEMA_VERSION,
        change_id=make_id("change"),
        spec=loaded.spec,
        spec_sha256=loaded.spec_sha256,
        thresholds=thresholds,
        thresholds_sha256=loaded.thresholds_sha256,
        epoch_a=side_a,
        epoch_b=side_b,
        order_basis=derive_order_basis(judgement),
        sign_convention=SIGN_CONVENTION,
        axis=derive_axis(side_a, side_b),
        grid=derive_grid(inputs.grid_a, inputs.stations, provenance.git_commit),
        stations=list(inputs.stations),
        change_ranges=list(inputs.change_ranges),
        stability=inputs.stability,
        datum_check=_with_gate(inputs.datum_check, product),
        significance=product.significance,
        diagnostics=diagnostics,
        judgement=judgement,
        claim=derive_claim(judgement),
        execution=derive_execution(side_a, side_b),
        maturity=derive_maturity(thresholds.thresholds_id if thresholds else None),
        notes=derive_notes(judgement, (*pair.a.notes, *pair.b.notes), loaded.spec),
        provenance=provenance,
    )


# --------------------------------------------------------------------------------------------
# Re-opening a record (§4.3, the artifact half of check_change_record)
# --------------------------------------------------------------------------------------------


@dataclass(frozen=True, eq=False)
class Reopened:
    """A record's pair loaded again from its stored spec, and the inputs recomputed from it."""

    pair: LoadedPair
    inputs: JudgeInputs


def _json(v: Any) -> Any:
    if isinstance(v, BaseModel):
        return v.model_dump(mode="json")
    if isinstance(v, (list, tuple)):
        return [_json(x) for x in v]
    return v


_MISSING = object()


def _first_difference(a: Any, b: Any, path: str = "") -> str:
    """The dotted path of the first place two JSON values differ (for the refusal message)."""
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b), key=str):
            if a.get(k, _MISSING) != b.get(k, _MISSING):
                return _first_difference(a.get(k, _MISSING), b.get(k, _MISSING), f"{path}.{k}")
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b, strict=True)):
            if x != y:
                return _first_difference(x, y, f"{path}.{i}")
    return path.lstrip(".") or "(value)"


def _require_same(record: ChangePairRecord, what: str, again: Any, stored: Any) -> None:
    ja, js = _json(again), _json(stored)
    if ja != js:
        where = _first_difference(js, ja)
        raise ContractError(
            f"change record {record.change_id}: stored {what} is not what the re-opened artifacts "
            f"give (first difference at {what}.{where}); a record whose evidence or measurements "
            "differ from their artifacts is refused (§4.3)"
        )


def _side_without_report_digest(side: EpochSide) -> dict[str, Any]:
    """An EpochSide as compared on re-opening: everything but the e2e report's digest.

    The digest is recorded, never a binding key: finalise rewrites the same report (§4.4), so
    only its presence is compared, and the report itself is bound again by content on loading.
    """
    data = side.model_dump(mode="json")
    digest = data["execution"].pop("e2e_report_sha256")
    data["execution"]["e2e_report_read"] = digest is not None
    return data


def _grid_without_commit(grid: PairGrid) -> dict[str, Any]:
    """The grid as compared on re-opening. ``validity_rule.code_commit`` is the commit that wrote
    the record — recorded, and not something a later re-check can derive."""
    data = grid.model_dump(mode="json")
    data["validity_rule"].pop("code_commit")
    return data


def _datum_without_gate(datum: DatumCheck) -> dict[str, Any]:
    """The datum check's measurement, without its verdict (re-derived with the judgement)."""
    data = datum.model_dump(mode="json")
    data.pop("gate")
    return data


def reopen_record(record: ChangePairRecord) -> Reopened:
    """Re-open every artifact *record* rests on and recompute its measurements (§4.3).

    The pair is loaded again from ``record.spec`` — absolute paths, stored resolved (§4.1) — with
    the same loader (§6 steps 3-6): both datasets re-hashed and their manifests re-read, each
    ``build_config.json``'s ``config_hash`` re-derived, both section records re-read and checked
    against their datasets with the surface re-cut for the claim evidence, and, for an epoch that
    reaches its run, ``run.json`` re-read through ``check_run`` and the e2e report bound again by
    content at its recorded path. The spec and thresholds *files* are not read; the thresholds are
    the record's. Then stations, change ranges (ΔV, V_A, V_B, coverage, intervals), stability and
    the DatumCheck statistics are computed again from the re-read section records and the re-hashed
    ``init_points.ply``.

    Refused (``ContractError``) when an artifact cannot be re-opened, when a re-opened artifact
    fails its binding (a dataset rebuilt or edited after the record is a stale hash), or when a
    stored side, grid or measurement is not exactly (JSON form) what comes back. Not recomputed:
    ``diagnostics`` (not claim or gate evidence, §4.3), the e2e report digest (presence only,
    §4.4) and ``grid.validity_rule.code_commit`` (the writing commit).
    """
    rid = record.change_id
    try:
        pair = load_pair(record.spec, None)
        inputs = _measured_inputs(pair, record.thresholds)
    except ContractError as e:
        raise ContractError(
            f"change record {rid}: the artifacts it rests on do not re-open as recorded: {e}"
        ) from e
    except (OSError, ValueError, yaml.YAMLError) as e:
        raise ContractError(
            f"change record {rid}: an artifact it rests on cannot be re-opened: {e}"
        ) from e
    for role, stored, again in (
        ("epoch_a", record.epoch_a, inputs.side_a),
        ("epoch_b", record.epoch_b, inputs.side_b),
    ):
        _require_same(
            record, role, _side_without_report_digest(again), _side_without_report_digest(stored)
        )
    grid = derive_grid(inputs.grid_a, inputs.stations, record.grid.validity_rule.code_commit)
    _require_same(record, "grid", _grid_without_commit(grid), _grid_without_commit(record.grid))
    _require_same(record, "stations", list(inputs.stations), record.stations)
    _require_same(record, "change_ranges", list(inputs.change_ranges), record.change_ranges)
    _require_same(record, "stability", inputs.stability, record.stability)
    _require_same(
        record,
        "datum_check",
        _datum_without_gate(inputs.datum_check),
        _datum_without_gate(record.datum_check),
    )
    return Reopened(pair=pair, inputs=inputs)


def check_derived_lines(
    record: ChangePairRecord, reopened: Reopened, product: ProductJudgement
) -> None:
    """The record lines derived from the re-opened pair and the re-derived judgement: ``notes``
    and the provenance's config digest and parents. Its commit, tool versions and time are the
    writing run's own and are not re-derivable."""
    rid = record.change_id
    notes = derive_notes(
        product.judgement, (*reopened.pair.a.notes, *reopened.pair.b.notes), record.spec
    )
    if notes != record.notes:
        raise ContractError(
            f"change record {rid}: stored notes are not the notes its re-opened artifacts and "
            f"re-derived judgement give ({notes!r} vs {record.notes!r})"
        )
    want = config_hash(provenance_config(record.spec, record.thresholds))
    if record.provenance.config_hash != want:
        raise ContractError(
            f"change record {rid}: provenance.config_hash is not the digest of its stored spec "
            "and thresholds"
        )
    parents = derive_parents(record.epoch_a, record.epoch_b)
    if list(record.provenance.parent_ids) != parents:
        raise ContractError(
            f"change record {rid}: provenance.parent_ids {record.provenance.parent_ids!r} are "
            f"not its epochs' dataset, run, surface and section ids {parents!r}"
        )
