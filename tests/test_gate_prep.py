"""Real-data gate preparation: the repository-side blockers that would stop a first G2/G3 run.

Each test pins one thing an operator would otherwise discover on a GPU machine (or a paid pod):
a workflow that cannot name its image, a dataset hash the runbooks ask for but no command
prints, a preflight that says what is missing before anything runs.
"""

from __future__ import annotations

import json

import pytest
import yaml
from minegs.core.errors import ContractError
from minegs.e2e.runner import E2EConfig
from minegs.e2e.stages import _runner_config

IMAGE = "ghcr.io/example/minegs:gpu@sha256:" + "ab" * 32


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
    assert secret not in res.output and secret not in out.read_text()
    report = json.loads(out.read_text())
    (g,) = report["gates"]
    assert g["gate"] == "6" and g["ready"] is True
    assert {c["name"] for c in g["checks"]} >= {"secret:RUNPOD_API_KEY", "image:pinned"}


def test_preflight_blocks_on_the_shipped_placeholders_and_exits_2(tmp_path, monkeypatch):
    from minegs.cli.main import app
    from typer.testing import CliRunner

    monkeypatch.delenv("RUNPOD_API_KEY", raising=False)
    res = CliRunner().invoke(
        app, ["gate", "preflight", "-g", "6", "--config", "configs/runner/runpod.yaml"]
    )
    text = res.output.replace("\n", " ")
    assert res.exit_code == 2
    assert "placeholder digest" in text and "network_volume_id is null" in text
    assert "RUNPOD_API_KEY is not set" in text


def test_preflight_refuses_an_unknown_gate_and_never_runs_anything(monkeypatch):
    import subprocess

    from minegs.gates.preflight import GATES, preflight

    with pytest.raises(ContractError, match="unknown gate"):
        preflight(["7"])
    calls: list = []
    real = subprocess.run

    def watch(argv, *a, **k):
        calls.append(list(argv))
        return real(argv, *a, **k)

    monkeypatch.setattr(subprocess, "run", watch)
    preflight(list(GATES))
    # probes only: nothing pulls, starts a container, or reaches a provider
    assert all(c[0] in ("nvidia-smi", "colmap") for c in calls), calls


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
