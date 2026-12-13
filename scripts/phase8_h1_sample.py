"""Phase 8 H1 sample: a hand-made Gaussian pattern, exported for format-interop observation.

docs/PHASE8_CONTRACT.md §9 (H1) and §12.7; the recording procedure is docs/PHASE8_ACCEPTANCE.md
(H1). Run it from this repository checkout, with this checkout installed
(``pip install -e ".[export]"``)::

    python scripts/phase8_h1_sample.py OUT_DIR

OUT_DIR must be a new or empty directory outside this checkout (``data/`` included, also when
it is reached through a link, a junction or another spelling of the same directory): the bundle
is generated where the reviewer works and is never committed. This script is not a minegs
command or option (contract §6 is unchanged) and is not part of the installed package. Each step
calls, in process, the function a minegs command wraps:

* ``OUT_DIR/raw``, ``OUT_DIR/dataset``: ``core.synthetic.generate`` (``minegs dataset
  synthetic``). The dataset exists only because an export binds a run to a dataset; the
  Gaussians do not come from its tunnel.
* ``OUT_DIR/runs/h1_axes_sh{0,3}``: a run record written by this script around a model written
  by this script. Nothing is trained: the backend, runner and profile labels say so, ``command``,
  ``runtime`` and ``trainer_config`` are empty and every execution field stays null.
* ``OUT_DIR/export/<export_id>`` x 4: ``viz.export.export_run`` (``minegs viz export``), each
  read back with ``viz.export.verify_export`` (``minegs viz verify-export``).
* ``viz.scene.build_scene`` (``minegs viz view --describe``) on ``runs/h1_axes_sh0``: a
  preflight of the viewer command the bundle prints. It writes no file.
* ``OUT_DIR/h1_sample.json`` then ``OUT_DIR/H1_SAMPLE.md``, written last: a bundle without both
  is unfinished.

The script itself starts no subprocess. minegs's own provenance stamping asks git and a few
command-line tools for their versions, as it does for every record.

The pattern is in LOCAL_METRIC metres and is written as stored (no axis conversion): a white
origin and three positive-only arms, +x red (8 beads), +y green (16 beads), +z blue (24 beads),
beads every 0.125 m, each arm ending in one elongated tip whose rotation lays it along the arm.
+z is the minegs viewer's assumed up, which the frame contract does not fix (contract §13 #1);
the reviewer records what a tool shows as up.

Exit codes: 0 written; 2 refused (nothing written when the refusal comes before writing, which
includes numpy or minegs not importable and an OUT_DIR that cannot be created); 4 zstandard
missing (``pip install -e ".[export]"``), nothing written; 1 a bug. Only the standard library is
imported before the argument is read, so a missing numpy or minegs is a refusal, not a traceback.
"""

from __future__ import annotations

import argparse
import contextlib
import importlib
import json
import math
import os
import struct
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

REPO = Path(__file__).resolve().parents[1]
GENERATOR = "scripts/phase8_h1_sample.py"
INSTALL = 'pip install -e ".[export]"'
LOCALE_HINT = "choose an ASCII path, or switch the terminal to a UTF-8 locale"
PATTERN_VERSION = "1"
DATASET_ID = "h1_sample_synthetic_v001"
FINAL_MODEL = "point_cloud/h1_axes.ply"
VIEWER_RUN = "h1_axes_sh0"
MANIFEST_JSON = "h1_sample.json"
MANIFEST_MD = "H1_SAMPLE.md"

# Honest labels around a hand-made model, without a schema change: RunRecord.backend is
# dict[str, str], runner is str, profile is a dict. The export binding (check_run_binding,
# load_bound_run) reads none of the three; export.json copies runner and profile name.
BACKEND = {
    "name": "handmade_h1_sample",
    "version": PATTERN_VERSION,
    "generator": GENERATOR,
    "trained": "no",
    "note": "Gaussian parameters written by hand; no training run, no GPU, no real data",
}
RUNNER = "handwritten_no_execution"
PROFILE_NAME = "h1_handmade_not_trained"
PROFILE_NOTE = "not a training profile; the hand-made H1 pattern"

