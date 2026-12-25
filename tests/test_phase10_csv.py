"""Phase 10 point and survey CSVs (docs/PHASE10_CONTRACT.md §6.5–§6.7; P10-T26 writer half,
P10-T30 reader half, P10-T38). All coordinates are made up here."""

from __future__ import annotations

import math

import numpy as np
import pytest
from minegs.core.errors import ContractError
from minegs.eval.register.initial_alignment import load_targets_csv
from minegs.site.csvio import points_csv_bytes, read_points_csv, read_survey_csv

#: Values whose shortest repr is long, signed zero, a tiny and a large one, all as numpy scalars.
AWKWARD = [
    (np.float64(0.1) + np.float64(0.2), np.float64(1 / 3), np.float64(-0.0)),
    (np.float64(1e-7), np.float64(-2.5e-12), np.float64(512345.123456789)),
    (np.float32(1.1), np.float64(np.pi), np.float64(-7.0)),
]


def test_targets_csv_rows_round_trip_through_load_targets_csv_bit_for_bit(tmp_path):
    """P10-T26 (writer half): ``repr(float(v))`` values read back bit for bit by
    ``load_targets_csv``; numpy's ``np.float64(...)`` repr never reaches the file (it would be a
    ValueError, exit 1, in that reader); ``.ctr`` rows only; one frame; UTF-8 without BOM, LF."""
    pts = {f"T{n}.ctr": xyz for n, xyz in zip((10, 0, 2), AWKWARD, strict=True)}
    data = points_csv_bytes(pts, "SFM_INTERNAL", "ctr")
    text = data.decode("utf-8")
    lines = text.split("\n")
    assert lines[0] == "id,x,y,z,frame" and lines[-1] == ""
    assert [ln.split(",")[0] for ln in lines[1:-1]] == [
        "T0.ctr",
        "T2.ctr",
        "T10.ctr",
    ]  # tag-number order
    assert all(ln.endswith(",SFM_INTERNAL") for ln in lines[1:-1])
    assert "np." not in text and "\r" not in text and not data.startswith(b"\xef\xbb\xbf")
    path = tmp_path / "targets_SFM_INTERNAL.csv"
    path.write_bytes(data)
    back = load_targets_csv(path)
    assert list(back) == ["T0.ctr", "T2.ctr", "T10.ctr"]
    for pid, xyz in pts.items():
        want = [float(v) for v in xyz]
        assert [float(v).hex() for v in back[pid]] == [v.hex() for v in want]
        assert math.copysign(1, back[pid][2]) == math.copysign(1, want[2])  # -0.0 kept
    assert read_points_csv(data, frame="SFM_INTERNAL", kind="ctr") == {
        k: tuple(float(v) for v in pts[k]) for k in ("T0.ctr", "T2.ctr", "T10.ctr")
    }


def test_points_csv_writer_refuses_what_the_format_forbids():
    """§6.5: corner rows in a targets CSV (and the reverse), a duplicate id, a non-finite value,
    an unknown frame, a bad id — a producer bug (ValueError), never a file."""
    xyz = (1.0, 2.0, 3.0)
    with pytest.raises(ValueError, match=r"only \.ctr"):
        points_csv_bytes({"T1.c0": xyz}, "SFM_INTERNAL", "ctr")
    with pytest.raises(ValueError, match="only corner"):
        points_csv_bytes({"T1.ctr": xyz}, "TLS_GLOBAL", "corner")
    with pytest.raises(ValueError, match="twice"):
        points_csv_bytes([("T1.ctr", xyz), ("T1.ctr", xyz)], "SFM_INTERNAL", "ctr")
    for bad in ((float("nan"), 0.0, 0.0), (0.0, float("inf"), 0.0), (0.0, 0.0)):
        with pytest.raises(ValueError):
            points_csv_bytes({"T1.ctr": bad}, "SFM_INTERNAL", "ctr")
    with pytest.raises(ValueError, match="frame"):
        points_csv_bytes({"T1.ctr": xyz}, "SOURCE", "ctr")  # type: ignore[arg-type]
    with pytest.raises(ContractError):
        points_csv_bytes({"T01.ctr": xyz}, "SFM_INTERNAL", "ctr")
    with pytest.raises(ValueError, match="at least one row"):
        points_csv_bytes({}, "SFM_INTERNAL", "ctr")


def test_read_points_csv_refuses_anything_minegs_would_not_write():
    good = points_csv_bytes(
        {"T1.c0": (1.0, 2.0, 3.0), "T1.c1": (1.5, 2.0, 3.0)}, "TLS_GLOBAL", "corner"
    )
    assert read_points_csv(good, frame="TLS_GLOBAL", kind="corner") == {
        "T1.c0": (1.0, 2.0, 3.0),
        "T1.c1": (1.5, 2.0, 3.0),
    }
    bad = {
        "crlf": good.replace(b"\n", b"\r\n"),
        "bom": b"\xef\xbb\xbf" + good,
        "other frame": good.replace(b"TLS_GLOBAL", b"SFM_INTERNAL"),
        "unsorted": b"id,x,y,z,frame\nT1.c1,1.5,2.0,3.0,TLS_GLOBAL\nT1.c0,1.0,2.0,3.0,TLS_GLOBAL\n",
        "not repr": good.replace(b"1.5,", b"1.50,"),
        "nan": good.replace(b"1.5,", b"nan,"),
        "duplicate": good + b"T1.c0,1.0,2.0,3.0,TLS_GLOBAL\n",
        "no final LF": good[:-1],
        "ctr in corners": b"id,x,y,z,frame\nT1.ctr,1.0,2.0,3.0,TLS_GLOBAL\n",
    }
    for name, data in bad.items():
        with pytest.raises(ContractError):
            read_points_csv(data, frame="TLS_GLOBAL", kind="corner")
        assert name


