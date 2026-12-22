"""Phase 10 M1a record models (docs/PHASE10_CONTRACT.md §6.0, §6.2–§6.4, §6.8, §6.9, AD-14, AD-28).

P10-T122 and P10-T123 at the model level (finite numbers only, every null with a reason, no NaN
token, no maturity field) and the consumer half of P10-T118 (a directory without its record is
"미완료" and refused; so is an altered or foreign set). Every record is published through
``publish_set`` and read back through its loader, as the commands will do.
"""

from __future__ import annotations

import json
import re
import types
import typing
from pathlib import Path

import pytest
from minegs.core.errors import ContractError
from minegs.site import records as rec
from minegs.site.records import (
    RECORD_MODELS,
    DatumRecord,
    ReferenceCloudRecord,
    TagDetectionRecord,
    TagSetRecord,
    TagSheetRecord,
    load_set,
)
from pydantic import BaseModel, ValidationError

import phase10_scene as scene


@pytest.fixture
def published(tmp_path):
    return scene.all_records(tmp_path / "out")


def _cls_of(key):
    return {"e57_tagset": TagSetRecord, "datum_e57": DatumRecord}.get(key, key)


def _nulls_without_reason(data, verbatim, path="$"):
    out = []
    if isinstance(data, dict):
        reasons = data.get("null_reasons", {})
        for k, v in data.items():
            if k in verbatim:
                continue
            if v is None and k not in reasons:
                out.append(f"{path}.{k}")
            out += _nulls_without_reason(v, verbatim, f"{path}.{k}")
    elif isinstance(data, list):
        for i, v in enumerate(data):
            if v is None:
                out.append(f"{path}[{i}]")
            out += _nulls_without_reason(v, verbatim, f"{path}[{i}]")
    return out


def _nulls(data):
    if isinstance(data, dict):
        return sum((v is None) + _nulls(v) for v in data.values())
    if isinstance(data, list):
        return sum(_nulls(v) for v in data)
    return 0


#: Maturity or verdict wording that AD-28 keeps out of every record (P10-T123).
MATURITY_KEY = re.compile(
    r"(^|_)(g[0-9]|gate|maturity|validat\w*|verified|real_data|human)(_|$)", re.I
)


def _keys(data):
    if isinstance(data, dict):
        for k, v in data.items():
            yield k
            yield from _keys(v)
    elif isinstance(data, list):
        for v in data:
            yield from _keys(v)


def test_records_have_no_nan_tokens_and_no_maturity_fields(published):
    """P10-T122/T123 (models): the JSON of every M1a record has no NaN/Infinity token, every null
    (outside verbatim blocks) has its reason in ``null_reasons``, the contract block is exactly
    ``{document, thresholds_id}``, no maturity or G1/G2 field, and never "G2" with "PASS"."""
    assert {_cls_of(k) for k in published} == set(RECORD_MODELS)
    total_nulls = 0
    for key, pub in published.items():
        cls = _cls_of(key)
        raw = (pub.directory / cls.RECORD_FILE).read_bytes()
        text = raw.decode("utf-8")
        assert "NaN" not in text and "Infinity" not in text
        data = json.loads(text, parse_constant=lambda t: pytest.fail(f"NaN-like token {t}"))
        assert _nulls_without_reason(data, cls.VERBATIM_KEYS) == [], key
        total_nulls += _nulls(data)
        assert data["contract"] == {
            "document": "docs/PHASE10_CONTRACT.md",
            "thresholds_id": "phase10-m0",
        }
        assert [k for k in _keys(data) if MATURITY_KEY.search(k)] == [], key
        assert not ("G2" in text and "PASS" in text)
        assert data["schema_version"] == "1.0" and data["publish_method"] == "link"
        assert data[cls.ID_FIELD] == pub.directory.name.split("_", 1)[1]
        assert ("cv2" in data["provenance"]) == (cls in (TagDetectionRecord, TagSheetRecord))
        loaded = load_set(pub.directory, cls)
        assert loaded.record_sha256 == pub.record_sha256
        assert rec.record_bytes(loaded.record) == raw  # what is read is what was written
    assert total_nulls >= 8  # the check above is not vacuous: the fixtures hold nulls


