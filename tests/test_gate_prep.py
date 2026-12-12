"""Real-data gate preparation: the repository-side blockers that would stop a first G2/G3 run.

Each test pins one thing an operator would otherwise discover on a GPU machine (or a paid pod):
a workflow that cannot name its image, a dataset hash the runbooks ask for but no command
prints, a preflight that says what is missing before anything runs.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from minegs.core.errors import ContractError
from minegs.e2e.runner import E2EConfig
from minegs.e2e.stages import _runner_config

IMAGE = "ghcr.io/example/minegs:gpu@sha256:" + "ab" * 32
REPO = Path(__file__).resolve().parents[1]


def _flat(text: str) -> str:
    """The terminal wraps long lines; a secret split across two must still be found."""
    return "".join(text.split())


def _runner_yaml(tmp_path, **over):
    d = {"schema_version": "1.1", "runner": "local", "native": False, "image": IMAGE}
    d.update(over)
    p = tmp_path / "runner.yaml"
    p.write_text(yaml.safe_dump(d))
    return p


def test_the_workflow_hands_its_runner_config_to_the_train_stage(tmp_path):
    p = _runner_yaml(tmp_path, gpus="device=1")
    cfg = E2EConfig(runner_config="runner.yaml").resolve_paths(tmp_path)
    assert cfg.runner_config == str(p.resolve())
    rc = _runner_config(cfg)
    assert rc.image == IMAGE and rc.gpus == "device=1"
    # without one, the old default is unchanged
    rc0 = _runner_config(E2EConfig())
    assert (rc0.runner, rc0.native, rc0.image) == ("local", False, "")


def test_a_runner_config_that_disagrees_with_the_workflow_is_refused(tmp_path):
    _runner_yaml(tmp_path, native=True)
    cfg = E2EConfig(runner_config="runner.yaml").resolve_paths(tmp_path)
    with pytest.raises(ContractError, match="set them to agree"):
        _runner_config(cfg)


def test_an_older_ledger_is_not_condemned_by_the_new_field(tmp_path):
    """A config written before ``runner_config`` existed parses to the same settings."""
    from minegs.e2e.runner import Workflow, WorkflowState

    wf = Workflow(tmp_path / "wf", E2EConfig(source_e57="a.e57"))
    state = json.loads(wf.path.read_text())
    state["config"].pop("runner_config", None)
    wf.path.write_text(json.dumps(state))
    assert WorkflowState.load(wf.path)
    Workflow(tmp_path / "wf", E2EConfig(source_e57="a.e57"))  # no "different config" refusal


def test_dataset_validate_prints_the_hash_runs_record(synthetic):
    from minegs.cli.main import app
    from minegs.core.provenance import sha256_tree
    from minegs.train.runner.base import DATASET_HASH_PATTERNS
    from typer.testing import CliRunner

    res = CliRunner().invoke(app, ["dataset", "validate", str(synthetic.dataset_dir)])
    assert res.exit_code == 0, res.output
    want = sha256_tree(synthetic.dataset_dir, DATASET_HASH_PATTERNS)
    assert f"dataset_hash={want}" in res.output.replace("\n", "")


def _runpod_yaml(tmp_path, volume):
    p = tmp_path / "runpod.yaml"
    p.write_text(
        yaml.safe_dump(
            {
                "schema_version": "1.1",
                "runner": "runpod",
                "image": IMAGE,
                "gpu_types": ["NVIDIA RTX A5000"],
                "network_volume_id": "vol123",
                "volume_mount": "/data",
                "sync": {"remote": str(volume)},
            }
        )
    )
    return p


def test_preflight_reports_presence_of_a_secret_never_its_value(tmp_path, monkeypatch):
    from minegs.cli.main import app
    from minegs.gates import preflight as pf
    from typer.testing import CliRunner

    secret = "rp-secret-value-not-to-print"
    _Machine(monkeypatch)
    monkeypatch.setenv("RUNPOD_API_KEY", secret)
    monkeypatch.setattr(
        pf, "check_runpod_sdk", lambda: pf.Check("python:runpod", pf.OK, "runpod 1.12.0")
    )
    volume = tmp_path / "vol"
    volume.mkdir()
    cfg = _runpod_yaml(tmp_path, volume)
    out = tmp_path / "pre.json"
    res = CliRunner().invoke(
        app, ["gate", "preflight", "-g", "6", "--config", str(cfg), "--out", str(out)]
    )
    assert res.exit_code == 0, res.output
    assert secret not in _flat(res.output) and secret not in out.read_text()
    report = json.loads(out.read_text())
    (g,) = report["gates"]
    assert g["gate"] == "6" and g["ready"] is True
    assert {c["name"] for c in g["checks"]} >= {"secret:RUNPOD_API_KEY", "image:pinned"}


def test_preflight_blocks_on_the_shipped_placeholders_and_exits_2(tmp_path, monkeypatch):
    from minegs.cli.main import app
    from typer.testing import CliRunner

    monkeypatch.delenv("RUNPOD_API_KEY", raising=False)
    res = CliRunner().invoke(
        app,
        ["gate", "preflight", "-g", "6", "--config", str(REPO / "configs/runner/runpod.yaml")],
    )
    text = res.output.replace("\n", " ")
    assert res.exit_code == 2
    assert "placeholder digest" in text and "network_volume_id is null" in text
    assert "RUNPOD_API_KEY is not set" in text


class _Machine:
    """A CUDA machine as the probes see it, and a tripwire for anything that is not a probe.

    Every command preflight may run is answered here from canned output; anything else (a
    docker pull, a container, a provider CLI) fails the test *before* it runs. Popen,
    os.system and socket connections are refused outright (review C-TEST-1). torch is a
    stand-in: the real one runs ldconfig while it imports, which is torch's business, and the
    host here has no CUDA for it to find anyway.
    """

    PROBES = {
        ("nvidia-smi", "-L"): "GPU 0: stand-in (UUID: GPU-0)\n",
        ("nvidia-smi", "--query-gpu=index,compute_cap"): "0, 8.6\n1, 12.0\n",
        # COLMAP 3.x/4.x refuse --version (exit non-zero); the banner is under -h
        ("colmap", "--version"): "",
        ("colmap", "-h"): "COLMAP 4.0.1 -- Structure-from-Motion\n",
        ("rclone", "listremotes"): "rs3:\n",
    }

    def __init__(self, monkeypatch, which=True):
        import os
        import shutil
        import socket

        self.calls: list[list[str]] = []
        self.returncode: dict[tuple[str, str], int] = {("colmap", "--version"): 1}
        monkeypatch.setattr(subprocess, "run", self.run)
        monkeypatch.setattr(subprocess, "Popen", self.refuse)
        monkeypatch.setattr(os, "system", self.refuse)
        monkeypatch.setattr(socket.socket, "connect", self.refuse)
        if which:
            monkeypatch.setattr(shutil, "which", lambda name, *a, **k: f"/usr/bin/{name}")
        cuda = SimpleNamespace(
            is_available=lambda: True,
            device_count=lambda: 1,
            get_device_capability=lambda i: (8, 6),
        )
        import importlib.machinery
        import sys
        import types

        torch = types.ModuleType("torch")
        torch.__spec__ = importlib.machinery.ModuleSpec("torch", None)
        torch.__version__, torch.cuda = "2.4.0", cuda
        monkeypatch.setitem(sys.modules, "torch", torch)

    def run(self, argv, *a, **k):
        argv = [str(x) for x in argv]
        self.calls.append(argv)
        key = (Path(argv[0]).name, argv[1] if len(argv) > 1 else "")
        if key not in self.PROBES:
            raise AssertionError(f"preflight ran something that is not a probe: {argv}")
        out = self.PROBES[key]
        return subprocess.CompletedProcess(argv, self.returncode.get(key, 0), out, "")

    @staticmethod
    def refuse(*a, **k):
        raise AssertionError(f"preflight started a process or a connection: {a}")


def _rc(**over):
    from minegs.train.runner.base import RunnerConfig

    return RunnerConfig(**{"runner": "local", "image": IMAGE, **over})


def _pod_rc(tmp_path, **over):
    vol = tmp_path / "vol"
    vol.mkdir(exist_ok=True)
    base = {
        "runner": "runpod",
        "image": IMAGE,
        "gpu_types": ["NVIDIA RTX A5000"],
        "network_volume_id": "vol123",
        "sync": {"remote": str(vol)},
    }
    return _rc(**{**base, **over})


def _by_name(report):
    return {c.name: c for c in report.checks}


def test_preflight_refuses_an_unknown_gate_and_never_runs_anything(tmp_path, monkeypatch):
    from minegs.gates.preflight import GATES, preflight

    with pytest.raises(ContractError, match="unknown gate"):
        preflight(["7"])
    m = _Machine(monkeypatch)
    for kw in (
        {},
        {"native": True},
        {"runner_config": _rc()},
        {"runner_config": _pod_rc(tmp_path)},
        {"runner_config": _pod_rc(tmp_path, sync={"remote": "rs3:vol"})},
    ):
        preflight(list(GATES), **kw)
    # the probes did run (this is not a vacuous pass on a machine without them) ...
    ran = {(Path(c[0]).name, c[1]) for c in m.calls}
    assert {("nvidia-smi", "-L"), ("nvidia-smi", "--query-gpu=index,compute_cap")} <= ran
    assert ("colmap", "-h") in ran and ("rclone", "listremotes") in ran


def test_the_gates_are_listed_in_the_documented_order():
    """Review C-DOC-10: the CLI help, docs/GATES.md §7 and the default run agree."""
    from minegs.gates.preflight import GATES

    assert list(GATES) == ["0b", "0c", "0d", "1", "2", "3-acceptance", "3", "4", "5", "6", "8"]
    doc = (REPO / "docs" / "GATES.md").read_text()
    rows = [ln.split("|")[2].strip().strip("`") for ln in doc.splitlines() if ln.startswith("| ")]
    assert [r for r in rows if r in GATES] == list(GATES)


def test_a_native_or_runpod_route_cannot_be_ready_for_the_0d_baseline(tmp_path, monkeypatch):
    """Review C3/C-DOC-4: 0D.2 item 1 is the image digest, which only local docker records."""
    from minegs.gates.preflight import preflight

    _Machine(monkeypatch)
    (ok,) = preflight(["0d"], runner_config=_rc())
    assert ok.ready, [(c.name, c.status, c.detail) for c in ok.checks]
    (native,) = preflight(["0d"], runner_config=_rc(native=True), native=True)
    assert not native.ready and _by_name(native)["route"].status == "missing"
    (pod,) = preflight(["0d"], runner_config=_pod_rc(tmp_path))
    assert not pod.ready and "RunPod" in _by_name(pod)["route"].detail


def test_a_runpod_config_is_checked_as_runpod_for_the_training_gates(tmp_path, monkeypatch):
    """Review C3: gates 4/5 on RunPod need the pod's requirements, not local docker's."""
    from minegs.gates.preflight import preflight

    _Machine(monkeypatch)
    monkeypatch.setenv("RUNPOD_API_KEY", "x")
    (g,) = preflight(["4"], runner_config=_pod_rc(tmp_path, network_volume_id=None))
    names = _by_name(g)
    assert "docker" not in names and names["config:network_volume_id"].status == "missing"
    assert not g.ready


def test_more_than_one_visible_gpu_is_not_ready(monkeypatch):
    """Review C3: the local runner refuses gpus=all (single_device_index); so does preflight."""
    from minegs.gates.preflight import preflight

    _Machine(monkeypatch)
    for native in (False, True):
        (g,) = preflight(["1"], runner_config=_rc(gpus="all", native=native), native=native)
        assert _by_name(g)["config:gpus"].status == "missing" and not g.ready


@pytest.mark.parametrize(
    "gpus, status",
    [("device=0", "ok"), ("device=1", "missing"), ("device=7", "unknown")],
)
def test_the_gpu_architecture_is_checked_for_the_device_that_will_train(monkeypatch, gpus, status):
    """Review C-DOC-5: device 0 is 8.6 (built for), device 1 is 12.0 (not), device 7 absent."""
    from minegs.gates.preflight import check_gpu_arch

    _Machine(monkeypatch)
    assert check_gpu_arch(_rc(gpus=gpus)).status == status


def test_a_driver_that_cannot_report_compute_cap_is_unknown(monkeypatch):
    from minegs.gates.preflight import check_gpu_arch

    m = _Machine(monkeypatch)
    m.returncode[("nvidia-smi", "--query-gpu=index,compute_cap")] = 6
    assert check_gpu_arch(_rc()).status == "unknown"


@pytest.mark.parametrize(
    "why, over, name",
    [
        (
            "mount that does not exist",
            {"sync": {"remote": "/no/such/volume"}},
            "config:sync.remote",
        ),
        ("not a string", {"sync": {"remote": 12345}}, "config:sync.remote"),
        ("no gpu types", {"gpu_types": []}, "config:gpu_types"),
        ("unsafe volume id", {"network_volume_id": "../../x y"}, "config:network_volume_id"),
        ("two gpus", {"gpu_count": 2}, "config:gpu_count"),
        ("root mount", {"volume_mount": "/"}, "config:volume_mount"),
        (
            "rclone remote rclone does not know",
            {"sync": {"remote": "other:vol"}},
            "config:sync.remote",
        ),
        # re-verify N5: "$" matched before a trailing newline in all three validators
        ("volume id then newline", {"network_volume_id": "vol\n"}, "config:network_volume_id"),
        ("mount then newline", {"volume_mount": "/data\n"}, "config:volume_mount"),
        ("remote then newline", {"sync": {"remote": "rs3:vol\n"}}, "config:sync.remote"),
    ],
)
def test_preflight_refuses_what_the_runpod_runner_refuses(tmp_path, monkeypatch, why, over, name):
    """Review C2: no "ready" for a config the runner itself refuses before any cost."""
    from minegs.gates.preflight import preflight
    from minegs.train.runner.runpod import RunPodRunner

    _Machine(monkeypatch)
    monkeypatch.setenv("RUNPOD_API_KEY", "x")
    rc = _pod_rc(tmp_path, **over)
    (g,) = preflight(["6"], runner_config=rc)
    assert _by_name(g)[name].status == "missing" and not g.ready, why
    if name != "config:sync.remote":
        with pytest.raises(ContractError):
            RunPodRunner(rc)._check_config()


def test_a_blank_api_key_is_not_a_key(monkeypatch):
    """Review C2: the same test require_api_key applies."""
    from minegs.gates.preflight import check_runpod_key

    monkeypatch.setenv("RUNPOD_API_KEY", "   ")
    assert check_runpod_key().status == "missing"


def test_a_credential_in_sync_remote_is_never_printed(tmp_path, monkeypatch):
    """Review C-SEC-1: a connection-string remote carries its secret inline."""
    from minegs.cli.main import app
    from minegs.train.remote.store import store_for
    from typer.testing import CliRunner

    _Machine(monkeypatch)
    secret = "S3-SECRET-NOT-TO-PRINT"
    remote = f":s3,provider=Other,access_key_id=AK,secret_access_key={secret}:bucket/vol"
    cfg = tmp_path / "rp.yaml"
    d = {"schema_version": "1.1", "runner": "runpod", "image": IMAGE, "gpu_types": ["A"]}
    cfg.write_text(yaml.safe_dump({**d, "network_volume_id": "v1", "sync": {"remote": remote}}))
    out = tmp_path / "pre.json"
    res = CliRunner().invoke(
        app, ["gate", "preflight", "-g", "6", "--config", str(cfg), "--out", str(out)]
    )
    assert res.exit_code == 2
    assert secret not in _flat(res.output) and secret not in out.read_text()
    checks = {c["name"]: c for c in json.loads(out.read_text())["gates"][0]["checks"]}
    assert checks["config:sync.remote"]["status"] == "missing"
    # and the runner's own refusal (store.py) does not echo it either
    with pytest.raises(ContractError) as e:
        store_for(remote)
    assert secret not in str(e.value)


def test_preflight_failures_are_reported_not_crashed(tmp_path, monkeypatch):
    """Review C5/C-DOC-8: a missing config is exit 2; a torch that cannot import is missing."""
    import importlib.metadata as md
    import sys

    from minegs.cli.main import app
    from minegs.gates import preflight as pf
    from typer.testing import CliRunner

    res = CliRunner().invoke(app, ["gate", "preflight", "--config", str(tmp_path / "no.yaml")])
    assert res.exit_code == 2 and "does not exist" in " ".join(res.output.split())
    monkeypatch.setattr(pf.importlib.util, "find_spec", lambda m: object())
    monkeypatch.setitem(sys.modules, "torch", None)  # import torch -> ImportError
    assert pf.check_torch_cuda().status == "missing"

    def gone(m):
        raise md.PackageNotFoundError(m)

    monkeypatch.setattr(md, "version", gone)
    assert pf.check_runpod_sdk().status == "unknown"


@pytest.mark.parametrize(
    "check, dist, version, status",
    [
        ("check_runpod_sdk", "runpod", "1.12.0rc1", "unknown"),
        ("check_runpod_sdk", "runpod", "1.13.0", "missing"),
        ("check_runpod_sdk", "runpod", "1.12.2", "ok"),
        ("check_zstandard", "zstandard", "0.24.0", "missing"),
        ("check_zstandard", "zstandard", "0.25.0", "ok"),
        ("check_viser", "viser", "1.1.1.post1", "unknown"),
        ("check_viser", "viser", "1.2.0", "missing"),
    ],
)
def test_versions_are_compared_with_the_pyproject_pins(monkeypatch, check, dist, version, status):
    """Review C8: only a plain release is compared; a pre-release is not guessed at."""
    import importlib.metadata as md

    from minegs.gates import preflight as pf

    real = md.version
    monkeypatch.setattr(pf.importlib.util, "find_spec", lambda m: object())
    monkeypatch.setattr(md, "version", lambda m: version if m == dist else real(m))
    assert getattr(pf, check)().status == status


def test_disk_is_unknown_where_the_runbook_needs_it_and_no_number_is_given(tmp_path):
    """Review C9: the amount is the operator's (--min-free-gb); it is never extrapolated."""
    from minegs.gates.preflight import check_disk, preflight

    assert check_disk(tmp_path, None, required=True).status == "unknown"
    assert check_disk(tmp_path, None, required=False).status == "info"
    assert check_disk(tmp_path, 0.001, required=True).status == "ok"
    assert check_disk(tmp_path, 1e9, required=True).status == "missing"
    (g,) = preflight(["0b"], work_dir=tmp_path, min_free_gb=1e9)
    assert not g.ready
    with pytest.raises(ContractError, match="positive"):
        preflight(["0b"], min_free_gb=0)


