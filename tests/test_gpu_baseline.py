"""Phase 0D.2 — the local GPU baseline execution contract, verified without a GPU.

A trainer that writes nothing exits 0 exactly like one that trained for seven thousand steps.
So every test here drives the *real* ``LocalRunner`` -> ``GsplatBackend`` -> ``normalize_outputs``
path and replaces only the executable, with a stand-in that writes the artifact layout upstream
gsplat v1.5.3 actually writes (``ckpts/ckpt_<step>_rank<n>.pt``, ``stats/train_step<step>_rank<n>
.json``, ``ply/point_cloud_<step>.ply``, ``renders/``) — or deliberately fails to.

Nothing here claims a GPU run happened. It claims that when one does, a run is called SUCCEEDED
only if it can be shown to have trained.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pytest
from minegs.train.runner import RunConfig, get_runner
from minegs.train.runner import local as runner_local
from minegs.train.runner.base import RunnerConfig, RunStatus, load_record

# gsplat writes its last checkpoint at ``max_steps - 1`` (upstream simple_trainer.py: the save
# branch fires on ``step == max_steps - 1``). A baseline that expected ``max_steps`` would fail
# every real run, so the fake models the real off-by-one rather than a convenient one.
FAKE_TRAINER = """
import json, sys, struct
from pathlib import Path

