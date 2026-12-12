"""``minegs gate preflight``: what each real-data gate needs, checked on this machine first.

Every check here only looks. It reads the environment and package metadata, imports torch to
ask it about CUDA, and runs a few local probes with a timeout: ``nvidia-smi -L`` and
``nvidia-smi --query-gpu=index,compute_cap``, the ``colmap`` banner, and ``rclone listremotes``
(the local rclone config, no remote is contacted). ffmpeg and docker are looked up on PATH only.
It never pulls an image, starts a container, calls a provider or writes anything but the report
it is asked for. A secret's *presence* may be reported; its value never is. Of ``sync.remote``
only an existing mount directory is shown in full and an rclone remote only as its ``name:``;
anything else is not shown (a connection-string remote carries credentials inline).

The gate list and what each needs come from docs/GATES.md (and the phase runbooks it points
to). A check that cannot decide says so (``unknown``) rather than passing, and ``unknown`` is
not ready.
"""

from __future__ import annotations

import importlib.metadata
import importlib.util
import os
import re
import shutil
import subprocess
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from minegs.core.errors import ContractError

OK, MISSING, UNKNOWN, INFO = "ok", "missing", "unknown", "info"

#: A plain release number. Anything else (``rc``, ``dev``, ``post``, ``+local``) is not
#: compared: a pre-release of the lower bound sorts *below* it, and guessing is not checking.
_PLAIN_VERSION = re.compile(r"^(\d+)\.(\d+)(?:\.(\d+))?\Z")
#: The probes are local commands; one that hangs is a machine problem, not a reason to hang.
PROBE_TIMEOUT_S = 30


@dataclass
class Check:
    name: str
    status: str
    detail: str
    remedy: str = ""


@dataclass
class GateReport:
    gate: str
    title: str
    checks: list[Check] = field(default_factory=list)

    @property
    def ready(self) -> bool:
        return all(c.status in (OK, INFO) for c in self.checks)


# ---------------------------------------------------------------- individual checks


def _findable(mod: str) -> bool:
    """Whether ``mod`` can be found; a broken install (``find_spec`` raising) cannot."""
    try:
        return importlib.util.find_spec(mod) is not None
    except (ImportError, ValueError):
        return False


def _plain(v: str) -> tuple[int, int, int] | None:
    m = _PLAIN_VERSION.match(v or "")
    if m is None:
        return None
    major, minor, patch = m.groups()
    return int(major), int(minor), int(patch or 0)


def _pinned_range(
    dist: str,
    extra: str,
    purpose: str,
    lo: tuple[int, int, int],
    hi: tuple[int, int, int],
    spec: str,
) -> Check:
    """``dist`` importable and inside the pyproject pin ``spec`` (``lo <= v < hi``)."""
    name = f"python:{dist}"
    if not _findable(dist):
        return Check(
            name, MISSING, f"{dist} is not importable ({purpose})", f"pip install 'minegs[{extra}]'"
        )
    try:
        v = importlib.metadata.version(dist)
    except importlib.metadata.PackageNotFoundError:
        return Check(
            name,
            UNKNOWN,
            f"{dist} imports but its distribution version is not recorded",
            f"pip install 'minegs[{extra}]'",
        )
    parts = _plain(v)
    if parts is None:
        return Check(
            name,
            UNKNOWN,
            f"{dist} {v}: not a plain release number, so it is not compared with {spec}",
            f"pip install '{dist}{spec}'",
        )
    if not lo <= parts < hi:
        return Check(name, MISSING, f"{dist} {v}, pinned {spec}", f"pip install '{dist}{spec}'")
    return Check(name, OK, f"{dist} {v}")


def check_pye57() -> Check:
    name = "python:pye57"
    if not _findable("pye57"):
        return Check(
            name,
            MISSING,
            "pye57 is not importable (reading E57 files)",
            "pip install 'minegs[e57]'",
        )
    try:
        version = importlib.metadata.version("pye57")
    except importlib.metadata.PackageNotFoundError:
        version = "unknown version"
    return Check(name, OK, f"pye57 {version}")


