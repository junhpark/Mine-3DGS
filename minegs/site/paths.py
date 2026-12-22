"""Path rules of Phase 10 inputs (docs/PHASE10_CONTRACT.md AD-26, AD-27, §6.1, §8.2, P10-T27, P10-T33).

* :func:`refuse_visual_tree` (AD-26): an input path whose own directory or any ancestor directory
  directly holds ``visual.json``, ``visual_export.json`` or ``export.json`` is inside a Phase 8/9
  output tree and is refused.
* :func:`refuse_phase9_workdir` (P10-T27, §8.2 ``phase9_visual_workdir``): a frame set or SfM
  directory inside a Phase 9 visual WORKDIR is refused. A WORKDIR is an ancestor ``A`` with
  ``A/visual/<id>/visual.json``, or (M1a reading, PO 확인) one that holds Phase 9's write lock
  ``.minegs-write.lock``, which a WORKDIR gets before its first stage, so a run stopped after
  SfM is refused too.
* :func:`resolve_site_path` (AD-27): a path written in site.yaml is relative to the site.yaml
  directory or absolute POSIX; Windows drive and UNC paths, a leading ``~``, control characters,
  leading or trailing spaces and backslashes are refused, with the WSL2 ``/mnt/<drive>/…`` form
  named for a drive path.

Both tree predicates look at the lexical absolute path and at the resolved one (symlinks
followed), so a link into a Phase 8/9 tree is refused like the tree itself.
"""

from __future__ import annotations

import os
import re
from pathlib import Path, PurePosixPath

from minegs.core.errors import ContractError

#: AD-26: the record files that mark a Phase 8 export tree or a Phase 9 visual tree. They are
#: the names of ``minegs.visual.records.VISUAL_FILE`` and ``minegs.viz.export.EXPORT_FILE``
#: (Phase 9 V2's ``visual_export.json`` has no constant yet); a test pins them to those.
VISUAL_TREE_FILES: tuple[str, ...] = ("visual.json", "visual_export.json", "export.json")
#: A Phase 9 visual WORKDIR: ``visual/<id>/visual.json`` (``minegs.visual.run.VISUAL_DIR``) and
#: the write lock it takes first (``minegs.visual.lock.LOCK_FILE``).
PHASE9_VISUAL_DIR = "visual"
PHASE9_VISUAL_FILE = "visual.json"
PHASE9_LOCK_FILE = ".minegs-write.lock"

_DRIVE = re.compile(r"^[A-Za-z]:")
_CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f]")


def _directories(path: Path) -> list[Path]:
    """The directory *path* is (or the one holding it) and its ancestors, lexical and resolved."""
    out: list[Path] = []
    for p in (Path(os.path.abspath(path)), Path(path).resolve()):
        start = p if p.is_dir() else p.parent
        for d in (start, *start.parents):
            if d not in out:
                out.append(d)
    return out


def visual_tree_marker(path: str | Path) -> Path | None:
    """The first Phase 8/9 tree record (AD-26) in *path*'s directory or an ancestor, if any."""
    try:
        for d in _directories(Path(path)):
            for name in VISUAL_TREE_FILES:
                if os.path.lexists(d / name):
                    return d / name
    except OSError as e:
        raise ContractError(f"cannot inspect {path} for Phase 8/9 output trees: {e}") from None
    return None


def phase9_workdir_marker(path: str | Path) -> Path | None:
    """The file that makes an ancestor of *path* (or *path* itself) a Phase 9 WORKDIR, if any."""
    try:
        for d in _directories(Path(path)):
            lock = d / PHASE9_LOCK_FILE
            if os.path.lexists(lock):
                return lock
            visual = d / PHASE9_VISUAL_DIR
            if visual.is_dir():
                for run in sorted(visual.iterdir()):
                    if os.path.lexists(run / PHASE9_VISUAL_FILE):
                        return run / PHASE9_VISUAL_FILE
    except OSError as e:
        raise ContractError(f"cannot inspect {path} for a Phase 9 WORKDIR: {e}") from None
    return None


def refuse_visual_tree(path: str | Path, what: str) -> None:
    """AD-26: refuse *path* when it lies inside a Phase 8/9 output tree."""
    marker = visual_tree_marker(path)
    if marker is not None:
        raise ContractError(
            f"{what} {path} is inside a Phase 8/9 output tree ({marker} is there); Phase 10 does "
            "not read from such a tree (docs/PHASE10_CONTRACT.md AD-26)"
        )


def refuse_phase9_workdir(path: str | Path, what: str) -> None:
    """P10-T27: refuse a frame set or SfM directory that lies inside a Phase 9 visual WORKDIR."""
    marker = phase9_workdir_marker(path)
    if marker is not None:
        raise ContractError(
            f"phase9_visual_workdir: {what} {path} is inside a Phase 9 visual WORKDIR ({marker} is "
            "there). A visual run's frame set and SfM are NOT METRIC and are not tag inputs; "
            "build the frame set and SfM with `minegs ingest video frameset` and `minegs ingest "
            "video sfm` outside it (docs/PHASE10_CONTRACT.md §8.2, P10-T27)"
        )


def resolve_site_path(raw: object, base_dir: str | Path, what: str) -> Path:
    """AD-27: the absolute path that *raw* (a site.yaml path value) names.

    A relative path is taken against *base_dir* (the site.yaml directory), never against the
    current directory, so the answer is the same from any working directory (P10-T33).
    """
    if not isinstance(raw, str) or raw == "":
        raise ContractError(f"{what}: a path is a non-empty string")
    if _CONTROL.search(raw):
        raise ContractError(f"{what}: the path {raw!r} holds a control character")
    if raw != raw.strip():
        raise ContractError(f"{what}: the path {raw!r} starts or ends with a space")
    if _DRIVE.match(raw):
        rest = raw[2:].replace("\\", "/").lstrip("/")
        raise ContractError(
            f"{what}: {raw!r} is a Windows drive path; minegs runs under WSL2 and reads the same "
            f"place as /mnt/{raw[0].lower()}/{rest} (docs/PHASE10_CONTRACT.md AD-27)"
        )
    if raw.startswith(("\\\\", "//")):
        raise ContractError(
            f"{what}: {raw!r} is a network (UNC) path; copy the data to the WSL2 disk or a "
            "/mnt/<drive>/… folder and give that path (docs/PHASE10_CONTRACT.md AD-27)"
        )
    if raw.startswith("~"):
        raise ContractError(
            f"{what}: {raw!r} starts with '~', which is not expanded; give an absolute path or "
            "one relative to the site.yaml folder"
        )
    if "\\" in raw:
        raise ContractError(
            f"{what}: {raw!r} holds a backslash; write the path with '/' (POSIX), relative to "
            "the site.yaml folder or absolute"
        )
    if PurePosixPath(raw).is_absolute():
        return Path(raw)
    return Path(os.path.abspath(base_dir)) / raw


__all__ = [
    "PHASE9_LOCK_FILE",
    "PHASE9_VISUAL_DIR",
    "PHASE9_VISUAL_FILE",
    "VISUAL_TREE_FILES",
    "phase9_workdir_marker",
    "refuse_phase9_workdir",
    "refuse_visual_tree",
    "resolve_site_path",
    "visual_tree_marker",
]
