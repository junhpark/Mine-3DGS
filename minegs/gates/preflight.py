"""``minegs gate preflight``: what each real-data gate needs, checked on this machine first.

Every check here only looks: it reads the environment, imports nothing heavy beyond version
metadata, runs ``nvidia-smi -L`` / ``colmap -h`` / ``ffmpeg -version`` style probes, and never
pulls an image, starts a container, calls a provider or writes outside the report it is asked
for. A secret's *presence* may be reported; its value never is.

The gate list and what each needs come from docs/GATES.md (and the phase runbooks it points
to). A check that cannot decide says so (``unknown``) rather than passing.
"""

from __future__ import annotations

import importlib.metadata
import importlib.util
import os
import shutil
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from minegs.core.errors import ContractError

OK, MISSING, UNKNOWN, INFO = "ok", "missing", "unknown", "info"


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


def _module(mod: str, extra: str, purpose: str) -> Check:
    if importlib.util.find_spec(mod) is None:
        return Check(
            f"python:{mod}",
            MISSING,
            f"{mod} is not importable ({purpose})",
            f"pip install 'minegs[{extra}]'",
        )
    try:
        version = importlib.metadata.version(mod)
    except importlib.metadata.PackageNotFoundError:
        version = "unknown version"
    return Check(f"python:{mod}", OK, f"{mod} {version}")


def check_pye57() -> Check:
    return _module("pye57", "e57", "reading E57 files")


def check_viser() -> Check:
    """The Phase 8 viewer was written against viser 1.1.x (``minegs[viz]`` pins >=1.1.1,<1.2)."""
    c = _module("viser", "viz", "the human review viewer")
    if c.status != OK:
        return c
    try:
        v = importlib.metadata.version("viser")
    except importlib.metadata.PackageNotFoundError:
        return Check("python:viser", UNKNOWN, "viser imports but its version is not recorded")
    try:
        parts = tuple(int(x) for x in v.split(".")[:3])
    except ValueError:
        return Check("python:viser", UNKNOWN, f"viser {v}: version not understood")
    if not (1, 1, 1) <= parts < (1, 2, 0):
        return Check(
            "python:viser",
            MISSING,
            f"viser {v}; the viewer's signatures were read from 1.1.1 (>=1.1.1,<1.2)",
            "pip install 'minegs[viz]'",
        )
    return c


def check_zstandard() -> Check:
    return _module("zstandard", "export", ".spz version 4 export (zstd streams)")


def check_nvidia() -> Check:
    from minegs.train.runner.base import cuda_available

    if cuda_available():
        return Check("gpu:nvidia-smi", OK, "nvidia-smi lists a device")
    return Check(
        "gpu:nvidia-smi", MISSING, "no NVIDIA device visible (nvidia-smi -L)", "run on a CUDA host"
    )


def check_torch_cuda(require_image_arch: bool) -> Check:
    """Torch on *this* interpreter (the native trainer and the 1B renderer import it here)."""
    if importlib.util.find_spec("torch") is None:
        return Check(
            "python:torch+cuda",
            MISSING,
            "torch is not importable here",
            "install the CUDA torch the GPU image pins (docker/Dockerfile.gpu)",
        )
    import torch

    if not torch.cuda.is_available():
        return Check(
            "python:torch+cuda",
            MISSING,
            f"torch {torch.__version__} sees no CUDA device",
            "install a CUDA build of torch on a CUDA host",
        )
    n = torch.cuda.device_count()
    caps = [".".join(map(str, torch.cuda.get_device_capability(i))) for i in range(n)]
    detail = f"torch {torch.__version__}, {n} device(s), capability {caps}"
    if require_image_arch:
        from minegs.train.runner.base import IMAGE_CUDA_ARCHS

        if caps and caps[0] not in IMAGE_CUDA_ARCHS:
            return Check(
                "python:torch+cuda",
                MISSING,
                f"{detail}; device 0 is not one of the image's architectures {IMAGE_CUDA_ARCHS}",
                "use a GPU the image is compiled for, or rebuild the image for it",
            )
    return Check("python:torch+cuda", OK, detail)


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

    sha = sha256_file(p)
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


def check_ffmpeg() -> Check:
    if shutil.which("ffmpeg") is None:
        return Check("ffmpeg", MISSING, "ffmpeg is not on PATH", "install ffmpeg")
    return Check("ffmpeg", OK, "ffmpeg is on PATH")


def check_runpod_sdk() -> Check:
    if importlib.util.find_spec("runpod") is None:
        return Check(
            "python:runpod",
            MISSING,
            "the RunPod SDK is not importable",
            "pip install 'minegs[runpod]'",
        )
    v = importlib.metadata.version("runpod")
    major_minor = tuple(int(x) for x in v.split(".")[:2] if x.isdigit())
    if major_minor != (1, 12):
        return Check(
            "python:runpod",
            MISSING,
            f"runpod {v}; the provider seam was written against 1.12",
            "pip install 'runpod>=1.12,<1.13'",
        )
    return Check("python:runpod", OK, f"runpod {v}")