def check_viser() -> Check:
    """The Phase 8 viewer was written against viser 1.1.x (``minegs[viz]`` pins >=1.1.1,<1.2)."""
    c = _pinned_range(
        "viser", "viz", "the human review viewer", (1, 1, 1), (1, 2, 0), ">=1.1.1,<1.2"
    )
    if c.status == MISSING and "pinned" in c.detail:
        c.detail += "; the viewer's signatures were read from 1.1.1"
    return c


def check_zstandard() -> Check:
    return _pinned_range(
        "zstandard",
        "export",
        ".spz version 4 export (zstd streams)",
        (0, 25, 0),
        (1, 0, 0),
        ">=0.25,<1",
    )


def check_nvidia() -> Check:
    from minegs.train.runner.base import cuda_available

    if cuda_available():
        return Check("gpu:nvidia-smi", OK, "nvidia-smi lists a device")
    return Check(
        "gpu:nvidia-smi", MISSING, "no NVIDIA device visible (nvidia-smi -L)", "run on a CUDA host"
    )


def check_single_device(runner_config: Any | None) -> Check:
    """The local runner trains on exactly one GPU (``single_device_index``), on both routes."""
    from minegs.train.runner.base import RunnerConfig, single_device_index

    gpus = (runner_config or RunnerConfig()).gpus
    try:
        idx = single_device_index(gpus)
    except ContractError as e:
        return Check("config:gpus", MISSING, str(e), "write gpus: device=<n>")
    return Check("config:gpus", OK, f"one device, index {idx}")


def check_gpu_arch(runner_config: Any | None) -> Check:
    """The device the docker route will use, against the architectures the image is built for.

    Asked of the driver (``nvidia-smi --query-gpu=index,compute_cap``), so no host torch is
    needed. A driver too old to report ``compute_cap`` leaves this ``unknown``: the docker route
    refuses the same mismatch at training time, but this command does not guess.
    """
    from minegs.train.runner.base import RunnerConfig, single_device_index

    rc = runner_config or RunnerConfig()
    name = "gpu:architecture"
    try:
        idx = single_device_index(rc.gpus)
    except ContractError:
        return Check(name, UNKNOWN, "which device will train is not decided (see config:gpus)")
    if shutil.which("nvidia-smi") is None:
        return Check(name, UNKNOWN, "nvidia-smi is not on PATH", "run on a CUDA host")
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=index,compute_cap", "--format=csv,noheader"],
            capture_output=True,
            text=True,
            timeout=PROBE_TIMEOUT_S,
            check=False,
            stdin=subprocess.DEVNULL,
            encoding="utf-8",
            errors="replace",
        )
    except (OSError, subprocess.SubprocessError) as e:
        return Check(name, UNKNOWN, f"nvidia-smi could not be asked for compute_cap: {e}")
    caps: dict[str, str] = {}
    for line in out.stdout.splitlines() if out.returncode == 0 else []:
        i, _, cap = (x.strip() for x in line.partition(","))
        if i.isdigit() and re.fullmatch(r"\d+\.\d+", cap):
            caps[i] = cap
    if idx not in caps:
        return Check(
            name,
            UNKNOWN,
            f"nvidia-smi did not report the compute capability of device {idx} "
            f"(exit {out.returncode})",
            f"confirm by hand that device {idx} is one of {list(rc.cuda_archs)}",
        )
    if caps[idx] not in rc.cuda_archs:
        return Check(
            name,
            MISSING,
            f"device {idx} has compute capability {caps[idx]}, which the image is not built for "
            f"({list(rc.cuda_archs)})",
            "use a GPU the image is compiled for, or rebuild the image for it",
        )
    return Check(name, OK, f"device {idx}: compute capability {caps[idx]}")