STATUS_H1 = "External-tool compatibility (H1): NOT VERIFIED (H1 not performed)"
STATUS_G2 = "Human review (G2): NOT PERFORMED"

STEP_M = 0.125  # exact in binary and on the .spz 1/4096 m position grid
HI, LO = 1.6, -1.6  # f_dc: 0.5 + SH_C0 * f = 0.951 / 0.049
_S = struct.unpack("<f", struct.pack("<f", math.sqrt(0.5)))[0]  # sqrt(0.5) as float32, no numpy
#: axis, colour, DC, bead count, tip quaternion (w, x, y, z) laying the tip's local +x along it
ARMS = (
    ("+x", "red", (HI, LO, LO), 8, (1.0, 0.0, 0.0, 0.0)),
    ("+y", "green", (LO, HI, LO), 16, (_S, 0.0, 0.0, _S)),  # +90 deg about z
    ("+z", "blue", (LO, LO, HI), 24, (_S, 0.0, -_S, 0.0)),  # -90 deg about y
)
# log scales on the .spz 1/16 grid
ORIGIN_LOG_SCALE = (-3.25, -3.25, -3.25)  # sigma 0.039 m: the first bead is 3.2 sigma away
BEAD_LOG_SCALE = (-3.75, -3.75, -3.75)  # sigma 0.024 m: beads stay apart at 0.125 m
TIP_LOG_SCALE = (-3.0, -4.5, -4.5)  # sigma 0.050 x 0.011 m, long along the tip's local x
OPACITY_LOGIT = 3.0
# SH degree 3 variant: one coefficient, exact on the .spz degree-1 grid (byte 192). f_rest is
# channel-major, so f_rest_1 is red, the second degree-1 coefficient: the one the 3DGS reference
# evaluation multiplies by the z component of the camera-to-Gaussian direction.
SH_COEFF_INDEX = 1
SH_COEFF_VALUE = 0.5

#: (run_id, SH degree, exports as (formats, spz version))
RUNS = (
    ("h1_axes_sh0", 0, ((("ply", "splat", "spz"), 4), (("spz",), 3))),
    ("h1_axes_sh3", 3, ((("ply", "spz"), 4), (("spz",), 3))),
)
NOT_EXPORTED = [
    {
        "what": "h1_axes_sh3 as .splat",
        "why": ".splat cannot carry SH (f_rest is dropped, contract §5.4.3); the file would be "
        "byte-identical to h1_axes_sh0.splat",
    }
]
FIXTURE_VALUES_NOT_CLAIMS = [
    "dataset/manifest.json is the minegs synthetic fixture (core/synthetic.py, the function "
    "behind `minegs dataset synthetic`): its source 'tls', pano_convention source "
    "'E57Embedded', capture_epoch and scale basis are fixture constants, not a scan, a camera "
    "or a survey.",
    "export.json T_tls_from_local is that manifest's transform: core/synthetic.py's float32 "
    "stress offset (318300, 4012300, 120) plus the fixture tunnel's centroid. It is not a "
    "location.",
    "provenance.tool_versions in run.json and export.json lists packages installed on the "
    "generating machine (torch, for example, whenever it is installed); being listed there does "
    "not say that a package was used.",
    "run.json status 'succeeded' is the export binding's precondition (contract AD-3). Here it "
    "means the record is complete and its final model exists, not that anything was trained.",
    "export.json notes carry the fixed sentences every export carries about the antialiased "
    "flag; they do not say that gsplat produced this model.",
    "export.json axes.reader_assumption is the contract's reading of the spz reference (contract "
    "§5.4.5), not a record of any tool.",
]

