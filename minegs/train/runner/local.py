"""LocalRunner (§8.2): ``docker run --gpus device=<n> <image@digest> ...``.

Refuses without CUDA and suggests RunPod. ``native=True`` runs the backend command in the
current environment (developer mode, no digest recorded). Exactly one GPU is exposed either
way: gsplat v1.5.3 reads ``torch.cuda.device_count()`` and spawns a rank per visible device
with no flag to decline, and its PLY export carries no rank in the name — so a second visible
GPU turns the baseline into a distributed run whose ranks overwrite one another (§0D.2)."""

from __future__ import annotations

import subprocess
from pathlib import Path

from minegs.core.errors import ContractError, NoGpuError
from minegs.core.provenance import sha256_file, sha256_tree
from minegs.train.backends import get_backend
from minegs.train.backends.gsplat import TRAINER_IMAGE_PATH
from minegs.train.runner.base import (
    RunConfig,
    RunHandle,
    Runner,
    RunRecord,
    RunStatus,
    container_runtime_info,
    cuda_available,
    docker_available,
    load_record,
    require_pinned_image,
    runtime_info,
    single_device_index,
    verify_postconditions,
)
from minegs.train.staging import STAGED_HASH_PATTERNS, stage_dataset, stage_depth_supervision


def _now() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _elapsed(start: str, end: str) -> float | None:
    from datetime import datetime

    try:
        return (datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds()
    except ValueError:
        return None


def _record_evidence(rec: RunRecord, ev, run_dir: Path) -> None:
    """Copy what the backend found into the record, as paths relative to the run directory.

    ``normalize_outputs`` has already copied ``ckpts`` -> ``ckpt`` and ``stats`` -> ``stats``, so
    the evidence is named where a reader of ``run.json`` will actually find it rather than in the
    backend's scratch tree — which on the docker path is a container-side path anyway.
    """

    def rel(p: Path | None) -> str | None:
        if p is None:
            return None
        try:
            return str(Path("ckpt") / p.name) if p.suffix == ".pt" else str(Path(p).name)
        except Exception:  # pragma: no cover - defensive
            return str(p)

    rec.checkpoints = [str(Path("ckpt") / c.name) for c in ev.checkpoints]
    rec.renders = [str(Path("renders") / r.name) for r in ev.renders]
    rec.final_checkpoint = rel(ev.final_checkpoint)
    rec.checkpoint_step = ev.checkpoint_step
    rec.final_model = (
        str(Path("point_cloud") / ev.final_model.name) if ev.final_model is not None else None
    )
    rec.observed_final_step = ev.observed_final_step
    rec.peak_gpu_memory_gb = ev.peak_gpu_memory_gb
    rec.train_seconds = ev.train_seconds
    if ev.gaussian_count is not None:
        rec.gaussian_count = ev.gaussian_count


class LocalHandle(RunHandle):
    def __init__(self, run_id: str, run_dir: Path, proc: subprocess.Popen | None) -> None:
        super().__init__(run_id, run_dir)
        self._proc = proc

    def status(self) -> RunStatus:
        if self._proc is None:
            try:
                return load_record(self.run_dir).status
            except ContractError:
                return RunStatus.UNKNOWN
        rc = self._proc.poll()
        if rc is None:
            return RunStatus.RUNNING
        return RunStatus.SUCCEEDED if rc == 0 else RunStatus.FAILED

    @property
    def returncode(self) -> int | None:
        """The trainer process's exit code once it has ended (None while running or unknown)."""
        return None if self._proc is None else self._proc.poll()

    def logs(self, tail: int | None = None) -> str:
        p = self.run_dir / "log" / "train.log"
        if not p.exists():
            return ""
        lines = p.read_text(errors="replace", encoding="utf-8").splitlines()
        return "\n".join(lines[-tail:] if tail else lines)

    def fetch_artifacts(self) -> list[Path]:
        return sorted((self.run_dir / "point_cloud").glob("*.ply"))


class LocalRunner(Runner):
    name = "local"

    def _require_image_arch(self, record: RunRecord) -> None:
        """The image's kernels are compiled for ``cuda_archs`` (Dockerfile TORCH_CUDA_ARCH_LIST);
        the RunPod worker already refuses another GPU, and so does the docker route now."""
        cap = (record.runtime or {}).get("capability")
        if cap is None:
            # Not knowing is not passing: the pod refuses the same way (remote/worker.py).
            raise ContractError(
                f"the GPU image {record.image} did not report its device's compute capability, so "
                f"whether its kernels are built for that GPU ({self.config.cuda_archs}) cannot be "
                "checked; refusing before anything is launched"
            )
        if str(cap) not in self.config.cuda_archs:
            raise ContractError(
                f"the GPU the image sees has compute capability {cap}, which the image is not "
                f"built for ({self.config.cuda_archs}); its kernels would fail or fall back"
            )

    @staticmethod
    def _bind_backend_to_image(record: RunRecord, backend_name: str) -> None:
        """On the docker route the trainer is the image's, so its library version is too.

        ``prepare`` filled ``backend.version`` from this host, which may not have the library at
        all; the image was just asked (``container_runtime_info``), and its answer replaces the
        host's. An image without the pinned gsplat cannot produce a run the later stages accept,
        so it is refused before anything is launched.
        """
        if backend_name != "gsplat":
            return
        from minegs.train.backends.gsplat import PINNED_GSPLAT

        in_image = (record.runtime or {}).get("gsplat")
        if str(in_image) != PINNED_GSPLAT:
            raise ContractError(
                f"the GPU image {record.image} reports gsplat {in_image}, not the pinned "
                f"{PINNED_GSPLAT}; rebuild docker/Dockerfile.gpu (its GSPLAT_VERSION) and re-pin"
            )
        # Only the value changes, never the keys: ``backend`` is part of the fingerprint that pairs
        # a local docker run with a RunPod run (eval/compare/execution.py), and the pod's record
        # carries exactly ``{name, version}``. Where the version came from is already in
        # ``runtime`` (``source: "container"``, ``gsplat``).
        record.backend = {**(record.backend or {}), "version": in_image}

    def _after_staging(self, dataset_dir: Path) -> None:
        """Called once staging has read everything it reads, before any trainer starts.

        A local run's dataset is this machine's own directory; nothing to re-check. The RunPod
        worker re-hashes the dataset on the shared volume here (Phase 6 §8).
        """

    def submit(self, run: RunConfig) -> RunHandle:
        run, manifest, profile, record = self.prepare(run)
        run_dir = Path(run.run_dir)
        dataset_dir = Path(run.dataset_dir).resolve()
        backend = get_backend(run.backend or profile.backend)
        work = run_dir / "backend_out"
        (run_dir / "log").mkdir(parents=True, exist_ok=True)

        if not cuda_available():
            raise NoGpuError(
                "No CUDA device found. Training needs a GPU. Run on a CUDA host (docker with "
                "--gpus device=0), or use --native for a developer run in the current environment. "
                "Or run it on a RunPod GPU: --runner runpod --config configs/runner/runpod.yaml."
            )

        # One GPU, decided before anything is staged. gsplat reads torch.cuda.device_count() and
        # spawns a rank per visible device with no way to decline, and its PLY export is not
        # rank-qualified — so a second visible GPU turns this baseline into a distributed run
        # whose ranks overwrite each other's point_cloud_<step>.ply (§0D.2 B2).
        device = single_device_index(self.config.gpus)

        enabled = backend.resolve_requests(profile)
        planned = getattr(self, "_chunk", None)
        staged = stage_dataset(
            dataset_dir,
            run_dir / "staged",
            manifest,
            max_images=profile.max_images,
            chunk_id=run.chunk_id,
            data_factor=profile.data_factor,
            clamp_init_rgb=bool(enabled.get("appearance_embedding")),
            chunk=None if planned is None else planned[1],
        )
        verified = getattr(self, "_verified_supervision", None)
        staged_supervision = None
        if verified is not None:
            staged_supervision = stage_depth_supervision(verified, staged.path)
        self._after_staging(dataset_dir)
        if planned is not None:
            chunk = dict(record.chunk or {})
            ev = dict(staged.chunk or {})
            if ev.get("chunk_id") != chunk.get("chunk_id"):
                raise ContractError(
                    f"staged chunk {ev.get('chunk_id')} is not the run's chunk "
                    f"{chunk.get('chunk_id')}"
                )
            if sorted(staged.images) != sorted(chunk.get("images") or []):
                raise ContractError(
                    "staged images are not exactly the chunk's planned images; capture groups "
                    "are trained whole (Phase 5 §5.3)"
                )
            chunk.update(
                {k: v for k, v in ev.items() if k.startswith("init_points_")},
                staged_images=len(staged.images),
                planned_images=len(chunk.get("images") or []),
            )
            if verified is not None:
                used = verified.images_with_samples(list(staged.images))
                if not used:
                    raise ContractError(
                        f"chunk {chunk['chunk_id']}: no staged image carries a depth sample"
                    )
                chunk["depth_images_with_samples"] = len(used)
                chunk["depth_samples_for_images"] = verified.samples_in_loss_for(used)
            record.chunk = chunk
        record.staged = {
            "path": "staged",
            "n_images": len(staged.images),
            "n_train_available": staged.n_train_available,
            "subset": staged.subset,
            "init_source": staged.init_source,
            "init_points": staged.init_points,
            "downscale": staged.downscale,
            "init_rgb_clamped": staged.init_rgb_clamped,
            **({} if staged.chunk is None else {"chunk": staged.chunk}),
            "depth_supervision": None
            if staged_supervision is None
            else str(staged_supervision.relative_to(staged.path)),
            "sha256": sha256_tree(staged.path, STAGED_HASH_PATTERNS),
        }
        # No resume branch here on purpose: --resume-from is refused in Runner.prepare, before
        # this method runs and before the run directory exists (docs/ROADMAP.md §Phase 0D).
        sup_sha = None if verified is None else verified.artifact_sha256
        if self.config.native:
            cmd = backend.build_command(
                staged.path,
                work,
                profile,
                depth_supervision_dir=staged_supervision,
                depth_supervision_sha256=sup_sha,
            )
            argv = cmd.argv
            # No docker to narrow the device set here, so say it directly. gsplat's own docs
            # give CUDA_VISIBLE_DEVICES as the way to choose ranks.
            cmd.env["CUDA_VISIBLE_DEVICES"] = device
        else:
            if not docker_available():
                raise ContractError(
                    "docker not found; use --native for a bare environment (no digest will be recorded)"
                )
            require_pinned_image(self.config.image)
            cmd = backend.build_command(
                Path("/data/run/staged"),
                Path("/data/run/backend_out"),
                profile,
                # The trainer lives inside the image, at the image's path: a host override
                # (MINEGS_GSPLAT_TRAINER, for --native) names a file the container does not have.
                trainer=Path(TRAINER_IMAGE_PATH),
                check_trainer=False,
                depth_supervision_dir=None
                if staged_supervision is None
                else Path("/data/run/staged") / staged_supervision.relative_to(staged.path),
                depth_supervision_sha256=sup_sha,
            )
            argv = [
                "docker",
                "run",
                "--rm",
                "--gpus",
                f"device={device}",
                # ...and again inside, because --gpus decides what the container *can* see while
                # CUDA_VISIBLE_DEVICES is what gsplat's launcher reads. Belt and braces: either
                # one alone leaves a way for a second rank to appear.
                "-e",
                "CUDA_VISIBLE_DEVICES=0",
                "--shm-size",
                self.config.shm_size,
                "-v",
                f"{dataset_dir}:/data/dataset:ro",
                "-v",
                f"{run_dir.resolve()}:/data/run",
                "--entrypoint",
                cmd.argv[0],
                self.config.image,
                *cmd.argv[1:],
            ]
        record.command = argv
        record.command_env = dict(cmd.env)
        record.T_local_from_internal = cmd.T_local_from_internal.to_list()
        record.trainer = dict(cmd.trainer)
        record.expected_trainer_config = dict(cmd.expected_config)
        record.image = self.recorded_image()[0]
        record.max_steps = profile.max_steps
        record.runtime = (
            runtime_info()
            if self.config.native
            else container_runtime_info(
                self.config.image, device, cmd.trainer.get("upstream_trainer", cmd.argv[1])
            )
        )
        if not self.config.native:
            self._require_image_arch(record)
            self._bind_backend_to_image(record, backend.name)
        if self.config.native:
            # The file that will train, hashed where it lives; the image hashes its own.
            script = Path(str(cmd.trainer.get("upstream_trainer") or ""))
            record.runtime = {
                **record.runtime,
                "trainer_sha256": sha256_file(script) if script.is_file() else None,
            }
        record.started_at = _now()
        record.status = RunStatus.RUNNING
        self.write_record(record, run_dir)
        log = open(run_dir / "log" / "train.log", "ab")  # noqa: SIM115 — closed in _finalize
        proc = subprocess.Popen(
            argv, stdout=log, stderr=subprocess.STDOUT, env={**_env(), **cmd.env}
        )
        handle = LocalHandle(run.run_id, run_dir, proc)
        return _FinalizingHandle(handle, backend, work, run_dir, record, profile, log)


class _FinalizingHandle(RunHandle):
    """Wraps LocalHandle: on completion, verify the run before calling it one.

    The trainer's exit code opens the question rather than answering it. A gsplat run that
    writes no checkpoint, no PLY, or gaussians at infinity exits 0 exactly like one that
    trained, so SUCCEEDED is published only after ``verify_postconditions`` has read the
    artifacts back (§0D.2 D2-4..D2-7, §11). Anything that fails there makes the run FAILED with
    the reason recorded — never a success with a caveat.
    """

    def __init__(
        self, inner: LocalHandle, backend, work: Path, run_dir: Path, record, profile, log=None
    ) -> None:
        super().__init__(inner.run_id, run_dir)
        self._inner, self._backend, self._work, self._record = inner, backend, work, record
        self._profile, self._log = profile, log
        #: The resolved terminal status, or None while the run is still in flight. A bare
        #: "have I finalized" latch would let a finalization that *failed* be reported as the
        #: process's own exit status on the next call.
        self._terminal: RunStatus | None = None

    def status(self) -> RunStatus:
        if self._terminal is not None:
            return self._terminal
        st = self._inner.status()
        if st not in (RunStatus.SUCCEEDED, RunStatus.FAILED):
            return st
        return self._finalize(st)

    def _finalize(self, exit_status: RunStatus) -> RunStatus:
        from minegs.core.frames import Sim3

        if self._log is not None:
            self._log.close()
            self._log = None
        rec = self._record
        rec.completed_at = _now()
        if rec.started_at:
            rec.duration_s = _elapsed(rec.started_at, rec.completed_at)

        if exit_status is RunStatus.FAILED:
            rec.status = RunStatus.FAILED
            rec.failure_reason = "the trainer exited non-zero; see log/train.log"
        else:
            try:
                plys = self._backend.normalize_outputs(
                    self._work, self.run_dir, Sim3.from_matrix(rec.T_local_from_internal)
                )
                ev = self._backend.collect_evidence(self._work, self._profile)
                _record_evidence(rec, ev, self.run_dir)
                verify_postconditions(rec, ev, self.run_dir, self.run_dir / "staged", plys)
            except ContractError as e:
                rec.status = RunStatus.FAILED
                rec.failure_reason = str(e)
            else:
                rec.outputs = [str(p.relative_to(self.run_dir)) for p in plys]
                rec.status = RunStatus.SUCCEEDED

        Runner.write_record(rec, self.run_dir)
        self._terminal = rec.status
        return self._terminal

    @property
    def returncode(self) -> int | None:
        return self._inner.returncode

    def logs(self, tail: int | None = None) -> str:
        return self._inner.logs(tail)

    def fetch_artifacts(self) -> list[Path]:
        self.status()
        return self._inner.fetch_artifacts()


def _env() -> dict[str, str]:
    import os

    return dict(os.environ)