def check_torch_cuda() -> Check:
    """Torch on *this* interpreter (the native trainer and the 1B renderer import it here)."""
    name = "python:torch+cuda"
    remedy = "install the CUDA torch the GPU image pins (docker/Dockerfile.gpu)"
    if not _findable("torch"):
        return Check(name, MISSING, "torch is not importable here", remedy)
    try:
        import torch
    except (ImportError, OSError) as e:
        return Check(name, MISSING, f"torch is installed but does not import: {e}", remedy)
    if not torch.cuda.is_available():
        return Check(
            name,
            MISSING,
            f"torch {torch.__version__} sees no CUDA device",
            "install a CUDA build of torch on a CUDA host",
        )
    n = torch.cuda.device_count()
    caps = [".".join(map(str, torch.cuda.get_device_capability(i))) for i in range(n)]
    return Check(name, OK, f"torch {torch.__version__}, {n} device(s), capability {caps}")


def check_gsplat_host() -> Check:
    """Depth rendering (1B) and promotion compare the run's recorded gsplat with the pin, and
    the native trainer imports this one; ``[train]`` alone does not guarantee the pin."""
    from minegs.train.backends.gsplat import PINNED_GSPLAT

    try:
        v = importlib.metadata.version("gsplat")
    except importlib.metadata.PackageNotFoundError:
        return Check(
            "python:gsplat",
            MISSING,
            f"gsplat is not installed (pinned {PINNED_GSPLAT})",
            f"pip install gsplat=={PINNED_GSPLAT} (against the CUDA torch)",
        )
    if v != PINNED_GSPLAT:
        return Check(
            "python:gsplat",
            MISSING,
            f"gsplat {v} is installed, pinned {PINNED_GSPLAT}",
            f"pip install gsplat=={PINNED_GSPLAT}",
        )
    return Check("python:gsplat", OK, f"gsplat {v} (pinned)")


def check_native_trainer() -> Check:
    from minegs.train.backends.gsplat import (
        TRAINER_ENV,
        TRAINER_IMAGE_PATH,
        UPSTREAM_TRAINER_SHA256,
    )

    path = os.environ.get(TRAINER_ENV) or TRAINER_IMAGE_PATH
    p = Path(path)
    if not p.is_file():
        return Check(
            "trainer:simple_trainer.py",
            MISSING,
            f"{path} does not exist ({TRAINER_ENV} unset or wrong)",
            f"export {TRAINER_ENV}=<gsplat v1.5.3 checkout>/examples/simple_trainer.py",
        )
    from minegs.core.provenance import sha256_file

    try:
        sha = sha256_file(p)
    except OSError as e:
        return Check("trainer:simple_trainer.py", UNKNOWN, f"{path} cannot be read: {e}")
    if sha != UPSTREAM_TRAINER_SHA256:
        return Check(
            "trainer:simple_trainer.py",
            MISSING,
            f"{path} is not the pinned upstream trainer (sha256 {sha[:12]})",
            "check out gsplat v1.5.3 unmodified",
        )
    return Check("trainer:simple_trainer.py", OK, f"{path} (pinned sha256)")


def check_docker() -> Check:
    from minegs.train.runner.base import docker_available

    if docker_available():
        return Check("docker", OK, "docker is on PATH")
    return Check(
        "docker", MISSING, "docker is not on PATH", "install docker + nvidia-container-toolkit"
    )


def check_pinned_image(runner_config: Any | None) -> Check:
    from minegs.train.runner.base import require_pinned_image

    if runner_config is None:
        return Check(
            "image:pinned",
            MISSING,
            "no runner config given (--config)",
            "pass the runner config whose image will train",
        )
    try:
        digest = require_pinned_image(runner_config.image)
    except ContractError as e:
        return Check(
            "image:pinned", MISSING, str(e), "build, push and pin the GPU image (docs/GATES.md §1)"
        )
    return Check("image:pinned", OK, f"{runner_config.image.split('@')[0]}@{digest[:19]}…")


