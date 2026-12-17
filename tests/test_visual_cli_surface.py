"""The surface of the ``visual`` commands: no way around the gate (Phase 9 V1, WP4b;
docs/PHASE9_CONTRACT.md §5.1 5, §5.3 8, §6, AD-3).

* ``minegs visual`` holds exactly ``train`` and ``run``, and each takes exactly the parameters
  §6 lists, with §6's choices. No parameter reads an environment variable, and no command has
  an option that substitutes ffmpeg, COLMAP or the trainer: a substitute is a Python argument of
  the library only (§5.3 8).
* The visual code (``minegs/visual``, ``minegs/cli/visual.py``) reads no environment variable
  but, by a literal key, the trainer's device (``CUDA_VISIBLE_DEVICES``) or the native trainer's
  location (``MINEGS_GSPLAT_TRAINER``, which Phase 4's ``locate_trainer`` reads today); the whole
  environment is handed on only to the native trainer's child (``NativeTrainer.__call__``).
  ``minegs/cli/visual.py`` touches no environment at all. Checked on the source (AST), with the
  checker itself tested on snippets.
* A visual command takes no metric product: a dataset given as the frame set or as the SfM of
  ``visual train`` is refused (2) before anything is written (§5.1 5).
"""

from __future__ import annotations

import ast
import enum
import inspect
import re
import typing
from pathlib import Path

import pytest
import typer.main
from minegs.cli import visual as cli_visual
from minegs.cli.main import app
from minegs.core.provenance import sha256_file
from minegs.visual import run as run_mod
from minegs.visual import train as train_mod
from typer.testing import CliRunner

from visual_fakes import build_inputs

runner = CliRunner()

_BOX = re.compile("[\u2500-\u257f]")
#: SGR colour codes. Typer forces a colour terminal when GITHUB_ACTIONS / FORCE_COLOR /
#: PY_COLORS is set, and its help then splits each option name such as "--kind" into "-" and
#: "-kind" with codes between them (as tests/test_change_pair_cli.py notes).
_SGR = re.compile(r"\x1b\[[0-9;]*m")

#: §6: ``visual train FRAMESET_DIR SFM_DIR OUT_ROOT --profile {preview,full} [--data-factor
#: {1,2,4}]``. (kind, name or option strings, required, flag)
TRAIN_PARAMS = [
    ("argument", "FRAMESET_DIR", True, False),
    ("argument", "SFM_DIR", True, False),
    ("argument", "OUT_ROOT", True, False),
    ("option", ("--profile",), True, False),
    ("option", ("--data-factor",), False, False),
]
#: §6: ``visual run SOURCE WORKDIR --kind {video,video360,image_set} [--camera theta] [--fps F]
#: [--max-frames N] [--nadir-el-deg X] [--profile {preview,full}] [--data-factor {1,2,4}]
#: [--sfm-cpu] [--stop-after {frameset,sfm,train}]``.
RUN_PARAMS = [
    ("argument", "SOURCE", True, False),
    ("argument", "WORKDIR", True, False),
    ("option", ("--kind",), True, False),
    ("option", ("--camera",), False, False),
    ("option", ("--fps",), False, False),
    ("option", ("--max-frames",), False, False),
    ("option", ("--nadir-el-deg",), False, False),
    ("option", ("--profile",), False, False),
    ("option", ("--data-factor",), False, False),
    ("option", ("--sfm-cpu",), False, True),
    ("option", ("--stop-after",), False, False),
]
#: §6's choices (the parameters typed by an Enum), and the type of every other parameter.
TRAIN_CHOICES = {"profile": ["preview", "full"], "data_factor": ["1", "2", "4"]}
RUN_CHOICES = {
    "kind": ["video", "video360", "image_set"],
    "camera": ["theta"],
    "profile": ["preview", "full"],
    "data_factor": ["1", "2", "4"],
    "stop_after": ["frameset", "sfm", "train"],
}
TRAIN_PLAIN = {"frameset_dir": Path, "sfm_dir": Path, "out_root": Path}
RUN_PLAIN = {
    "source": Path,
    "workdir": Path,
    "fps": float,
    "max_frames": int,
    "nadir_el_deg": float,
    "sfm_cpu": bool,
}


def _plain(text: str) -> str:
    return " ".join(_BOX.sub(" ", _SGR.sub("", text)).split())


def _listing(root: Path) -> dict[str, str | None]:
    return {
        p.relative_to(root).as_posix(): sha256_file(p) if p.is_file() else None
        for p in sorted(root.rglob("*"))
    }


