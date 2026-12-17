"""The training gate of the visual path: ``visual/<visual_id>/`` (docs/PHASE9_CONTRACT.md §4.2,
§5.3, AD-4, AD-9, AD-10).

``train_visual(frameset_dir, sfm_dir, out_root, profile=…)`` trains the pinned upstream gsplat
trainer (v1.5.3 ``examples/simple_trainer.py``) on a frame set and its SfM reconstruction and
writes one visual run, NOT METRIC: the model stays in the SfM's own coordinates
(``SFM_INTERNAL``, arbitrary scale) and its record says ``metric: false`` (AD-2).

It is split in two so that ``visual run`` can judge its train stage inside the ``visual/`` lock:

* ``prepare_visual_training`` reads and checks, and writes nothing. In order: the profile name;
  the frame set (never a ``.partial`` one, AD-10; ``check_frameset``); the SfM (never a
  ``.partial`` one either) bound to it (``check_sfm`` with the frame set's
  ``images_sha256``, then equal ``frameset_id``, §5.3 1); the data factor of the frame set's
  kind (§5.7); the SfM model itself (§5.3 2) and the camera sizes against the factor (§5.3 5);
  the display up axis (§5.6). For the native trainer only, then: CUDA (``NoGpuError``, §5.3 9)
  and the trainer file's sha256 (§5.3 8, AD-9). Every refusal comes before anything exists.
* ``run_prepared_training`` writes, under the caller's write lock of ``out_root`` (§4.1):
  everything goes into ``<visual_id>.partial/`` (the trainer input, the trainer's
  ``result_dir``, its log, the labelled model, ``visual.json`` last), which is renamed to
  ``<visual_id>/`` when complete (AD-10). A handled failure (``MinegsError``, a trainer exit
  other than 0, ``KeyboardInterrupt``) copies the trainer log to ``<visual_id>.failed.log``,
  shows its last lines and removes the ``.partial``. A failed rename leaves the ``.partial``
  (the one exception, AD-10).

The trainer runs through a ``TrainerExecutor`` seam ``(argv, env, log_path) -> int``. The
native one is ``NativeTrainer`` (a child process of this interpreter, ``sys.executable``, #2
(d)). A substitute is injected from Python only (``trainer_executor=``), never by a CLI option
or an environment variable (§5.3 8, AD-3); such a run skips the CUDA and trainer-file checks,
records ``runner "substituted_<name>"`` and ``real_training_execution: false`` (AD-9).
"""

from __future__ import annotations

import os
import platform
import re
import shutil
import subprocess
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol, get_args

from pydantic import ValidationError

from minegs.core.errors import ContractError, MinegsError, NoGpuError
from minegs.core.pointcloud import read_ply
from minegs.core.provenance import make_id, sha256_file, sha256_tree_of, source_asset, stamp
from minegs.ingest.common.colmap_io import ColmapModel
from minegs.ingest.video.build import find_images
from minegs.ingest.video.models import FrameSetRecord, check_frameset, load_frameset
from minegs.ingest.video.sfm.base import MapperName
from minegs.ingest.video.sfm.models import SfmRecord, check_sfm, load_sfm
from minegs.train.backends.gsplat import (
    PINNED_GSPLAT,
    UPSTREAM_TRAINER_SHA256,
    GsplatBackend,
    _step_of,
    locate_trainer,
)
from minegs.train.profiles import Profile
from minegs.train.runner.base import _MISSING, _cfg_value, _same
from minegs.visual.lock import held_lock_fds, holds_lock, write_lock
from minegs.visual.model_ply import SFM_INTERNAL, label_sfm_internal, require_sfm_internal_ply
from minegs.visual.profiles import load_visual_profile, profile_sources, resolve_data_factor
from minegs.visual.records import (
    ARGV_DATA_DIR,
    ARGV_PYTHON,
    ARGV_RESULT_DIR,
    ARGV_TRAINER,
    PARTIAL_SUFFIX,
    SPARSE_BIN_DIR,
    SPARSE_BIN_FILES,
    VISUAL_FILE,
    VISUAL_ID_RE,
    SfmBlock,
    SourceBlock,
    VisualRunRecord,
    check_visual_tree,
)
from minegs.visual.theta import PRESET_UNVERIFIED, THETA_CAMERA_PRESET, THETA_PRESET
from minegs.visual.tools import (
    cuda_gpu_model,
    ffmpeg_version_probe,
    gsplat_version,
    torch_cuda_available,
    torch_version,
)
from minegs.visual.trainer_input import (
    build_trainer_input,
    check_divisible,
    check_sfm_model,
    rig_frames,
    verify_upstream_png_set,
)
from minegs.visual.up_axis import UpAxis, estimate_up_axis
from minegs.viz.gaussians import load_gaussians

