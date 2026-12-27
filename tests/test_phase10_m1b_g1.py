"""The M1b synthetic gates G1-M1b-register and G1-M1b-mirror (docs/PHASE10_CONTRACT.md §10.2), and
the E57 side and one sensor from a staging tree to ``site register-check`` by command line.

Tolerances are the M0 values and nothing here changes them. A miss is a STOP to report, never a new
tolerance. G1-M1b-register prints its numbers as one JSON line for Phase 10 §12.5.

**G1-M1b-register.** The tags, cameras and pixel noise are those of G1-M1a-geom
(``tests/test_phase10_g1.py``, the same draws), and the camera poses are moved into an SfM frame by
a random Sim3 (scale in [0.2, 5], any rotation, |t| <= 150). The tags are triangulated there. The
datum holds their true centres. Control tags are ``T<i>`` with ``i % 4`` in (0, 3), as in the M0
probe: both walls and the ceiling. The control tags a sensor saw must pass the layout rule (TH15);
for the seeds used here they do. That is a premise of the scene: a seed where they do not would say
nothing about the tolerances.

**G1-M1b-mirror.** The M0 layouts A and I with 10 mm of tag noise, as in the M0 probe
``probe_mirror_subset``: the model mirrored by y -> -y is refused, the correct one is accepted.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from minegs.core.frames import Sim3
from minegs.core.pointcloud import read_ply
from minegs.ingest.common.colmap_io import Point3D
from minegs.ingest.video.sfm.run import run_sfm
from minegs.site.ids import CORNERS
from minegs.site.records import (
    TagRegistrationCheckRecord,
    load_datum,
    load_reference_cloud,
    load_register_check,
)
from minegs.tags.detect import detect_tags
from minegs.tags.triangulate import Observation, triangulate_tag

import phase10_m1b_scene as ms
import phase10_scene as ps
import test_phase10_exit_codes as codes
import test_phase10_g1 as g1
from test_phase10_regcheck import SEVEN, drift_layout

SEEDS = (0, 1, 2)
#: M0 tolerances of G1-M1b-register; the last is TH17.
MAX_SCALE_ERROR = 1e-4
MAX_ROTATION_MRAD = 0.5
MAX_CHECK_M = 0.007
MAX_REDERIVE_M = 1e-9


def cli(*argv, code: int = 0) -> str:
    """One minegs command; its console text on one line."""
    r = codes.invoke(*argv)
    codes.assert_no_bug(r, {0, 2}, " ".join(map(str, argv[:3])))
    text = " ".join((r.out + r.err).split())
    assert r.code == code, text
    return text


def only(root: Path, prefix: str) -> Path:
    (d,) = root.glob(f"{prefix}_*")
    return d


def register(datum: Path, sfm: Path, tags: Path, ref: Path, root: Path) -> Path:
    """``eval register`` by the command template of *datum* with its folder names filled in."""
    template = load_datum(datum).record.register_command_template
    folders = {
        "SITE_DIR": root,
        "SENSOR_ID": "theta",
        "SFM_DIR": sfm,
        "TAG_DIR": tags,
        "DATUM_DIR": datum,
        "REF_DIR": ref,
    }
    for name, folder in folders.items():
        template = template.replace(name, str(folder))
    program, *argv = template.split()
    assert program == "minegs"
    cli(*argv)
    return Path(argv[3])


def checked(site: Path, out: Path) -> TagRegistrationCheckRecord:
    """The record of a passing ``site register-check`` of the Theta sensor."""
    cli("site", "register-check", site, "--sensor", "theta", "--out-root", out)
    return load_register_check(only(out, "regchk")).record


@pytest.fixture(scope="module")
def dataset(tmp_path_factory):
    return ms.e57_survey(tmp_path_factory.mktemp("m1b_g1_ds")).ds


# ---------------------------------------------------------------- G1-M1b-register


def random_sim3(rng: np.random.Generator) -> Sim3:
    R = ps.rot_axis(rng.normal(size=3), float(rng.uniform(0.0, 180.0)))
    t = rng.normal(size=3)
    return Sim3(float(rng.uniform(0.2, 5.0)), R, t / np.linalg.norm(t) * rng.uniform(0.0, 150.0))


def triangulated_centres(capture: str, seed: int, S: Sim3) -> tuple[list[g1.Tag], dict]:
    """The scene of G1-M1a-geom and the ``.ctr`` of each accepted tag, triangulated with the camera
    poses moved by *S*."""
    rng = np.random.default_rng(seed)
    tags = g1.contract_tags(rng)
    observations: dict[str, list[Observation]] = {}
    centres = {}
    for cam in g1.capture(capture):
        C = S.apply(cam.C)
        R = cam.R @ S.R.T
        centres[cam.centre_id] = C
        for tag in tags:
            uv = g1.visible(cam, tag)
            if uv is None:
                continue
            noisy = uv + rng.normal(0.0, g1.NOISE_PX, uv.shape)
            observations.setdefault(tag.tag_id, []).append(
                Observation(cam.image, cam.centre_id, cam.K, R, -R @ C, noisy)
            )
    entries = [triangulate_tag(t, obs, centres, None) for t, obs in observations.items()]
    return tags, {
        f"{e['tag_id']}.ctr": np.array(e["ctr"]) for e in entries if e["status"] == "accepted"
    }


def register_run(capture: str, seed: int, dataset: Path, root: Path) -> tuple[dict, list[str]]:
    """One seed: its numbers, and what missed the gate."""
    S = random_sim3(np.random.default_rng(1000 + seed))
    tags, sfm_ctr = triangulated_centres(capture, seed, S)
    control = [t.tag_id for i, t in enumerate(tags) if i % 4 in (0, 3)]
    check = [t.tag_id for t in tags if t.tag_id not in control]
    s = ms.register_scene(
        root,
        dataset,
        tags={t.tag_id: (tuple(t.ctr), "ceiling" if t.normal[2] else "left") for t in tags},
        control=control,
        check=check,
        e57_noise=0.0,
        sfm_ctr=sfm_ctr,
        sfm_from_tls=S,
    )
    out = register(s.dir("datum"), s.dir("sfm"), s.dir("tags"), s.dir("reference"), root)
    s.dirs["registration"] = out.relative_to(root).as_posix()
    s.pin()
    rec = checked(s.write(), root / "out")
    reg = s.registration

    T = np.array(reg["T_tls_from_sfm"])
    turn = T[:3, :3] / reg["scale"] @ S.R
    truth = {f"{t.tag_id}.ctr": t.ctr for t in tags}
    errors = {
        k: float(np.linalg.norm(T[:3, :3] @ p + T[:3, 3] - truth[k])) for k, p in sfm_ctr.items()
    }
    seen_control = [f"{t}.ctr" for t in control if f"{t}.ctr" in sfm_ctr]
    seen_check = [f"{t}.ctr" for t in check if f"{t}.ctr" in sfm_ctr]
    numbers = {
        "s_true": S.s,
        "scale_error_ppm": 1e6 * abs(rec.scale * S.s - 1.0),
        # the sine of the angle: arccos of the trace has no digits at 1e-5 rad
        "rotation_mrad": 1000.0 * float(np.linalg.norm(turn - turn.T) / np.sqrt(8.0)),
        "n_control": len(seen_control),
        "control_residual_max_mm": 1000 * max(errors[k] for k in seen_control),
        "n_check": len(seen_check),
        "check_error_max_mm": 1000 * max(errors[k] for k in seen_check),
        "rederive_max_m": rec.rederive.max_point_diff_m,
        "coverage": rec.support.layout.coverage,
    }
    missed = []
    if numbers["scale_error_ppm"] > 1e6 * MAX_SCALE_ERROR:
        missed.append("scale error over 1e-4")
    if numbers["rotation_mrad"] > MAX_ROTATION_MRAD:
        missed.append("rotation error over 0.5 mrad")
    if numbers["check_error_max_mm"] > 1000 * MAX_CHECK_M:
        missed.append("check tag error over 7 mm")
    if rec.rederive.max_point_diff_m > MAX_REDERIVE_M:
        missed.append("the fit made again differs by more than 1e-9 m")
    if sorted(rec.support.used) != sorted(seen_control):
        missed.append(f"control tags not used: {rec.support.excluded_by_ransac}")

    assert np.trace(turn) > 0, "the sine above is of an angle under 90 degrees"
    recorded = {t.id: t.residual_m for t in rec.residuals.control}
    recorded |= {t.id: t.error_m for t in rec.residuals.check}
    assert recorded == pytest.approx(errors, abs=1e-9), "errors against the true centres"
    claim = rec.registration
    assert (claim.claim_allowed, claim.claim_refusals) == (
        reg["claim_allowed"],
        reg["claim_refusals"],
    )
    return numbers, missed


@pytest.mark.parametrize("capture", ["theta_stills", "iphone"])
def test_g1_m1b_register(capture, dataset, tmp_path):
    """G1-M1b-register: a known Sim3 comes back from the triangulated control tags through the real
    ``eval register`` and ``site register-check``."""
    runs, missed = {}, {}
    for seed in SEEDS:
        runs[seed], missed[seed] = register_run(capture, seed, dataset, tmp_path / str(seed))
    print(f"G1-M1b-register numbers: {json.dumps({'capture': capture, 'seeds': runs})}", flush=True)
    assert not any(missed.values()), (
        f"STOP (docs/PHASE10_CONTRACT.md §10.2 G1-M1b-register, M0 tolerance missed; report, never "
        f"a new tolerance): {missed}; numbers: {json.dumps(runs)}"
    )


# ---------------------------------------------------------------- G1-M1b-mirror


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("form", ["A", "I"])
def test_g1_m1b_mirror(form, seed, dataset, tmp_path):
    """G1-M1b-mirror: ``site register-check`` refuses the mirrored reconstruction of a layout whose
    control tags are not in one plane, and accepts the correct one."""
    kw = {"tags": drift_layout(form), "noise_m": 0.01, "seed": seed, **SEVEN}
    good = ms.register_scene(tmp_path / "good", dataset, **kw)
    assert len(checked(good.write(), tmp_path / "out").support.used) == 7
    bad = ms.register_scene(tmp_path / "bad", dataset, mirrored=True, **kw)
    site, out = bad.write(), tmp_path / "bad_out"
    argv = ("site", "register-check", site, "--sensor", "theta", "--out-root", out)
    assert "register-check refused sensor 'theta'" in cli(*argv, code=2)
    assert not out.exists()


# ---------------------------------------------------------------- from a staging tree to the check


def theta_capture(root: Path, s: SimpleNamespace, S: Sim3) -> tuple[Path, Path]:
    """``(det_<id>/, SfM)`` of a camera walked past every tag of the survey *s*: five images a tag,
    a metre apart on the drift's axis. The stand-in SfM holds the true poses and every 50th point
    of the first scan, moved from TLS_GLOBAL by *S*."""
    size, f = (640, 480), 300.0
    K = [[f, 0.0, size[0] / 2], [0.0, f, size[1] / 2], [0.0, 0.0, 1.0]]
    T = s.T_tls_from_source
    look = {"left": (0, -1, 0), "right": (0, 1, 0), "ceiling": (0, 0, 1)}
    poses = {}
    for n, ((x, _, _), surface) in ms.DRIFT_TAGS.items():
        for k in range(5):
            C = T.apply(np.array([x + k - 2.0, 0.0, 0.0]) + ms.SMALL_OFFSET)
            poses[f"t{n}_{k}.png"] = (S.R @ T.R @ g1.look(look[surface]), S.apply(C))
    fs = ps.tag_frameset(root, {n: ps.noise_image(i, *size) for i, n in enumerate(poses)})
    corners = {int(t[1:]): S.apply(X) for t, X in s.truth.items()}
    quads = ps.visible_quads(poses, lambda _n: K, lambda _n: size, corners)
    backend = ps.SceneBackend(fs / "images", quads)
    points = S.apply(T.apply(read_ply(s.staging / "scans" / "scan_000.ply").xyz[::50]))

    def add_points(model) -> None:
        model.points3D = {
            i: Point3D(i, p, np.array([1, 2, 3])) for i, p in enumerate(points, start=1)
        }

    _, sfm = run_sfm(fs, root / "sfm", executor=ps.PoseSfm(poses, f=f, edit=add_points))
    det = detect_tags(fs, root / "det", family="tag36h11", backend=backend)
    return det.published.directory, sfm


def test_the_e57_side_and_a_sensor_end_to_end(tmp_path):
    """§6.1 pin order, every Phase 10 step by command line on what the step before wrote (only the
    detector and COLMAP are stand-ins): ``triangulate --e57-dataset``, ``site reference-cloud``,
    ``site datum-check`` (basis e57, M1a's code), ``triangulate --sfm``, ``eval register`` by the
    datum's own template, ``site register-check``. The datum and the check tags are the survey's
    true ones. M1a's P10-T44 and P10-T48 hold on the real products too."""
    s = ms.tag_survey(tmp_path / "s", ms.DRIFT_TAGS, length_m=40.0)
    out = tmp_path / "out"
    det = ms.detect_survey(s, tmp_path / "det_e57")
    cli("ingest", "tags", "triangulate", det, "--e57-dataset", s.ds, "--out-root", out)
    cli("site", "reference-cloud", s.ds, "--staging", s.staging, "--out-root", out)
    e57_tags, ref = only(out, "tags"), only(out, "ref")
    site = ms.e57_datum_site(tmp_path, s, e57_tags, ref)
    site_yaml = ps.dump_site(tmp_path / "site.yaml", site)
    cli("site", "datum-check", site_yaml, "--out-root", out)
    datum = only(out, "datum")
    ms.assert_datum_is_true(datum, s)

    S = ms.SFM_FROM_TLS
    det, sfm = theta_capture(tmp_path / "theta", s, S)
    cli("ingest", "tags", "triangulate", det, "--sfm", sfm, "--out-root", tmp_path / "theta")
    tags = only(tmp_path / "theta", "tags")
    reg = register(datum, sfm, tags, ref, tmp_path)
    fit = json.loads((reg / "registration.json").read_text(encoding="utf-8"))["diagnostics"]
    assert fit["inlier_ratio"] == 1.0 and fit["rmse_m"] < 1e-6, "the reference is where it says"

    def pin(d: Path, record: str) -> dict:
        return {"path": str(d), "record_sha256": ps.bsha((d / record).read_bytes())}

    whole = copy.deepcopy(site)
    whole["datum"]["record"] = pin(datum, "datum.json")
    whole["sensors"][1]["artifacts"] = {
        "tags": pin(tags, "tags.json"),
        "registration": pin(reg, "registration.json"),
    }
    cloud_record = load_reference_cloud(ref).record
    cli("site", "validate", ps.dump_site(site_yaml, whole))
    rec = checked(site_yaml, out)
    assert rec.support.used == rec.support.declared == [f"{t}.ctr" for t in ps.CONTROL]
    assert [t.id for t in rec.residuals.check] == [f"{t}.ctr" for t in ps.CHECK]
    assert max(t.error_m for t in rec.residuals.check) < 1e-6
    assert rec.scale * S.s == pytest.approx(1.0, abs=1e-6)
    assert rec.registration.reference_sha256 == cloud_record.reg_subsample.sha256

    # P10-T44: the sensor's own tag set as the E57 side
    site["datum"]["e57_tags"] = pin(tags, "tags.json")
    path = ps.dump_site(tmp_path / "t44.yaml", site)
    assert "SFM_INTERNAL" in cli("site", "datum-check", path, code=2)

    # P10-T48: corners a person picked in that reference cloud, and in another cloud
    corners = {f"{t}.{c}": p for t, X in s.truth.items() for c, p in zip(CORNERS, X, strict=True)}
    csv = ps.corner_csv(corners)
    (tmp_path / "picked.csv").write_bytes(csv)
    picked = {"file": "picked.csv", "sha256": ps.bsha(csv), "tool": "합성 도구"}
    site["datum"]["e57_tags"] = {"picked": picked | {"operator": "합성 작업자"}}
    picked_out = tmp_path / "picked"
    for picked_in, code in ((ps.sha("another cloud"), 2), (cloud_record.full.sha256, 0)):
        site["datum"]["e57_tags"]["picked"]["picked_in_sha256"] = picked_in
        path = ps.dump_site(tmp_path / "t48.yaml", site)
        text = cli("site", "datum-check", path, "--out-root", picked_out, code=code)
        assert picked_out.exists() == (code == 0)
        assert code == 0 or "picked_in_sha256" in text
    assert load_datum(only(picked_out, "datum")).record.e57_tags.origin == "picked_by_human"
