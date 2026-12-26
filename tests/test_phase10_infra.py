"""Phase 10 M1a core infrastructure (docs/PHASE10_CONTRACT.md AD-13, AD-14, AD-25, AD-26, AD-27).

write-once publication (P10-T117 library part, P10-T118, P10-T119), the AD-13 canonical JSON and
ids, the AD-25 ordering-word pattern (P10-T120 pattern part), the cv2 gate (P10-T9 unit part),
the Phase 8/9 tree predicates (AD-26, P10-T27 unit part) and the site.yaml path rules (AD-27,
P10-T33 unit part). Nothing here needs cv2.
"""

from __future__ import annotations

import ast
import errno
import hashlib
import json
import os
import re
import subprocess
import sys
import types
from pathlib import Path

import pytest
import typer
from minegs.core.errors import ContractError, MissingDependencyError
from minegs.core.publish import (
    Rehash,
    publish_once,
    publish_set,
    refuse_existing,
    set_directory,
)
from minegs.site import ids
from minegs.site.guard import minegs_strings, require_clean
from minegs.site.paths import (
    VISUAL_TREE_FILES,
    phase9_workdir_marker,
    refuse_phase9_workdir,
    refuse_visual_tree,
    resolve_site_path,
)
from minegs.site.records import (
    TagSheetRecord,
    current_provenance,
    load_tag_sheet,
    record_bytes,
)
from minegs.tags.cv2gate import require_cv2
from minegs.viz.wording import RANKING, ranking_violations
from typer.testing import CliRunner

import phase10_scene as scene

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "minegs"
SET_ID = "0123456789abcdef"


def _state(directory: Path) -> dict[str, tuple[bytes, int]]:
    return {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in sorted(directory.iterdir())}


# ---------------------------------------------------------------- publish_once / publish_set


def test_publish_once_never_overwrites(tmp_path, monkeypatch):
    """AD-14: link publication; a second call is refused and changes nothing (P10-T117)."""
    target = tmp_path / "tags.json"
    assert publish_once(target, b"first\n") == "link"
    before = (target.read_bytes(), target.stat().st_mtime_ns)
    with pytest.raises(ContractError, match=r"already computed at .*tags\.json"):
        publish_once(target, b"second\n")
    assert (target.read_bytes(), target.stat().st_mtime_ns) == before
    assert sorted(p.name for p in tmp_path.iterdir()) == ["tags.json"]  # no temporary file left

    # A filesystem without hard links: exclusive create, still never over a name.
    def no_link(src, dst):
        raise OSError(errno.EPERM, "Operation not permitted")

    monkeypatch.setattr(os, "link", no_link)
    other = tmp_path / "other.json"
    assert publish_once(other, b"x\n") == "exclusive_create"
    with pytest.raises(ContractError, match="already computed at"):
        publish_once(other, b"y\n")
    assert other.read_bytes() == b"x\n"
    with pytest.raises(ContractError, match="by hard link"):
        publish_once(tmp_path / "third.json", b"z\n", method="link")
    assert sorted(p.name for p in tmp_path.iterdir()) == ["other.json", "tags.json"]


def _record(published, method):
    return json.dumps({"members": published, "publish_method": method}).encode("utf-8")


def test_publish_set_writes_members_first_and_the_record_last(tmp_path):
    out = tmp_path / "out" / "deeper"
    seen: list[tuple[str, list[str]]] = []
    directory = set_directory(out, "det", SET_ID)

    def after(name):
        seen.append((name, sorted(p.name for p in directory.iterdir())))

    def before_rehash():
        seen.append(("rehash", sorted(p.name for p in directory.iterdir())))

    members = [("targets_SFM_INTERNAL.csv", b"id,x,y,z,frame\n"), ("report.md", b"# r\n")]
    pub = publish_set(
        out,
        "det",
        SET_ID,
        members,
        "rec.json",
        _record,
        _after_member=after,
        _before_rehash=before_rehash,
    )
    assert seen == [
        ("targets_SFM_INTERNAL.csv", ["targets_SFM_INTERNAL.csv"]),
        ("report.md", ["report.md", "targets_SFM_INTERNAL.csv"]),
        ("rehash", ["report.md", "targets_SFM_INTERNAL.csv"]),
    ]
    assert pub.directory == directory == out / f"det_{SET_ID}"
    assert pub.publish_method == "link"
    rec = json.loads((directory / "rec.json").read_bytes())
    assert rec["members"] == [[n, hashlib.sha256(d).hexdigest()] for n, d in members]
    assert sorted(p.name for p in directory.iterdir()) == [
        "rec.json",
        "report.md",
        "targets_SFM_INTERNAL.csv",
    ]
    assert pub.record_sha256 == hashlib.sha256((directory / "rec.json").read_bytes()).hexdigest()