@pytest.fixture(autouse=True)
def _no_host_trainer(tmp_path, monkeypatch):
    monkeypatch.setenv("MINEGS_GSPLAT_TRAINER", str(tmp_path / "no_such_trainer.py"))
    monkeypatch.delenv("CUDA_VISIBLE_DEVICES", raising=False)


def _group():
    return typer.main.get_command(app).commands["visual"]


def _surface(cmd) -> list[tuple]:
    out: list[tuple] = []
    for p in cmd.params:
        if p.param_type_name == "argument":
            out.append(("argument", p.name.upper(), p.required, False))
        else:
            assert p.secondary_opts == [], f"{p.opts} has a negative form {p.secondary_opts}"
            out.append(("option", tuple(p.opts), p.required, bool(getattr(p, "is_flag", False))))
    return out


def _help_options(*command: str) -> set[str]:
    res = runner.invoke(app, ["visual", *command, "--help"])
    assert res.exit_code == 0, res.output
    return set(re.findall(r"(?<![\w-])--[a-z][a-z-]*", _SGR.sub("", res.output)))


# ---------------------------------------------------------------- the parameters


def test_the_visual_group_holds_exactly_train_and_run():
    group = _group()
    assert sorted(group.commands) == ["run", "train"]
    assert group.params == []
    res = runner.invoke(app, ["visual", "--help"])
    assert res.exit_code == 0 and "visual-only 3DGS" in _plain(res.output)


@pytest.mark.parametrize(
    ("command", "params"), [("train", TRAIN_PARAMS), ("run", RUN_PARAMS)], ids=["train", "run"]
)
def test_each_command_takes_exactly_the_contract_s_parameters(command, params):
    """§6's parameter list, in order, and nothing else: no option names a trainer, an SfM or
    an extractor substitute (§5.3 8), and ``--sfm-cpu`` is a plain flag."""
    cmd = _group().commands[command]
    assert _surface(cmd) == params
    options = {o for kind, opts, _req, _flag in params if kind == "option" for o in opts}
    assert _help_options(command) == options | {"--help"}


@pytest.mark.parametrize(
    ("fn", "choices", "plain"),
    [
        (cli_visual.train, TRAIN_CHOICES, TRAIN_PLAIN),
        (cli_visual.run, RUN_CHOICES, RUN_PLAIN),
    ],
    ids=["train", "run"],
)
def test_the_choices_are_the_contract_s(fn, choices, plain):
    """Each parameter's type, read from the command's signature: an Enum of §6's values for a
    choice, otherwise a path, a number or a flag (which parameters are required is pinned
    above)."""
    hints = typing.get_type_hints(fn)
    hints.pop("return")
    got_choices, got_plain = {}, {}
    for name, hint in hints.items():
        (one,) = [a for a in typing.get_args(hint) if a is not type(None)] or [hint]
        if isinstance(one, type) and issubclass(one, enum.Enum):
            got_choices[name] = [m.value for m in one]
        else:
            got_plain[name] = one
    assert (got_choices, got_plain) == (choices, plain)


def test_no_parameter_reads_an_environment_variable():
    """AD-3, §5.3 8: no ``envvar`` on any parameter, and no automatic environment prefix on the
    root, the group or a command (click would then read ``<PREFIX>_<OPTION>``)."""
    root = typer.main.get_command(app)
    group = _group()
    for cmd in (root, group, *group.commands.values()):
        assert not cmd.context_settings.get("auto_envvar_prefix"), cmd.name
    for name, cmd in group.commands.items():
        for p in cmd.params:
            assert p.envvar is None, (name, p.name, p.envvar)
    for fn in (cli_visual.train, cli_visual.run):
        for name, param in inspect.signature(fn).parameters.items():
            assert param.default.envvar is None, (fn.__name__, name)


# ---------------------------------------------------------------- the environment, on the source

#: The names through which Python code reaches the process environment.
ENV_NAMES = frozenset({"environ", "environb", "getenv", "getenvb", "putenv", "unsetenv"})
#: The keys the visual code may read (§5.3 6 the trainer's device; §5.3 8 the trainer file).
ALLOWED_KEYS = frozenset({"CUDA_VISIBLE_DEVICES", "MINEGS_GSPLAT_TRAINER"})
#: The one place that hands the whole environment on: the native trainer's child process.
WHOLE_ENV_AT = ("minegs/visual/train.py", "NativeTrainer.__call__")


def _qualnames(tree: ast.AST) -> dict[int, str]:
    """id(node) → the qualified name of the function or class it sits in ('' at module level)."""
    where: dict[int, str] = {}

    def visit(node: ast.AST, name: str) -> None:
        where[id(node)] = name
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                visit(child, f"{name}.{child.name}" if name else child.name)
            else:
                visit(child, name)

    visit(tree, "")
    return where