def _bare_floats(ann, metadata, where, seen, out):
    """Every ``float`` reachable from *ann* that is not strict and finite-only."""
    origin = typing.get_origin(ann)
    if ann is float:
        names = {
            (type(m).__name__, getattr(m, "allow_inf_nan", getattr(m, "strict", None)))
            for m in metadata
        }
        if not {("AllowInfNan", False), ("Strict", True)} <= names:
            out.append(where)
        return
    if origin is typing.Annotated:
        base, *extra = typing.get_args(ann)
        meta = []
        for m in extra:
            meta.extend(getattr(m, "metadata", None) or [m])
        _bare_floats(base, meta, where, seen, out)
        return
    if isinstance(ann, type) and issubclass(ann, BaseModel):
        if ann in seen:
            return
        seen.add(ann)
        for name, f in ann.model_fields.items():
            _bare_floats(f.annotation, f.metadata, f"{ann.__name__}.{name}", seen, out)
        return
    if (
        origin in (typing.Union, types.UnionType, list, tuple, dict, set, frozenset)
        or origin is typing.Literal
    ):
        for a in typing.get_args(ann):
            if a is not Ellipsis and not isinstance(a, (str, int, bool)) and a is not type(None):
                _bare_floats(a, [], where, seen, out)


def test_every_float_of_every_record_is_strict_and_finite():
    """§6.0 / critic: a plain ``float`` field fed NaN would be written as ``null`` by pydantic's
    JSON dump and lose its reason; every float of every model (xyz triples, matrices and
    percentiles included) is the strict finite type, so NaN fails loudly."""
    out: list[str] = []
    seen: set[type] = set()
    for cls in RECORD_MODELS:
        _bare_floats(cls, [], cls.__name__, seen, out)
    assert out == []
    assert len(seen) > 30  # every block was walked

    class Mutant(rec.Block):  # the mutation the walk must catch
        x: float

    probe: list[str] = []
    _bare_floats(Mutant, [], "Mutant", set(), probe)
    assert probe == ["Mutant.x"]


def test_nan_inf_and_booleans_fail_loudly(published):
    pub = published[TagSetRecord]
    data = json.loads((pub.directory / "tags.json").read_bytes())
    for path, value in (
        (("tags", 0, "rms_mrad"), float("nan")),
        (("tags", 0, "ctr", 1), float("inf")),
        (("preconditions", "360", "spread", "max"), True),
        (("tags", 0, "rms_mrad"), "0.8"),
    ):
        bad = json.loads(json.dumps(data))
        node = bad
        for p in path[:-1]:
            node = node[p]
        node[path[-1]] = value
        with pytest.raises(ValidationError):
            TagSetRecord.model_validate(bad)
    with pytest.raises(ValidationError):
        rec.Block.model_validate({"null_reasons": {"x": "Bad Code"}})
    # a NaN inside a verbatim JSON block or OpenCV's parameter dump is refused too
    det = json.loads((published[TagDetectionRecord].directory / "tag_detections.json").read_bytes())
    det["detector"]["params_dump"]["minCornerDistanceRate"] = float("nan")
    with pytest.raises(ValidationError, match="not finite"):
        TagDetectionRecord.model_validate(det)
    # and a NaN token in a record file is refused by its loader
    d = published[TagSetRecord].directory
    text = (
        (d / "tags.json")
        .read_text(encoding="utf-8")
        .replace('"rms_mrad": 0.8', '"rms_mrad": NaN', 1)
    )
    (d / "tags.json").write_text(text, encoding="utf-8")
    with pytest.raises(ContractError, match="NaN"):
        rec.load_tagset(d)


def test_a_null_needs_its_reason_and_a_reason_its_null():
    body = scene.rejected_tag("T5")
    rec.TriangulatedTag(**body)
    no_reason = {
        **body,
        "null_reasons": {k: v for k, v in body["null_reasons"].items() if k != "rms_mrad"},
    }
    with pytest.raises(
        ValidationError, match=r"null without a reason code in null_reasons: \['rms_mrad'\]"
    ):
        rec.TriangulatedTag(**no_reason)
    stale = scene.accepted_tag("T0", 2.0)
    stale["null_reasons"] = {"rms_mrad": "too_few_centres"}
    with pytest.raises(ValidationError, match="names fields that are not null"):
        rec.TriangulatedTag(**stale)
    # assignment is validated too (a producer cannot blank a value afterwards)
    tag = rec.TriangulatedTag(**scene.accepted_tag("T0", 2.0))
    with pytest.raises(ValidationError):
        tag.rms_mrad = None