def test_ffmpeg_is_needed_only_for_video_in_the_manual_acceptance(monkeypatch):
    """Review C-DOC-12: PHASE3_ACCEPTANCE extracts frames with ffmpeg only from video."""
    import shutil

    from minegs.gates.preflight import check_ffmpeg

    monkeypatch.setattr(shutil, "which", lambda name, *a, **k: None)
    assert check_ffmpeg(video_only=True).status == "info"
    assert check_ffmpeg().status == "missing"


def _train_ctx(tmp_path, dataset_dir, runner_yaml, seen):
    from minegs.e2e.models import Stage, StageRecord, StageStatus
    from minegs.e2e.runner import StageContext, Workflow

    from test_depth_render import make_run

    def trainer(run_cfg, runner_cfg):
        seen.append(runner_cfg)
        run_dir = Path(run_cfg.run_dir)
        make_run(Path(run_cfg.dataset_dir), run_dir, run_id=run_dir.name)
        return run_dir

    cfg = E2EConfig(runner_config=str(runner_yaml), runs_dir=str(tmp_path / "runs"))
    wf = Workflow(tmp_path / "wf", cfg)
    wf.state.stages[Stage.DATASET] = StageRecord(
        stage=Stage.DATASET, status=StageStatus.SUCCEEDED, outputs={"dataset_dir": str(dataset_dir)}
    )
    return StageContext(
        stage=Stage.TRAIN, config=cfg, work_dir=tmp_path, state=wf.state, trainer=trainer
    )