_REF = "docs/PHASE9_CONTRACT.md"

#: ``trainer_input/`` and the trainer's ``result_dir`` inside ``<visual_id>.partial/`` (§4.2).
TRAINER_INPUT_DIR = "trainer_input"
TRAINER_DIR = "trainer"
LOG_DIR = "log"
TRAIN_LOG = "train.log"
MODEL_DIR = "model"
#: The upstream PLY folder inside ``trainer/``; removed once the model is labelled (§5.3 7).
TRAINER_PLY_DIR = "ply"
FAILED_LOG_SUFFIX = ".failed.log"
#: Lines of a failed trainer log shown on the console (§4.2 "마지막 줄들").
TAIL_LINES = 20
#: Seconds the native trainer gets to stop on an interrupt before it is killed.
TRAINER_STOP_GRACE = 10.0
#: ``VisualRunRecord.trainer.upstream`` (§4.2).
UPSTREAM_NAME = "gsplat examples/simple_trainer.py"
#: ``execution.runner`` of an injected executor is ``substituted_<name>`` (§4.2).
_EXECUTOR_NAME = re.compile(r"[A-Za-z0-9_]+")

Echo = Callable[[str], None]


# ---------------------------------------------------------------- the trainer seam


class TrainerExecutor(Protocol):
    """Runs one trainer command: ``argv`` with ``env`` added, output appended to ``log_path``
    (whose directory exists); returns the exit code."""

    name: str

    def __call__(self, argv: list[str], env: dict[str, str], log_path: Path) -> int: ...


class NativeTrainer:
    """The real trainer: a child process ``argv`` (``sys.executable`` running the upstream
    script), stdout and stderr appended to the log, this process's environment plus ``env``.

    The child shares every write lock this process holds (``held_lock_fds``, POSIX): if this
    process is killed while the trainer still writes in the ``.partial``, the lock stays taken
    until the trainer has exited too, so no other writer deletes the ``.partial`` under it
    (§4.1). On an interrupt the child gets ``TRAINER_STOP_GRACE`` seconds to stop (a terminal's
    or the launcher's SIGINT reaches its process group too) and is then killed; the interrupt is
    raised once the child is gone.
    """

    name = "native"

    def __call__(self, argv: list[str], env: dict[str, str], log_path: Path) -> int:
        pass_fds = () if os.name == "nt" else held_lock_fds()
        with open(log_path, "ab") as log:
            try:
                proc = subprocess.Popen(
                    list(argv),
                    stdin=subprocess.DEVNULL,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    env={**os.environ, **env},
                    pass_fds=pass_fds,
                )
            except OSError as e:
                raise ContractError(f"could not start the trainer {argv[:2]} ({e})") from e
            try:
                return proc.wait()
            except BaseException:
                _stop(proc)
                raise


def _stop(proc: subprocess.Popen[bytes]) -> None:
    """Give the child ``TRAINER_STOP_GRACE`` seconds, then kill it; return once it is reaped."""
    try:
        proc.wait(timeout=TRAINER_STOP_GRACE)
    except subprocess.TimeoutExpired:
        pass
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()


def _single_device() -> str:
    """``CUDA_VISIBLE_DEVICES`` for the trainer: the first entry of this process's value, else
    ``"0"`` (§5.3 6; ``train/runner/local.py`` precedent). More than one visible device makes
    gsplat spawn a rank per device."""
    visible = os.environ.get("CUDA_VISIBLE_DEVICES")
    entries = [e.strip() for e in (visible or "").split(",") if e.strip()]
    return entries[0] if entries else "0"


# ---------------------------------------------------------------- what the run was fed


@dataclass(frozen=True)
class SourceFacts:
    """``VisualRunRecord.source`` values the frame set record does not hold.

    ``visual run`` passes them (it sees SOURCE); ``visual train`` derives them from the frame set
    with ``source_facts_from_frameset``.
    """

    source_type: str
    source_tree_sha256: str | None = None
    camera_preset: str | None = None
    preset_status: str | None = None
    projection_evidence: str | None = None


