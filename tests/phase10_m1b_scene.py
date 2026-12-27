"""Synthetic E57 surveys for the M1b tests (docs/PHASE10_CONTRACT.md §9): a Phase 0B staging tree,
the 0C dataset built from it, and tag detections of that dataset; and a site whose Theta sensor
has a tag set and a registration (:class:`RegisterScene`).

``minegs.core.synthetic_staging`` places its survey at a national-grid offset (4e6 m), which TH11
refuses, so every builder here takes the SOURCE offset. Everything is generated; nothing comes
from a real E57.
"""

from __future__ import annotations

import copy
import json
import shutil
from collections.abc import Callable, Sequence
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest import mock

import numpy as np
from minegs.core import synthetic_staging as syn
from minegs.core.frames import SE3, Sim3
from minegs.dataset.build_config import DatasetBuildConfig
from minegs.dataset.materialize import build_dataset
from minegs.eval.register.run import register_sfm
from minegs.ingest.common.colmap_io import Point3D
from minegs.ingest.video.sfm.run import run_sfm
from minegs.site import ids
from minegs.site.csvio import read_points_csv
from minegs.site.datum import datum_check
from minegs.site.records import DatumRecord, ReferenceCloudRecord, TagSetRecord, load_datum
from minegs.tags.detect import detect_tags

import phase10_scene as ps

SMALL_OFFSET = (120.0, -80.0, 5.0)
#: The declared SOURCE -> TLS_GLOBAL of every survey here unless a test gives another.
T_TLS = SE3(ps.rot_axis((0, 0, 1), 30.0), np.array([1000.0, 2000.0, 10.0]))
PINHOLE = {"mode": "e57_pinhole", "R_e57cam_from_cam": [list(r) for r in syn.MATTERPORT_LIKE]}
SPHERICAL = {"mode": "e57_spherical", "ring_crop": {"n_yaw": 4, "width": 24, "height": 24}}


def make_staging(root: Path, offset: Sequence[float] = SMALL_OFFSET, **spec: Any) -> Any:
    """A staging tree of a straight 10 m drift with two stations (``spec`` overrides)."""
    fields = {
        "length_m": 10.0,
        "station_spacing_m": 5.0,
        "points_per_m": 60,
        "image_size": 24,
        "curvature_deg_per_m": 0.0,
        "grade": 0.0,
        **spec,
    }
    with mock.patch.object(syn, "SOURCE_OFFSET", np.array(offset, dtype=float)):
        return syn.generate_staging(root, syn.StagingSpec(**fields))


def make_dataset(
    staging_dir: Path,
    out: Path,
    *,
    T_tls_from_source: Any = None,
    camera: dict[str, Any] | None = None,
    dataset_id: str = "syn_m1b",
) -> Path:
    """The 0C dataset of a staging tree; ``T_tls_from_source`` is an SE3 or a 4 × 4 as typed."""
    T = T_TLS if T_tls_from_source is None else T_tls_from_source
    config = DatasetBuildConfig.model_validate(
        {
            "dataset_id": dataset_id,
            "source_frame": {
                "mode": "explicit_transform",
                "T_tls_from_source": T.to_list() if isinstance(T, SE3) else np.asarray(T).tolist(),
            },
            "camera": camera or PINHOLE,
            "initialization": {"voxel_m": 0.05, "max_points": 2000, "sparse_max_points": 200},
        }
    )
    return build_dataset(staging_dir, out, config).dataset_dir


def e57_survey(root: Path, **kw: Any) -> SimpleNamespace:
    """``SimpleNamespace(staging, stg, ds)``: a staging directory, its StagingResult and the 0C
    dataset built from it. ``offset`` and the StagingSpec fields go to :func:`make_staging`, the
    rest to :func:`make_dataset`."""
    ds_kw = {k: kw.pop(k) for k in ("T_tls_from_source", "camera", "dataset_id") if k in kw}
    stg = make_staging(root / "src", **kw)
    return SimpleNamespace(
        staging=stg.staging_dir, stg=stg, ds=make_dataset(stg.staging_dir, root / "ds", **ds_kw)
    )