def test_loaders_refuse_incomplete_altered_and_foreign_sets(published, tmp_path):
    """P10-T118 (consumer half) and AD-14: 미완료 (no record), a changed or missing member, a file
    the record does not name, a record under another directory name, and records the models
    refuse (unknown key, other schema_version, other thresholds, a site_yaml_sha256 binding)."""
    empty = tmp_path / "out" / "tags_00000000000000ab"
    empty.mkdir()
    for loader in (
        rec.load_tagset,
        rec.load_detections,
        rec.load_datum,
        rec.load_reference_cloud,
        rec.load_tag_sheet,
    ):
        target = empty.with_name(f"{loader.__name__.removeprefix('load_')}_x")
        with pytest.raises(ContractError, match=r"incomplete \(미완료\)"):
            loader(empty)
        with pytest.raises(ContractError, match="not a directory"):
            loader(target)

    d = published[TagSetRecord].directory
    (d / "targets_SFM_INTERNAL.csv").chmod(0o644)
    original = (d / "targets_SFM_INTERNAL.csv").read_bytes()
    (d / "targets_SFM_INTERNAL.csv").write_bytes(original.replace(b"2.0", b"2.5", 1))
    with pytest.raises(ContractError, match="sha256 mismatch"):
        rec.load_tagset(d)
    (d / "targets_SFM_INTERNAL.csv").write_bytes(original)
    rec.load_tagset(d)
    (d / "notes.txt").write_text("x", encoding="utf-8")
    with pytest.raises(ContractError, match=r"files its record does not name: \['notes.txt'\]"):
        rec.load_tagset(d)
    (d / "notes.txt").unlink()
    (d / "corners_SFM_INTERNAL.csv").unlink()
    with pytest.raises(ContractError, match=r"member corners_SFM_INTERNAL\.csv is missing"):
        rec.load_tagset(d)

    sheet = published[TagSheetRecord].directory
    moved = sheet.with_name("sheet_ffffffffffffffff")
    sheet.rename(moved)
    with pytest.raises(ContractError, match="is not the one its directory"):
        rec.load_tag_sheet(moved)
    moved.rename(sheet)

    datum = published[DatumRecord].directory
    raw = json.loads((datum / "datum.json").read_bytes())
    for change, part in (
        ({"site_yaml_sha256": "0" * 64}, "Extra inputs are not permitted"),
        ({"schema_version": "1.1"}, "schema_version"),
        ({"thresholds": {**raw["thresholds"], "max_loo_m": 0.2}}, "not the M0 value"),
        ({"split_sha256": "0" * 64}, "split_sha256"),
    ):
        p = tmp_path / "bad" / datum.name
        p.mkdir(parents=True, exist_ok=True)
        for m in raw["members"]:
            (p / m["name"]).write_bytes((datum / m["name"]).read_bytes())
        (p / "datum.json").write_text(json.dumps({**raw, **change}), encoding="utf-8")
        with pytest.raises(ContractError, match=re.escape(part)):
            rec.load_datum(p)


def _body_with(body, path, value):
    b = json.loads(json.dumps(body))
    node = b
    for p in path[:-1]:
        node = node[p]
    node[path[-1]] = value
    return b


def _common(cls, members, **extra):
    return {
        cls.ID_FIELD: "0123456789abcdef",
        "created_at": scene.CREATED_AT,
        "inputs": [],
        "members": [{"name": n, "sha256": scene.bsha(d)} for n, d in members],
        "publish_method": "link",
        "provenance": rec.current_provenance("4.11.0"),
        **extra,
    }


def _small(body, side):
    """*body* with its second detection rejected as below_min_side at *side* px."""
    b = _body_with(body, ("detections", 1, "reason"), "below_min_side")
    b["detections"][1]["side_px_min"] = side
    b["reason_counts"].update(other_family=0, below_min_side=1)
    b["mirrored_check"]["n_normal"] = 2
    return b