def source_facts_from_frameset(rec_fs: FrameSetRecord) -> SourceFacts:
    """``visual train``'s view (it never sees SOURCE): a file SOURCE when the frame set records
    a source digest, else a directory; no tree digest (``check_frameset`` does not digest
    ``frames/``, so a value derived here would rest on unchecked content); the THETA preset only
    when the frame set's convention equals ``THETA_PRESET`` in all five fields (a source string
    alone is a free string); no projection evidence (read from SOURCE only)."""
    theta = rec_fs.pano_convention is not None and rec_fs.pano_convention == THETA_PRESET
    return SourceFacts(
        source_type="file" if rec_fs.source_sha256 else "directory",
        source_tree_sha256=None,
        camera_preset=THETA_CAMERA_PRESET if theta else None,
        preset_status=PRESET_UNVERIFIED if theta else None,
        projection_evidence=None,
    )


def tree_digest(root: str | Path) -> str:
    """The original tree digest of a directory SOURCE (§6): every ``find_images(root)`` file as
    (relative POSIX path, content sha256), sorted and hashed (``sha256_tree_of``)."""
    root = Path(root)
    return sha256_tree_of(
        {p.relative_to(root).as_posix(): sha256_file(p) for p in find_images(root)}
    )


# ---------------------------------------------------------------- prepare (writes nothing)


@dataclass
class PreparedTraining:
    """Everything ``run_prepared_training`` needs, read and checked; nothing written yet."""

    rec_fs: FrameSetRecord
    fs_dir: Path
    rec_sfm: SfmRecord
    sfm_dir: Path
    #: The SfM's digest-covered TXT model (``check_sfm_model``).
    model: ColmapModel
    #: A fresh visual profile with ``data_factor`` set to the resolved value.
    profile: Profile
    data_factor: int
    sources: list[str]
    up_axis: UpAxis
    sfm_block: SfmBlock
    #: The injected executor, or None for the native trainer.
    executor: TrainerExecutor | None
    native: bool
    runner: str
    #: The upstream trainer file (native: located and pinned; injected: the one found, if any).
    trainer_script: Path | None
    trainer_sha256: str | None
    #: The real ``torch.cuda.is_available()`` probe (None without torch), whichever trainer runs.
    torch_cuda_available: bool | None


def _mapper(rec_sfm: SfmRecord) -> str:
    """Phase 3 names an SfM backend ``[substituted_]<backend>_<mapper>``."""
    for mapper in get_args(MapperName):
        if rec_sfm.backend.endswith(f"_{mapper}"):
            return mapper
    raise ContractError(
        f"SfM {rec_sfm.sfm_id}: backend {rec_sfm.backend!r} names no mapper of "
        f"{list(get_args(MapperName))}; nothing was written"
    )


def _sfm_block(rec_fs: FrameSetRecord, rec_sfm: SfmRecord, sfm_dir: Path) -> SfmBlock:
    opts = rec_sfm.options
    try:
        return SfmBlock.model_validate(
            {
                "sfm_id": rec_sfm.sfm_id,
                "backend": rec_sfm.backend,
                "backend_version": rec_sfm.backend_version,
                "mapper": _mapper(rec_sfm),
                "model_sha256": rec_sfm.model_sha256,
                "registered_images": rec_sfm.registered_images,
                "points": rec_sfm.points,
                "real_sfm_execution": rec_sfm.real_sfm_execution,
                "options": {
                    "camera_model": opts["camera_model"],
                    "fix_intrinsics": opts["fix_intrinsics"],
                    "extra": opts["extra"],
                },
                "rig_frames": rig_frames(sfm_dir, rec_sfm, kind=rec_fs.kind),
            }
        )
    except (KeyError, ValidationError) as e:
        raise ContractError(
            f"SfM {rec_sfm.sfm_id}: its record does not give what a visual run records "
            f"({_REF} §4.2): {e}; nothing was written"
        ) from e


def _executor_name(executor: Any) -> str:
    name = getattr(executor, "name", None)
    if not callable(executor) or not isinstance(name, str) or not _EXECUTOR_NAME.fullmatch(name):
        raise ContractError(
            "an injected trainer executor is a callable (argv, env, log_path) -> int with a "
            f"name of letters, digits and '_' (got name {name!r}); nothing was written"
        )
    return name


def executor_runner(executor: TrainerExecutor | None) -> str:
    """``execution.runner`` for this executor: ``"native"`` or ``"substituted_<name>"``; an
    injected executor without a valid name is refused (nothing is written)."""
    return "native" if executor is None else f"substituted_{_executor_name(executor)}"