def test_publish_set_record_is_last_and_exception_leaves_nothing(tmp_path):
    """P10-T118 (a): an exception after the md member leaves no record, member or directory
    (the out-root the call made included); a set whose record came first would be left behind."""
    out = tmp_path / "made_by_the_call"

    def boom(name):
        raise RuntimeError(f"injected after {name}")

    with pytest.raises(RuntimeError, match=r"injected after report\.md"):
        publish_set(
            out,
            "det",
            SET_ID,
            [("report.md", b"# r\n"), ("b.csv", b"x\n")],
            "rec.json",
            _record,
            _after_member=boom,
        )
    assert not out.exists()
    # the out-root that existed before stays, empty
    out.mkdir()
    with pytest.raises(KeyboardInterrupt):
        publish_set(
            out,
            "det",
            SET_ID,
            [("report.md", b"# r\n")],
            "rec.json",
            _record,
            _before_rehash=lambda: (_ for _ in ()).throw(KeyboardInterrupt()),
        )
    assert out.is_dir() and list(out.iterdir()) == []


def test_publish_set_killed_child_leaves_an_incomplete_dir_that_is_named_not_deleted(tmp_path):
    """P10-T118 (b): a child killed with ``os._exit`` after a member leaves a recordless
    directory; the consumer reports it as 미완료, a rerun with the same id is refused naming it,
    and nothing deletes it."""
    out = tmp_path / "out"
    code = (
        "import os, sys\n"
        "from minegs.core.publish import publish_set\n"
        "publish_set(sys.argv[1], 'sheet', sys.argv[2], [('page_1.svg', b'<svg/>')], 'tag_sheet.json',\n"
        "            lambda m, k: b'{}', _after_member=lambda name: os._exit(17))\n"
    )
    res = subprocess.run(
        [sys.executable, "-c", code, str(out), SET_ID],
        cwd=ROOT,
        capture_output=True,
        timeout=120,
        check=False,
    )
    assert res.returncode == 17, res.stderr
    leftover = out / f"sheet_{SET_ID}"
    assert sorted(p.name for p in leftover.iterdir()) == ["page_1.svg"]
    state = _state(leftover)

    with pytest.raises(ContractError, match=r"incomplete \(미완료\)") as e:
        load_tag_sheet(leftover)
    assert "tag_sheet.json" in str(e.value)
    for refuse in (
        lambda: refuse_existing(out, "sheet", SET_ID, "tag_sheet.json"),
        lambda: publish_set(
            out, "sheet", SET_ID, [("page_1.svg", b"<svg/>")], "tag_sheet.json", _record
        ),
    ):
        with pytest.raises(ContractError) as e:
            refuse()
        msg = str(e.value)
        assert (
            f"already computed at {leftover}" in msg and "미완료" in msg and "never deletes" in msg
        )
    assert _state(leftover) == state


def test_publish_set_refuses_an_input_changed_before_publish(tmp_path):
    """P10-T119: an input changed between read and publish → exit 2 (ContractError), nothing
    published; without the re-hash the record would bind a digest the file no longer has."""
    src = tmp_path / "survey.csv"
    src.write_bytes(b"id,x,y,z\n")
    item = Rehash(src, hashlib.sha256(src.read_bytes()).hexdigest(), "survey CSV")
    out = tmp_path / "out"
    out.mkdir()
    with pytest.raises(ContractError, match=r"survey CSV .*survey\.csv changed after it was read"):
        publish_set(
            out,
            "datum",
            SET_ID,
            [("a.csv", b"x\n")],
            "datum.json",
            _record,
            [item],
            _before_rehash=lambda: src.write_bytes(b"id,x,y,z\nT1.c0,0,0,0\n"),
        )
    assert list(out.iterdir()) == []
    src.write_bytes(b"id,x,y,z\n")
    with pytest.raises(ContractError, match="can no longer be read"):
        publish_set(
            out,
            "datum",
            SET_ID,
            [("a.csv", b"x\n")],
            "datum.json",
            _record,
            [item],
            _before_rehash=src.unlink,
        )
    assert list(out.iterdir()) == []