def check_colmap() -> Check:
    from minegs.ingest.video.sfm.base import MIN_COLMAP, colmap_version

    if shutil.which("colmap") is None:
        return Check("colmap", MISSING, "colmap is not on PATH", "install COLMAP >= 4.0")
    v = colmap_version()
    want = ".".join(map(str, MIN_COLMAP))
    if v is None:
        return Check(
            "colmap",
            UNKNOWN,
            "colmap is on PATH but its version could not be read",
            f"confirm COLMAP >= {want} by hand",
        )
    if v < MIN_COLMAP:
        return Check(
            "colmap",
            MISSING,
            f"COLMAP {'.'.join(map(str, v))} < {want}",
            f"install COLMAP >= {want}",
        )
    return Check("colmap", OK, f"COLMAP {'.'.join(map(str, v))}")


def check_ffmpeg(video_only: bool = False) -> Check:
    """ffmpeg extracts frames from video; a photo set does not need it (PHASE3_ACCEPTANCE)."""
    if shutil.which("ffmpeg") is not None:
        return Check("ffmpeg", OK, "ffmpeg is on PATH")
    if video_only:
        return Check(
            "ffmpeg",
            INFO,
            "ffmpeg is not on PATH; needed only when frames are extracted from video",
            "install ffmpeg before a video input",
        )
    return Check("ffmpeg", MISSING, "ffmpeg is not on PATH", "install ffmpeg")


def check_runpod_sdk() -> Check:
    return _pinned_range(
        "runpod", "runpod", "the RunPod provider seam", (1, 12, 0), (1, 13, 0), ">=1.12,<1.13"
    )


def check_runpod_key() -> Check:
    """The same test ``require_api_key`` applies (blank is unset). The value is not shown."""
    from minegs.train.remote.secrets import API_KEY_ENV

    if (os.environ.get(API_KEY_ENV) or "").strip():
        return Check("secret:" + API_KEY_ENV, OK, f"{API_KEY_ENV} is set (value not shown)")
    return Check(
        "secret:" + API_KEY_ENV,
        MISSING,
        f"{API_KEY_ENV} is not set",
        f"export {API_KEY_ENV}=... in this shell (never in a file)",
    )


def _rclone_remote(remote: str) -> Check:
    """An ``rclone`` ``name:path`` the runner would accept, and a ``name`` rclone knows."""
    from minegs.train.remote.store import _RCLONE_REMOTE

    name = "config:sync.remote"
    if not _RCLONE_REMOTE.match(remote):
        return Check(
            name,
            MISSING,
            "sync.remote is neither an absolute mount path nor an rclone remote:path "
            "(value not shown)",
            "give the volume's mount path, or a remote configured with `rclone config`",
        )
    label = remote.split(":", 1)[0] + ":"
    exe = shutil.which("rclone")
    if exe is None:
        return Check(
            name, MISSING, f"rclone remote {label}…; rclone is not on PATH", "install rclone"
        )
    try:
        out = subprocess.run(
            [exe, "listremotes", "--ask-password=false"],
            capture_output=True,
            text=True,
            timeout=PROBE_TIMEOUT_S,
            check=False,
            stdin=subprocess.DEVNULL,
            encoding="utf-8",
            errors="replace",
        )
    except (OSError, subprocess.SubprocessError) as e:
        return Check(name, UNKNOWN, f"rclone listremotes could not run: {type(e).__name__}")
    if out.returncode != 0:
        return Check(
            name,
            UNKNOWN,
            f"rclone listremotes failed (exit {out.returncode}); remote {label} not checked",
            "an encrypted rclone config needs RCLONE_CONFIG_PASS in this shell",
        )
    if label not in {ln.strip() for ln in out.stdout.splitlines()}:
        return Check(
            name,
            MISSING,
            f"rclone has no remote {label} configured",
            "configure it with `rclone config` (the volume's S3 endpoint)",
        )
    return Check(name, OK, f"rclone remote {label}… is configured (not contacted)")


