"""Text I/O never depends on the platform's locale encoding.

Python opens text files, decodes ``Path.read_text`` and decodes ``subprocess(text=True)`` output
in the *locale* encoding unless told otherwise. On Korean Windows that is cp949: artifacts with
Korean in them were written as cp949, UTF-8 inputs saved by VS Code were misread, and a piped
``minegs ... > log.txt`` aborted on the first em dash (G2 pre-flight R1). CI runs on UTF-8 Linux,
where none of this shows.

Two guards:

* a static scan that every text-mode I/O call in ``minegs/`` names an encoding — ruff's
  PLW1514 is preview-only and cannot see ``Path`` receivers it does not infer, so it missed
  ``VersionedModel.save`` itself;
* a behavioural run in a child interpreter whose locale encoding is ASCII, the strictest
  non-UTF-8 case available on any POSIX CI runner without installing locales: every
  non-ASCII byte that went through the locale codec fails loudly there.
"""

from __future__ import annotations

import ast
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

PKG = Path(__file__).resolve().parents[1] / "minegs"

_SUBPROCESS = {"run", "Popen", "check_output", "check_call", "call"}
_TEMPFILE = {"NamedTemporaryFile", "TemporaryFile", "SpooledTemporaryFile"}
_NOT_TEXT_OPENERS = {"Image", "PILImage", "io", "os", "gzip", "zipfile", "tarfile"}


def _kw(call: ast.Call, name: str):
    return next((k.value for k in call.keywords if k.arg == name), None)


def _mode(call: ast.Call, pos: int) -> str | None:
    m = _kw(call, "mode")
    if m is None and len(call.args) > pos:
        m = call.args[pos]
    if m is None:
        return "r"
    return m.value if isinstance(m, ast.Constant) and isinstance(m.value, str) else None


def _text(mode: str | None) -> bool:
    return mode is None or "b" not in mode  # a mode we cannot read is treated as text


def unspecified_encoding(node: ast.AST) -> str | None:
    """The kind of locale-dependent text I/O *node* is, or None."""
    if not isinstance(node, ast.Call) or any(k.arg is None for k in node.keywords):
        return None
    if _kw(node, "encoding") is not None:
        return None
    f = node.func
    name = f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else None
    owner = f.value.id if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) else None
    if name == "read_text" and not node.args:
        return "Path.read_text"
    if name == "write_text" and len(node.args) < 2:
        return "Path.write_text"
    if name == "open" and isinstance(f, ast.Name):
        return "open" if _text(_mode(node, 1)) and len(node.args) < 4 else None
    if name == "open" and owner not in _NOT_TEXT_OPENERS:
        return "Path.open" if _text(_mode(node, 0)) and len(node.args) < 3 else None
    if name == "fdopen":
        return "os.fdopen" if _text(_mode(node, 1)) else None
    if name in _SUBPROCESS and owner == "subprocess":
        t = _kw(node, "text") or _kw(node, "universal_newlines")
        return f"subprocess.{name}(text=True)" if isinstance(t, ast.Constant) and t.value else None
    if name in _TEMPFILE:
        explicit = _kw(node, "mode") is not None or node.args
        return name if explicit and _text(_mode(node, 0)) else None
    if name == "TextIOWrapper":
        return name
    return None


def test_every_text_io_call_names_an_encoding():
    offenders = []
    for path in sorted(PKG.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), str(path))
        for node in ast.walk(tree):
            kind = unspecified_encoding(node)
            if kind:
                offenders.append(f"{path.relative_to(PKG.parent)}:{node.lineno}: {kind}")
    assert not offenders, "text I/O without an explicit encoding:\n" + "\n".join(offenders)


@pytest.mark.parametrize(
    "src, kind",
    [
        ("p.read_text()", "Path.read_text"),
        ("p.write_text(s)", "Path.write_text"),
        ("open(p, 'w')", "open"),
        ("open(p)", "open"),
        ("q.open()", "Path.open"),
        ("os.fdopen(fd, 'w')", "os.fdopen"),
        ("subprocess.run(a, text=True)", "subprocess.run(text=True)"),
        ("io.TextIOWrapper(b)", "TextIOWrapper"),
        ("p.read_text(encoding='utf-8')", None),
        ("open(p, 'rb')", None),
        ("os.fdopen(fd, 'wb')", None),
        ("Image.open(p)", None),
        ("subprocess.run(a, capture_output=True)", None),
        ("subprocess.run(a, text=True, encoding='utf-8', errors='replace')", None),
        ("p.write_text(s, 'utf-8')", None),
    ],
)
def test_scanner_classifies(src, kind):
    assert unspecified_encoding(ast.parse(src).body[0].value) == kind


# ------------------------------------------------------------------ behavioural, ASCII locale

