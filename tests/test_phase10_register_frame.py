"""P10-19 / P10-T52: ``eval register`` refuses a target CSV whose ``frame`` column contradicts its
role; four-column CSVs read exactly as before (docs/PHASE10_CONTRACT.md AD-10, §7.1, §8.4).

The scene is the Phase 3 survey of ``tests/video_survey.py`` (imported, unmodified): a stand-in
SfM in ``SFM_INTERNAL`` and survey control in both frames, written by ``_write_targets`` as
four-column CSVs with CRLF line ends. The Phase 10 five-column files are written here with the
M1a writer (``minegs.site.csvio.points_csv_bytes``) under the ``T<n>.ctr`` ids Phase 10 uses.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from minegs.cli.main import app
from minegs.core.errors import ContractError
from minegs.eval.register.initial_alignment import load_targets_csv
from minegs.eval.register.run import register_sfm
from minegs.eval.register.target_frame import require_role_frame
from minegs.site.csvio import points_csv_bytes
from typer.testing import CliRunner


def _stream_runner() -> CliRunner:
    """stderr apart from stdout on both Click APIs (``tests/test_change_pair_cli.py`` precedent)."""
    try:
        return CliRunner(mix_stderr=False)
    except TypeError:
        return CliRunner()


@pytest.fixture(scope="module")
def scene(tmp_path_factory):
    from minegs.core.pointcloud import PointCloud, write_ply
    from minegs.core.synthetic_staging import StagingSpec, generate_staging
    from minegs.ingest.video.build import build_frameset
    from minegs.ingest.video.sfm.run import run_sfm

    from video_survey import generate_video_survey, stand_in_sfm

    root = tmp_path_factory.mktemp("p10_reg_frame")
    staging = generate_staging(
        root / "synthetic",
        StagingSpec(length_m=60.0, station_spacing_m=12.0, points_per_m=1500, image_size=64),
    )
    survey = generate_video_survey(
        root / "video", staging.centerline_source, staging.points_source.xyz
    )
    _, fs_dir = build_frameset(
        root / "fs",
        kind="image_set",
        image_dir=survey.frames_dir,
        blur_threshold=0.0,
        hamming_threshold=0,
    )
    _, sfm_dir = run_sfm(fs_dir, root / "sfm", executor=stand_in_sfm(survey))
    tls = write_ply(
        PointCloud(staging.points_source.xyz, frame="TLS_GLOBAL"),
        root / "raw" / "tls_full.ply",
        xyz_dtype="f8",
    )
    src = load_targets_csv(survey.targets_sfm)
    dst = load_targets_csv(survey.targets_tls)
    names = sorted(src)
    # Phase 10 ids for the same points: T<n>.ctr in the order of the survey's own ids.
    rename = {old: f"T{n}.ctr" for n, old in enumerate(names)}
    p10 = root / "p10"
    p10.mkdir()
    sfm5 = p10 / "targets_SFM_INTERNAL.csv"
    sfm5.write_bytes(points_csv_bytes({rename[k]: src[k] for k in names}, "SFM_INTERNAL", "ctr"))
    tls5 = p10 / "targets_TLS_GLOBAL_control.csv"
    tls5.write_bytes(points_csv_bytes({rename[k]: dst[k] for k in names}, "TLS_GLOBAL", "ctr"))
    return {
        "root": root,
        "sfm_dir": sfm_dir,
        "tls": tls,
        "sfm4": Path(survey.targets_sfm),
        "tls4": Path(survey.targets_tls),
        "sfm5": sfm5,
        "tls5": tls5,
    }


def _register(scene, out: Path, targets: Path, targets_tls: Path):
    argv = [
        "eval",
        "register",
        str(scene["sfm_dir"]),
        str(out),
        "--basis",
        "known_target",
        "--targets",
        str(targets),
        "--targets-tls",
        str(targets_tls),
        "--reference-ply",
        str(scene["tls"]),
    ]
    return _stream_runner().invoke(app, argv)


def _refused(res, out: Path, *fragments: str) -> None:
    """P10-T124 for this path: exit 2, the message, no traceback, nothing written."""
    assert res.exit_code == 2, res.output
    err = res.stderr if res.stderr_bytes is not None else res.output
    assert "Traceback" not in err and "Traceback" not in res.output
    flat = " ".join(err.split())
    for f in fragments:
        assert f in flat, (f, err)
    assert not out.exists()


def test_t52_sfm_targets_given_as_tls_targets_is_exit_2(scene, tmp_path):
    """P10-T52: the S1 path (targets_SFM_INTERNAL.csv as --targets-tls) is closed, and the
    other direction too; the same files in their own roles register (exit 0)."""
    out = tmp_path / "reg_bad_tls"
    res = _register(scene, out, scene["sfm5"], scene["sfm5"])
    _refused(res, out, "says frame 'SFM_INTERNAL'", "--targets-tls takes TLS_GLOBAL", "P10-19")

    out = tmp_path / "reg_bad_sfm"
    res = _register(scene, out, scene["tls5"], scene["tls5"])
    _refused(res, out, "says frame 'TLS_GLOBAL'", "--targets takes SFM_INTERNAL", "P10-19")

    out = tmp_path / "reg_ok"
    res = _register(scene, out, scene["sfm5"], scene["tls5"])
    assert res.exit_code == 0, res.output
    rec = json.loads((out / "registration.json").read_text(encoding="utf-8"))
    assert rec["initial_support"]["file"] == "targets_TLS_GLOBAL_control.csv"


def _write(path: Path, text: str, *, bom: bool = False, crlf: bool = False) -> Path:
    if crlf:
        text = text.replace("\n", "\r\n")
    path.write_bytes((b"\xef\xbb\xbf" if bom else b"") + text.encode("utf-8"))
    return path


ROWS = "T0.ctr,0.0,0.0,0.0,{a}\nT1.ctr,1.0,0.0,0.0,{b}\nT2.ctr,0.0,1.0,0.0,{c}\n"


@pytest.mark.parametrize(
    ("name", "text", "fragment"),
    [
        (
            "mixed",
            "id,x,y,z,frame\n" + ROWS.format(a="TLS_GLOBAL", b="TLS_GLOBAL", c="SFM_INTERNAL"),
            "row 4 says frame 'SFM_INTERNAL'",
        ),
        (
            "empty_cell",
            "id,x,y,z,frame\n" + ROWS.format(a="TLS_GLOBAL", b="", c="TLS_GLOBAL"),
            "row 3 has no value in the 'frame' column",
        ),
        (
            "short_row",
            "id,x,y,z,frame\nT0.ctr,0.0,0.0,0.0,TLS_GLOBAL\nT1.ctr,1.0,0.0,0.0\n",
            "row 3 has no value in the 'frame' column",
        ),
        (
            "upper_case_header",
            "id,x,y,z,Frame\n" + ROWS.format(a="TLS_GLOBAL", b="TLS_GLOBAL", c="TLS_GLOBAL"),
            "names a column 'Frame'",
        ),
        (
            "spaced_header",
            "id,x,y,z, frame\n" + ROWS.format(a="TLS_GLOBAL", b="TLS_GLOBAL", c="TLS_GLOBAL"),
            "names a column ' frame'",
        ),
        (
            "two_frame_columns",
            "id,x,y,z,frame,frame\nT0.ctr,0,0,0,TLS_GLOBAL,TLS_GLOBAL\n",
            "names the 'frame' column twice",
        ),
        (
            "other_frame_string",
            "id,x,y,z,frame\n" + ROWS.format(a="SITE_DATUM", b="SITE_DATUM", c="SITE_DATUM"),
            "row 2 says frame 'SITE_DATUM'",
        ),
        (
            "lower_case_value",
            "id,x,y,z,frame\n" + ROWS.format(a="tls_global", b="tls_global", c="tls_global"),
            "row 2 says frame 'tls_global'",
        ),
    ],
)
def test_frame_column_must_match_on_every_row(scene, tmp_path, name, text, fragment):
    """Fail closed (M1a reading): every row names the role's frame; a header cell that is
    ``frame`` only after trimming or case folding is refused by name, not ignored as an extra
    column. Each case also runs through the CLI: exit 2, no traceback, no output directory."""
    bad = _write(tmp_path / f"{name}.csv", text)
    with pytest.raises(ContractError) as e:
        require_role_frame(bad, "targets_tls")
    assert fragment in str(e.value)
    out = tmp_path / f"reg_{name}"
    with pytest.raises(ContractError, match="frame"):
        register_sfm(
            scene["sfm_dir"],
            out,
            basis="known_target",
            targets_sfm=scene["sfm5"],
            targets_tls=bad,
            reference_ply=scene["tls"],
        )
    assert not out.exists()
    res = _register(scene, out, scene["sfm5"], bad)
    _refused(res, out, fragment)


def test_a_bom_crlf_five_column_csv_with_the_right_frame_registers(scene, tmp_path):
    """Critic nit: Excel re-saves the Phase 10 CSV as UTF-8 with BOM and CRLF; the header is read
    with ``csv.reader`` (as ``load_targets_csv`` reads it), so ``frame\\r`` never appears."""
    sfm = _write(
        tmp_path / "sfm.csv", scene["sfm5"].read_text(encoding="utf-8"), bom=True, crlf=True
    )
    tls = _write(
        tmp_path / "tls.csv", scene["tls5"].read_text(encoding="utf-8"), bom=True, crlf=True
    )
    assert require_role_frame(sfm, "targets") == "SFM_INTERNAL"
    assert require_role_frame(tls, "targets_tls") == "TLS_GLOBAL"
    out = tmp_path / "reg"
    res = _register(scene, out, sfm, tls)
    assert res.exit_code == 0, res.output
    assert (out / "registration.json").is_file()


@pytest.mark.parametrize("bom", [False, True], ids=["utf8", "utf8-bom"])
@pytest.mark.parametrize("crlf", [False, True], ids=["lf", "crlf"])
def test_four_column_csvs_behave_as_before(scene, tmp_path, bom, crlf):
    """AD-10: no frame column → no new rule. The inputs of ``tests/test_text_encoding.py``'s
    target reader (Korean id, BOM, CRLF) are not refused, and the survey's own four-column
    CSVs still register end to end."""
    p = _write(
        tmp_path / "targets.csv", "id,x,y,z\nT1,0,0,0\nT2,1,0,0\n표적3,0,1,0\n", bom=bom, crlf=crlf
    )
    assert require_role_frame(p, "targets") is None
    assert require_role_frame(p, "targets_tls") is None
    assert sorted(load_targets_csv(p)) == ["T1", "T2", "표적3"]
    # a column that merely contains the word is not the frame column
    q = _write(tmp_path / "other.csv", "id,x,y,z,frame_note\nT1,0,0,0,x\n", bom=bom, crlf=crlf)
    assert require_role_frame(q, "targets_tls") is None
    if bom or crlf:
        return  # the end-to-end run below needs to happen once only
    assert scene["sfm4"].read_bytes().startswith(b"id,x,y,z\r\n")  # csv.writer's CRLF
    out = tmp_path / "reg4"
    res = _register(scene, out, scene["sfm4"], scene["tls4"])
    assert res.exit_code == 0, res.output
    assert (out / "registration.json").is_file()


def test_cp949_and_empty_target_csvs_keep_their_old_refusals(tmp_path):
    """The frame check reads the file the way ``load_targets_csv`` does, so a cp949 file keeps
    its sentence (exit 2) and an empty one still reaches the old "no targets" refusal."""
    p = tmp_path / "t.csv"
    p.write_bytes("id,x,y,z,frame\n표적1,0,0,0,TLS_GLOBAL\n".encode("cp949"))
    with pytest.raises(ContractError, match=r"not UTF-8 text.*CSV UTF-8"):
        require_role_frame(p, "targets_tls")
    empty = tmp_path / "empty.csv"
    empty.write_bytes(b"")
    assert require_role_frame(empty, "targets_tls") is None
    with pytest.raises(ContractError, match="no targets"):
        load_targets_csv(empty)