def check_runpod_config(runner_config: Any | None) -> list[Check]:
    """What ``RunPodRunner`` refuses before any cost, reported item by item."""
    if runner_config is None or runner_config.runner != "runpod":
        given = "" if runner_config is None else f" (the one given names {runner_config.runner!r})"
        return [
            Check(
                "config:runpod",
                MISSING,
                f"no RunPod runner config given (--config){given}",
                "pass configs/runner/runpod.yaml filled in",
            )
        ]
    from minegs.train.remote.layout import safe_id, safe_mount
    from minegs.train.runner.runpod import RunPodRunner

    rc = runner_config
    out: list[Check] = []

    def item(name: str, test: Callable[[], Any], remedy: str, ok: str = "set") -> None:
        try:
            test()
        except ContractError as e:
            out.append(Check(name, MISSING, str(e), remedy))
        else:
            out.append(Check(name, OK, ok))

    if not rc.network_volume_id:
        out.append(
            Check(
                "config:network_volume_id",
                MISSING,
                "network_volume_id is null",
                "create a network volume and set its id",
            )
        )
    else:
        item(
            "config:network_volume_id",
            lambda: safe_id(rc.network_volume_id, "network_volume_id"),
            "use the volume id RunPod shows",
        )
    item(
        "config:volume_mount", lambda: safe_mount(rc.volume_mount), "an absolute path other than /"
    )

    def one_gpu() -> None:
        if rc.gpu_count != 1:
            raise ContractError(f"gpu_count={rc.gpu_count}: a run trains on exactly one GPU")

    def gpu_types() -> None:
        if not rc.gpu_types:
            raise ContractError("gpu_types is empty: name the RunPod GPU type(s) to request")

    def archs() -> None:
        if not rc.cuda_archs:
            raise ContractError("cuda_archs is empty: the image's architectures are needed")

    item("config:gpu_count", one_gpu, "gpu_count: 1", ok="1")
    item("config:gpu_types", gpu_types, "list the GPU type(s)", ok=", ".join(rc.gpu_types or []))
    item("config:cuda_archs", archs, "the image's TORCH_CUDA_ARCH_LIST")

    remote = (rc.sync or {}).get("remote")
    if not isinstance(remote, str) or not remote or "VOLUME_ID" in remote:
        out.append(
            Check(
                "config:sync.remote",
                MISSING,
                "sync.remote is unset, not a string, or still the VOLUME_ID placeholder",
                "set an rclone remote for the volume's S3 endpoint, or its mount path",
            )
        )
    elif remote.startswith("/"):
        if Path(remote).is_dir():
            out.append(Check("config:sync.remote", OK, f"mounted path {remote}"))
        else:
            out.append(
                Check(
                    "config:sync.remote",
                    MISSING,
                    "sync.remote names a mount path that is not an existing directory "
                    "(value not shown)",
                    "mount the network volume there",
                )
            )
    else:
        out.append(_rclone_remote(remote))

    # Backstop: the runner's own pre-cost checks, with the image (reported by image:pinned)
    # set aside, so a refusal added to the runner later is not reported as ready here.
    if all(c.status == OK for c in out):
        probe = rc.model_copy(update={"image": "preflight@sha256:" + "a" * 64})
        item("config:runpod", RunPodRunner(probe)._check_config, "see the message", ok="accepted")

    if rc.allowed_cuda_versions is None:
        out.append(
            Check(
                "config:allowed_cuda_versions",
                INFO,
                "null: RunPod may place the pod on any host CUDA version; the image is "
                "CUDA 12.4 (docs/GATES.md §6)",
            )
        )
    return out