def test_an_existing_output_directory_is_refused_before_anything_and_kept(tmp_path):
    """P10-T117 (library part): complete, empty (incomplete) and non-directory leftovers are each
    refused by the early check and by publish_set; their bytes and mtimes stay. A publisher that
    made the directory with ``exist_ok=True`` (or published with ``os.replace``) would write into
    the empty one and over the complete one."""
    out = tmp_path / "out"
    pub = scene.publish_record(
        out, TagSheetRecord, scene.sheet_body(scene.sheet_pages()), scene.sheet_pages()
    )
    complete = _state(pub.directory)
    set_id = pub.directory.name.removeprefix("sheet_")
    with pytest.raises(
        ContractError,
        match=rf"already computed at {re.escape(str(pub.directory))} \(its tag_sheet.json is there\)",
    ):
        refuse_existing(out, "sheet", set_id, "tag_sheet.json")
    with pytest.raises(ContractError, match="already computed at"):
        scene.publish_record(
            out, TagSheetRecord, scene.sheet_body(scene.sheet_pages()), scene.sheet_pages()
        )
    assert _state(pub.directory) == complete

    empty = out / f"det_{SET_ID}"
    empty.mkdir()
    mtime = empty.stat().st_mtime_ns
    for refuse in (
        lambda: refuse_existing(out, "det", SET_ID, "tag_detections.json"),
        lambda: publish_set(out, "det", SET_ID, [], "tag_detections.json", _record),
    ):
        with pytest.raises(
            ContractError, match=rf"already computed at {re.escape(str(empty))}, but incomplete"
        ):
            refuse()
    assert list(empty.iterdir()) == [] and empty.stat().st_mtime_ns == mtime

    (out / f"datum_{SET_ID}").write_bytes(b"not a directory")
    with pytest.raises(ContractError, match="is not an output directory"):
        refuse_existing(out, "datum", SET_ID, "datum.json")
    with pytest.raises(ValueError, match="prefix"):
        set_directory(out, "bogus", SET_ID)
    with pytest.raises(ValueError, match="16 lower-case hex"):
        set_directory(out, "det", "0123")


# ---------------------------------------------------------------- AD-13 canonical JSON and ids


def test_canonical_bytes_is_ad13():
    """AD-13 canonical JSON escapes non-ASCII (``ensure_ascii=True``); the repo's
    ``config.canonical_json`` keeps it and must not be what Phase 10 hashes."""
    assert (
        ids.canonical_bytes({"b": 1, "a": "현장", "c": [1.5, None]})
        == b'{"a":"\\ud604\\uc7a5","b":1,"c":[1.5,null]}'
    )
    with pytest.raises(ValueError):
        ids.canonical_bytes({"x": float("nan")})
    split = {
        "control": ["T8", "T0", "T2", "T4", "T6"],
        "check": ["T7", "T1", "T3", "T5"],
        "photo": [],
    }
    hand = b'{"check":["T1","T3","T5","T7"],"control":["T0","T2","T4","T6","T8"],"photo":[]}'
    assert ids.split_sha256(split) == hashlib.sha256(hand).hexdigest()
    # n order, not string order: T10 after T9
    assert (
        ids.split_sha256({"control": ["T10", "T9"], "check": [], "photo": []})
        == hashlib.sha256(b'{"check":[],"control":["T9","T10"],"photo":[]}').hexdigest()
    )
    for bad in (
        {"control": ["T1", "T1"], "check": [], "photo": []},
        {"control": ["T01"], "check": [], "photo": []},
        {"control": [], "check": []},
    ):
        with pytest.raises(ContractError):
            ids.split_sha256(bad)
    spec = ids.tag_spec("tag36h11", {"T7": 0.15, "T0": 0.2}, ["T7", "T0"])
    assert spec == {"family": "tag36h11", "side_m": {"T0": 0.2, "T7": 0.15}, "ids": ["T0", "T7"]}
    assert (
        ids.tag_spec_sha256("tag36h11", {"T7": 0.15, "T0": 0.2}, ["T7", "T0"])
        == hashlib.sha256(
            b'{"family":"tag36h11","ids":["T0","T7"],"side_m":{"T0":0.2,"T7":0.15}}'
        ).hexdigest()
    )