def test_the_train_stage_trains_with_the_workflows_runner_config(dataset_small, tmp_path):
    """Review C-TEST-4: the stage itself, not only the helper, uses the runner config, and a
    re-pinned image is a different training input while a changed poll interval is not."""
    from minegs.e2e.stages import _train_inputs, _train_run

    p = _runner_yaml(tmp_path, gpus="device=1")
    seen: list = []
    ctx = _train_ctx(tmp_path, dataset_small.dataset_dir, p, seen)
    outcome = _train_run(ctx)
    (rc,) = seen
    assert rc.image == IMAGE and rc.gpus == "device=1"
    assert outcome.command["call"] == "minegs.train.runner.local.LocalRunner.submit"

    before = _train_inputs(ctx)
    _runner_yaml(tmp_path, gpus="device=1", poll_interval_s=300, data_root="/elsewhere")
    assert _train_inputs(ctx) == before  # transport, not computation (review C10)
    _runner_yaml(tmp_path, gpus="device=1", image=IMAGE.replace("ab" * 32, "cd" * 32))
    assert _train_inputs(ctx)["runner_config"]["image"] != before["runner_config"]["image"]

    _runner_yaml(tmp_path, native=True)
    with pytest.raises(ContractError, match="set them to agree"):
        _train_run(ctx)


