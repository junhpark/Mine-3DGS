"""Phase 8 test scene: succeeded Gaussian runs written by hand, and a recording viser stand-in.

A run here is what ``minegs train`` leaves after ``normalize_outputs``: ``run.json`` plus one
``point_cloud/point_cloud_6999.ply`` in the upstream property order with the minegs frame
comment. Nothing is trained; the viewer and export only read these files.
"""

from __future__ import annotations

import sys
import types
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from minegs.core.manifest import Manifest
from minegs.core.pointcloud import PointCloud, read_ply, write_ply
from minegs.core.provenance import ProvenanceRecord, sha256_tree
from minegs.train.runner.base import DATASET_HASH_PATTERNS, RunRecord, RunStatus

FINAL = "point_cloud/point_cloud_6999.ply"


def gaussian_cloud(
    n: int, *, f_rest: int = 45, seed: int = 0, center=(0.0, 0.0, 0.0), frame="LOCAL_METRIC"
) -> PointCloud:
    rng = np.random.default_rng(seed)
    xyz = rng.normal(scale=1.0, size=(n, 3)) + np.asarray(center, np.float64)
    extra: dict[str, np.ndarray] = {}
    for i in range(3):
        extra[f"f_dc_{i}"] = rng.normal(scale=0.8, size=n).astype("f4")
    for i in range(f_rest):
        extra[f"f_rest_{i}"] = rng.normal(scale=0.1, size=n).astype("f4")
    extra["opacity"] = rng.normal(scale=2.0, size=n).astype("f4")
    for i in range(3):
        extra[f"scale_{i}"] = rng.uniform(-5.0, -2.0, size=n).astype("f4")
    q = rng.normal(size=(n, 4))
    q /= np.linalg.norm(q, axis=1, keepdims=True)
    for i in range(4):
        extra[f"rot_{i}"] = q[:, i].astype("f4")
    return PointCloud(xyz, normals=np.zeros((n, 3)), extra=extra, frame=frame)


def init_centre(dataset_dir: Path) -> np.ndarray:
    m = Manifest.load_dataset(dataset_dir)
    return read_ply(Path(dataset_dir) / m.initialization.file).xyz.mean(axis=0)


def write_gaussian_run(
    dataset_dir: Path,
    run_dir: Path,
    run_id: str = "run_p8",
    *,
    n: int = 200,
    f_rest: int = 45,
    seed: int = 0,
    cloud: PointCloud | None = None,
    **over,
) -> RunRecord:
    """A succeeded run over *dataset_dir* whose final model is a small Gaussian PLY."""
    dataset_dir, run_dir = Path(dataset_dir), Path(run_dir)
    m = Manifest.load_dataset(dataset_dir)
    if cloud is None:
        cloud = gaussian_cloud(n, f_rest=f_rest, seed=seed, center=init_centre(dataset_dir))
    write_ply(cloud, run_dir / FINAL)
    fields = {
        "run_id": run_id,
        "dataset_id": m.dataset_id,
        "dataset_hash": sha256_tree(dataset_dir, DATASET_HASH_PATTERNS),
        "backend": {"name": "gsplat", "version": "1.5.3"},
        "profile": {"name": "light"},
        "runner": "local",
        "status": RunStatus.SUCCEEDED,
        "T_local_from_internal": np.eye(4).tolist(),
        "final_model": FINAL,
        "outputs": [FINAL],
        "gaussian_count": len(cloud),
        "provenance": ProvenanceRecord(),
    }
    fields.update(over)
    rec = RunRecord(**fields)
    rec.save(run_dir / "run.json")
    return rec


# ---------------------------------------------------------------- recording viser stand-in


class _Handle(SimpleNamespace):
    def __init__(self, kind: str, name: str, kwargs: dict):
        super().__init__(kind=kind, name=name, kwargs=kwargs, visible=True, image=None)
        self._cb = []

    def on_update(self, fn):
        self._cb.append(fn)
        return fn

    def fire(self):
        for fn in self._cb:
            fn(None)


class _Api:
    def __init__(self, calls: list, kind: str):
        self._calls, self._kind = calls, kind

    def __getattr__(self, method):
        def record(*args, **kwargs):
            name = args[0] if args else kwargs.get("label", method)
            h = _Handle(method, name, {"args": args, **kwargs})
            if method == "add_dropdown":
                h.value = kwargs.get("initial_value") or args[1][0]
            if method == "add_slider":
                h.value = args[4] if len(args) > 4 else kwargs.get("initial_value")
            if method == "add_checkbox":
                h.value = args[1] if len(args) > 1 else kwargs.get("initial_value")
            self._calls.append((self._kind, method, args, kwargs))
            return h

        return record


class _Folder:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class _Gui(_Api):
    def add_folder(self, label, **kw):
        self._calls.append((self._kind, "add_folder", (label,), kw))
        return _Folder()


def install_recording_viser(monkeypatch) -> SimpleNamespace:
    """Put a recording ``viser`` module in ``sys.modules``; return what it records."""
    rec = SimpleNamespace(servers=[], calls=[], hardened=[])

    class ViserServer:
        def __init__(self, host="0.0.0.0", port=8080, **kw):
            self.host, self.port, self.stopped = host, port, False
            self.scene = _Api(rec.calls, "scene")
            self.gui = _Gui(rec.calls, "gui")
            rec.servers.append(self)

        def get_host(self):
            return self.host

        def get_port(self):
            return self.port

        def stop(self):
            self.stopped = True

    mod = types.ModuleType("viser")
    mod.ViserServer = ViserServer
    mod.__version__ = "1.1.1"  # the stand-in presents as the pinned version
    monkeypatch.setitem(sys.modules, "viser", mod)
    # The stand-in has none of viser's private API, so viz.viser_guard.new_server would refuse it
    # (fail-closed); the guard itself is tested against real viser in tests/test_viewer_guard.py.
    import minegs.viz.viser_adapter as adapter

    def new_server(viser, *, host, port):
        server = viser.ViserServer(host=host, port=port)
        rec.hardened.append((server, len(rec.calls)))  # with the calls made before it
        return server

    monkeypatch.setattr(adapter, "new_server", new_server)
    return rec


def block_viser(monkeypatch) -> None:
    """Make ``import viser`` fail (as when the extra is not installed)."""
    monkeypatch.setitem(sys.modules, "viser", None)