def copy_dataset(ds: Path, root: Path) -> Path:
    """A private copy to edit (0C hard-links its images to the staging tree)."""
    return Path(shutil.copytree(ds, root / ds.name))


def edit_json(path: Path, edit: Callable[[dict[str, Any]], None]) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    edit(data)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- tags

#: Tags on both walls and the roof of the drift, in the drift's own frame (x along, z up).
TAG_SIDE = 0.6
E57_TAGS: dict[int, tuple[tuple[float, float, float], str]] = {
    0: ((4.0, -2.2, 0.6), "left"),
    3: ((6.0, 2.2, -0.4), "right"),
    7: ((4.0, 0.3, 2.2), "ceiling"),
}
#: Nine tags along a 40 m drift, on both walls and one on the roof, each whole in the images of
#: three stations or more: the split of ``phase10_scene`` (T0 … T8) passes the layout rule (TH15).
DRIFT_TAGS: dict[int, tuple[tuple[float, float, float], str]] = {
    0: ((3.4, -2.2, 0.6), "left"),
    1: ((6.0, 2.2, -0.4), "right"),
    2: ((10.0, 2.2, 0.9), "right"),
    3: ((14.0, -2.2, -0.5), "left"),
    4: ((18.0, -2.2, 0.2), "left"),
    5: ((22.0, 2.2, 0.5), "right"),
    6: ((26.0, 2.2, -0.7), "right"),
    7: ((30.0, -2.2, 0.8), "left"),
    8: ((36.4, 0.3, 2.2), "ceiling"),
}


def tag_survey(
    root: Path, tags: dict[int, tuple[tuple[float, float, float], str]] = E57_TAGS, **kw: Any
) -> SimpleNamespace:
    """:func:`e57_survey` with cube faces large enough for tags, and ``truth``: each tag's corners
    (4 × 3, c0..c3) in TLS_GLOBAL. The painted wall is closer than a scan reaches, so no face is
    blank and every image has its own pixels (the stand-in detector tells images apart by them)."""
    kw = {
        "station_spacing_m": 2.0,
        "image_size": 400,
        "radius_m": 1.2,
        "points_per_m": 200,
        "offset": SMALL_OFFSET,
        **kw,
    }
    s = e57_survey(root, **kw)
    s.source_tags = {
        n: np.array([ps.tag_square(c, surface, TAG_SIDE)[k] for k in ids.CORNERS])
        + np.array(kw["offset"])
        for n, (c, surface) in tags.items()
    }
    config = json.loads((s.ds / "build_config.json").read_text(encoding="utf-8"))["config"]
    s.T_tls_from_source = SE3.from_matrix(config["source_frame"]["T_tls_from_source"])
    s.truth = {f"T{n}": s.T_tls_from_source.apply(X) for n, X in s.source_tags.items()}
    f = kw["image_size"] / 2.0
    s.K = [[f, 0.0, f], [0.0, f, f], [0.0, 0.0, 1.0]]
    s.size = (kw["image_size"], kw["image_size"])
    return s


def dataset_poses(s: SimpleNamespace, ds: Path) -> dict[str, tuple[Any, Any]]:
    """Each dataset image's true pose in the SOURCE frame (the generator's, not ``sparse/0``)."""
    manifest = json.loads((ds / "manifest.json").read_text(encoding="utf-8"))
    out = {}
    for station, group in manifest["capture_groups"].items():
        for name in group["members"]:
            T = s.stg.image_poses_cam[Path(name).stem.removeprefix(f"{station}_")]
            out[name] = (T.R, T.t)
    return out