def test_an_e2e_runpod_run_is_polled_at_the_configs_pace(monkeypatch):
    """Review C4: not a provider call every two seconds."""
    from minegs.e2e import stages
    from minegs.train.runner.base import RunStatus

    waits: list = []

    class Handle:
        run_dir = "/nowhere"

        def wait(self, poll_s):
            waits.append(poll_s)
            return RunStatus.SUCCEEDED

    runner = SimpleNamespace(submit=lambda run_cfg: Handle())
    monkeypatch.setattr("minegs.train.runner.get_runner", lambda name, cfg: runner)
    stages._default_trainer(None, SimpleNamespace(runner="runpod", poll_interval_s=45))
    stages._default_trainer(None, SimpleNamespace(runner="local", poll_interval_s=45))
    assert waits == [45.0, 2.0]


def test_the_phase8_gate_checks_the_viewer_and_export_versions(monkeypatch):
    """Gate 8 (H1/G2) needs viser 1.1.x and zstandard; a viser outside 1.1.x is not ready."""
    import importlib.metadata as md

    from minegs.gates import preflight as pf

    (g,) = pf.preflight(["8"])
    assert {c.name for c in g.checks} == {"python:viser", "python:zstandard"}
    real = md.version
    monkeypatch.setattr(pf.importlib.util, "find_spec", lambda m: object())
    monkeypatch.setattr(md, "version", lambda m: "0.2.7" if m == "viser" else real(m))
    c = pf.check_viser()
    assert c.status == pf.MISSING and ">=1.1.1,<1.2" in c.detail
    monkeypatch.setattr(md, "version", lambda m: "1.1.1" if m == "viser" else real(m))
    assert pf.check_viser().status == pf.OK