#: The H1 table cells a reviewer fills (contract §4.4 column order; '{...}' never renders as HTML)
CELL_DATE = "{YYYY-MM-DD}"
CELL_REVIEWER = "{reviewer}"
CELL_TOOL = "{tool + version/commit/URL}"
CELL_LOADS = "{Y/N}"
CELL_COUNT = "{count or 'not shown'}"
CELL_UP = "{+x/-x/+y/-y/+z/-z/none/n/a}"
CELL_SCREENSHOTS = "{screenshot name + attachment URL}"  # contract §4.4 "screenshot paths"
NOTES = (
    "colours={key/other(...)}; arm order by length/beads={Y/N}; "
    "xy-turn from +z tip={ccw/cw/unsure}; tips along arms={Y/N}"
)
NOTES_SH = "; sh: from -z side={redder/less red/same/other(...)}"

DESCRIBE_COMMAND = (
    f"minegs viz view dataset --run runs/{VIEWER_RUN} --describe review/scene_{{YYYYMMDD}}.json"
)
SERVE_COMMAND = f"minegs viz view dataset --run runs/{VIEWER_RUN}"


def pattern(sh_degree: int):
    """The hand-made model: 1 origin + (8 + 16 + 24) beads + 3 tips = 52 Gaussians."""
    import numpy as np
    from minegs.core.pointcloud import PointCloud

    ident = (1.0, 0.0, 0.0, 0.0)
    rows = [((0.0, 0.0, 0.0), (HI, HI, HI), ORIGIN_LOG_SCALE, ident)]
    for i, (_, _, dc, beads, tip_q) in enumerate(ARMS):
        axis = np.eye(3)[i]
        for k in range(1, beads + 1):
            rows.append((tuple(axis * k * STEP_M), dc, BEAD_LOG_SCALE, ident))
        rows.append((tuple(axis * (beads + 1) * STEP_M), dc, TIP_LOG_SCALE, tip_q))
    n = len(rows)
    extra: dict[str, np.ndarray] = {}
    dc = np.array([r[1] for r in rows], np.float32)
    for c in range(3):
        extra[f"f_dc_{c}"] = dc[:, c]
    dim = {0: 0, 3: 15}[sh_degree]
    if dim:
        rest = np.zeros((n, 3 * dim), np.float32)  # channel-major, as a run stores f_rest
        rest[:, SH_COEFF_INDEX] = SH_COEFF_VALUE
        for j in range(3 * dim):
            extra[f"f_rest_{j}"] = rest[:, j]
    extra["opacity"] = np.full(n, OPACITY_LOGIT, np.float32)
    ls = np.array([r[2] for r in rows], np.float32)
    for c in range(3):
        extra[f"scale_{c}"] = ls[:, c]
    q = np.array([r[3] for r in rows], np.float32)
    for c in range(4):
        extra[f"rot_{c}"] = q[:, c]
    xyz = np.array([r[0] for r in rows], np.float64)
    return PointCloud(xyz, normals=np.zeros((n, 3)), extra=extra, frame="LOCAL_METRIC")


def _sigma(log_scale: float) -> str:
    return f"{math.exp(log_scale):.3f}"


def key_table() -> list[dict]:
    """The colour and axis key, in stored LOCAL_METRIC coordinates."""
    tip = (
        f"one tip, sigma {_sigma(TIP_LOG_SCALE[0])} x {_sigma(TIP_LOG_SCALE[1])} m, laid along "
        "the arm by its rotation"
    )
    out = [
        {
            "part": "origin",
            "colour": "white",
            "gaussians": 1,
            "position_m": [0.0, 0.0, 0.0],
            "shape": f"round, sigma {_sigma(ORIGIN_LOG_SCALE[0])} m",
        }
    ]
    for axis, colour, _, beads, _ in ARMS:
        out.append(
            {
                "part": f"{axis} arm",
                "colour": colour,
                "gaussians": beads + 1,
                "beads": beads,
                "bead_spacing_m": STEP_M,
                "beads_from_m": STEP_M,
                "beads_to_m": beads * STEP_M,
                "tip_at_m": (beads + 1) * STEP_M,
                "shape": f"round beads, sigma {_sigma(BEAD_LOG_SCALE[0])} m; {tip}",
            }
        )
    return out


def _norm(p: Path) -> Path:
    return Path(os.path.normcase(str(p)))