def require_cuda() -> bool:
    """The native trainer's CUDA precondition (§5.3 9): the probe's True, else ``NoGpuError``."""
    cuda = torch_cuda_available()
    if cuda is not True:
        why = "torch does not import here" if cuda is None else "torch.cuda.is_available() is False"
        raise NoGpuError(
            f"CUDA is not available ({why}): the native trainer needs a CUDA device "
            f"({_REF} §5.3 9); nothing was written"
        )
    return cuda


def pinned_trainer() -> tuple[Path, str]:
    """The native trainer file and its sha256: located (``MINEGS_GSPLAT_TRAINER`` or the
    installed gsplat), a file, and the pinned upstream one (§5.3 8, AD-9); else refused."""
    script = locate_trainer(require=True)
    if script is None or not script.is_file():
        raise ContractError(f"the upstream trainer {script} is not a file; nothing was written")
    sha = sha256_file(script)
    if sha != UPSTREAM_TRAINER_SHA256:
        raise ContractError(
            f"{script} hashes to {sha}, not the pinned upstream trainer "
            f"{UPSTREAM_TRAINER_SHA256} (gsplat v{PINNED_GSPLAT} examples/simple_trainer.py; "
            f"{_REF} §5.3 8, AD-9); nothing was written"
        )
    return script, sha


def _not_partial(directory: Path, what: str) -> None:
    """Refuse a ``.partial`` directory as an input (AD-10: every consumer refuses a ``.partial``).

    The directory is resolved first, so ``.``, ``<stage>.partial/images/..`` or a symlink name a
    ``.partial`` just as its own name does (as ``check_visual`` reads its argument). A crash-left
    ``frameset.partial/`` or ``sfm.partial/`` is not a result, and the next ``visual run`` on its
    WORKDIR removes it under a lock this command does not hold (§4.1).
    """
    try:
        d = directory.resolve()
    except (OSError, RuntimeError) as e:  # RuntimeError: a symlink loop before Python 3.13
        raise ContractError(
            f"{directory}: cannot resolve the path ({e}); nothing was written"
        ) from e
    if d.name.endswith(PARTIAL_SUFFIX):
        raise ContractError(
            f"{d}: a {PARTIAL_SUFFIX} directory is an unfinished write, not a {what} (AD-10); "
            "nothing was written"
        )


def prepare_visual_training(
    frameset_dir: str | Path,
    sfm_dir: str | Path,
    *,
    profile: str,
    data_factor: int | None = None,
    trainer_executor: TrainerExecutor | None = None,
) -> PreparedTraining:
    """Read and check everything a visual run needs; write nothing (see the module text)."""
    prof = load_visual_profile(profile)
    runner = executor_runner(trainer_executor)
    rec_fs, fs_dir = load_frameset(frameset_dir)
    _not_partial(fs_dir, "frame set")
    check_frameset(rec_fs, fs_dir)
    rec_sfm, sfm_root = load_sfm(sfm_dir)
    _not_partial(sfm_root, "SfM result")
    check_sfm(rec_sfm, sfm_root, images_sha256=rec_fs.images_sha256)
    if rec_sfm.frameset_id != rec_fs.frameset_id:
        raise ContractError(
            f"SfM {rec_sfm.sfm_id} was reconstructed from frame set {rec_sfm.frameset_id}, not "
            f"{rec_fs.frameset_id} ({_REF} §5.3 1); nothing was written"
        )
    factor = resolve_data_factor(rec_fs.kind, data_factor)
    model = check_sfm_model(sfm_root, rec_sfm)
    check_divisible(model, factor)
    up_axis = estimate_up_axis(model)
    prof.data_factor = factor
    sources = profile_sources(prof, factor)
    sfm_block = _sfm_block(rec_fs, rec_sfm, sfm_root)

    native = trainer_executor is None
    if native:
        cuda: bool | None = require_cuda()
        script, sha = pinned_trainer()
    else:
        cuda = torch_cuda_available()
        found = locate_trainer(require=False)
        script = found
        sha = sha256_file(found) if found is not None and found.is_file() else None
    return PreparedTraining(
        rec_fs=rec_fs,
        fs_dir=fs_dir,
        rec_sfm=rec_sfm,
        sfm_dir=sfm_root,
        model=model,
        profile=prof,
        data_factor=factor,
        sources=sources,
        up_axis=up_axis,
        sfm_block=sfm_block,
        executor=trainer_executor,
        native=native,
        runner=runner,
        trainer_script=script,
        trainer_sha256=sha,
        torch_cuda_available=cuda,
    )