@pytest.mark.parametrize("name", ["rundpod", "RunPod", "runpod ", "slurm"])
def test_a_runner_no_runner_accepts_is_never_ready(monkeypatch, name):
    """Re-verify N1: a name get_runner refuses is not the local docker route by default."""
    from minegs.gates.preflight import GATES, preflight
    from minegs.train.runner import get_runner

    _Machine(monkeypatch)
    with pytest.raises(ContractError, match="unknown runner"):
        get_runner(name, _rc(runner=name))
    for g in preflight(
        [k for k in GATES if k not in ("0b", "0c", "3-acceptance", "8")], _rc(runner=name)
    ):
        assert not g.ready, g.gate


def test_gate_6_does_not_take_the_local_device_from_the_runpod_config(tmp_path, monkeypatch):
    """Re-verify N2: RunPod never reads ``gpus``; the local half's device is local.yaml's."""
    from minegs.gates.preflight import preflight

    _Machine(monkeypatch)
    monkeypatch.setenv("RUNPOD_API_KEY", "x")
    (g,) = preflight(["6"], runner_config=_pod_rc(tmp_path, gpus="device=1"))  # 12.0 there
    names = _by_name(g)
    assert "gpu:architecture" not in names and names["local-half"].status == "info"


def test_a_missing_mount_path_is_not_echoed(tmp_path, monkeypatch):
    """Re-verify N4: only an existing mount directory is shown in full."""
    from minegs.gates.preflight import check_runpod_config

    remote = "/mnt/secret-looking-path-xyz"
    checks = {c.name: c for c in check_runpod_config(_pod_rc(tmp_path, sync={"remote": remote}))}
    c = checks["config:sync.remote"]
    assert c.status == "missing" and remote not in c.detail