def detect_survey(
    s: SimpleNamespace,
    out_root: Path,
    *,
    ds: Path | None = None,
    see: Callable[[str, int], bool] | None = None,
) -> Path:
    """``det_<id>/`` of the dataset: the exact projections of ``source_tags`` (D7 stand-in), only
    those with ``see(image name, tag number)``."""
    ds = s.ds if ds is None else ds
    with np.errstate(divide="ignore", invalid="ignore"):  # a corner in a face's focal plane
        quads = ps.visible_quads(
            dataset_poses(s, ds), lambda _n: s.K, lambda _n: s.size, s.source_tags
        )
    if see is not None:
        quads = {n: [q for q in items if see(n, q[0])] for n, items in quads.items()}
    backend = ps.SceneBackend(ds / "images", quads)
    assert len(backend.by_key) == sum(1 for items in quads.values() if items), "images alike"
    return detect_tags(ds, out_root, family="tag36h11", backend=backend).published.directory


def e57_datum_site(root: Path, s: SimpleNamespace, tags: Path, ref: Path) -> dict[str, Any]:
    """A site of basis e57 whose datum inputs are the dataset, the tag set and the reference cloud
    of the 40 m survey *s* (:data:`DRIFT_TAGS`) and the drift's axis as the centerline."""
    ends = np.array([[0.0, 0.0, 0.0], [40.0, 0.0, 0.0]]) + np.array(SMALL_OFFSET)
    rows = [",".join(repr(float(v)) for v in p) for p in s.T_tls_from_source.apply(ends)]
    axis = ("\n".join(["x,y,z", *rows]) + "\n").encode("utf-8")
    (root / "axis.csv").write_bytes(axis)
    site = ps.site_dict(root)
    site["tags"]["side_m"] = TAG_SIDE
    site["datum"] = {
        "basis": "e57",
        "centerline": {"file": "axis.csv", "sha256": ps.bsha(axis)},
        **{
            key: {"path": str(d), "record_sha256": ps.bsha((d / name).read_bytes())}
            for key, d, name in (
                ("e57_dataset", s.ds, "manifest.json"),
                ("e57_tags", tags, TagSetRecord.RECORD_FILE),
                ("reference_cloud", ref, ReferenceCloudRecord.RECORD_FILE),
            )
        },
    }
    return site


def assert_datum_is_true(datum_dir: Path, s: SimpleNamespace) -> None:
    """The datum's control and check tags are the survey's true ones in TLS_GLOBAL."""
    rec = load_datum(datum_dir).record
    assert rec.e57_tags.origin == "triangulated"
    for name, split in ((rec.CONTROL_CSV, ps.CONTROL), (rec.CHECK_CSV, ps.CHECK)):
        got = read_points_csv(datum_dir / name, frame="TLS_GLOBAL", kind="ctr")
        assert list(got) == [f"{t}.ctr" for t in split]
        want = [s.truth[t].mean(axis=0) for t in split]
        np.testing.assert_allclose(list(got.values()), want, rtol=0, atol=1e-8)


# ---------------------------------------------------------------- a registered sensor

#: TLS_GLOBAL -> SFM_INTERNAL of every register scene unless a test gives another.
SFM_FROM_TLS = Sim3(0.37, ps.rot_axis((1, 2, 3), 71.0), np.array([12.0, -30.0, 7.0]))
FULL_PLY, REG_PLY = "reference_TLS_GLOBAL.ply", "reference_TLS_GLOBAL_reg.ply"