# ---------------------------------------------------------------- the lock-holder's chores


def clean_stale_visual_partials(out_root: str | Path, echo: Echo = print) -> list[str]:
    """Remove every ``<visual_id>.partial/`` directly under ``out_root``; return their names.

    Precondition: the caller holds ``write_lock(out_root)``. Then no live process writes there,
    so a ``.partial`` is a dead process's leftover (§4.1, §4.2). Only real directories named
    ``visual_<YYYYMMDD>_<hex6>.partial`` are removed; anything else (``foo.partial``, a file, a
    symlink) is left alone. Each removal is printed.
    """
    root = Path(out_root)
    if not holds_lock(root):
        raise ContractError(
            f"{root}: removing an unfinished visual run needs the write lock of the directory "
            f"that holds it ({_REF} §4.1); nothing was removed"
        )
    removed: list[str] = []
    for child in sorted(root.iterdir()):
        name = child.name
        if not name.endswith(PARTIAL_SUFFIX) or child.is_symlink() or not child.is_dir():
            continue
        if not VISUAL_ID_RE.fullmatch(name[: -len(PARTIAL_SUFFIX)]):
            continue
        try:
            shutil.rmtree(child)
        except OSError as e:
            raise ContractError(f"could not remove the unfinished visual run {child} ({e})") from e
        echo(f"removed {child}: an unfinished visual run left by a process that no longer runs")
        removed.append(name)
    return removed


def _tail(path: Path, n: int) -> list[str]:
    data = path.read_bytes()
    return data.decode("utf-8", errors="replace").splitlines()[-n:]


def _keep_failed_log(partial: Path, failed: Path, echo: Echo) -> None:
    log = partial / LOG_DIR / TRAIN_LOG
    if not log.is_file():
        return
    try:
        shutil.copyfile(log, failed)
        lines = _tail(failed, TAIL_LINES)
    except OSError as e:
        echo(f"could not keep the trainer log as {failed} ({e})")
        return
    echo(f"trainer log kept as {failed}; its last {len(lines)} lines:")
    for line in lines:
        echo(line)


def _discard(partial: Path, echo: Echo) -> None:
    try:
        shutil.rmtree(partial)
    except OSError as e:
        echo(
            f"could not remove {partial} ({e}); it is not a visual run, and the next process "
            "that takes the write lock removes it"
        )


# ---------------------------------------------------------------- run (writes, under the lock)


def _source_block(prep: PreparedTraining, facts: SourceFacts) -> SourceBlock:
    rec_fs = prep.rec_fs
    want_type = "file" if rec_fs.source_sha256 else "directory"
    if facts.source_type != want_type:
        raise ContractError(
            f"frame set {rec_fs.frameset_id} was made from a {want_type} SOURCE, not a "
            f"{facts.source_type}; nothing was written"
        )
    if facts.camera_preset is not None and rec_fs.pano_convention != THETA_PRESET:
        raise ContractError(
            f"frame set {rec_fs.frameset_id} does not carry the THETA preset's convention "
            f"({_REF} §5.5); a run cannot record camera_preset {facts.camera_preset!r} for it; "
            "nothing was written"
        )
    pc = rec_fs.pano_convention
    try:
        return SourceBlock.model_validate(
            {
                "frameset_id": rec_fs.frameset_id,
                "kind": rec_fs.kind,
                "source_name": rec_fs.source_name,
                "source_sha256": rec_fs.source_sha256,
                "images_sha256": rec_fs.images_sha256,
                "source_type": facts.source_type,
                "source_tree_sha256": facts.source_tree_sha256,
                "extraction": {
                    "method": rec_fs.extraction.method,
                    "real_execution": bool(rec_fs.extraction.real_execution),
                    "fps": rec_fs.extraction.fps,
                },
                "ffmpeg_version_probe": ffmpeg_version_probe(),
                "pano_convention": None
                if pc is None
                else {
                    "az_sign": int(pc.az_sign),
                    "el_flip": bool(pc.el_flip),
                    "az_offset_deg": float(pc.az_offset_deg),
                    "source": str(pc.source),
                    "vendor": pc.vendor,
                },
                "camera_preset": facts.camera_preset,
                "preset_status": facts.preset_status,
                "projection_evidence": facts.projection_evidence,
            }
        )
    except ValidationError as e:
        raise ContractError(
            f"the source of this visual run does not fit its record ({e}); nothing was written"
        ) from e