def _inside(path: Path, root: Path) -> bool:
    return _norm(path).is_relative_to(_norm(root))


def check_minegs_checkout(repo: Path | None = None) -> None:
    """Refuse a minegs imported from anywhere but this checkout (git commit and script digest
    would describe two different trees)."""
    import minegs
    from minegs.core.errors import ContractError

    repo = (repo or REPO).resolve()
    pkg = Path(minegs.__file__).resolve().parents[1]
    if _norm(pkg) != _norm(repo):
        raise ContractError(
            f"the imported minegs is {pkg}, not this checkout {repo}; install this checkout "
            f"({INSTALL}, run in {repo})"
        )


def _abs(p: Path) -> Path:
    """Absolute, with '..' folded as text: the path as typed, before any link is followed."""
    return Path(os.path.abspath(p))


def _real(p: Path) -> Path:
    """Absolute, with every link (and junction) followed. A link loop raises RuntimeError up to
    Python 3.12, which check_out_dir refuses; 3.13 returns a path that leads nowhere, which
    check_out_dir or make_out_dir refuses."""
    return p.resolve()


def _existing_ancestors(p: Path) -> list[Path]:
    """p's nearest existing ancestor (p itself when it exists; a link counts) and all above it."""
    chain = [p, *p.parents]
    for i, q in enumerate(chain):
        if os.path.lexists(q):
            return chain[i:]
    return []


def _same_dir(a: Path, b: Path) -> bool:
    """os.path.samefile, False when either cannot be read. A zero file id (a file system that
    has none) never matches, so such a volume cannot make every directory look the same."""
    try:
        sa, sb = os.stat(a), os.stat(b)
    except (OSError, ValueError):
        return False
    return sa.st_ino != 0 and os.path.samestat(sa, sb)


def check_out_dir(out: Path, repo: Path) -> Path:
    """The resolved output directory, or a refusal. Nothing is written here.

    The checkout and its data/ are refused however OUT reaches them (data/ may be a link or a
    junction to another disk). OUT as typed and OUT resolved are compared with the checkout and
    data/, each as given and resolved; then every existing directory on OUT's way up is compared
    with them by identity (os.path.samefile), which also sees another spelling of the same
    directory on a case-insensitive volume, or a bind mount."""
    from minegs.core.errors import ContractError

    try:
        typed, resolved = _abs(out), _real(out)
        for p in (typed, resolved):
            str(p).encode("utf-8")
        roots = [repo, repo / "data"]
        root_forms = {form(r) for r in roots for form in (_abs, _real)}
    except UnicodeEncodeError:
        raise ContractError(
            f"{out!s}: this path cannot be written as UTF-8 under the current locale; {LOCALE_HINT}"
        ) from None
    except (OSError, RuntimeError, ValueError) as e:
        raise ContractError(f"{out!s}: cannot be resolved ({e})") from None
    shown = f"{typed}" if typed == resolved else f"{typed} (resolved: {resolved})"
    if (repo / "pyproject.toml").is_file():
        forms = (typed, resolved)
        inside = any(_inside(p, r) for p in forms for r in root_forms) or any(
            _same_dir(a, r) for p in forms for a in _existing_ancestors(p) for r in roots
        )
        if inside:
            raise ContractError(
                f"{shown} is inside the repository checkout {repo} (data/ included, also through "
                "a link or another name for it): generated files are never committed and data/ "
                "holds original data only. Choose a directory outside the checkout"
            )
    up = _existing_ancestors(resolved)
    if not up or (up[0] != resolved and not os.path.isdir(up[0])):
        where = up[0] if up else resolved
        raise ContractError(
            f"{shown}: {where} is not a directory, nor a link that leads to one, so the output "
            "directory cannot be created there"
        )
    try:
        occupied = resolved.exists() and (not resolved.is_dir() or any(resolved.iterdir()))
    except OSError as e:
        raise ContractError(f"{resolved}: cannot be read ({e})") from e
    if occupied:
        raise ContractError(
            f"{resolved} exists and is not an empty directory; the sample is written once, "
            "into a new or empty directory"
        )
    return resolved