def check_runpod_key() -> Check:
    from minegs.train.remote.secrets import API_KEY_ENV

    if os.environ.get(API_KEY_ENV):
        return Check("secret:" + API_KEY_ENV, OK, f"{API_KEY_ENV} is set (value not read)")
    return Check(
        "secret:" + API_KEY_ENV,
        MISSING,
        f"{API_KEY_ENV} is not set",
        f"export {API_KEY_ENV}=... in this shell (never in a file)",
    )


def check_runpod_config(runner_config: Any | None) -> list[Check]:
    if runner_config is None or runner_config.runner != "runpod":
        return [
            Check(
                "config:runpod",
                MISSING,
                "no RunPod runner config given (--config)",
                "pass configs/runner/runpod.yaml filled in",
            )
        ]
    out = []
    if not runner_config.network_volume_id:
        out.append(
            Check(
                "config:network_volume_id",
                MISSING,
                "network_volume_id is null",
                "create a network volume and set its id",
            )
        )
    else:
        out.append(Check("config:network_volume_id", OK, "set"))
    remote = (runner_config.sync or {}).get("remote") or ""
    if not remote or "VOLUME_ID" in remote:
        out.append(
            Check(
                "config:sync.remote",
                MISSING,
                f"sync.remote is {remote!r} (placeholder)",
                "set an rclone remote for the volume's S3 endpoint, or its mount path",
            )
        )
    elif remote.startswith("/"):
        out.append(Check("config:sync.remote", OK, f"mounted path {remote}"))
    else:
        has = shutil.which("rclone") is not None
        out.append(
            Check(
                "config:sync.remote",
                OK if has else MISSING,
                f"rclone remote {remote.split(':')[0]}:…" + ("" if has else "; rclone not on PATH"),
                "" if has else "install rclone and configure the remote",
            )
        )
    if runner_config.allowed_cuda_versions is None:
        out.append(
            Check(
                "config:allowed_cuda_versions",
                INFO,
                "null: RunPod may place the pod on any host CUDA version; the image is "
                "CUDA 12.4 (docs/GATES.md §6)",
            )
        )
    return out


def check_disk(work_dir: Path) -> Check:
    try:
        usage = shutil.disk_usage(work_dir if work_dir.exists() else work_dir.parent)
    except OSError as e:
        return Check("disk", UNKNOWN, f"cannot read free space at {work_dir}: {e}")
    return Check(
        "disk",
        INFO,
        f"{usage.free / 1e9:.0f} GB free at {work_dir} "
        "(docs/PHASE2_E57_G2.md: about 60 GB for a 17 GB E57)",
    )


# ---------------------------------------------------------------- gates


@dataclass(frozen=True)
class Gate:
    key: str
    title: str
    needs: Callable[[dict[str, Any]], list[Check]]


def _gpu_training(ctx: dict[str, Any]) -> list[Check]:
    """Training on the docker route (the only route that records an image digest) or native."""
    if ctx.get("native"):
        return [
            check_nvidia(),
            check_torch_cuda(False),
            check_gsplat_host(),
            check_native_trainer(),
        ]
    return [check_nvidia(), check_docker(), check_pinned_image(ctx.get("runner_config"))]


def _render(ctx: dict[str, Any]) -> list[Check]:
    """1B depth rendering imports gsplat on this host whatever route trained."""
    return [check_torch_cuda(False), check_gsplat_host()]


def _dedupe(checks: list[Check]) -> list[Check]:
    seen, out = set(), []
    for c in checks:
        if c.name not in seen:
            seen.add(c.name)
            out.append(c)
    return out


GATES: dict[str, Gate] = {
    g.key: g
    for g in (
        Gate(
            "0b",
            "Phase 0B real E57 ingest",
            lambda ctx: [check_pye57(), check_disk(ctx["work_dir"])],
        ),
        Gate(
            "0c",
            "Phase 0C golden gate (G2, human overlay + viewer review)",
            lambda ctx: [check_pye57(), check_viser()],
        ),
        Gate("0d", "Phase 0D.2 GPU baseline", _gpu_training),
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
                check_disk(ctx["work_dir"]),
            ],
        ),
        Gate(
            "3-acceptance",
            "Phase 3 manual acceptance (no GPU)",
            lambda ctx: [check_colmap(), check_ffmpeg()],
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
            "8",
            "Phase 8 H1 format observation / G2 viewer review (human; export needs no GPU)",
            lambda ctx: [check_viser(), check_zstandard()],
        ),
        Gate(
            "6",
            "Phase 6 live RunPod + Local<->RunPod (G3; billable, PO approval)",
            lambda ctx: [
                check_runpod_sdk(),
                check_runpod_key(),
                check_pinned_image(ctx.get("runner_config")),
                *check_runpod_config(ctx.get("runner_config")),
            ],
        ),
    )
}


def preflight(
    gates: list[str],
    runner_config: Any | None = None,
    native: bool = False,
    work_dir: str | Path = ".",
) -> list[GateReport]:
    unknown = [g for g in gates if g not in GATES]
    if unknown:
        raise ContractError(f"unknown gate(s) {unknown}; known: {list(GATES)}")
    ctx = {"runner_config": runner_config, "native": native, "work_dir": Path(work_dir)}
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