def test_detection_record_checks_the_contract_rules():
    """§6.2 consumer checks: AD-6 (+0.5 once), TH5/TH6 constants, counts, the mirrored rule."""
    body = scene.detection_body()
    TagDetectionRecord(**body, **_common(TagDetectionRecord, []))
    cases = {
        "corners_uv not cv + 0.5 (AD-6)": _body_with(
            body, ("detections", 0, "corners_uv", 0), (10.0, 10.0)
        ),
        "maxCorrectionBits default 0": _body_with(body, ("detector", "max_correction_bits"), 0),
        "perimeter rate 0.03": _body_with(
            body, ("detector", "perimeter_rate_by_size", "1200x1200"), 0.03
        ),
        "inverted": _body_with(body, ("detector", "detect_inverted"), True),
        "count": _body_with(body, ("images", 0, "n_accepted"), 2),
        "reason count": _body_with(body, ("reason_counts", "other_family"), 0),
        "accepted with reason": _body_with(body, ("detections", 0, "reason"), "mirrored"),
        "accepted out of dictionary": _body_with(body, ("detections", 0, "tag_id"), "T600"),
        "family": _body_with(body, ("detector", "family"), "tagStandard41h12"),
        "accepted under 20 px (TH5)": _body_with(body, ("detections", 0, "side_px_min"), 19.5),
        "below_min_side at 50 px": _small(body, 50.25),
    }
    TagDetectionRecord(**_small(body, 15.0), **_common(TagDetectionRecord, []))  # the valid twin
    for name, b in cases.items():
        with pytest.raises(ValidationError):
            TagDetectionRecord(**b, **_common(TagDetectionRecord, []))
        assert name
    mirrored = _body_with(body, ("detections", 1, "reason"), "mirrored")
    mirrored["reason_counts"].update(other_family=0, mirrored=1)
    mirrored["mirrored_check"] = {"n_mirrored": 1, "n_normal": 1, "by_id": {"T5": 1}}
    with pytest.raises(ValidationError, match="mirrored_input"):
        TagDetectionRecord(**mirrored, **_common(TagDetectionRecord, []))
    with pytest.raises(ValidationError, match="record only"):
        TagDetectionRecord(**body, **_common(TagDetectionRecord, [("a.csv", b"x")]))


def test_tagset_record_binds_frame_outputs_and_gates():
    """§6.4: frame from pose_source only; outputs are the accepted tags' two CSVs; an accepted tag
    passes every gate and its ctr is the corner mean (AD-4); a rejected one names each failure;
    a passing 360 judgement is within TH7–TH10. The TLS_GLOBAL variant is a model (M1b makes it)."""
    tags = [scene.accepted_tag("T0", 2.0), scene.rejected_tag("T5")]
    members = scene.tag_csvs("SFM_INTERNAL", tags)
    body = scene.tagset_body(members, tags)
    TagSetRecord(**body, **_common(TagSetRecord, members))
    e57_tags = [scene.accepted_tag("T0", 2.0, elevation=False)]
    e57_members = scene.tag_csvs("TLS_GLOBAL", e57_tags)
    TagSetRecord(
        **scene.e57_tagset_body(e57_members, e57_tags), **_common(TagSetRecord, e57_members)
    )
    cases = {
        "rms over 4.0 accepted": _body_with(body, ("tags", 0, "rms_mrad"), 4.5),
        "angle below 20 accepted": _body_with(body, ("tags", 0, "max_angle_deg"), 15.0),
        "two centres accepted": _body_with(body, ("tags", 0, "n_centres"), 2),
        "ctr not the corner mean": _body_with(body, ("tags", 0, "ctr", 0), 2.05),
        "rejected for a gate it passes": _body_with(
            body, ("tags", 1, "reasons"), ["reprojection_rms_exceeded"]
        ),
        "rejected without reason": _body_with(body, ("tags", 1, "n_centres"), 3) | {},
        "K drift passing": _body_with(body, ("preconditions", "360", "k_check", 0, "fy"), 0.4),
        "TH8 passing": _body_with(
            body, ("preconditions", "360", "completeness", "p0y01"), (26, 30)
        ),
        "TH9 passing": _body_with(body, ("preconditions", "360", "spread", "max"), 0.06),
        "TH10 passing": _body_with(
            body, ("preconditions", "360", "rot_disagreement_deg", "max"), 0.55
        ),
        "e57 block on an SfM set": _body_with(
            body,
            ("preconditions",),
            {
                **body["preconditions"],
                "e57": {"max_source_abs_m": 1.0, "verdict": "pass"},
                "null_reasons": {},
            },
        ),
    }
    cases["rejected without reason"]["tags"][1].update(reasons=[], n_centres=3)
    for name, b in cases.items():
        with pytest.raises(ValidationError):
            TagSetRecord(**b, **_common(TagSetRecord, members))
        assert name
    with pytest.raises(ValidationError, match="outputs"):
        TagSetRecord(**body, **_common(TagSetRecord, members[:1]))
    # an SfM pose source with a TLS_GLOBAL frame, everything else consistent with that frame
    tls_members = scene.tag_csvs("TLS_GLOBAL", tags)
    as_tls = scene.tagset_body(tls_members, tags)
    as_tls["frame"] = "TLS_GLOBAL"
    for o in as_tls["outputs"]:
        o["frame"] = "TLS_GLOBAL"
    with pytest.raises(ValidationError, match="frame comes from pose_source only"):
        TagSetRecord(**as_tls, **_common(TagSetRecord, tls_members))
    only_rejected = [scene.rejected_tag("T5")]
    TagSetRecord(
        **scene.tagset_body([], only_rejected), **_common(TagSetRecord, [])
    )  # D9: exit 0, no CSV