def test_tag_and_point_ids_follow_ad13():
    """AD-13 / P10-T12 (id part): T0 is a tag; zero padding, case, spaces and n >= 587 are not."""
    assert ids.tag_number("T0") == 0 and ids.tag_number("T586") == 586
    for bad in ("T00", "T07", "t1", "T 1", "T1 ", "T587", "T-1", "1", 7, None, "T١"):
        with pytest.raises(ContractError):
            ids.tag_number(bad)
    assert ids.point_parts("T12.ctr") == (12, "ctr") and ids.point_parts("T0.c3") == (0, "c3")
    for bad in ("T1.c4", "T1.C0", "T01.c0", "T1.ctr ", "T1", "T587.c0"):
        with pytest.raises(ContractError):
            ids.point_parts(bad)
    assert sorted(["T2.ctr", "T10.c0", "T2.c3", "T2.c0"], key=ids.point_sort_key) == [
        "T2.c0",
        "T2.c3",
        "T2.ctr",
        "T10.c0",
    ]


def test_output_id_is_16_hex_of_the_ad14_identity():
    prov = current_provenance()
    a, b = hashlib.sha256(b"a").hexdigest(), hashlib.sha256(b"b").hexdigest()
    one = ids.output_id("det", [a, b], {"family": "tag36h11"}, provenance=prov)
    assert re.fullmatch(r"[0-9a-f]{16}", one)
    identity = {
        "kind": "det",
        "input_sha256": sorted([a, b]),
        "parameters": {"family": "tag36h11"},
        "thresholds_id": "phase10-m0",
        "minegs_version": prov.minegs_version,
        "git_commit": prov.git_commit,
    }
    assert one == hashlib.sha256(ids.canonical_bytes(identity)).hexdigest()[:16]
    assert ids.output_id("det", [b, a], {"family": "tag36h11"}, provenance=prov) == one
    others = {
        ids.output_id("tags", [a, b], {"family": "tag36h11"}, provenance=prov),
        ids.output_id("det", [a], {"family": "tag36h11"}, provenance=prov),
        ids.output_id("det", [a, b], {"family": "tag36h11", "ids": [0, 13]}, provenance=prov),
        ids.output_id(
            "det",
            [a, b],
            {"family": "tag36h11"},
            provenance=prov.model_copy(update={"git_commit": "f" * 40}),
        ),
    }
    assert one not in others and len(others) == 4
    with pytest.raises(ValueError, match="64 lower-case hex"):
        ids.output_id("det", ["A" * 64], {}, provenance=prov)


# ---------------------------------------------------------------- AD-25 (P10-22)

#: P10-T120's hit list and the directive's seven words (docs/PHASE10_CONTRACT.md §10, AD-25).
SHOULD_HIT = [
    "최고의",
    "우수한",
    "가장정확한",
    "most-accurate",
    "best_iphone",
    "best",
    "winner",
    "most accurate",
    "superior",
    "최고",
    "우수",
    "가장 정확",
]
SHOULD_PASS = ["T1 위치 오차 (m)", "검사 태그 c1 위쪽 모서리", "station 21 위험 구간", "T1 위"]