def _flag_value_index(argv: Sequence[str], flag: str) -> int:
    at = [i for i, a in enumerate(argv) if a == flag]
    if len(at) != 1 or at[0] + 1 >= len(argv):
        raise ContractError(f"the trainer command names {flag} {len(at)} times; expected once")
    return at[0] + 1


def _check_config(ev: Any, expected: dict[str, Any]) -> None:
    """§5.3 7: the ``cfg.yml`` the trainer wrote is the configuration this run requested."""
    if ev.trainer_config_sha256 is None:
        raise ContractError(
            "the trainer left no cfg.yml, so the configuration it ran cannot be compared with "
            f"the one requested ({_REF} §5.3 7)"
        )
    cfg = dict(ev.trainer_config_full or {})
    if not cfg:
        raise ContractError("the trainer's cfg.yml could not be read as a configuration")
    differ: list[str] = []
    for key, want in sorted(expected.items()):
        got = _cfg_value(cfg, key)
        if got is _MISSING:
            differ.append(f"{key}: missing (requested {want!r})")
        elif not _same(got, want):
            differ.append(f"{key}: {got!r} (requested {want!r})")
    if differ:
        raise ContractError(
            "the trainer did not run the configuration this visual run requested — "
            + "; ".join(differ)
            + f" ({_REF} §5.3 7); no result was written"
        )


def _labelled_model(final_ply: Path, model_path: Path) -> tuple[Any, Any]:
    """Read the trainer's PLY (Gaussian property contract), label it ``SFM_INTERNAL`` into
    ``model_path`` and read that back (§5.3 7). Returns (upstream set, labelled set)."""
    try:
        raw = load_gaussians(final_ply)
    except (ValueError, KeyError, IndexError, UnicodeDecodeError) as e:
        raise ContractError(f"{final_ply}: not readable as a Gaussian model ({e})") from e
    label_sfm_internal(final_ply, model_path)
    require_sfm_internal_ply(model_path)
    pc_frame = read_ply(model_path).frame
    gs = load_gaussians(model_path)
    if pc_frame != SFM_INTERNAL or gs.frame != SFM_INTERNAL:
        raise ContractError(
            f"{model_path}: reads as frame {pc_frame} / {gs.frame}, not {SFM_INTERNAL}"
        )
    if (len(gs), gs.sh_degree, gs.payload_sha256) != (
        len(raw),
        raw.sh_degree,
        raw.payload_sha256,
    ):
        raise ContractError(
            f"{model_path}: the labelled model does not hold the trainer's Gaussians unchanged"
        )
    return raw, gs


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def run_prepared_training(
    prep: PreparedTraining,
    out_root: str | Path,
    *,
    source: SourceFacts | None = None,
    echo: Echo = print,
) -> tuple[VisualRunRecord, Path]:
    """Write one visual run under ``out_root``; return its record and directory.

    Precondition: the caller holds ``write_lock(out_root)`` and has removed stale partials
    (``clean_stale_visual_partials``). ``source`` defaults to ``source_facts_from_frameset``.
    """
    out = Path(out_root).absolute()
    if not holds_lock(out):
        raise ContractError(
            f"{out}: a visual run is written only by the holder of that directory's write lock "
            f"({_REF} §4.1); nothing was written"
        )
    source_block = _source_block(prep, source or source_facts_from_frameset(prep.rec_fs))

    visual_id = make_id("visual")
    final = out / visual_id
    partial = out / f"{visual_id}{PARTIAL_SUFFIX}"
    for p in (final, partial):
        if p.exists() or p.is_symlink():
            raise ContractError(
                f"{p} already exists; a visual run is written once, into a new directory "
                "(AD-10); nothing was written"
            )
    try:
        partial.mkdir()
    except OSError as e:
        raise ContractError(f"cannot create {partial} ({e}); nothing was written") from e

    try:
        try:
            rec = _train_into(prep, partial, visual_id, source_block)
        except OSError as e:
            raise ContractError(f"{partial}: cannot write the visual run ({e})") from e
        if final.exists() or final.is_symlink():
            raise ContractError(f"{final} already exists; a visual run is written once (AD-10)")
    except (MinegsError, KeyboardInterrupt):
        _keep_failed_log(partial, out / f"{visual_id}{FAILED_LOG_SUFFIX}", echo)
        _discard(partial, echo)
        raise
    try:
        os.replace(partial, final)
    except OSError as e:
        raise ContractError(
            f"could not rename {partial} to {final} ({e}); {partial} is left in place and is "
            "not a visual run; the next process that takes the write lock removes it (AD-10)"
        ) from e
    return rec, final