def test_datum_record_binds_split_tag_spec_and_passes_only():
    """§6.9: split_sha256 and tag_spec_sha256 are the AD-13 digests of what the record holds; the
    basis decides which blocks exist; a record exists only when every gate passed; no
    site_yaml_sha256."""
    members = scene.datum_members()
    body = scene.datum_body(members)
    DatumRecord(**body, **_common(DatumRecord, members))
    DatumRecord(**scene.datum_body(members, "e57"), **_common(DatumRecord, members))
    assert "site_yaml_sha256" not in DatumRecord.model_fields
    cases = {
        "split changed": _body_with(body, ("split", "check"), ["T1", "T3", "T5"]),
        "split_sha256 of another split": _body_with(body, ("split_sha256",), scene.sha("other")),
        "tag_spec_sha256 of another spec": _body_with(
            body, ("tag_spec_sha256",), scene.sha("other")
        ),
        "split naming a tag twice": _body_with(
            body, ("split", "check"), ["T1", "T3", "T5", "T7", "T7"]
        ),
        "split id out of dictionary": _body_with(body, ("split", "photo"), ["T600"]),
        "tag spec changed": _body_with(body, ("tag_spec", "side_m", "T0"), 0.15),
        "loo at 0.10": _body_with(body, ("fit", "loo_residual_m", "T0"), 0.10),
        "scale": _body_with(body, ("fit", "sim3_diag", "scale"), 1.02),
        "reflection better": _body_with(body, ("fit", "reflection_test", "rms_reflect"), 0.001),
        "collinear layout": _body_with(body, ("layout", "s2_s1"), 0.02),
        "coplanar layout": _body_with(body, ("layout", "sigma_m"), (22.6, 2.4, 0.09)),
        "diagonal 16 mm": _body_with(
            body, ("survey", "per_tag", "T1", "diag_length_err_m", "c0c2"), 0.016
        ),
        "E57 side 25 mm": _body_with(body, ("e57_tags", "side_err_mm", "T1"), 25.0),
        "grid without k": _body_with(body, ("survey", "coordinate_kind"), "projected_grid"),
        "pnp corners invented": _body_with(
            body, ("pnp_points", "per_tag", "T1", "corners"), ["c0", "c1"]
        ),
        "a split tag without pnp points": _body_with(
            body,
            ("pnp_points", "per_tag"),
            {t: v for t, v in body["pnp_points"]["per_tag"].items() if t != "T1"},
        ),
    }
    for name, b in cases.items():
        with pytest.raises(ValidationError):
            DatumRecord(**b, **_common(DatumRecord, members))
        assert name
    e57 = scene.datum_body(members, "e57")
    for name, b in {
        "ranges unordered": _body_with(e57, ("target_ranges_m",), "17.5:18.5,1.5:2.5"),
        "ranges junk": _body_with(e57, ("target_ranges_m",), "1.5-2.5"),
        "survey on basis e57": _body_with(e57, ("survey",), body["survey"])
        | {"null_reasons": {"fit": "basis_e57"}},
    }.items():
        with pytest.raises(ValidationError):
            DatumRecord(**b, **_common(DatumRecord, members))
        assert name