def check_disk(work_dir: Path, min_free_gb: float | None, required: bool) -> Check:
    """Free space where the gate's artifacts go.

    How much is enough depends on the survey (PHASE2_E57_G2.md gives about 60 GB for a 17 GB
    E57), so the number is the operator's (``--min-free-gb``), never extrapolated here. Where
    the runbook lists disk as a requirement and no number is given, it stays ``unknown``.
    """
    try:
        usage = shutil.disk_usage(work_dir if work_dir.exists() else work_dir.parent)
    except OSError as e:
        return Check("disk", UNKNOWN, f"cannot read free space at {work_dir}: {e}")
    free_gb = usage.free / 1e9
    detail = f"{free_gb:.0f} GB free at {work_dir}"
    if min_free_gb is not None:
        if free_gb >= min_free_gb:
            return Check("disk", OK, f"{detail} (>= {min_free_gb:g} GB asked)")
        return Check(
            "disk", MISSING, f"{detail}, {min_free_gb:g} GB asked", "free space or move --work-dir"
        )
    hint = "(docs/PHASE2_E57_G2.md: about 60 GB for a 17 GB E57)"
    if required:
        return Check(
            "disk",
            UNKNOWN,
            f"{detail}; whether that is enough depends on the survey {hint}",
            "pass --min-free-gb <what this survey needs>",
        )
    return Check("disk", INFO, f"{detail} {hint}")


# ---------------------------------------------------------------- gates


@dataclass(frozen=True)
class Gate:
    key: str
    title: str
    needs: Callable[[dict[str, Any]], list[Check]]


def _local_docker(rc: Any | None) -> list[Check]:
    return [
        check_nvidia(),
        check_docker(),
        check_pinned_image(rc),
        check_single_device(rc),
        check_gpu_arch(rc),
    ]


def _local_native(rc: Any | None) -> list[Check]:
    return [
        check_nvidia(),
        check_single_device(rc),
        check_torch_cuda(),
        check_gsplat_host(),
        check_native_trainer(),
    ]


def _runpod(rc: Any | None) -> list[Check]:
    return [
        check_runpod_sdk(),
        check_runpod_key(),
        check_pinned_image(rc),
        *check_runpod_config(rc),
    ]


#: The runner names ``get_runner`` accepts. Any other name trains nowhere.
RUNNERS = ("local", "runpod")


def _unknown_runner(rc: Any | None) -> Check | None:
    if rc is None or rc.runner in RUNNERS:
        return None
    return Check(
        "config:runner",
        MISSING,
        f"runner {rc.runner!r} is not one the runners accept {RUNNERS}; nothing would train",
        "write runner: local or runner: runpod",
    )


def _gpu_training(ctx: dict[str, Any]) -> list[Check]:
    """Training on the route the runner config names: local docker (the only local route that
    records an image digest), local native, or RunPod (billable; gate 6's checks)."""
    rc = ctx.get("runner_config")
    bad = _unknown_runner(rc)
    if bad is not None:
        return [bad]
    if rc is not None and rc.runner == "runpod":
        return _runpod(rc)
    if ctx.get("native"):
        return _local_native(rc)
    return _local_docker(rc)


def _gpu_baseline(ctx: dict[str, Any]) -> list[Check]:
    """0D.2 is the local docker baseline: item 1 is the image digest, which only the docker
    route records (ROADMAP §Phase 0D; docs/GATES.md §5)."""
    rc = ctx.get("runner_config")
    bad = _unknown_runner(rc)
    if bad is not None:
        return [bad]
    route: list[Check] = []
    if rc is not None and rc.runner == "runpod":
        route.append(
            Check(
                "route",
                MISSING,
                "0D.2 is the local GPU baseline; a RunPod config does not run it",
                "pass configs/runner/local.yaml",
            )
        )
    elif ctx.get("native"):
        route.append(
            Check(
                "route",
                MISSING,
                "a native run records no image digest, and 0D.2 item 1 needs image@sha256",
                "drop --native / native: true and train through docker",
            )
        )
    return route + _local_docker(rc)


def _render(ctx: dict[str, Any]) -> list[Check]:
    """1B depth rendering imports gsplat on this host whatever route trained."""
    return [check_torch_cuda(), check_gsplat_host()]