def make_out_dir(out: Path) -> None:
    """Create OUT and its missing parents, the last step before writing. On failure, remove the
    directories this call made (never one that existed), so the refusal can say nothing was
    written."""
    from minegs.core.errors import ContractError

    made = [q for q in (out, *out.parents) if not os.path.lexists(q)]  # deepest first
    try:
        out.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        for q in made:
            with contextlib.suppress(OSError):
                q.rmdir()
        raise ContractError(f"{out}: cannot be created ({e})") from e


def write_run(ds: Path, run_dir: Path, run_id: str, sh_degree: int):
    """A run record around the hand-made model. Nothing executed, so nothing else is recorded."""
    import numpy as np
    from minegs.core.manifest import Manifest
    from minegs.core.pointcloud import write_ply
    from minegs.core.provenance import SourceAsset, sha256_file, sha256_tree, stamp
    from minegs.train.runner.base import DATASET_HASH_PATTERNS, RunRecord, RunStatus

    m = Manifest.load_dataset(ds)
    pc = pattern(sh_degree)
    write_ply(pc, run_dir / FINAL_MODEL)
    script = Path(__file__).resolve()
    asset = SourceAsset(
        path=script.relative_to(REPO).as_posix(),  # POSIX on every platform
        sha256=sha256_file(script),
        size_bytes=script.stat().st_size,
    )
    rec = RunRecord(
        run_id=run_id,
        dataset_id=m.dataset_id,
        dataset_hash=sha256_tree(ds, DATASET_HASH_PATTERNS),
        backend=dict(BACKEND),
        profile={"name": PROFILE_NAME, "sh_degree": sh_degree, "note": PROFILE_NOTE},
        runner=RUNNER,
        command=[],  # nothing was executed
        runtime={},
        trainer_config={},
        # SUCCEEDED is the export binding's precondition (contract AD-3). Here it means "the
        # record is complete and its final model exists", never "trained": the backend, runner
        # and profile labels and the empty execution fields say nothing was trained.
        status=RunStatus.SUCCEEDED,
        # Authored directly in LOCAL_METRIC metres: there is no backend frame to map from.
        T_local_from_internal=np.eye(4).tolist(),
        frame_of_outputs="LOCAL_METRIC",
        final_model=FINAL_MODEL,
        outputs=[FINAL_MODEL],
        gaussian_count=len(pc),
        provenance=stamp(
            {"generator": GENERATOR, "pattern_version": PATTERN_VERSION, "sh_degree": sh_degree},
            parents=[m.dataset_id],
            assets=[asset],
        ),
    )
    rec.save(run_dir / "run.json")
    return rec