def test_reference_cloud_record_checks_its_members():
    members = scene.reference_members()
    body = scene.reference_body(members)
    ReferenceCloudRecord(**body, **_common(ReferenceCloudRecord, members))
    for b in (
        _body_with(body, ("n_points",), 1999),
        _body_with(body, ("reg_subsample", "n_points"), 1000),
        _body_with(body, ("T_tls_from_source", 0, 0), -1.0),
        _body_with(body, ("full", "sha256"), scene.sha("other")),
    ):
        with pytest.raises(ValidationError):
            ReferenceCloudRecord(**b, **_common(ReferenceCloudRecord, members))


def test_a_record_is_never_saved_over_a_path(tmp_path):
    members = scene.sheet_pages()
    r = TagSheetRecord(**scene.sheet_body(members), **_common(TagSheetRecord, members))
    with pytest.raises(TypeError, match="published once"):
        r.save(tmp_path / "tag_sheet.json")
    assert not Path(tmp_path / "tag_sheet.json").exists()


#: A 0C ``dataset_id`` is free text (``minegs/dataset/build_config.py``), so its user may write an
#: ordering word into it; such words are the input's, outside the AD-25 guard (§6.0, §8.1).
USER_IDS = ("best_tunnel_ep1", "최고점_갱도")


def _user_id_bodies(user_id):
    """Every M1a record model whose body copies the 0C dataset id (or the detection source id)."""
    det = scene.detection_body()
    det["source"]["id"] = user_id
    e57_tags = [scene.accepted_tag("T0", 2.0, elevation=False)]
    e57_members = scene.tag_csvs("TLS_GLOBAL", e57_tags)
    e57 = scene.e57_tagset_body(e57_members, e57_tags)
    e57["pose_source"]["dataset_id"] = user_id
    ref_members = scene.reference_members()
    ref = scene.reference_body(ref_members)
    ref["dataset_id"] = user_id
    datum_members = scene.datum_members()
    datum = scene.datum_body(datum_members)
    datum["tls_global_definition"]["dataset_id"] = user_id
    return [
        (TagDetectionRecord, det, ()),
        (TagSetRecord, e57, e57_members),
        (ReferenceCloudRecord, ref, ref_members),
        (DatumRecord, datum, datum_members),
    ]


@pytest.mark.parametrize("user_id", USER_IDS)
def test_a_users_dataset_id_with_an_ordering_word_is_published_verbatim(tmp_path, user_id):
    """Every model treats the 0C dataset id as the user's word: it publishes and reads back
    with the id unchanged, and the guard still bites on a minegs-authored string (a role name)."""
    from minegs.viz.wording import ranking_violations

    assert ranking_violations([user_id]) == [user_id]
    for n, (cls, body, members) in enumerate(_user_id_bodies(user_id)):
        out = tmp_path / f"out{n}"
        published = scene.publish_record(out, cls, body, members)
        loaded = load_set(published.directory, cls)
        assert user_id in loaded.record.model_dump_json(), cls.__name__
        minegs_word = rec.InputRef(
            role="best_source", path_as_given="frameset", sha256=scene.sha("frameset.json")
        )
        with pytest.raises(AssertionError, match="minegs-authored text hits the AD-25 pattern"):
            scene.publish_record(tmp_path / f"bite{n}", cls, body, members, inputs=[minegs_word])
        assert not any((tmp_path / f"bite{n}").glob(f"{cls.PREFIX}_*/{cls.RECORD_FILE}"))