_CHILD = textwrap.dedent(
    r"""
    import json, locale, sys
    from pathlib import Path

    enc = locale.getpreferredencoding(False)
    if enc.lower().replace("-", "").replace("_", "") == "utf8":
        print("LOCALE-NOT-FORCED", enc)
        sys.exit(0)

    from minegs.dataset.build_config import DatasetBuildConfig, example_config
    from minegs.ingest.e57.pano.base import read_mapping
    import yaml

    out = Path(sys.argv[1])
    note = "보고광산 신풍갱 360M.L — Matterport 등록 좌표계 ≈ TLS_GLOBAL ✓"

    # 1. a UTF-8 config with a BOM (PowerShell 5.1 `Out-File -Encoding utf8`, Notepad) loads
    cfg = example_config()
    cfg["source_frame"]["note"] = note
    src = out / "build.yaml"
    src.write_bytes(b"\xef\xbb\xbf" + yaml.safe_dump(cfg, allow_unicode=True).encode("utf-8"))
    loaded = DatasetBuildConfig.load(src)
    assert loaded.source_frame.note == note, loaded.source_frame.note

    # 2. saving writes UTF-8 without a BOM, as JSON and as YAML, and reads back
    for name in ("saved.json", "saved.yaml"):
        p = loaded.save(out / name)
        raw = p.read_bytes()
        assert not raw.startswith(b"\xef\xbb\xbf"), name
        assert note in raw.decode("utf-8"), name
        assert DatasetBuildConfig.load(p).source_frame.note == note, name

    # 3. an Excel "CSV UTF-8" mapping keeps its first column name
    m = out / "mapping.csv"
    m.write_bytes(b"\xef\xbb\xbfstation_id,pano_id\r\nS001,0.jpg\r\n")
    assert read_mapping(m) == {"S001": "0.jpg"}, read_mapping(m)
    print("child ok", enc)
    """
)


def _ascii_locale_env() -> dict[str, str]:
    drop = ("LC_", "LANG", "PYTHONUTF8", "PYTHONIOENCODING", "PYTHONCOERCECLOCALE")
    env = {k: v for k, v in os.environ.items() if not k.startswith(drop)}
    env.update(
        LC_ALL="C",
        PYTHONUTF8="0",  # PEP 540 would otherwise switch UTF-8 mode on in the C locale
        PYTHONCOERCECLOCALE="0",  # PEP 538 would otherwise coerce C to C.UTF-8
    )
    return env


needs_posix = pytest.mark.skipif(
    os.name == "nt", reason="locale is forced through environment variables on POSIX only"
)


@needs_posix
def test_artifacts_are_utf8_under_a_non_utf8_locale(tmp_path):
    # a source file, not -c: argv is decoded in the locale codec, source files always as UTF-8
    child = tmp_path / "child.py"
    child.write_text(_CHILD, encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(child), str(tmp_path)],
        env=_ascii_locale_env(),
        capture_output=True,
    )
    out = proc.stdout.decode("utf-8", "replace") + proc.stderr.decode("utf-8", "replace")
    if "LOCALE-NOT-FORCED" in out:
        pytest.skip("this interpreter ignores the forced locale")
    assert proc.returncode == 0, out
    assert "child ok" in out


@needs_posix
@pytest.mark.parametrize(
    "argv",
    [
        ["--help"],  # the root help text carries an em dash
        ["viz", "export"],  # a usage error, rendered by rich on stderr
    ],
)
def test_cli_output_survives_a_non_utf8_pipe(argv):
    proc = subprocess.run(
        [sys.executable, "-m", "minegs.cli.main", *argv],
        env=_ascii_locale_env(),
        capture_output=True,
    )
    both = (proc.stdout + proc.stderr).decode("ascii", "replace")
    assert "UnicodeEncodeError" not in both and "Traceback" not in both, both
    assert proc.returncode in (0, 2), both
    if argv == ["--help"]:
        assert "\\u2014" in both  # written escaped, not dropped and not fatal


# ------------------------------------------------------------------ hand-written CSV inputs


def _readers():
    from minegs.core.centerline import Centerline
    from minegs.eval.register.initial_alignment import load_targets_csv
    from minegs.ingest.e57.pano.base import read_mapping

    return [
        (
            "centerline",
            "# 보고광산 신풍갱 설계 중심선 (측점 간격 10 m)\nx,y,z\n0,0,0\n10,0,0\n20,0,0\n",
            lambda p: Centerline.from_csv(p).vertices.shape,
            (3, 3),
        ),
        (
            "targets",
            "id,x,y,z\nT1,0,0,0\nT2,1,0,0\n표적3,0,1,0\n",
            lambda p: sorted(load_targets_csv(p)),
            ["T1", "T2", "표적3"],
        ),
        (
            "mapping",
            "station_id,pano_id\nS001,신풍갱_0.jpg\n",
            read_mapping,
            {"S001": "신풍갱_0.jpg"},
        ),
    ]


@pytest.mark.parametrize("idx", range(3), ids=["centerline", "targets", "mapping"])
@pytest.mark.parametrize("bom", [False, True], ids=["utf8", "utf8-bom"])
def test_user_csv_reads_utf8_with_or_without_bom(tmp_path, idx, bom):
    name, text, read, expected = _readers()[idx]
    p = tmp_path / f"{name}.csv"
    p.write_bytes((b"\xef\xbb\xbf" if bom else b"") + text.replace("\n", "\r\n").encode("utf-8"))
    assert read(p) == expected


@pytest.mark.parametrize("idx", range(3), ids=["centerline", "targets", "mapping"])
def test_user_csv_in_cp949_is_refused_with_a_sentence(tmp_path, idx):
    from minegs.core.errors import ContractError

    name, text, read, _ = _readers()[idx]
    p = tmp_path / f"{name}.csv"
    p.write_bytes(text.encode("cp949"))  # Excel's default "CSV (comma delimited)" on Korean Windows
    with pytest.raises(ContractError, match=r"not UTF-8 text.*CSV UTF-8"):
        read(p)