def build(out: Path) -> dict:
    """Write the dataset, runs and exports into *out* (already checked); return the manifest."""
    import minegs
    from minegs.core.errors import ContractError
    from minegs.core.provenance import git_commit, sha256_file
    from minegs.core.synthetic import SyntheticSpec, generate
    from minegs.viz.export import export_run, verify_export
    from minegs.viz.scene import build_scene

    syn = generate(
        out,
        SyntheticSpec(dataset_id=DATASET_ID, length_m=60.0, station_spacing_m=15.0, image_size=32),
    )
    ds = syn.dataset_dir
    runs, exports = [], []
    for run_id, sh, plan in RUNS:
        run_dir = out / "runs" / run_id
        rec = write_run(ds, run_dir, run_id, sh)
        runs.append(
            {
                "run_id": run_id,
                "path": f"runs/{run_id}",
                "sh_degree": sh,
                "gaussian_count": rec.gaussian_count,
                "final_model": rec.final_model,
                "backend": rec.backend,
                "runner": rec.runner,
                "profile": rec.profile,
                "status": rec.status.value,
                "final_model_sha256": sha256_file(run_dir / FINAL_MODEL),
                "run_json_sha256": sha256_file(run_dir / "run.json"),
            }
        )
        for formats, spz_version in plan:
            edir, _ = export_run(
                run_dir, ds, list(formats), spz_version=spz_version, out_root=out / "export"
            )
            # minegs viz verify-export: every file re-hashed and decoded against export.json.
            # The manifest lists what this read back, not what the writer meant to write.
            vrec = verify_export(edir)
            exports.append(
                {
                    "export_id": vrec.export_id,
                    "dir": f"export/{vrec.export_id}",
                    "run_id": run_id,
                    "formats": list(formats),
                    "spz_version": spz_version if "spz" in formats else None,
                    "files": [
                        {
                            "path": PurePosixPath("export", vrec.export_id, f.path).as_posix(),
                            "format": f.format,
                            "format_version": f.format_version,
                            "sha256": f.sha256,
                            "size_bytes": f.size_bytes,
                            "gaussian_count": f.gaussian_count,
                            "sh_degree_written": f.sh_degree_written,
                        }
                        for f in vrec.files
                    ],
                }
            )

    counts = {f["gaussian_count"] for e in exports for f in e["files"]}
    counts |= {r["gaussian_count"] for r in runs}
    key = key_table()
    if len(counts) != 1 or counts != {sum(k["gaussians"] for k in key)}:
        raise ContractError(f"the files hold {sorted(counts)} Gaussians; the key says otherwise")
    per_file = counts.pop()

    # Preflight of the viewer command the bundle prints (minegs viz view --describe); no file.
    scene = build_scene(ds, runs=[out / "runs" / VIEWER_RUN])
    layer = next(x for x in scene.layers if x.name == f"runs/{VIEWER_RUN}")
    if (layer.total, layer.shown) != (per_file, per_file):
        raise ContractError(f"the viewer shows {layer.shown} of {layer.total}, not {per_file}")

    return {
        "manifest": "minegs Phase 8 H1 sample",
        "pattern_version": PATTERN_VERSION,
        "generator": GENERATOR,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "git_commit": git_commit(REPO),
        "minegs_version": minegs.__version__,
        "status": {"h1": STATUS_H1, "g2": STATUS_G2},
        "provenance": (
            "Hand-made Gaussian pattern. No training run, no gsplat, no GPU, no real dataset "
            "and no real tunnel produced it. The dataset is the minegs synthetic fixture, present "
            "only because an export binds a run to a dataset."
        ),
        "procedure": "docs/PHASE8_ACCEPTANCE.md, section H1, in the minegs repository",
        "coordinates": {
            "frame": "LOCAL_METRIC",
            "unit": "m",
            "stored": "as written; no axis conversion (export.json axes.conversion: none)",
            "assumed_up": "+z is the minegs viewer's assumption; the frame contract does not fix "
            "an up axis (contract §13 #1)",
            "reviewer_records": "the stored axis (+x, -x, +y, -y, +z, -z), 'none' or 'n/a' a "
            "tool shows as up",
        },
        "key": key,
        "sh_variant": {
            "run_id": "h1_axes_sh3",
            "stored": f"f_rest_{SH_COEFF_INDEX} = {SH_COEFF_VALUE} on every Gaussian (red "
            "channel, the degree-1 coefficient multiplied by the z component of the "
            "camera-to-Gaussian direction); the other 44 f_rest values are 0; positions and DC "
            "as in h1_axes_sh0",
            "reference_evaluation": "under the 3DGS reference evaluation (0.5 + C0*dc - "
            "C1*y*sh1 + C1*z*sh2 - C1*x*sh3) the red channel rises when seen from the stored -z "
            "side, falls when seen from +z and stays the same when seen from the side; this "
            "describes the stored values, not any tool",
        },
        "gaussians_per_file": per_file,
        "dataset": {
            "dataset_id": syn.manifest.dataset_id,
            "path": "dataset",
            "why": "an export binds a run to a dataset; the Gaussians do not come from it",
        },
        "runs": runs,
        "exports": exports,
        "not_exported": NOT_EXPORTED,
        "fixture_values_not_claims": FIXTURE_VALUES_NOT_CLAIMS,
        "viewer": {
            "run_from": "<OUT>, the directory holding this file",
            "describe_command": DESCRIBE_COMMAND,
            "serve_command": SERVE_COMMAND,
            "use": "usability only; not G2 (PHASE8 §9)",
        },
    }