@pytest.mark.parametrize(
    "body",
    [
        "api_key: {secret}\n",  # a key pasted into the wrong place (extra="forbid")
        'sync: ":s3,secret_access_key={secret}:b"\n',  # the flat shape (sync is a mapping)
        # unterminated quote; short, because PyYAML's quoted snippet is cut at ~75 columns
        'sync: {{remote: ":s3,k={secret}}}\n',
    ],
)
def test_a_runner_config_error_never_prints_what_it_holds(tmp_path, body):
    """Re-verify N3: pydantic's input_value and PyYAML's quoted line are not printed."""
    from minegs.cli.main import app
    from typer.testing import CliRunner

    secret = "Zq9SECRET"
    cfg = tmp_path / "rp.yaml"
    cfg.write_text("schema_version: '1.1'\nrunner: runpod\n" + body.format(secret=secret))
    res = CliRunner().invoke(app, ["gate", "preflight", "-g", "6", "--config", str(cfg)])
    assert res.exit_code == 2, res.output
    assert secret not in _flat(res.output) and secret not in str(res.exception or "")


def test_the_console_prints_check_names_as_text(tmp_path):
    """Round-2 check R2-1: rich read "config:runner:" as the ":runner:" emoji shortcode."""
    from minegs.cli.main import app
    from typer.testing import CliRunner

    cfg = tmp_path / "typo.yaml"
    cfg.write_text(f"schema_version: '1.1'\nrunner: rundpod\nimage: {IMAGE}\n")
    res = CliRunner().invoke(app, ["gate", "preflight", "-g", "0d", "--config", str(cfg)])
    assert res.exit_code == 2 and "config:runner:" in _flat(res.output), res.output


def test_a_yaml_control_character_is_located_not_quoted(tmp_path):
    """Round-2 check R2-2: a ReaderError has a position but no mark; the content stays out."""
    from minegs.train.runner.base import RunnerConfig

    cfg = tmp_path / "ctrl.yaml"
    cfg.write_text("schema_version: '1.1'\nrunner: local\nimage: Zq9\x07SECRET\n")
    with pytest.raises(ContractError) as e:
        RunnerConfig.load(cfg)
    assert "character" in str(e.value) and "unknown position" not in str(e.value)
    assert "SECRET" not in str(e.value)