def _dedupe(checks: list[Check]) -> list[Check]:
    seen, out = set(), []
    for c in checks:
        if c.name not in seen:
            seen.add(c.name)
            out.append(c)
    return out


def _disk(ctx: dict[str, Any], required: bool) -> Check:
    return check_disk(ctx["work_dir"], ctx.get("min_free_gb"), required)


GATES: dict[str, Gate] = {
    g.key: g
    for g in (
        Gate(
            "0b",
            "Phase 0B real E57 ingest",
            lambda ctx: [check_pye57(), _disk(ctx, required=False)],
        ),
        Gate(
            "0c",
            "Phase 0C golden gate (G2, human overlay + viewer review)",
            lambda ctx: [check_pye57(), check_viser()],
        ),
        Gate("0d", "Phase 0D.2 GPU baseline (local docker)", _gpu_baseline),
        Gate(
            "1",
            "Phase 1 metric depth rendering (G2)",
            lambda ctx: _gpu_training(ctx) + _render(ctx),
        ),
        Gate(
            "2",
            "Phase 2 E57 end-to-end (G2)",
            lambda ctx: [
                check_pye57(),
                *_gpu_training(ctx),
                *_render(ctx),
                _disk(ctx, required=True),
            ],
        ),
        Gate(
            "3-acceptance",
            "Phase 3 manual acceptance (no GPU)",
            lambda ctx: [check_colmap(), check_ffmpeg(video_only=True)],
        ),
        Gate(
            "3",
            "Phase 3 image/360 (G2)",
            lambda ctx: [check_colmap(), check_ffmpeg(), *_gpu_training(ctx), *_render(ctx)],
        ),
        Gate("4", "Phase 4 heavy profile (G3)", lambda ctx: _gpu_training(ctx) + _render(ctx)),
        Gate(
            "5", "Phase 5 chunked long tunnel (G3)", lambda ctx: _gpu_training(ctx) + _render(ctx)
        ),
        Gate(
            "6",
            "Phase 6 live RunPod + Local<->RunPod (G3; billable, PO approval)",
            # The pod half, then what the local docker half needs on this machine. Which local
            # device trains is configs/runner/local.yaml's, not the RunPod config's (RunPod never
            # reads ``gpus``), so its architecture is checked with -g 0d and that config.
            lambda ctx: [
                *_runpod(ctx.get("runner_config")),
                check_nvidia(),
                check_docker(),
                Check(
                    "local-half",
                    INFO,
                    "the local run of the pair trains on configs/runner/local.yaml; check it "
                    "with -g 0d --config configs/runner/local.yaml",
                ),
            ],
        ),
        Gate(
            "8",
            "Phase 8 H1 format observation / G2 viewer review (human; export needs no GPU)",
            lambda ctx: [check_viser(), check_zstandard()],
        ),
    )
}


def preflight(
    gates: list[str],
    runner_config: Any | None = None,
    native: bool = False,
    work_dir: str | Path = ".",
    min_free_gb: float | None = None,
) -> list[GateReport]:
    unknown = [g for g in gates if g not in GATES]
    if unknown:
        raise ContractError(f"unknown gate(s) {unknown}; known: {list(GATES)}")
    if min_free_gb is not None and not min_free_gb > 0:
        raise ContractError("--min-free-gb must be positive")
    ctx = {
        "runner_config": runner_config,
        "native": native,
        "work_dir": Path(work_dir),
        "min_free_gb": min_free_gb,
    }
    out = []
    for key in gates or list(GATES):
        g = GATES[key]
        out.append(GateReport(g.key, g.title, _dedupe(g.needs(ctx))))
    return out


def as_json(reports: list[GateReport]) -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "gates": [
            {
                "gate": r.gate,
                "title": r.title,
                "ready": r.ready,
                "checks": [asdict(c) for c in r.checks],
            }
            for r in reports
        ],
    }


__all__ = ["GATES", "Check", "GateReport", "as_json", "preflight"]