def env_uses(source: str, rel: str) -> tuple[list[tuple[str, str]], list[str]]:
    """Every use of the process environment in ``source`` (the file ``rel``): the allowed ones
    as (kind, detail), and the violations as messages. Allowed: a read of one literal key of
    ``ALLOWED_KEYS`` (``os.environ[K]``, ``os.environ.get(K, …)``, ``os.getenv(K, …)``), and
    ``**os.environ`` in a dict display at ``WHOLE_ENV_AT``."""
    tree = ast.parse(source)
    parents = {id(c): p for p in ast.walk(tree) for c in ast.iter_child_nodes(p)}
    where = _qualnames(tree)
    allowed: list[tuple[str, str]] = []
    bad: list[str] = []

    def literal(node: ast.AST | None) -> str | None:
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        return None

    for node in ast.walk(tree):
        line = f"{rel}:{getattr(node, 'lineno', '?')}"
        if isinstance(node, ast.ImportFrom) and node.module in ("os", "posix", "nt"):
            names = sorted(a.name for a in node.names if a.name in ENV_NAMES or a.name == "*")
            if names:
                bad.append(f"{line}: from {node.module} import {', '.join(names)}")
            continue
        if isinstance(node, ast.Attribute) and node.attr in ENV_NAMES:
            name = node.attr
        elif isinstance(node, ast.Name) and node.id in ENV_NAMES:
            name = node.id
        else:
            continue
        parent = parents.get(id(node))
        grand = parents.get(id(parent)) if parent is not None else None
        key: str | None = None
        if name == "environ" and isinstance(parent, ast.Subscript) and parent.value is node:
            if not isinstance(parent.ctx, ast.Load):
                bad.append(f"{line}: os.environ[…] is written or deleted")
                continue
            key = literal(parent.slice)
        elif (
            name == "environ"
            and isinstance(parent, ast.Attribute)
            and parent.attr == "get"
            and isinstance(grand, ast.Call)
            and grand.func is parent
        ):
            key = literal(grand.args[0]) if grand.args else None
        elif name == "getenv" and isinstance(parent, ast.Call) and parent.func is node:
            key = literal(parent.args[0]) if parent.args else None
        elif (
            name == "environ"
            and isinstance(parent, ast.Dict)
            and any(
                v is node and k is None for k, v in zip(parent.keys, parent.values, strict=True)
            )
        ):
            if (rel, where.get(id(node), "")) == WHOLE_ENV_AT:
                allowed.append(("whole", where[id(node)]))
            else:
                bad.append(f"{line}: the whole environment handed on in {where.get(id(node))!r}")
            continue
        else:
            bad.append(f"{line}: {name} used other than to read one literal key")
            continue
        if key is None:
            bad.append(f"{line}: an environment key that is not a literal")
        elif key not in ALLOWED_KEYS:
            bad.append(f"{line}: reads the environment variable {key!r}")
        else:
            allowed.append(("key", key))
    return allowed, bad


@pytest.mark.parametrize(
    ("rel", "source"),
    [
        ("m.py", 'import os\nos.environ.get("MINEGS_VISUAL_STANDIN")\n'),
        ("m.py", 'import os\nos.getenv("MINEGS_VISUAL_STANDIN", "")\n'),
        ("m.py", 'import os\nx = os.environ["MINEGS_VISUAL_STANDIN"]\n'),
        ("m.py", 'import os as o\no.environ.get("MINEGS_VISUAL_STANDIN")\n'),
        ("m.py", 'import os\nos.environ["CUDA_VISIBLE_DEVICES"] = "1"\n'),
        ("m.py", 'import os\ndel os.environ["CUDA_VISIBLE_DEVICES"]\n'),
        ("m.py", 'import os\nos.putenv("CUDA_VISIBLE_DEVICES", "1")\n'),
        ("m.py", 'import os\nk = "CUDA_VISIBLE_DEVICES"\nos.environ.get(k)\n'),
        ("m.py", 'import os\n"CUDA_VISIBLE_DEVICES" in os.environ\n'),
        ("m.py", "import os\nenv = os.environ.copy()\n"),
        ("m.py", "import os\nenv = os.environ\n"),
        ("m.py", 'from os import environ\nenviron.get("CUDA_VISIBLE_DEVICES")\n'),
        ("m.py", 'from os import getenv\ngetenv("CUDA_VISIBLE_DEVICES")\n'),
        ("m.py", "from os import *\n"),
        ("m.py", "import os\ndef f():\n    return {**os.environ}\n"),
        (
            "minegs/visual/train.py",
            "import os\nclass NativeTrainer:\n    def other(self):\n        return {**os.environ}\n",
        ),
        ("m.py", 'import os\nos.environb.get(b"CUDA_VISIBLE_DEVICES")\n'),
    ],
)
def test_the_environment_checker_catches_every_other_use(rel, source):
    _allowed, bad = env_uses(source, rel)
    assert bad