def _train_into(
    prep: PreparedTraining, partial: Path, visual_id: str, source_block: SourceBlock
) -> VisualRunRecord:
    rec_fs, rec_sfm, prof, factor = prep.rec_fs, prep.rec_sfm, prep.profile, prep.data_factor
    ti = partial / TRAINER_INPUT_DIR
    result = partial / TRAINER_DIR
    facts = build_trainer_input(ti, prep.fs_dir, rec_fs, prep.model, rec_sfm, factor)

    backend = GsplatBackend()
    cmd = backend.build_command(
        ti, result, prof, trainer=prep.trainer_script, check_trainer=prep.native
    )
    if cmd.trainer.get("entrypoint") != "upstream" or cmd.argv[:1] != ["python"]:
        raise ContractError(
            f"the trainer command is not upstream's script run by python ({cmd.argv[:3]}); a "
            f"visual run trains upstream as it is ({_REF} AD-4)"
        )
    argv = [sys.executable, *cmd.argv[1:]]
    i_data = _flag_value_index(argv, "--data_dir")
    i_result = _flag_value_index(argv, "--result_dir")
    if Path(argv[i_data]) != ti or Path(argv[i_result]) != result:
        raise ContractError(
            f"the trainer command reads {argv[i_data]} and writes {argv[i_result]}, not this "
            f"run's {ti} and {result} ({_REF} §5.3 6)"
        )
    device = _single_device()
    env = {**cmd.env, "CUDA_VISIBLE_DEVICES": device}

    executor = prep.executor if prep.executor is not None else NativeTrainer()
    log_path = partial / LOG_DIR / TRAIN_LOG
    log_path.parent.mkdir()
    started_at = _now()
    code = executor(list(argv), dict(env), log_path)
    finished_at = _now()
    if isinstance(code, bool) or not isinstance(code, int):
        raise ContractError(f"the trainer executor returned {code!r}, not an exit code")
    if code != 0:
        raise ContractError(f"the trainer exited with code {code}; no result was written")

    names = [e.name for e in rec_fs.images]
    if facts.downscale.get("mode") == "upstream_resize_from_jpg":
        verify_upstream_png_set(ti, factor, names)

    ev = backend.collect_evidence(result, prof)
    expected = {
        **cmd.expected_config,
        "disable_viewer": True,
        "save_ply": True,
        "ply_steps": list(prof.backend_args["ply_steps"]),
        "data_dir": str(ti),
        "result_dir": str(result),
    }
    _check_config(ev, expected)
    final_ply = ev.final_model
    if final_ply is None:
        raise ContractError(
            f"the trainer wrote no PLY under {result / TRAINER_PLY_DIR}; there is no model "
            f"({_REF} §5.3 7)"
        )
    want_step = int(prof.max_steps) - 1
    if _step_of(final_ply.name) != want_step:
        raise ContractError(
            f"the trainer's last PLY is {final_ply.name}, not point_cloud_{want_step}.ply: the "
            f"run did not reach its last step ({_REF} §5.3 7)"
        )
    model_path = partial / MODEL_DIR / f"{visual_id}.ply"
    _, gs = _labelled_model(final_ply, model_path)
    try:
        shutil.rmtree(result / TRAINER_PLY_DIR)
    except OSError as e:
        raise ContractError(
            f"could not remove {result / TRAINER_PLY_DIR} ({e}): an unlabelled PLY would stay "
            f"in the visual tree ({_REF} §5.3 7, AD-2); no result was written"
        ) from e

    gsplat = gsplat_version()
    cuda = prep.torch_cuda_available
    real = (
        prep.native
        and prep.trainer_sha256 == UPSTREAM_TRAINER_SHA256
        and gsplat == PINNED_GSPLAT
        and cuda is True
        and code == 0
    )
    rec_argv = list(argv)
    rec_argv[0], rec_argv[1] = ARGV_PYTHON, ARGV_TRAINER
    rec_argv[i_data], rec_argv[i_result] = ARGV_DATA_DIR, ARGV_RESULT_DIR
    probe = source_block.ffmpeg_version_probe
    tools = {
        k: v
        for k, v in (("gsplat", gsplat), ("torch", torch_version()), ("ffmpeg", probe))
        if v is not None
    }
    params = {
        "frameset_id": rec_fs.frameset_id,
        "sfm_id": rec_sfm.sfm_id,
        "profile": prof.name,
        "max_steps": int(prof.max_steps),
        "data_factor": factor,
        "runner": prep.runner,
    }
    try:
        rec = VisualRunRecord(
            visual_id=visual_id,
            created_at=_now(),
            source=source_block,
            sfm=prep.sfm_block,
            trainer_input=facts.block(),
            trainer={
                "upstream": UPSTREAM_NAME,
                "gsplat_version": gsplat,
                "upstream_trainer_sha256": prep.trainer_sha256,
                "preset": "default",
                "profile": {
                    "name": prof.name,
                    "max_steps": int(prof.max_steps),
                    "data_factor": factor,
                    "sources": list(prep.sources),
                },
                "argv": rec_argv,
                "interpreter": {
                    "route": "same_interpreter",
                    "python_version": platform.python_version(),
                },
                "env": {"CUDA_VISIBLE_DEVICES": device},
                "cfg_yml_sha256": ev.trainer_config_sha256,
                "config_matches_request": True,
                "normalize_world_space": False,
                "viewer_disabled": True,
                "masks_used_by_trainer": False,
            },
            execution={
                "real_training_execution": bool(real),
                "runner": prep.runner,
                "gpu_model": cuda_gpu_model() if prep.native else None,
                "torch_cuda_available": cuda,
                "exit_code": 0,
                "started_at": started_at,
                "finished_at": finished_at,
            },
            model={
                "path": f"{MODEL_DIR}/{visual_id}.ply",
                "sha256": sha256_file(model_path),
                "size_bytes": model_path.stat().st_size,
                "gaussian_count": len(gs),
                "sh_degree": gs.sh_degree,
                "frame_comment": SFM_INTERNAL,
            },
            display=prep.up_axis.display_block(),
            provenance=stamp(
                params,
                parents=[rec_fs.frameset_id, rec_sfm.sfm_id],
                assets=[
                    source_asset(partial / SPARSE_BIN_DIR / n, rel_to=partial)
                    for n in SPARSE_BIN_FILES
                ],
                tools=tools,
            ),
        )
    except ValidationError as e:
        raise ContractError(f"the visual run does not fit its record ({e})") from e
    check_visual_tree(partial, rec)
    rec.save(partial / VISUAL_FILE)
    return rec