def test_ranking_pattern_is_ad25_and_bites():
    """P10-T120 (pattern part): the pattern is AD-25's three lines joined, IGNORECASE; it hits the
    contract's list and the directive's words and passes the tag-position strings that the
    M0-rejected ``1\\s*위`` (no lookbehind) would hit."""
    text = (ROOT / "docs" / "PHASE10_CONTRACT.md").read_text(encoding="utf-8")
    block = text.split("### 3.25 AD-25.", 1)[1].split("```text\n", 1)[1].split("```", 1)[0]
    lines = [ln.strip() for ln in block.strip().splitlines()]
    assert len(lines) == 3
    assert RANKING.pattern == "".join(lines)
    assert RANKING.flags & re.IGNORECASE
    assert ranking_violations(SHOULD_HIT) == SHOULD_HIT
    assert ranking_violations(SHOULD_PASS) == []
    assert (
        ranking_violations(["T11 위", "21위치", "chainage 31 위", "near_coplanar", "rms_mrad"])
        == []
    )
    assert ranking_violations(["rank 1", "1위", "Best", "RANKED"]) == [
        "rank 1",
        "1위",
        "Best",
        "RANKED",
    ]


def test_require_clean_raises_assertion_error():
    """§8.1: a hit in minegs' own text is a bug (AssertionError), verbatim keys are skipped."""
    with pytest.raises(AssertionError, match="best fit"):
        require_clean(["layout ok", "best fit"], "console")
    require_clean(["layout ok"], "console")
    data = {
        "notes": ["fine"],
        "inputs": [{"path_as_given": "/data/best_run/frameset"}],
        "per_tag": {"T1": 1.0},
    }
    assert minegs_strings(data, {"path_as_given"}) == ["notes", "fine", "inputs", "per_tag", "T1"]
    # a record's fixed note that says 'best' cannot be written; a verbatim path that does can
    body = scene.sheet_body(scene.sheet_pages())
    prov = current_provenance("4.11.0")
    common = {
        "sheet_id": SET_ID,
        "created_at": scene.CREATED_AT,
        "members": [{"name": n, "sha256": scene.bsha(d)} for n, d in scene.sheet_pages()],
        "publish_method": "link",
        "provenance": prov,
    }
    ok = TagSheetRecord(
        **body,
        **common,
        inputs=[{"role": "source", "path_as_given": "/data/best_run", "sha256": "0" * 64}],
    )
    assert b"best_run" in record_bytes(ok)
    bad = TagSheetRecord(**{**body, "notes": ["the best print"]}, **common, inputs=[])
    with pytest.raises(AssertionError, match="the best print"):
        record_bytes(bad)