SURVEY = "id,x,y,z\nT1.c0,1.0,2.0,3.0\nT1.c2,1.2,2.0,2.8\n"


def _survey(tmp_path, text, name="survey.csv", encoding="utf-8"):
    p = tmp_path / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(text.encode(encoding))
    return p


def test_survey_csv_refusals(tmp_path):
    """P10-T38: each defect is a ContractError (exit 2) naming the file; ``load_targets_csv`` would
    take most of them silently or with a KeyError/ValueError traceback (exit 1)."""
    cases = {
        "duplicate": (SURVEY + "T1.c0,1.0,2.0,3.0\n", "appears twice"),
        "nan": ("id,x,y,z\nT1.c0,nan,2.0,3.0\n", "column x is not a finite decimal"),
        "inf": ("id,x,y,z\nT1.c0,1.0,inf,3.0\n", "column y is not a finite decimal"),
        "huge": ("id,x,y,z\nT1.c0,1e999,2.0,3.0\n", "too large to be finite"),
        "no z": ("id,x,y\nT1.c0,1.0,2.0\n", "missing column(s) ['z']"),
        "semicolon": ("id;x;y;z\nT1.c0;1,0;2,0;3,0\n", "separated by ';'"),
        "upper": ("ID,X,Y,Z\nT1.c0,1.0,2.0,3.0\n", "lower case"),
        "spaced header": ("id, x, y, z\nT1.c0,1.0,2.0,3.0\n", "lower case"),
        "unknown": ("id,x,y,z,note\nT1.c0,1.0,2.0,3.0,a\n", "unknown column(s) ['note']"),
        "ctr": ("id,x,y,z\nT5.ctr,1.0,2.0,3.0\n", "'T5.ctr' is not a corner id"),
        "zero padded": ("id,x,y,z\nT05.c0,1.0,2.0,3.0\n", "'T05.c0' is not a corner id"),
        "out of dictionary": ("id,x,y,z\nT587.c0,1.0,2.0,3.0\n", "outside the tag36h11 dictionary"),
        "empty": ("", "is empty"),
        "blank": ("\r\n \n", "is empty"),
        "header only": ("id,x,y,z\n", "a header and no rows"),
        "empty row": (SURVEY + ",,,\n", "row 4 id ''"),
        "blank row": (SURVEY + "\n", "row 4 has 0 cells"),
        "comma decimal": ("id,x,y,z\nT1.c0,1,0,2.0,3.0\n", "row 2 has 5 cells"),
        "underscore number": ("id,x,y,z\nT1.c0,1_000,2.0,3.0\n", "column x"),
        "negative sigma": ("id,x,y,z,sigma_m\nT1.c0,1.0,2.0,3.0,-0.002\n", "sigma_m is negative"),
        "order": ("x,y,z,id\n1.0,2.0,3.0,T1.c0\n", "out of order"),
    }
    for name, (text, part) in cases.items():
        p = _survey(tmp_path, text, f"{name}.csv")
        with pytest.raises(ContractError) as e:
            read_survey_csv(p)
        assert part in str(e.value), (name, str(e.value))
        assert str(p) in str(e.value), name
    cp949 = _survey(tmp_path, "id,x,y,z\n# 측량\n", "cp949.csv", encoding="cp949")
    with pytest.raises(ContractError, match="not UTF-8"):
        read_survey_csv(cp949)
    # the old reader takes the duplicate and the .ctr row without a word
    assert (
        len(load_targets_csv(_survey(tmp_path, SURVEY + "T1.c0,9.0,9.0,9.0\n", "dup_old.csv"))) == 2
    )
    assert "T5.ctr" in load_targets_csv(
        _survey(tmp_path, "id,x,y,z\nT5.ctr,1.0,2.0,3.0\n", "ctr_old.csv")
    )


def test_survey_csv_from_excel_in_a_korean_folder_reads(tmp_path):
    """§6.6: UTF-8 with BOM, CRLF (Excel), a folder name with a space and Korean, the optional
    sigma_m column — read, in file order."""
    text = "\ufeffid,x,y,z,sigma_m\r\nT1.c2,1.2,2.0,2.8,0.002\r\nT1.c0,1.0,2.0,3.0,0.002\r\nT0.c1,-1.5e2,2,3.,0\r\n"
    p = _survey(tmp_path, text, "현장 1/측량.csv")
    t = read_survey_csv(p)
    assert list(t.points) == ["T1.c2", "T1.c0", "T0.c1"]
    assert t.points["T0.c1"] == (-150.0, 2.0, 3.0) and t.sigma_m == {
        "T1.c2": 0.002,
        "T1.c0": 0.002,
        "T0.c1": 0.0,
    }
    assert t.n_rows == 3 and t.path == p
    plain = read_survey_csv(_survey(tmp_path, SURVEY, "plain.csv"), what="picked CSV")
    assert plain.sigma_m is None and plain.n_rows == 2


def test_survey_id_variants_name_the_bad_id(tmp_path):
    """P10-T30 (reader half): a near-miss id is refused by name, never matched or dropped."""
    for bad in ("T01.c0", "t1.C0", "T1.ctr ", " T1.c0", "T1.c4", "T1-c0"):
        p = _survey(tmp_path, f"id,x,y,z\n{bad},1.0,2.0,3.0\n", "variant.csv")
        with pytest.raises(ContractError) as e:
            read_survey_csv(p)
        assert repr(bad) in str(e.value)