# ---------------------------------------------------------------- the gate


def train_visual(
    frameset_dir: str | Path,
    sfm_dir: str | Path,
    out_root: str | Path,
    *,
    profile: str,
    data_factor: int | None = None,
    trainer_executor: TrainerExecutor | None = None,
    source: SourceFacts | None = None,
    echo: Echo = print,
) -> tuple[VisualRunRecord, Path]:
    """``visual train``: always a new ``<out_root>/<visual_id>/`` (§6), under ``out_root``'s
    write lock (§4.1). Every refusal of ``prepare_visual_training`` comes before ``out_root`` is
    created."""
    prep = prepare_visual_training(
        frameset_dir,
        sfm_dir,
        profile=profile,
        data_factor=data_factor,
        trainer_executor=trainer_executor,
    )
    out = Path(out_root).absolute()
    try:
        out.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        raise ContractError(f"cannot create {out} ({e}); nothing was written") from e
    with write_lock(out):
        clean_stale_visual_partials(out, echo)
        return run_prepared_training(prep, out, source=source, echo=echo)


__all__ = [
    "FAILED_LOG_SUFFIX",
    "LOG_DIR",
    "MODEL_DIR",
    "TAIL_LINES",
    "TRAINER_DIR",
    "TRAINER_INPUT_DIR",
    "TRAINER_PLY_DIR",
    "TRAINER_STOP_GRACE",
    "TRAIN_LOG",
    "UPSTREAM_NAME",
    "NativeTrainer",
    "PreparedTraining",
    "SourceFacts",
    "TrainerExecutor",
    "clean_stale_visual_partials",
    "executor_runner",
    "pinned_trainer",
    "prepare_visual_training",
    "require_cuda",
    "run_prepared_training",
    "source_facts_from_frameset",
    "train_visual",
    "tree_digest",
]