class RegisterScene:
    """A site whose datum is a real ``site datum-check`` output and whose Theta sensor has a
    stand-in SfM model, a tag set in its frame and a real ``register_sfm`` output, all pinned.

    ``truth`` is each control and check tag's ``.ctr`` in the datum. The members rewrite one part
    and pin it again; :meth:`copy` gives a private tree to edit.
    """

    def __init__(self, root: Path, site: dict[str, Any], dirs: dict[str, str]) -> None:
        self.root = root
        self.site = site
        self.dirs = dirs

    def dir(self, key: str) -> Path:
        """``datum``, ``reference``, ``sfm``, ``tags`` or ``registration``."""
        return self.root / self.dirs[key]

    @property
    def datum(self) -> DatumRecord:
        return load_datum(self.dir("datum")).record

    @property
    def truth(self) -> dict[str, np.ndarray]:
        out = {}
        for name in (DatumRecord.CONTROL_CSV, DatumRecord.CHECK_CSV):
            rows = read_points_csv(self.dir("datum") / name, frame="TLS_GLOBAL", kind="ctr")
            out.update({k: np.array(v) for k, v in rows.items()})
        return out

    @property
    def registration(self) -> dict[str, Any]:
        """``registration.json`` as data."""
        path = self.dir("registration") / "registration.json"
        return json.loads(path.read_text(encoding="utf-8"))

    @property
    def artifacts(self) -> dict[str, Any]:
        """The pins of the Theta sensor."""
        return self.site["sensors"][1]["artifacts"]

    def write(self) -> Path:
        return ps.dump_site(self.root / "site.yaml", self.site)

    def copy(self, root: Path) -> RegisterScene:
        shutil.copytree(self.root, root)
        return RegisterScene(root, copy.deepcopy(self.site), dict(self.dirs))

    def _pin(self, holder: dict[str, Any], pin: str, key: str, record: str) -> None:
        holder[pin] = {
            "path": self.dirs[key],
            "record_sha256": ps.bsha((self.dir(key) / record).read_bytes()),
        }

    def pin(self) -> None:
        """Pin the datum record, the tag set and the registration as they are now."""
        self._pin(self.site["datum"], "record", "datum", DatumRecord.RECORD_FILE)
        self._pin(self.artifacts, "tags", "tags", TagSetRecord.RECORD_FILE)
        self._pin(self.artifacts, "registration", "registration", "registration.json")

    def publish_tags(self, ctr: dict[str, np.ndarray]) -> None:
        """A tag set of the SfM model with these tag centres."""
        sfm = json.loads((self.dir("sfm") / "sfm.json").read_text(encoding="utf-8"))
        h = 0.037
        corners = {"c0": (-h, 0, h), "c1": (h, 0, h), "c2": (h, 0, -h), "c3": (-h, 0, -h)}
        tags = [
            ps.e57_accepted(k.split(".")[0], {c: ctr[k] + d for c, d in corners.items()})
            for k in sorted(ctr, key=ids.point_sort_key)
        ]
        members = ps.tag_csvs("SFM_INTERNAL", tags)
        body = ps.tagset_body(members, tags)
        body["pose_source"].update(
            sfm_id=sfm["sfm_id"], model_sha256=sfm["model_sha256"], frameset_id=sfm["frameset_id"]
        )
        d = ps.publish_record(self.root / "out", TagSetRecord, body, members).directory
        self.dirs["tags"] = d.relative_to(self.root).as_posix()

    def register(self, name: str, **over: Any) -> None:
        """``eval register`` as the datum's command template has it, except for *over*."""
        datum = self.datum
        ranges = datum.target_ranges_m
        kw: dict[str, Any] = {
            "basis": "known_target" if datum.basis == "survey" else "sim3_to_tls",
            "targets_sfm": self.dir("tags") / "targets_SFM_INTERNAL.csv",
            "targets_tls": self.dir("datum") / DatumRecord.CONTROL_CSV,
            "target_ranges_m": None
            if ranges is None
            else [tuple(float(v) for v in r.split(":")) for r in ranges.split(",")],
            "reference_ply": self.dir("reference") / REG_PLY,
            **over,
        }
        register_sfm(self.dir("sfm"), self.root / "out" / name, **kw)
        self.dirs["registration"] = f"out/{name}"

    def edit_registration(self, edit: Callable[[dict[str, Any]], None]) -> None:
        """Change ``registration.json`` and pin it again."""
        edit_json(self.dir("registration") / "registration.json", edit)
        self.pin()

    def edit_datum_csv(self, name: str, edit: Callable[[bytes], bytes]) -> None:
        """Change a CSV of the datum and bind ``datum.json`` and the pin to it again."""
        path = self.dir("datum") / name
        path.write_bytes(edit(path.read_bytes()))
        sha = ps.bsha(path.read_bytes())
        key = "control" if name == DatumRecord.CONTROL_CSV else "check"

        def rebind(record: dict[str, Any]) -> None:
            record["outputs"][f"{key}_csv_sha256"] = sha
            next(m for m in record["members"] if m["name"] == name)["sha256"] = sha

        edit_json(self.dir("datum") / DatumRecord.RECORD_FILE, rebind)
        self.pin()