def format_cell(fmt: str, version, name: str) -> str:
    return f"{f'spz v{version}' if fmt == 'spz' else fmt} ({name})"


def row_template(export_id: str, f: dict) -> str:
    """One H1 table row in the contract §4.4 column order, the reviewer's cells left open."""
    notes = NOTES + (NOTES_SH if f["sh_degree_written"] else "")
    cells = [
        CELL_DATE,
        CELL_REVIEWER,
        export_id,
        f["sha256"],
        format_cell(f["format"], f["format_version"], PurePosixPath(f["path"]).name),
        CELL_TOOL,
        CELL_LOADS,
        CELL_COUNT,
        CELL_UP,
        CELL_SCREENSHOTS,
        notes,
    ]
    return "| " + " | ".join(cells) + " |"


def markdown(m: dict) -> str:
    files = [(e, f) for e in m["exports"] for f in e["files"]]
    lines = [
        "# minegs Phase 8 H1 sample",
        "",
        "```",
        m["status"]["h1"],
        m["status"]["g2"],
        "```",
        "",
        f"Pattern version {m['pattern_version']}, generated {m['generated_at']} by "
        f"`{m['generator']}` at commit `{m['git_commit']}` (minegs {m['minegs_version']}).",
        "",
        m["provenance"],
        "",
        f"Recording procedure: {m['procedure']}.",
        "",
        "Values in this bundle that are fixture values, not claims:",
        "",
        *[f"* {x}" for x in m["fixture_values_not_claims"]],
        "",
        "## Files to open in a tool",
        "",
        f"Open only these {len(files)} files, {m['gaussians_per_file']} Gaussians in each.",
        "",
        "| # | file | format | version | SH degree | Gaussians | sha256 | export_id |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for i, (e, f) in enumerate(files, 1):
        lines.append(
            f"| {i} | `{f['path']}` | {f['format']} | {f['format_version']} | "
            f"{f['sh_degree_written']} | {f['gaussian_count']} | `{f['sha256']}` | "
            f"`{e['export_id']}` |"
        )
    lines += ["", "Not exported:", ""]
    lines += [f"* {n['what']}: {n['why']}" for n in m["not_exported"]]
    c = m["coordinates"]
    lines += [
        "",
        "## Colour and axis key (stored coordinates)",
        "",
        f"Frame {c['frame']}, unit {c['unit']}, {c['stored']}. {c['assumed_up']}. Record "
        f"{c['reviewer_records']}.",
        "",
        "| part | colour | Gaussians | stored position (m) | shape |",
        "|---|---|---|---|---|",
    ]
    for k in m["key"]:
        if k["part"] == "origin":
            where = "(0, 0, 0)"
        else:
            where = (
                f"{k['beads']} beads from {k['beads_from_m']} to {k['beads_to_m']} every "
                f"{k['bead_spacing_m']}, tip at {k['tip_at_m']}"
            )
        lines.append(f"| {k['part']} | {k['colour']} | {k['gaussians']} | {where} | {k['shape']} |")
    sh = m["sh_variant"]
    lines += [
        "",
        "Arms exist on the positive side only. An arm can be named by its colour, by its bead "
        "count (8, 16 or 24 beads, which no projection alters) or by its length order (red "
        "shortest, blue longest).",
        "",
        f"SH degree 3 files ({sh['run_id']}): {sh['stored']}. Read as stored values, "
        f"{sh['reference_evaluation']}.",
        "",
        "## Re-check every export (run from `<OUT>`, the directory holding this file)",
        "",
        "Each must exit 0. Then compute the sha256 of the file you open and compare it with the "
        "table above.",
        "",
        "```",
        'cd "<OUT>"',
        *[f"minegs viz verify-export {e['dir']}" for e in m["exports"]],
        "```",
        "",
        "## minegs viewer (usability only, not G2)",
        "",
        "Run from `<OUT>` with the viz extra installed. The first command writes a new scene "
        "description: replace `{YYYYMMDD}` with the date (an existing file is refused). The "
        "second serves the same scene on 127.0.0.1:8080 until Ctrl-C. What this shows is "
        "usability only: it is not G2 (contract §9) and says nothing about any other tool.",
        "",
        "```",
        'cd "<OUT>"',
        m["viewer"]["describe_command"],
        m["viewer"]["serve_command"],
        "```",
        "",
        "## Rows for the H1 table in docs/PHASE8_ACCEPTANCE.md",
        "",
        "One row per file and tool version, cells in the order of that table (contract §4.4). "
        "export_id, file sha256 and format are filled in; fill every `{...}` cell (a row with a "
        "`{...}` left is not a record). Keep `|` out of the cells and separate note items "
        "with `;`.",
        "",
        "```",
        *[row_template(e["export_id"], f) for e, f in files],
        "```",
        "",
    ]
    return "\n".join(lines)


def write_manifest(out: Path, manifest: dict) -> None:
    """JSON first, then Markdown: UTF-8 without BOM, LF line ends."""
    (out / MANIFEST_JSON).write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    (out / MANIFEST_MD).write_text(markdown(manifest), encoding="utf-8", newline="\n")


def _say(msg: str) -> None:
    print(msg, file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="phase8_h1_sample.py",
        description="Write the Phase 8 H1 sample bundle (hand-made, not trained) into OUT_DIR. "
        "Exit 0 written, 2 refused, 4 zstandard missing, 1 a bug.",
    )
    p.add_argument("out_dir", type=Path, help="a new or empty directory outside this checkout")
    args = p.parse_args(argv)
    # minegs's own hint names the package; this script needs this checkout installed (exit 4 in
    # docs/PHASE8_ACCEPTANCE.md H1.1).
    install_hint = f"In this checkout ({REPO}) run {INSTALL}"
    for module in ("numpy", "minegs.core.errors"):  # the first imports beyond the standard library
        try:
            importlib.import_module(module)
        except ImportError as e:
            name = module.split(".")[0]
            _say(
                f"refused: {name} is not importable ({e}); {INSTALL} (in {REPO}). "
                "Nothing was written."
            )
            return 2
    from minegs.core.errors import MinegsError, MissingDependencyError

    try:
        check_minegs_checkout()
        out = check_out_dir(args.out_dir, REPO)
        from minegs.viz.formats.spz import require_zstandard

        require_zstandard()  # .spz version 4 needs minegs[export]; refuse before writing
        make_out_dir(out)  # the last check: a directory that cannot be made is a refusal
    except MissingDependencyError as e:
        _say(f"missing dependency: {e}. {install_hint}. Nothing was written.")
        return 4
    except MinegsError as e:
        _say(f"refused: {e}. Nothing was written.")
        return 2

    unfinished = f"{out} is unfinished: delete {out} before running again"
    try:
        manifest = build(out)
        write_manifest(out, manifest)
    except MissingDependencyError as e:
        _say(f"missing dependency: {e}. {install_hint}. {unfinished}")
        return 4
    except MinegsError as e:
        _say(f"refused: {e}. {unfinished}")
        return 2
    except Exception:
        traceback.print_exc()
        _say(f"unexpected error (a bug, or the file system refused a write). {unfinished}")
        return 1

    print(f"H1 sample written: {out}")
    print(f"  read {MANIFEST_MD} (and {MANIFEST_JSON}) there")
    for e in manifest["exports"]:
        print(f"  {e['export_id']}: " + ", ".join(Path(f["path"]).name for f in e["files"]))
    print(f"  {STATUS_H1}")
    print(f"  {STATUS_G2}")
    return 0


if __name__ == "__main__":
    # A console that cannot show a path's characters (cp949, ascii) escapes them, never exit 1.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")
    sys.exit(main())