@pytest.mark.parametrize(
    ("rel", "source", "want"),
    [
        (
            "m.py",
            'import os\nos.environ.get("CUDA_VISIBLE_DEVICES")\n',
            ("key", "CUDA_VISIBLE_DEVICES"),
        ),
        (
            "m.py",
            'import os\nos.getenv("MINEGS_GSPLAT_TRAINER")\n',
            ("key", "MINEGS_GSPLAT_TRAINER"),
        ),
        (
            "m.py",
            'import os\nos.environ["CUDA_VISIBLE_DEVICES"]\n',
            ("key", "CUDA_VISIBLE_DEVICES"),
        ),
        (
            "minegs/visual/train.py",
            "import os\nclass NativeTrainer:\n    def __call__(self, env):\n"
            "        return {**os.environ, **env}\n",
            ("whole", "NativeTrainer.__call__"),
        ),
    ],
)
def test_the_environment_checker_lets_the_allowed_uses_through(rel, source, want):
    assert env_uses(source, rel) == ([want], [])


def _repo_root() -> Path:
    return Path(run_mod.__file__).resolve().parents[2]


def test_the_visual_code_reads_only_the_two_named_variables():
    """Every module of ``minegs/visual`` and ``minegs/cli/visual.py``: no environment variable
    but ``CUDA_VISIBLE_DEVICES`` and ``MINEGS_GSPLAT_TRAINER`` is read, so none can select a
    stand-in or change what the gate checks (§5.3 8); the whole environment goes only to the
    native trainer's child."""
    root = _repo_root()
    files = sorted((root / "minegs" / "visual").rglob("*.py"))
    files.append(root / "minegs" / "cli" / "visual.py")
    assert Path(train_mod.__file__).resolve() in files
    seen: dict[str, list[tuple[str, str]]] = {}
    violations: list[str] = []
    for path in files:
        rel = path.relative_to(root).as_posix()
        allowed, bad = env_uses(path.read_text(encoding="utf-8"), rel)
        violations += bad
        if allowed:
            seen[rel] = allowed
    assert violations == []
    # Not a scan of nothing: the two uses the gate has are found where they are.
    assert {rel: sorted(uses) for rel, uses in seen.items()} == {
        "minegs/visual/train.py": [
            ("key", "CUDA_VISIBLE_DEVICES"),
            ("whole", "NativeTrainer.__call__"),
        ]
    }


def test_the_visual_command_module_touches_no_environment():
    """``minegs/cli/visual.py`` reads no environment variable, imports neither ``os`` nor
    ``subprocess``, and declares no ``envvar`` or ``auto_envvar_prefix``."""
    path = Path(cli_visual.__file__)
    tree = ast.parse(path.read_text(encoding="utf-8"))
    assert env_uses(path.read_text(encoding="utf-8"), "minegs/cli/visual.py") == ([], [])
    imported = {
        a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names
    } | {
        n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module
    }
    assert not imported & {"os", "subprocess", "posix", "nt"}
    keywords = {k.arg for n in ast.walk(tree) if isinstance(n, ast.Call) for k in n.keywords}
    assert not keywords & {"envvar", "auto_envvar_prefix", "context_settings"}


# ---------------------------------------------------------------- no metric product in


def test_visual_train_takes_no_metric_dataset(tmp_path, synthetic):
    """§5.1 5: a metric dataset is neither a frame set nor an SfM. Given as either, ``visual
    train`` refuses it (2) before anything is written, and the dataset is left as it is."""
    ds = synthetic.dataset_dir
    before = _listing(ds)
    fs, sfm = build_inputs(tmp_path / "inputs", "image_set", source="folder")
    cases = [
        ((ds, ds), f"{ds}: not a frame set artifact (no frameset.json)"),
        ((ds, sfm), f"{ds}: not a frame set artifact (no frameset.json)"),
        ((fs, ds), f"{ds}: not an SfM artifact (no sfm.json)"),
    ]
    for i, ((a, b), want) in enumerate(cases):
        out = tmp_path / f"out{i}"
        res = runner.invoke(
            app, ["visual", "train", str(a), str(b), str(out), "--profile", "preview"]
        )
        assert res.exit_code == 2 and res.exit_code != 1, res.output
        assert "".join(want.split()) in "".join(res.output.split())
        assert "CUDA" not in res.output
        assert not out.exists()
    assert _listing(ds) == before