def _distinct_reference(sc: ps.DatumScene) -> Path:
    """Publish the scene's reference cloud again with a full PLY that is not byte for byte the
    registration one, as in a real set (whose full cloud has RGB or more points), and pin it."""
    old = sc.ref.directory
    body = json.loads((old / ReferenceCloudRecord.RECORD_FILE).read_text(encoding="utf-8"))
    body = {
        k: body[k]
        for k in ReferenceCloudRecord.model_fields
        if k in body and k not in (*ps.Phase10Record.model_fields, "ref_id")
    }
    reg = (old / REG_PLY).read_bytes()
    full = reg.replace(b"element vertex", b"comment synthetic\nelement vertex", 1)
    body["full"]["sha256"] = ps.bsha(full)
    pub = ps.publish_record(
        old.parent, ReferenceCloudRecord, body, [(FULL_PLY, full), (REG_PLY, reg)]
    )
    sc.pin_dir("reference_cloud", pub)
    assert body["full"]["sha256"] != body["reg_subsample"]["sha256"]
    return pub.directory


def register_scene(
    root: Path,
    dataset_dir: Path,
    *,
    seen: Sequence[str] | None = None,
    mirrored: bool = False,
    sfm_ctr: dict[str, np.ndarray] | None = None,
    sfm_from_tls: Sim3 = SFM_FROM_TLS,
    noise_m: float = 0.0005,
    **datum: Any,
) -> RegisterScene:
    """Build a :class:`RegisterScene` and write its pinned site.yaml; *datum* goes to
    ``phase10_scene.datum_scene``.

    The SfM side is the datum's tags and reference points under *sfm_from_tls* (after y -> -y when
    *mirrored*), each tag with *noise_m* per axis (TLS metres). Only the tags *seen* are in the
    tag set; *sfm_ctr* gives other tag centres in the SfM frame.
    """
    sc = ps.datum_scene(root, dataset_dir, **{"basis": "e57", **datum})
    reference = _distinct_reference(sc)
    published = datum_check(sc.write(), root / "out").published.directory
    rel = lambda p: p.relative_to(root).as_posix()  # noqa: E731
    s = RegisterScene(root, sc.site, {"datum": rel(published), "reference": rel(reference)})

    M = np.diag([1.0, -1.0 if mirrored else 1.0, 1.0])
    rows = (reference / REG_PLY).read_bytes().split(b"end_header\n", 1)[1]
    cloud = sfm_from_tls.apply(np.frombuffer(rows, "<f8").reshape(-1, 3) @ M)
    images = {f"img_{i}.png": ps.noise_image(i, 64, 48) for i in range(3)}

    def add_points(model: Any) -> None:
        model.points3D = {
            i: Point3D(i, p, np.array([1, 2, 3])) for i, p in enumerate(cloud, start=1)
        }

    poses = {n: (np.eye(3), np.array([i, 0.0, 0.0])) for i, n in enumerate(images)}
    run_sfm(
        ps.tag_frameset(root, images), root / "sfm", executor=ps.PoseSfm(poses, edit=add_points)
    )
    s.dirs["sfm"] = "sfm"
    if sfm_ctr is None:
        rng = np.random.default_rng(5)
        sfm_ctr = {
            k: sfm_from_tls.apply(M @ p + rng.normal(0.0, noise_m, 3))
            for k, p in s.truth.items()
            if seen is None or k.split(".")[0] in seen
        }
    s.publish_tags(sfm_ctr)
    s.register("reg")
    s.pin()
    s.write()
    return s