def _message_literals(path: Path) -> list[str]:
    """Every string literal of a module but its docstrings and pydantic's ``mode=`` argument
    (the precedent of ``tests/test_visual_wording.py``; the commands' docstrings are their
    ``--help``, which the CLI tests of the later packages read)."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    skip: set[int] = set()
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if (
            isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
            and body
            and isinstance(body[0], ast.Expr)
            and isinstance(body[0].value, ast.Constant)
        ):
            skip.add(id(body[0].value))
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in ("model_validator", "field_validator")
        ):
            skip.update(id(k.value) for k in node.keywords if k.arg == "mode")
    return [
        n.value
        for n in ast.walk(tree)
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in skip
    ]


#: The Phase 10 code M1a adds (critic: a refusal no test runs must not hold an ordering word
#: either, or it would raise at the PO's site). Later packages add their modules here.
M1A_SOURCES = sorted(
    [
        *(PKG / "site").rglob("*.py"),
        *(PKG / "tags").rglob("*.py"),
        PKG / "core" / "publish.py",
        PKG / "eval" / "register" / "target_frame.py",
        PKG / "cli" / "site.py",
        PKG / "cli" / "tags.py",
    ]
)


def test_the_m1a_sources_are_scanned():
    names = {p.relative_to(PKG).as_posix() for p in M1A_SOURCES}
    assert {
        "core/publish.py",
        "site/ids.py",
        "site/records.py",
        "site/csvio.py",
        "site/paths.py",
        "site/guard.py",
        "tags/cv2gate.py",
        "site/load.py",
        "site/validate.py",
        "eval/register/target_frame.py",
        "cli/site.py",
        "tags/idlist.py",
        "tags/detector.py",
        "tags/detect.py",
        "tags/sheet.py",
        "cli/tags.py",
        "tags/colmap_text.py",
        "tags/rig360.py",
        "tags/triangulate.py",
        "tags/tagset.py",
        "site/fit.py",
        "site/consume.py",
        "site/datum.py",
    } <= names


@pytest.mark.parametrize("path", M1A_SOURCES, ids=lambda p: p.relative_to(PKG).as_posix())
def test_every_message_literal_of_the_m1a_code_passes_ranking(path):
    """P10-T120 (static part): every literal minegs can print or write from this code."""
    assert ranking_violations(_message_literals(path)) == []


# ---------------------------------------------------------------- cv2 gate (P10-T9 unit)


def _fake_cv2(version, aruco=True):
    mod = types.ModuleType("cv2")
    mod.__version__ = version
    if aruco:
        mod.aruco = types.SimpleNamespace()
    return mod


def test_cv2_missing_and_wrong_version_exit_4(monkeypatch):
    """P10-T9 (unit): no cv2, an import that fails, a version outside [4.11, 4.12) or no aruco →
    MissingDependencyError naming ``minegs[tags]`` (exit 4 through run_guarded, no traceback);
    a plain ``import cv2`` would be a traceback (exit 1) or would accept 5.1.0."""
    monkeypatch.setitem(sys.modules, "cv2", None)
    with pytest.raises(MissingDependencyError, match=re.escape("pip install 'minegs[tags]'")) as e:
        require_cv2()
    assert "opencv-python-headless" in str(e.value)
    for version, aruco, shown in (
        ("5.1.0", True, "5.1.0"),
        ("4.10.0", True, "4.10.0"),
        ("4.12.0", True, "4.12.0"),
        (None, True, "None"),
        ("4.11.0", False, "no aruco"),
    ):
        monkeypatch.setitem(sys.modules, "cv2", _fake_cv2(version, aruco))
        with pytest.raises(
            MissingDependencyError, match=re.escape("pip install 'minegs[tags]'")
        ) as e:
            require_cv2()
        assert shown in str(e.value) and "opencv-python-headless>=4.11,<4.12" in str(e.value)
    good = _fake_cv2("4.11.0")
    monkeypatch.setitem(sys.modules, "cv2", good)
    assert require_cv2() is good

    from minegs.cli._common import run_guarded

    app = typer.Typer()

    @app.command()
    def go() -> None:
        run_guarded(require_cv2)

    monkeypatch.setitem(sys.modules, "cv2", _fake_cv2("5.1.0"))
    res = CliRunner().invoke(app, [])
    assert res.exit_code == 4, res.output
    assert "minegs[tags]" in res.output and "5.1.0" in res.output and "Traceback" not in res.output


def test_importing_the_m1a_modules_imports_no_cv2():
    """Rule 4 of the plan: the CI viz and visual-real jobs have no cv2 and collect every module."""
    code = (
        "import sys\n"
        "import minegs.core.publish, minegs.site.ids, minegs.site.records, minegs.site.csvio, "
        "minegs.site.paths, minegs.site.guard, minegs.tags.cv2gate, minegs.viz.wording, minegs.cli.main\n"
        "import minegs.site.fit, minegs.site.consume, minegs.site.datum\n"
        "print('cv2' in sys.modules)\n"
    )
    res = subprocess.run(
        [sys.executable, "-c", code],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
        check=False,
    )
    assert res.returncode == 0, res.stderr
    assert res.stdout.strip() == "False"


# ---------------------------------------------------------------- AD-26 / P10-T27 predicates


def test_tree_predicates(tmp_path):
    """AD-26: a path whose directory or an ancestor holds visual.json, visual_export.json or
    export.json is refused (a link into such a tree too); P10-T27: an ancestor with
    ``visual/<id>/visual.json`` or Phase 9's write lock is a WORKDIR (``phase9_visual_workdir``)."""
    clean = tmp_path / "clean" / "frameset"
    clean.mkdir(parents=True)
    refuse_visual_tree(clean, "frame set")
    refuse_phase9_workdir(clean, "frame set")
    refuse_visual_tree(clean / "not_there.csv", "survey CSV")

    for name in VISUAL_TREE_FILES:
        tree = tmp_path / f"tree_{name}"
        (tree / "deep").mkdir(parents=True)
        (tree / name).write_text("{}", encoding="utf-8")
        for p in (tree, tree / "deep", tree / "deep" / "survey.csv"):
            with pytest.raises(
                ContractError, match=rf"inside a Phase 8/9 output tree .*{re.escape(name)}"
            ):
                refuse_visual_tree(p, "input")
        link = tmp_path / f"link_{name}"
        link.symlink_to(tree / "deep", target_is_directory=True)
        with pytest.raises(ContractError, match="AD-26"):
            refuse_visual_tree(link, "input")

    wd = tmp_path / "workdir"
    (wd / "frameset").mkdir(parents=True)
    (wd / "visual" / "vis_20261222_abc123").mkdir(parents=True)
    (wd / "visual" / "vis_20261222_abc123" / "visual.json").write_text("{}", encoding="utf-8")
    for p in (wd / "frameset", wd / "sfm_not_made_yet"):
        with pytest.raises(ContractError, match=r"phase9_visual_workdir: .*P10-T27"):
            refuse_phase9_workdir(p, "frame set")
    stopped = tmp_path / "stopped"
    (stopped / "sfm").mkdir(parents=True)
    (stopped / ".minegs-write.lock").write_bytes(b"")
    assert phase9_workdir_marker(stopped / "sfm") == stopped / ".minegs-write.lock"
    with pytest.raises(ContractError, match="phase9_visual_workdir"):
        refuse_phase9_workdir(stopped / "sfm", "SfM")
    # a visual/ folder without a run record is not a WORKDIR
    plain = tmp_path / "plain"
    (plain / "visual" / "x").mkdir(parents=True)
    refuse_phase9_workdir(plain / "visual" / "x", "frame set")