argv = sys.argv[1:]
def opt(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default

result = Path(opt("--result_dir"))
max_steps = int(opt("--max_steps", "10"))
final = max_steps - 1
cfg = json.loads(Path(__file__).with_suffix(".cfg.json").read_text())

if cfg.get("exit_code"):
    sys.exit(cfg["exit_code"])

if cfg.get("write_stats", True):
    (result / "stats").mkdir(parents=True, exist_ok=True)
    step = cfg.get("stop_at", final)
    (result / "stats" / f"train_step{step:04d}_rank0.json").write_text(
        json.dumps({"mem": 3.25, "ellipse_time": 12.5, "num_GS": cfg.get("n", 64)})
    )

if cfg.get("write_ckpt", True):
    (result / "ckpts").mkdir(parents=True, exist_ok=True)
    step = cfg.get("stop_at", final)
    p = result / "ckpts" / f"ckpt_{step}_rank0.pt"
    p.write_bytes(b"" if cfg.get("empty_ckpt") else b"\\x80\\x02}q\\x00.")

if cfg.get("write_ply", True):
    (result / "ply").mkdir(parents=True, exist_ok=True)
    n = cfg.get("n", 64)
    props = (["x","y","z","nx","ny","nz"] + [f"f_dc_{i}" for i in range(3)]
             + [f"f_rest_{i}" for i in range(45)] + ["opacity"]
             + [f"scale_{i}" for i in range(3)] + [f"rot_{i}" for i in range(4)])
    hdr = "ply\\nformat binary_little_endian 1.0\\nelement vertex %d\\n" % n
    hdr += "".join("property float %s\\n" % q for q in props) + "end_header\\n"
    import random
    random.seed(0)
    rows = []
    span = cfg.get("span", 10.0)
    rot0 = props.index("rot_0")
    for i in range(n):
        v = [random.uniform(-span / 2, span / 2) for _ in range(3)] + [0.0] * (len(props) - 3)
        v[props.index("opacity")] = 0.5
        for k in range(3):
            v[props.index("scale_%d" % k)] = -2.0   # gsplat stores log-scale
        v[rot0] = 1.0                                # unit quaternion (w, x, y, z)
        rows.append(v)
    if cfg.get("nonfinite"):
        rows[0][0] = float("nan")
    body = b"".join(struct.pack("<%df" % len(props), *r) for r in rows)
    (result / "ply" / f"point_cloud_{cfg.get('stop_at', final)}.ply").write_bytes(
        hdr.encode() + body
    )

if cfg.get("write_cfg", True):
    # upstream dumps vars(cfg) with the default Dumper (simple_trainer.py:552-554): every
    # Config field, the parsed CLI applied, strategy as a python-tagged object
    import yaml
    up = {"data_dir": None, "result_dir": None, "data_factor": 4, "test_every": 8,
          "patch_size": None, "global_scale": 1.0, "normalize_world_space": True,
          "camera_model": "pinhole", "batch_size": 1, "steps_scaler": 1.0, "max_steps": 30000,
          "eval_steps": [7000, 30000], "save_steps": [7000, 30000], "save_ply": False,
          "init_type": "sfm", "sh_degree": 3, "near_plane": 0.01, "far_plane": 1e10,
          "antialiased": False, "pose_opt": False, "pose_noise": 0.0, "app_opt": False,
          "use_bilateral_grid": False, "depth_loss": False, "depth_lambda": 0.01,
          "with_ut": False, "with_eval3d": False, "disable_viewer": False, "scale_reg": 0.0}
    sub, rest = argv[0], argv[1:]
    strat = {"absgrad": False} if sub == "default" else {"noise_lr": 5e5, "cap_max": 1000000}
    i = 0
    while i < len(rest):
        key = rest[i].lstrip("-").replace("-", "_")
        vals = []
        i += 1
        while i < len(rest) and not rest[i].startswith("--"):
            vals.append(rest[i]); i += 1
        on = not key.startswith("no_")
        key = key if on else key[3:]
        if key.startswith("strategy."):
            strat[key.split(".", 1)[1]] = on if not vals else float(vals[0])
            continue
        old = up.get(key)
        if not vals:
            up[key] = on
        elif isinstance(old, list):
            up[key] = [int(v) for v in vals]
        elif isinstance(old, bool):
            up[key] = vals[0] == "True"
        elif isinstance(old, int):
            up[key] = int(vals[0])
        elif isinstance(old, float):
            up[key] = float(vals[0])
        else:
            up[key] = vals[0]
    if "normalize" in cfg:
        up["normalize_world_space"] = cfg["normalize"] == "true"
    up.update(cfg.get("cfg_override", {}))
    cls = type("DefaultStrategy" if sub == "default" else "MCMCStrategy", (), {})
    cls.__module__ = "gsplat.strategy." + ("default" if sub == "default" else "mcmc")
    st = cls()
    st.__dict__.update(strat)
    up["strategy"] = st
    (result / "cfg.yml").write_text(yaml.dump(up))

if cfg.get("write_renders", True):
    (result / "renders").mkdir(parents=True, exist_ok=True)
    (result / "renders" / ("val_step%04d.png" % final)).write_bytes(b"\\x89PNG\\r\\n\\x1a\\n")
"""


@pytest.fixture
def gpu(monkeypatch):
    """A CUDA device, as far as the runner can tell. The gate is real; the device is not."""
    monkeypatch.setattr(runner_local, "cuda_available", lambda: True)


@pytest.fixture
def trainer(tmp_path, monkeypatch):
    """Install a fake ``simple_trainer.py`` and return a knob to configure what it writes."""
    script = tmp_path / "simple_trainer.py"
    script.write_text(FAKE_TRAINER)
    monkeypatch.setenv("MINEGS_GSPLAT_TRAINER", str(script))

    def configure(**cfg):
        script.with_suffix(".cfg.json").write_text(json.dumps(cfg))
        return script

    configure()
    return configure


def _run(synthetic, tmp_path, **overrides):
    r = get_runner("local", RunnerConfig(runner="local", native=True))
    run_dir = tmp_path / "runs" / "r1"
    h = r.submit(
        RunConfig(
            dataset_dir=str(synthetic.dataset_dir),
            profile="light",
            run_dir=str(run_dir),
            overrides={"max_steps": 10, "max_images": 4, **overrides},
        )
    )
    return h, run_dir


# ---------------------------------------------------------------- the happy path


def test_a_verified_run_records_what_it_produced(synthetic, tmp_path, gpu, trainer):
    """D2-4 / D2-5 / D2-6 / D2-8 / D2-9: success carries its own evidence."""
    trainer(n=128, span=8.0)
    h, run_dir = _run(synthetic, tmp_path)
    assert h.wait(poll_s=0.01) is RunStatus.SUCCEEDED

    rec = load_record(run_dir)
    assert rec.status is RunStatus.SUCCEEDED and rec.failure_reason is None
    assert rec.max_steps == 10 and rec.observed_final_step == 9  # max_steps - 1, as upstream
    assert rec.final_checkpoint == "ckpt/ckpt_9_rank0.pt"
    assert (run_dir / rec.final_checkpoint).stat().st_size > 0
    assert rec.checkpoint_step == 9
    assert rec.final_model == "point_cloud/point_cloud_9.ply"
    assert (run_dir / rec.final_model).is_file()
    assert rec.gaussian_count == 128
    assert rec.peak_gpu_memory_gb == pytest.approx(3.25)  # from the trainer's own stats json
    assert rec.train_seconds == pytest.approx(12.5)
    assert rec.started_at and rec.completed_at and rec.duration_s is not None
    assert rec.outputs == ["point_cloud/point_cloud_9.ply"]
    assert rec.frame_of_outputs == "LOCAL_METRIC"  # D2-12
    assert rec.extents["output_span_m"] > 0 and "init_span_m" in rec.extents
    # D2-10: a render to look at, named in the record rather than left for the reader to find
    assert rec.renders == ["renders/val_step0009.png"]
    assert (run_dir / rec.renders[0]).is_file()


def test_the_executed_command_is_the_recorded_command(
    synthetic, tmp_path, gpu, trainer, monkeypatch
):
    """D2-7 (tests list): run.json must describe the process that actually ran."""
    seen: list[list[str]] = []
    real_popen = runner_local.subprocess.Popen

    def spy(argv, **kw):
        seen.append(list(argv))
        return real_popen(argv, **kw)

    monkeypatch.setattr(runner_local.subprocess, "Popen", spy)
    h, run_dir = _run(synthetic, tmp_path)
    h.wait(poll_s=0.01)
    # subprocess.run goes through Popen too, so the spy also catches provenance's git and
    # tool-version probes; the trainer is the one handed a --result_dir.
    launched = [a for a in seen if "--result_dir" in a]
    assert len(launched) == 1, seen
    assert load_record(run_dir).command == launched[0]


def test_a_fresh_run_carries_no_checkpoint_argument(synthetic, tmp_path, gpu, trainer):
    """D2-9 (tests list). The 0D.1 guard, asserted on a real assembled run."""
    h, run_dir = _run(synthetic, tmp_path)
    h.wait(poll_s=0.01)
    argv = load_record(run_dir).command
    assert not any(a.startswith("--ckpt") for a in argv)
    assert "--no-normalize_world_space" in argv  # D2-11: no hidden normalisation
    assert not any(a.lstrip("-") == "normalize_world_space" for a in argv)


# ---------------------------------------------------------------- fail closed


def test_no_cuda_refuses_rather_than_training_on_the_cpu(synthetic, tmp_path, trainer, monkeypatch):
    """D2-1 (tests list). A CPU baseline is not a slower GPU baseline, it is another experiment."""
    from minegs.core.errors import NoGpuError

    monkeypatch.setattr(runner_local, "cuda_available", lambda: False)
    with pytest.raises(NoGpuError, match="No CUDA device"):
        _run(synthetic, tmp_path)


def test_a_trainer_that_fails_makes_a_failed_run(synthetic, tmp_path, gpu, trainer):
    """D2-2 (tests list)."""
    trainer(exit_code=3)
    h, run_dir = _run(synthetic, tmp_path)
    assert h.wait(poll_s=0.01) is RunStatus.FAILED
    rec = load_record(run_dir)
    assert rec.status is RunStatus.FAILED and "non-zero" in (rec.failure_reason or "")


@pytest.mark.parametrize(
    ("cfg", "needle"),
    [
        ({"write_ckpt": False}, "wrote no checkpoint"),
        ({"empty_ckpt": True}, "is empty"),
        ({"write_ply": False}, "produced no PLY"),
        ({"nonfinite": True}, "not finite"),
        ({"stop_at": 3}, "stopped at step 3"),
        ({"span": 0.05}, "beyond the 20.0x"),
    ],
)
def test_exit_zero_without_the_artifacts_is_not_success(
    synthetic, tmp_path, gpu, trainer, cfg, needle
):
    """D2-3 / D2-4 / D2-5 (tests list) plus D2-4 progression and D2-7 frame.

    Every case here is a trainer that exits 0. That is the whole point: the exit code is the
    weakest signal in the run, so none of these may reach SUCCEEDED.
    """
    trainer(n=64, **cfg)
    h, run_dir = _run(synthetic, tmp_path)
    assert h.wait(poll_s=0.01) is RunStatus.FAILED
    rec = load_record(run_dir)
    assert rec.status is RunStatus.FAILED
    assert needle in (rec.failure_reason or ""), rec.failure_reason
    assert rec.outputs == []  # a failed run advertises no artifacts


def test_a_failed_verification_stays_failed_on_every_later_call(synthetic, tmp_path, gpu, trainer):
    """D2-13 (tests list): the terminal status is resolved once, not recomputed from the exit code.

    A latch that only remembers *that* it finalised lets the second call fall through to the
    process's own exit status — which for these runs is 0 — and report SUCCEEDED for a run that
    was just refused.
    """
    trainer(write_ckpt=False)
    h, run_dir = _run(synthetic, tmp_path)
    assert h.wait(poll_s=0.01) is RunStatus.FAILED
    assert h.status() is RunStatus.FAILED
    assert h.status() is RunStatus.FAILED
    assert load_record(run_dir).status is RunStatus.FAILED


def test_an_unfinished_run_is_not_mistakable_for_a_finished_one(synthetic, tmp_path, gpu, trainer):
    """D2-13 (tests list) and §12: a run nobody finalised reads as RUNNING, never SUCCEEDED."""
    h, run_dir = _run(synthetic, tmp_path)
    # the record as it stands the moment the trainer was launched, before anyone asked
    rec = load_record(run_dir)
    assert rec.status is RunStatus.RUNNING
    assert rec.outputs == [] and rec.final_model is None and rec.completed_at is None
    h.wait(poll_s=0.01)


# ---------------------------------------------------------------- provenance


def test_identity_and_runtime_are_recorded(synthetic, tmp_path, gpu, trainer):
    """D2-8 (tests list): git SHA, dataset identity, image, runtime description."""
    h, run_dir = _run(synthetic, tmp_path)
    h.wait(poll_s=0.01)
    rec = load_record(run_dir)
    assert rec.dataset_id and len(rec.dataset_hash) == 64
    assert rec.provenance.git_commit
    assert rec.runner == "local" and rec.backend["name"] == "gsplat"
    assert "torch" in rec.runtime  # best-effort description, collected before the trainer ran
    assert rec.staged["init_source"] == "init_points.ply"


def test_the_docker_path_pins_the_image_by_digest(synthetic, tmp_path, gpu, trainer, monkeypatch):
    """D2-1: a tag is not a pin. The digest is what makes a run repeatable."""
    from minegs.core.errors import ContractError

    monkeypatch.setattr(runner_local, "docker_available", lambda: True)
    r = get_runner("local", RunnerConfig(runner="local", native=False, image="minegs:gpu"))
    with pytest.raises(ContractError, match="pinned by digest"):
        r.submit(
            RunConfig(
                dataset_dir=str(synthetic.dataset_dir),
                profile="light",
                run_dir=str(tmp_path / "runs" / "d1"),
            )
        )


def test_evidence_is_read_back_from_the_artifacts_not_the_profile(tmp_path):
    """D2-4/D2-5/D2-9: ``collect_evidence`` discovers, it does not assume.

    The step it reports is the one on disk. A profile asking for 7000 steps whose output stops at
    3 must report 3, or the check that catches a short run has nothing to catch it with.
    """
    from minegs.train.backends.gsplat import GsplatBackend
    from minegs.train.profiles import load_profile

    work = tmp_path / "backend_out"
    (work / "ckpts").mkdir(parents=True)
    (work / "stats").mkdir(parents=True)
    (work / "ckpts" / "ckpt_3_rank0.pt").write_bytes(b"x")
    (work / "stats" / "train_step0003_rank0.json").write_text(
        json.dumps({"mem": 1.5, "ellipse_time": 2.0, "num_GS": 7})
    )
    prof = load_profile("light")
    prof.max_steps = 7000
    ev = GsplatBackend().collect_evidence(work, prof)
    assert ev.observed_final_step == 3 and ev.configured_max_steps == 7000
    assert ev.checkpoint_step == 3 and ev.final_checkpoint.name == "ckpt_3_rank0.pt"
    assert ev.peak_gpu_memory_gb == 1.5 and ev.gaussian_count == 7
    assert ev.final_model is None  # no ply/ was written, and it does not invent one


def test_the_final_model_is_the_latest_step_not_the_last_name(tmp_path):
    """``point_cloud_10.ply`` sorts before ``point_cloud_9.ply`` as a string."""
    from minegs.train.backends.gsplat import GsplatBackend
    from minegs.train.profiles import load_profile

    work = tmp_path / "backend_out"
    (work / "ply").mkdir(parents=True)
    for step in (9, 10, 100):
        (work / "ply" / f"point_cloud_{step}.ply").write_bytes(b"ply\n")
    ev = GsplatBackend().collect_evidence(work, load_profile("light"))
    assert ev.final_model.name == "point_cloud_100.ply"


def test_gaussian_extent_is_measured_against_the_initialisation(synthetic, tmp_path, gpu, trainer):
    """D2-7: the recorded spans are the evidence behind the frame claim, not a bare verdict."""
    trainer(n=256, span=6.0)
    h, run_dir = _run(synthetic, tmp_path)
    assert h.wait(poll_s=0.01) is RunStatus.SUCCEEDED
    ext = load_record(run_dir).extents
    assert ext["unit"] == "m"
    assert ext["output_span_m"] == pytest.approx(6.0, abs=1.5)
    assert ext["init_span_m"] > 0 and ext["camera_span_m"] > 0
    assert 1 / 20.0 < ext["output_over_init"] < 20.0


def test_the_trainers_own_config_is_what_settles_the_frame_question(
    synthetic, tmp_path, gpu, trainer
):
    """D2-7 / D2-11: gsplat defaults normalize_world_space to True, so its cfg.yml is the record.

    The extent ratio is corroboration — blind to rotation and translation, and thin-margined
    against a real normalisation. What the trainer wrote down about its own configuration is
    not. A run whose cfg.yml says it normalised is refused even when the output still measures
    plausibly, which is precisely the case a ratio would wave through.
    """
    trainer(n=64, span=8.0, normalize="true")
    h, run_dir = _run(synthetic, tmp_path)
    assert h.wait(poll_s=0.01) is RunStatus.FAILED
    rec = load_record(run_dir)
    assert "normalize_world_space" in (rec.failure_reason or "")
    assert "arbitrary units" in (rec.failure_reason or "")
    assert rec.extents["trainer_normalize_world_space"] == "true"


def test_a_normalised_scene_is_refused_even_though_the_trainer_exited_zero(
    synthetic, tmp_path, gpu, trainer
):
    """D2-7 / failure semantics: a scene rescaled to unit size is what normalisation looks like."""
    trainer(n=64, span=0.02)
    h, run_dir = _run(synthetic, tmp_path)
    assert h.wait(poll_s=0.01) is RunStatus.FAILED
    rec = load_record(run_dir)
    assert "normalised the scene" in (rec.failure_reason or "")
    assert np.isfinite(rec.extents["output_over_init"])


def test_the_default_cli_invocation_finalises_the_run(synthetic, tmp_path, gpu, trainer):
    """A verification that only runs when someone asks is not a contract.

    Finalisation happens when the handle reaches a terminal state, so a CLI that returned
    immediately left ``run.json`` at 'running' with ``point_cloud/`` never written, however the
    trainer ended — and the default invocation could therefore never satisfy D2-8. Waiting is
    the default for that reason; ``--no-wait`` still exists and says what it costs.
    """
    from minegs.cli.main import app
    from typer.testing import CliRunner

    r = CliRunner().invoke(
        app, ["train", "run", str(synthetic.dataset_dir), "--profile", "light", "--native"]
    )
    assert r.exit_code == 0, r.output
    out = " ".join(r.output.split())
    assert "status: succeeded" in out

    run_dir = Path(out.split(" -> ", 1)[1].split(" status:", 1)[0].strip())
    rec = load_record(run_dir)
    assert rec.status is RunStatus.SUCCEEDED
    assert rec.outputs and (run_dir / rec.outputs[0]).is_file()
    assert rec.completed_at and rec.final_checkpoint


def test_there_is_no_way_to_detach_a_run_from_its_verification(synthetic, tmp_path, gpu, trainer):
    """A detached run could never be finalised, so the flag that allowed it is gone.

    Verification happens when the handle reaches a terminal state. Nothing reattaches to a run
    whose submitter walked away, so ``--no-wait`` could only ever leave run.json at 'running'
    for ever — a record that says less than nothing about what the trainer did. Detaching needs
    a finalize-on-inspection path; until that exists the honest interface has no such flag.
    """
    from minegs.cli.main import app
    from typer.testing import CliRunner

    r = CliRunner().invoke(
        app,
        ["train", "run", str(synthetic.dataset_dir), "--profile", "light", "--native", "--no-wait"],
    )
    assert r.exit_code != 0
    assert "no such option" in " ".join(r.output.split()).lower()


# ------------------------------------------------- B1: a fresh run needs a fresh directory


def test_a_second_run_cannot_inherit_the_first_runs_artifacts(synthetic, tmp_path, gpu, trainer):
    """B1: valid stale artifacts + a trainer that writes nothing must not read as success.

    Evidence is discovered in ``backend_out`` after the trainer exits, and nothing clears it
    between runs. Without the refusal, run two finds run one's checkpoint, stats and PLY —
    every postcondition passes on someone else's work, and "exit 0 having produced nothing"
    is recorded as a verified baseline.
    """
    from minegs.core.errors import ContractError

    trainer(n=64, span=8.0)
    h, run_dir = _run(synthetic, tmp_path)
    assert h.wait(poll_s=0.01) is RunStatus.SUCCEEDED
    stale = run_dir / "backend_out" / "ply" / "point_cloud_9.ply"
    assert stale.is_file()  # a genuine, complete artifact from run one

    # run two into the same directory, with a trainer that produces nothing at all
    trainer(write_ckpt=False, write_ply=False, write_stats=False, write_renders=False)
    with pytest.raises(ContractError, match="already holds"):
        _run(synthetic, tmp_path)

    # and run one's record is untouched by the attempt
    assert load_record(run_dir).status is RunStatus.SUCCEEDED
    assert stale.is_file()


def test_the_refusal_comes_before_anything_is_written(synthetic, tmp_path, gpu, trainer):
    """A directory holding one stray file is refused without being added to."""
    from minegs.core.errors import ContractError

    run_dir = tmp_path / "runs" / "r1"
    run_dir.mkdir(parents=True)
    (run_dir / "notes.txt").write_text("someone's working notes")
    with pytest.raises(ContractError, match="already holds"):
        _run(synthetic, tmp_path)
    assert sorted(p.name for p in run_dir.iterdir()) == ["notes.txt"]


# ------------------------------------------------- B2: one GPU, both paths


@pytest.mark.parametrize("spec", ["all", "device=0,1", "2", "0", ""])
def test_a_multi_gpu_spec_is_refused(spec):
    """B2: gsplat decides to go distributed from the device count alone, with no flag to decline.

    Its PLY export is not rank-qualified (upstream writes ``ply/point_cloud_{step}.ply`` with no
    rank in the name and no rank guard), so several ranks race on one file. A bare integer is
    refused too: to docker ``--gpus 2`` means two GPUs, not GPU 2.
    """
    from minegs.core.errors import ContractError
    from minegs.train.runner.base import single_device_index

    with pytest.raises(ContractError, match="more than one GPU"):
        single_device_index(spec)


@pytest.mark.parametrize(("spec", "want"), [("device=0", "0"), ("device=3", "3")])
def test_one_device_is_accepted_by_index(spec, want):
    from minegs.train.runner.base import single_device_index

    assert single_device_index(spec) == want


def test_the_native_path_exposes_exactly_one_gpu(synthetic, tmp_path, gpu, trainer, monkeypatch):
    """CUDA_VISIBLE_DEVICES is what gsplat's launcher reads, and there is no docker to narrow."""
    seen: list[dict] = []
    real_popen = runner_local.subprocess.Popen

    def spy(argv, **kw):
        if "--result_dir" in argv:
            seen.append(dict(kw.get("env") or {}))
        return real_popen(argv, **kw)

    monkeypatch.setattr(runner_local.subprocess, "Popen", spy)
    h, _ = _run(synthetic, tmp_path)
    h.wait(poll_s=0.01)
    assert seen and seen[0].get("CUDA_VISIBLE_DEVICES") == "0"


def test_the_docker_path_narrows_the_device_and_says_so_inside(
    synthetic, tmp_path, gpu, monkeypatch
):
    """--gpus decides what the container can see; CUDA_VISIBLE_DEVICES is what gsplat reads."""
    monkeypatch.setattr(runner_local, "docker_available", lambda: True)
    monkeypatch.setattr(
        runner_local,
        "container_runtime_info",
        lambda *a, **k: {"source": "container", "gsplat": "1.5.3", "capability": "8.6"},
    )
    seen: list[list[str]] = []
    real_popen = runner_local.subprocess.Popen

    def spy(argv, **kw):
        # docker is not installed here, and provenance's git probes go through Popen too, so
        # stand in for the container launch only and let everything else run for real.
        if argv and argv[0] == "docker":
            seen.append(list(argv))
            return real_popen([sys.executable, "-c", ""], **kw)
        return real_popen(argv, **kw)

    monkeypatch.setattr(runner_local.subprocess, "Popen", spy)
    r = get_runner(
        "local",
        RunnerConfig(runner="local", native=False, image="minegs:gpu@sha256:" + "a" * 64),
    )
    r.submit(
        RunConfig(
            dataset_dir=str(synthetic.dataset_dir),
            profile="light",
            run_dir=str(tmp_path / "runs" / "d1"),
            overrides={"max_steps": 10, "max_images": 4},
        )
    )
    argv = seen[0]
    assert argv[:3] == ["docker", "run", "--rm"]
    assert "--gpus" in argv and argv[argv.index("--gpus") + 1] == "device=0"
    assert "CUDA_VISIBLE_DEVICES=0" in argv
    assert "all" not in argv


def test_a_multi_gpu_runner_config_never_reaches_the_trainer(synthetic, tmp_path, gpu, trainer):
    """The refusal is on the run, not only on the helper."""
    from minegs.core.errors import ContractError

    r = get_runner("local", RunnerConfig(runner="local", native=True, gpus="all"))
    with pytest.raises(ContractError, match="more than one GPU"):
        r.submit(
            RunConfig(
                dataset_dir=str(synthetic.dataset_dir),
                profile="light",
                run_dir=str(tmp_path / "runs" / "multi"),
            )
        )


# ------------------------------------------------- S2: the record is a versioned schema


def test_a_pre_0d2_run_record_still_loads():
    """S2: 1.1 adds evidence fields, so a 1.0 record migrates forward rather than failing."""
    from minegs.train.runner.base import RunRecord

    old = {
        "schema_version": "1.0",
        "run_id": "gsplat_20260101_abcdef",
        "dataset_id": "d",
        "dataset_hash": "0" * 64,
        "backend": {"name": "gsplat", "version": "1.5.3"},
        "profile": {},
        "runner": "local",
        "provenance": {"git_commit": "abc", "source_assets": [], "tool_versions": {}},
    }
    rec = RunRecord.from_dict(old)
    # 1.0 -> 1.1 (0D.2 evidence) -> 1.2 (Phase 4 trainer evidence) -> 1.3 (Phase 5 chunk)
    # -> 1.4 (Phase 6 remote evidence; null for a run that never ran remotely)
    assert rec.schema_version == "1.4" and rec.chunk is None
    assert rec.remote_execution is None and rec.remote_sync is None
    # a 1.0 run recorded no evidence, and the migration does not invent any
    assert rec.final_model is None and rec.observed_final_step is None and rec.extents == {}
    assert rec.trainer == {} and rec.depth_supervision is None and rec.trainer_config == {}


def test_a_fresh_run_record_is_written_at_the_current_schema(synthetic, tmp_path, gpu, trainer):
    """The label on disk says which fields the record was written with, before any migration."""
    from minegs.train.runner.base import RunRecord

    h, run_dir = _run(synthetic, tmp_path)
    h.wait(poll_s=0.01)
    assert json.loads((run_dir / "run.json").read_text())["schema_version"] == (
        RunRecord.SCHEMA_VERSION
    )


def test_the_docker_path_runs_the_image_trainer_even_with_a_host_override(
    synthetic, tmp_path, gpu, trainer, monkeypatch
):
    """MINEGS_GSPLAT_TRAINER names a host file for --native; the container does not have it."""
    from minegs.train.backends.gsplat import TRAINER_IMAGE_PATH

    host = os.environ["MINEGS_GSPLAT_TRAINER"]
    assert Path(host).is_file()
    monkeypatch.setattr(runner_local, "docker_available", lambda: True)
    asked: list[str] = []

    def runtime(image, device, trainer_path, *a, **k):
        asked.append(str(trainer_path))
        return {"source": "container", "gsplat": "1.5.3", "capability": "8.6"}

    monkeypatch.setattr(runner_local, "container_runtime_info", runtime)
    seen: list[list[str]] = []
    real_popen = runner_local.subprocess.Popen

    def spy(argv, **kw):
        if argv and argv[0] == "docker":
            seen.append(list(argv))
            return real_popen([sys.executable, "-c", ""], **kw)
        return real_popen(argv, **kw)

    monkeypatch.setattr(runner_local.subprocess, "Popen", spy)
    r = get_runner(
        "local",
        RunnerConfig(runner="local", native=False, image="minegs:gpu@sha256:" + "a" * 64),
    )
    h = r.submit(
        RunConfig(
            dataset_dir=str(synthetic.dataset_dir),
            profile="light",
            run_dir=str(tmp_path / "runs" / "d2"),
            overrides={"max_steps": 10, "max_images": 4},
        )
    )
    argv = seen[0]
    assert TRAINER_IMAGE_PATH in argv and host not in argv
    assert asked == [TRAINER_IMAGE_PATH]
    rec = json.loads((Path(h.run_dir) / "run.json").read_text())
    assert host not in json.dumps(rec["trainer"]) and host not in json.dumps(rec["command"])


def _docker_run(synthetic, tmp_path, monkeypatch, reported, name, image=None):
    monkeypatch.setattr(runner_local, "docker_available", lambda: True)
    monkeypatch.setattr(
        runner_local,
        "container_runtime_info",
        lambda *a, **k: {"source": "container", "gsplat": reported, "capability": "8.6"},
    )
    launched: list[list[str]] = []
    real_popen = runner_local.subprocess.Popen

    def spy(argv, **kw):
        if argv and argv[0] == "docker":
            launched.append(list(argv))
            return real_popen([sys.executable, "-c", ""], **kw)
        return real_popen(argv, **kw)

    monkeypatch.setattr(runner_local.subprocess, "Popen", spy)
    r = get_runner(
        "local",
        RunnerConfig(runner="local", native=False, image=image or "minegs:gpu@sha256:" + "a" * 64),
    )
    run_dir = tmp_path / "runs" / name
    cfg = RunConfig(
        dataset_dir=str(synthetic.dataset_dir),
        profile="light",
        run_dir=str(run_dir),
        overrides={"max_steps": 10, "max_images": 4},
    )
    return r, cfg, run_dir, launched


def test_a_docker_run_records_the_image_gsplat_not_the_hosts(
    synthetic, tmp_path, gpu, trainer, monkeypatch
):
    """Gate prep: the host may have no gsplat at all; the image is what trained."""
    from minegs.train.backends import gsplat as gsplat_backend

    monkeypatch.setattr(gsplat_backend.GsplatBackend, "version", lambda self: "0.0-host")
    r, cfg, run_dir, launched = _docker_run(synthetic, tmp_path, monkeypatch, "1.5.3", "img")
    r.submit(cfg)
    rec = json.loads((run_dir / "run.json").read_text())
    assert launched and rec["backend"]["version"] == "1.5.3"
    # where it came from is the runtime's record; backend keeps the pod's exact keys
    assert rec["runtime"]["source"] == "container" and rec["runtime"]["gsplat"] == "1.5.3"
    assert rec["backend"] == {"name": "gsplat", "version": "1.5.3"}


def test_a_docker_run_and_a_pod_run_of_one_experiment_pair(
    synthetic, tmp_path, gpu, trainer, monkeypatch
):
    """Review C1: a key only the docker route wrote made Local<->RunPod never a pair.

    The pod's record is what ``Runner.prepare`` writes inside the image (whose gsplat is the
    pin); the docker run's record must fingerprint the same, keys and all.
    """
    from minegs.eval.compare.execution import fingerprint
    from minegs.train.backends import gsplat as gsplat_backend
    from minegs.train.runner.base import RunRecord

    monkeypatch.setattr(gsplat_backend.GsplatBackend, "version", lambda self: "0.0-host")
    r, cfg, run_dir, _launched = _docker_run(synthetic, tmp_path, monkeypatch, "1.5.3", "pair")
    r.submit(cfg)
    local = RunRecord.load(run_dir / "run.json")
    pod = local.model_copy(deep=True)
    pod.backend = {"name": "gsplat", "version": "1.5.3"}  # base.prepare on the pod
    pod.runner = "runpod"
    assert fingerprint(local) == fingerprint(pod)


def test_an_image_that_does_not_report_its_capability_never_launches(
    synthetic, tmp_path, gpu, trainer, monkeypatch
):
    """Review C-FAIL-1: not knowing the architecture is not passing it (the pod refuses too)."""
    from minegs.core.errors import ContractError

    r, cfg, _run_dir, launched = _docker_run(synthetic, tmp_path, monkeypatch, "1.5.3", "nocap")
    monkeypatch.setattr(
        runner_local,
        "container_runtime_info",
        lambda *a, **k: {"source": "container", "gsplat": "1.5.3", "capability": None},
    )
    with pytest.raises(ContractError, match="did not report its device's compute capability"):
        r.submit(cfg)
    assert launched == []


def test_the_docker_route_refuses_the_placeholder_digest_before_asking_the_image(
    synthetic, tmp_path, gpu, trainer, monkeypatch
):
    """Review C-TEST-2: the shipped all-zero digest is refused at the call site, not only in
    ``require_pinned_image``: no probe container, no training container."""
    from minegs.core.errors import ContractError

    r, cfg, _run_dir, launched = _docker_run(
        synthetic, tmp_path, monkeypatch, "1.5.3", "zero", image="minegs:gpu@sha256:" + "0" * 64
    )
    asked: list = []
    monkeypatch.setattr(
        runner_local, "container_runtime_info", lambda *a, **k: asked.append(a) or {}
    )
    with pytest.raises(ContractError, match="placeholder"):
        r.submit(cfg)
    assert launched == [] and asked == []


def test_an_image_without_the_pinned_gsplat_never_launches(
    synthetic, tmp_path, gpu, trainer, monkeypatch
):
    from minegs.core.errors import ContractError

    r, cfg, _run_dir, launched = _docker_run(synthetic, tmp_path, monkeypatch, "1.4.0", "old")
    with pytest.raises(ContractError, match=r"reports gsplat 1\.4\.0"):
        r.submit(cfg)
    assert launched == []


@pytest.mark.parametrize(
    "image, match",
    [
        ("ghcr.io/x/minegs:gpu", "not pinned by digest"),
        ("ghcr.io/x/minegs:gpu@sha256:abc", "not pinned by digest"),
        ("ghcr.io/x/minegs:gpu@sha256:" + "0" * 64, "placeholder"),
    ],
)
def test_the_shipped_placeholder_digest_is_not_an_image(image, match):
    from minegs.core.errors import ContractError
    from minegs.train.runner.base import require_pinned_image

    with pytest.raises(ContractError, match=match):
        require_pinned_image(image)
    assert require_pinned_image("r/m@sha256:" + "ab" * 32) == "sha256:" + "ab" * 32


def test_a_gpu_outside_the_image_architectures_never_launches(
    synthetic, tmp_path, gpu, trainer, monkeypatch
):
    """Gate prep: the docker route refuses what the RunPod worker refuses."""
    from minegs.core.errors import ContractError

    r, cfg, _run_dir, launched = _docker_run(synthetic, tmp_path, monkeypatch, "1.5.3", "arch")
    monkeypatch.setattr(
        runner_local,
        "container_runtime_info",
        lambda *a, **k: {"source": "container", "gsplat": "1.5.3", "capability": "12.0"},
    )
    with pytest.raises(ContractError, match=r"compute capability 12\.0"):
        r.submit(cfg)
    assert launched == []


def test_the_probe_reports_the_capability_in_the_form_the_check_compares(
    tmp_path, monkeypatch, capsys
):
    """Review C-TEST-3: run the probe itself against a stand-in torch and gsplat, so a wrong
    capability format is found here rather than as a refusal of every real docker run."""
    import hashlib
    import types

    from minegs.train.runner.base import _PROBE, IMAGE_CUDA_ARCHS

    cuda = types.SimpleNamespace(
        is_available=lambda: True,
        device_count=lambda: 1,
        get_device_capability=lambda i: (8, 6),
        get_device_name=lambda i: "stand-in GPU",
    )
    fake_torch = types.SimpleNamespace(
        __version__="2.4.0", version=types.SimpleNamespace(cuda="12.4"), cuda=cuda
    )
    monkeypatch.setitem(sys.modules, "torch", fake_torch)
    monkeypatch.setitem(sys.modules, "gsplat", types.SimpleNamespace(__version__="1.5.3"))
    script = tmp_path / "simple_trainer.py"
    script.write_text("# trainer\n")
    monkeypatch.setattr(sys, "argv", ["-c", str(script)])
    exec(compile(_PROBE, "<probe>", "exec"), {"__name__": "__main__"})
    line = next(ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("MINEGS_PROBE"))
    info = json.loads(line[len("MINEGS_PROBE") :])
    assert info["capability"] == "8.6" and info["capability"] in IMAGE_CUDA_ARCHS
    assert info["gsplat"] == "1.5.3"
    assert info["trainer_sha256"] == hashlib.sha256(script.read_bytes()).hexdigest()