def test_tree_marker_names_are_the_phase8_and_phase9_constants():
    from minegs.site import paths
    from minegs.visual.lock import LOCK_FILE
    from minegs.visual.records import VISUAL_FILE
    from minegs.visual.run import VISUAL_DIR
    from minegs.viz.export import EXPORT_FILE

    assert VISUAL_FILE in paths.VISUAL_TREE_FILES and EXPORT_FILE in paths.VISUAL_TREE_FILES
    assert (paths.PHASE9_VISUAL_DIR, paths.PHASE9_VISUAL_FILE, paths.PHASE9_LOCK_FILE) == (
        VISUAL_DIR,
        VISUAL_FILE,
        LOCK_FILE,
    )


# ---------------------------------------------------------------- AD-27 path rules


def test_site_paths_are_relative_to_the_site_yaml_or_absolute_posix(tmp_path, monkeypatch):
    """AD-27 / P10-T33 (unit): relative to the site.yaml folder from any working directory;
    Windows drive (with the /mnt/<drive>/ form), UNC, ~, control characters, edge spaces and
    backslashes refused."""
    base = tmp_path / "현장 1"
    base.mkdir()
    answers = set()
    for cwd in (tmp_path, base):
        monkeypatch.chdir(cwd)
        answers.add(resolve_site_path("측량/survey.csv", base, "datum.survey.file"))
    assert answers == {base / "측량" / "survey.csv"}
    monkeypatch.chdir(base)
    assert resolve_site_path("survey.csv", Path("."), "x") == base / "survey.csv"
    assert resolve_site_path("/data/site/survey.csv", base, "x") == Path("/data/site/survey.csv")
    cases = {
        "D:\\현장\\survey.csv": "/mnt/d/현장/survey.csv",
        "d:/data/survey.csv": "/mnt/d/data/survey.csv",
        "\\\\server\\share\\s.csv": "UNC",
        "//server/share/s.csv": "UNC",
        "~/site/survey.csv": "'~'",
        "a\tb.csv": "control character",
        "a\x00b.csv": "control character",
        " survey.csv": "space",
        "survey.csv ": "space",
        "data\\survey.csv": "backslash",
        "": "non-empty",
    }
    for raw, part in cases.items():
        with pytest.raises(ContractError, match=re.escape(part)):
            resolve_site_path(raw, base, "datum.survey.file")
    with pytest.raises(ContractError, match="non-empty string"):
        resolve_site_path(5, base, "datum.survey.file")
