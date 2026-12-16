"""The trainer input of a visual run: ``<visual_id>.partial/trainer_input/`` (docs/PHASE9_CONTRACT.md
§5.3 2–5, AD-5).

The pinned upstream trainer (gsplat v1.5.3 ``examples/simple_trainer.py``) cannot be pointed at a
Phase 3 SfM directory: it holds no images, only ``sparse/`` (§2.1 A1). The visual path therefore
builds a directory of its own, and only out of what the records cover:

* ``images/`` holds exactly the frame set record's images (``FrameSetRecord.images``), hardlinked
  or copied with ``_link_or_copy`` (``train/staging.py``), sub-directories kept, every file read
  back against its record digest. A stray ``Thumbs.db`` or ``desktop.ini`` in the frame set's
  ``images/`` is not one of them, so it never reaches the trainer, whose parser pairs folders by
  their sorted file lists (§2.1 A8). No subset is made: a point track naming an image that is not
  there stops upstream's parser (§5.3 3).
* ``sparse/0/{cameras,images,points3D}.bin`` is always written from the TXT model that
  ``check_sfm`` digests, and read back and compared with it field by field. COLMAP's own ``.bin``
  beside that TXT model is covered by no record digest, and the trainer reads ``.bin`` first, so it
  is never copied (§5.3 4). No ``rigs.bin``, ``frames.bin`` or ``*.txt`` goes in (§2.1 A2).
* ``images_<f>/`` for a data factor above 1 comes from ``stage_downscaled`` (``train/staging.py``)
  unchanged, and its relative file set must equal ``images/``'s exactly, as upstream's parser
  sees them (every file, not only images; §2.1 A8). Every camera size must be divisible by the
  factor (§5.3 5).

Before anything is written, the SfM model itself is checked (``check_sfm_model``, §5.3 2): exactly
one model directory under ``sparse/``, counted here rather than by Phase 3's
``enumerate_components`` (which sees text models only, §13.3 O-11); at least one 3D point (§2.1
A13); camera models with COLMAP ids 0–5 only, the ones upstream's parser reads (§2.1 A3).

``rig_frames`` and ``crop_intrinsics_drift`` are 360-only record values; they are recorded and
never judged (§4.2, #13). The model stays in ``SFM_INTERNAL``, at arbitrary scale.
"""

from __future__ import annotations

import os
import posixpath
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from pydantic import ValidationError

from minegs.core.errors import ContractError
from minegs.core.provenance import sha256_file
from minegs.ingest.common import colmap_io
from minegs.ingest.common.colmap_io import CAMERA_MODEL_IDS, ColmapModel
from minegs.ingest.video.models import FrameSetKind, FrameSetRecord
from minegs.ingest.video.sfm.models import SfmRecord, check_sfm
from minegs.train.staging import _link_or_copy, stage_downscaled
from minegs.visual.records import SPARSE_BIN_FILES, TrainerInputBlock

#: The trainer input's sub-directories (§5.3, AD-5).
IMAGES_DIR = "images"
SPARSE_DIR = "sparse/0"
#: ``sparse_source`` is always this (§5.3 4).
SPARSE_SOURCE = "converted_from_txt"
#: The data factors a visual run's record can hold (§5.7); the per-kind sets are in
#: ``minegs.visual.profiles.DATA_FACTORS`` and are applied by the caller.
RECORD_DATA_FACTORS = (1, 2, 4)
#: COLMAP camera models the pinned upstream parser reads: ids 0–5 (§2.1 A3).
TRAINER_CAMERA_MODELS = tuple(name for name, i in CAMERA_MODEL_IDS.items() if 0 <= i <= 5)
#: A model directory under ``sparse/`` is one holding either of these (§5.3 2).
MODEL_DIR_MARKERS = ("cameras.bin", "cameras.txt")
#: COLMAP writes this beside a model (``model_converter --output_type TXT``, 4.0).
FRAMES_TXT = "frames.txt"

_REF = "docs/PHASE9_CONTRACT.md"


# ---------------------------------------------------------------- SfM model checks (§5.3 2)


def count_model_dirs(sparse_root: str | Path) -> list[Path]:
    """Every model directory under ``sparse_root``: each ``sparse/<i>`` holding ``cameras.bin``
    or ``cameras.txt``, binary or text, and ``sparse/`` itself when it holds one directly.

    Phase 3's ``enumerate_components`` counts directories holding the three TXT files only; a
    real COLMAP run converts only ``sparse/0`` to text, so a second, binary-only reconstruction
    is invisible to it (§13.3 O-11). This counts it.
    """
    root = Path(sparse_root)
    if not root.is_dir():
        return []
    found: list[Path] = []
    if any((root / m).is_file() for m in MODEL_DIR_MARKERS):
        found.append(root)
    found += [
        d
        for d in sorted(root.iterdir(), key=lambda p: p.name)
        if d.is_dir() and any((d / m).is_file() for m in MODEL_DIR_MARKERS)
    ]
    return found


def _require_consistent(model: ColmapModel, what: str) -> None:
    """References the upstream parser follows must resolve (it stops with a KeyError otherwise)."""
    counts = Counter(im.name for im in model.images.values())
    dup = sorted(n for n, k in counts.items() if k > 1)
    if dup:
        raise ContractError(f"{what}: image names {dup[:5]} appear more than once in the model")
    no_cam = sorted(
        {im.camera_id for im in model.images.values() if im.camera_id not in model.cameras}
    )
    if no_cam:
        raise ContractError(f"{what}: images name cameras {no_cam[:5]} that the model lacks")
    tracks = [np.asarray(p.image_ids, dtype=np.int64).ravel() for p in model.points3D.values()]
    seen = np.unique(np.concatenate(tracks)) if tracks else np.zeros(0, dtype=np.int64)
    stray = sorted(set(seen.tolist()) - set(model.images))
    if stray:
        raise ContractError(
            f"{what}: point tracks name images {stray[:5]} that the model lacks; upstream's "
            "parser stops on such a track"
        )


def check_sfm_model(sfm_dir: str | Path, rec_sfm: SfmRecord) -> ColmapModel:
    """The digest-covered TXT model of ``sfm_dir``, after the §5.3 2 checks; writes nothing.

    ``check_sfm`` first (the TXT files hash to the record's ``model_sha256``), then: exactly one
    model directory under ``sparse/`` and it is the record's; at least one registered image and
    one 3D point; every camera model among COLMAP ids 0–5. Any failure is ``ContractError``.
    """
    sfm_dir = Path(sfm_dir)
    model_dir = check_sfm(rec_sfm, sfm_dir)
    what = f"SfM {rec_sfm.sfm_id}"
    sparse = sfm_dir / "sparse"
    found = count_model_dirs(sparse)
    if len(found) != 1:
        names = [p.relative_to(sfm_dir).as_posix() for p in found]
        raise ContractError(
            f"{what}: {sparse} holds {len(found)} model directories {names}, where a visual run "
            "trains on exactly one. Separate reconstructions are in unrelated coordinates, and "
            "Phase 3 counts text models only, so a binary-only one beside them goes unseen "
            f"({_REF} §5.3 2, §13.3 O-11); nothing was written"
        )
    if found[0].resolve() != model_dir.resolve():
        raise ContractError(
            f"{what}: the one model directory under {sparse} is {found[0].name}, but the record's "
            f"model is {rec_sfm.model_dir} ({_REF} §5.3 2); nothing was written"
        )
    try:
        model = colmap_io.read_model(model_dir)
    except (ValueError, IndexError, KeyError, UnicodeDecodeError) as e:
        raise ContractError(f"{what}: cannot read the text model at {model_dir} ({e})") from e
    if not model.images:
        raise ContractError(
            f"{what}: the model at {model_dir} has no registered image; there is nothing to "
            f"train from ({_REF} §5.3 2); nothing was written"
        )
    if not model.points3D:
        raise ContractError(
            f"{what}: the model at {model_dir} has no 3D points ({len(model.images)} registered "
            "images). The trainer starts its Gaussians from the SfM points, and COLMAP's global "
            f"mapper can leave a reconstruction with cameras and no points ({_REF} §2.1 A13, "
            "§7); nothing was written"
        )
    bad = sorted(
        f"camera {c.id} is {c.model}"
        for c in model.cameras.values()
        if c.model not in TRAINER_CAMERA_MODELS
    )
    if bad:
        raise ContractError(
            f"{what}: {', '.join(bad[:5])}. The pinned upstream parser reads COLMAP camera "
            f"models {', '.join(TRAINER_CAMERA_MODELS)} (ids 0–5) and stops on any other "
            f"({_REF} §2.1 A3, §7); nothing was written"
        )
    _require_consistent(model, f"{what}: the model at {model_dir}")
    return model


def check_divisible(model: ColmapModel, factor: int) -> None:
    """Every camera's width and height must be a multiple of ``factor`` (§5.3 5).

    Upstream divides each camera's size and K by the factor, then rescales every camera by the
    first image's actual-to-expected size ratio (``colmap.py:107,262-273``). Only when every size
    divides exactly is that ratio 1 for every camera, as in ``train/staging.py``.
    """
    odd = sorted(
        f"camera {c.id} {c.width}x{c.height}"
        for c in model.cameras.values()
        if c.width % factor or c.height % factor
    )
    if odd:
        raise ContractError(
            f"data_factor {factor} does not divide {', '.join(odd[:5])}. Upstream would train "
            "those cameras with a K scaled by another camera's rounding; choose a data_factor "
            f"that divides every camera size ({_REF} §5.3 5, §7); nothing was written"
        )


# ---------------------------------------------------------------- record-only 360 values


def rig_frames(
    sfm_dir: str | Path, rec_sfm: SfmRecord, *, kind: FrameSetKind
) -> dict[str, int] | None:
    """``{frame_count, max_frame_size}`` from the SfM model's ``frames.txt`` (§4.2, #13).

    360 only; null for video and image_set, and when there is no ``frames.txt`` (a substituted
    SfM writes none). The file is outside the record digest, so the value is recorded and never
    judged; a file that does not parse as COLMAP's frame list is refused rather than recorded as
    something it is not. Each line is ``FRAME_ID RIG_ID QW QX QY QZ TX TY TZ NUM_DATA_IDS``
    followed by that many ``SENSOR_TYPE SENSOR_ID DATA_ID`` triples.
    """
    if kind != "video360":
        return None
    path = rec_sfm.model_path(sfm_dir) / FRAMES_TXT
    if not path.is_file():
        return None
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        raise ContractError(f"{path}: cannot read COLMAP's frame list ({e})") from e
    sizes: list[int] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        tok = s.split()
        try:
            n = int(tok[9])
        except (IndexError, ValueError):
            n = -1
        if n < 0 or len(tok) != 10 + 3 * n:
            raise ContractError(
                f"{path}:{lineno}: not a COLMAP frame line (FRAME_ID RIG_ID, 7 pose values, "
                "NUM_DATA_IDS, then that many SENSOR_TYPE SENSOR_ID DATA_ID triples)"
            )
        sizes.append(n)
    return {"frame_count": len(sizes), "max_frame_size": max(sizes, default=0)}


def _pinhole_k(cam: colmap_io.Camera) -> list[float]:
    """``[fx, fy, cx, cy]`` of a camera with COLMAP id 0–5."""
    p = [float(v) for v in cam.params]
    if cam.model in ("SIMPLE_PINHOLE", "SIMPLE_RADIAL", "RADIAL"):
        return [p[0], p[0], p[1], p[2]]
    return p[:4]


def crop_intrinsics_drift(rec_fs: FrameSetRecord, model: ColmapModel) -> list[dict] | None:
    """For a 360 frame set, each crop camera's ``CropRecord`` K beside the model's (§4.2).

    Null unless the frame set has crops. One entry per (camera, crop K) pair over the registered
    crops, sorted by camera id; a crop SfM did not register has no camera and is left out. Both K
    are ``[fx, fy, cx, cy]``. Recorded only: there is no threshold (#9).
    """
    if not rec_fs.crops:
        return None
    by_name = model.image_by_name()
    entries: dict[tuple[int, tuple[float, ...]], dict[str, Any]] = {}
    for crop in rec_fs.crops:
        im = by_name.get(crop.name)
        if im is None:
            continue
        cam = model.cameras.get(im.camera_id)
        if cam is None:
            raise ContractError(f"crop {crop.name} names camera {im.camera_id}, not in the model")
        record_k = [float(crop.fx), float(crop.fy), float(crop.cx), float(crop.cy)]
        entries.setdefault(
            (cam.id, tuple(record_k)),
            {"camera_id": cam.id, "record_K": record_k, "model_K": _pinhole_k(cam)},
        )
    return [entries[k] for k in sorted(entries)]


# ---------------------------------------------------------------- the trainer input (§5.3 3–5)


def relative_files(root: str | Path) -> set[str]:
    """Every file under ``root`` as a relative POSIX path, the way upstream's parser lists a
    folder (``_get_rel_paths``: ``os.walk``, every file name, image or not)."""
    root = Path(root)
    out: set[str] = set()
    for dirpath, _dirnames, filenames in os.walk(root):
        for name in filenames:
            out.add(Path(dirpath, name).relative_to(root).as_posix())
    return out


def _same_array(a: Any, b: Any) -> bool:
    x, y = np.asarray(a), np.asarray(b)
    return x.shape == y.shape and bool(np.array_equal(x, y))


def model_differences(txt: ColmapModel, binary: ColmapModel) -> list[str]:
    """Where two models differ: cameras (model, size, params), images (pose, camera, name, 2-D
    points and their point ids), points (position, colour, error, track). Exact equality: the
    binary layout stores the doubles the text model was parsed into."""
    out: list[str] = []
    if sorted(txt.cameras) != sorted(binary.cameras):
        out.append(f"camera ids {sorted(txt.cameras)} vs {sorted(binary.cameras)}")
    else:
        for cid, a in txt.cameras.items():
            b = binary.cameras[cid]
            if (a.id, a.model, a.width, a.height) != (b.id, b.model, b.width, b.height) or not (
                _same_array(a.params, b.params)
            ):
                out.append(f"camera {cid}")
    if sorted(txt.images) != sorted(binary.images):
        out.append("image ids")
    else:
        for iid, a in txt.images.items():
            b = binary.images[iid]
            same = (
                (a.id, a.camera_id, a.name) == (b.id, b.camera_id, b.name)
                and _same_array(a.qvec, b.qvec)
                and _same_array(a.tvec, b.tvec)
                and _same_array(np.asarray(a.xys).reshape(-1, 2), np.asarray(b.xys).reshape(-1, 2))
                and _same_array(a.point3D_ids, b.point3D_ids)
            )
            if not same:
                out.append(f"image {iid} ({a.name})")
    if sorted(txt.points3D) != sorted(binary.points3D):
        out.append("point ids")
    else:
        for pid, a in txt.points3D.items():
            b = binary.points3D[pid]
            same = (
                a.id == b.id
                and _same_array(a.xyz, b.xyz)
                and _same_array(a.rgb, b.rgb)
                and _same_array(a.error, b.error)
                and _same_array(a.image_ids, b.image_ids)
                and _same_array(a.point2D_idxs, b.point2D_idxs)
            )
            if not same:
                out.append(f"point {pid}")
    return out


@dataclass(frozen=True)
class TrainerInputFacts:
    """What ``build_trainer_input`` wrote, as ``VisualRunRecord.trainer_input`` records it."""

    path: Path
    images: int
    link_mode: str
    data_factor: int
    #: ``stage_downscaled``'s dict kept whole (``factor``, ``pillow`` included), or
    #: ``{mode: "none", rule: None, folder: None}`` for data_factor 1.
    downscale: dict[str, Any]
    sparse_txt_model_sha256: str
    sparse_bin_sha256: dict[str, str]
    cameras_as_read: list[dict[str, Any]]
    crop_intrinsics_drift: list[dict[str, Any]] | None
    #: The binary model as read back: what the trainer reads.
    model_as_read: ColmapModel
    sparse_source: str = SPARSE_SOURCE

    def block(self) -> TrainerInputBlock:
        """``VisualRunRecord.trainer_input`` (§4.2)."""
        return TrainerInputBlock.model_validate(
            {
                "images": self.images,
                "link_mode": self.link_mode,
                "data_factor": self.data_factor,
                "downscale": self.downscale,
                "sparse_source": self.sparse_source,
                "sparse_txt_model_sha256": self.sparse_txt_model_sha256,
                "sparse_bin_sha256": self.sparse_bin_sha256,
                "cameras_as_read": self.cameras_as_read,
                "crop_intrinsics_drift": self.crop_intrinsics_drift,
            }
        )


def _require_data_factor(data_factor: Any) -> int:
    if (
        isinstance(data_factor, bool)
        or not isinstance(data_factor, int)
        or data_factor not in RECORD_DATA_FACTORS
    ):
        raise ContractError(
            f"data_factor {data_factor!r}: a visual run's data_factor is one of "
            f"{', '.join(map(str, RECORD_DATA_FACTORS))} ({_REF} §5.7); nothing was written"
        )
    return data_factor


def _require_sets_equal(got: set[str], want: set[str], where: Path, against: str) -> None:
    if got != want:
        extra, missing = sorted(got - want), sorted(want - got)
        raise ContractError(
            f"{where}: its files are not the same set as {against} (extra {extra[:5]}, missing "
            f"{missing[:5]}). Upstream's parser pairs the two folders by their sorted file lists, "
            f"so one extra file pairs images with the wrong pixels without an error ({_REF} "
            "§2.1 A8, §5.3 5)"
        )


def _write_images(images_dir: Path, fs_dir: str | Path, rec_fs: FrameSetRecord) -> str:
    """``images/``: exactly the record's images, each linked (or copied) and read back; the link
    mode (``hardlink``, ``copy`` or ``mixed``) is read off the files, not assumed."""
    src_root = rec_fs.image_root(fs_dir)
    images_dir.mkdir(parents=True)
    linked: list[bool] = []
    for entry in rec_fs.images:
        src, dst = src_root / entry.name, images_dir / entry.name
        _link_or_copy(src, dst)
        if sha256_file(dst) != entry.sha256:
            raise ContractError(
                f"{dst}: does not hash to frame set {rec_fs.frameset_id}'s digest for "
                f"{entry.name}; the image is not the one the record names"
            )
        linked.append(os.path.samefile(src, dst))
    names = {e.name for e in rec_fs.images}
    _require_sets_equal(relative_files(images_dir), names, images_dir, "the record's images")
    return "hardlink" if all(linked) else ("copy" if not any(linked) else "mixed")


def _write_sparse(
    sparse: Path, model: ColmapModel, rec_sfm: SfmRecord
) -> tuple[ColmapModel, dict[str, str]]:
    """``sparse/0/*.bin``: always written from the TXT model, then read back and compared with
    it (§5.3 4). Returns the model as read back and the three files' digests."""
    colmap_io.write_model_binary(ColmapModel(model.cameras, model.images, model.points3D), sparse)
    try:
        as_read = colmap_io.read_model_binary(sparse)
    except (KeyError, ValueError, UnicodeDecodeError) as e:  # struct.error is a ValueError
        raise ContractError(
            f"{sparse}: the binary model written for the trainer does not read back ({e})"
        ) from e
    diff = model_differences(model, as_read)
    if diff:
        raise ContractError(
            f"{sparse}: the binary model written for the trainer reads back differently from "
            f"SfM {rec_sfm.sfm_id}'s text model ({', '.join(diff[:5])}); the trainer would not "
            f"read the reconstruction the record digests ({_REF} §5.3 4, §7)"
        )
    return as_read, {n: sha256_file(sparse / n) for n in SPARSE_BIN_FILES}


def _write_downscaled(ti: Path, names: list[str], factor: int) -> dict[str, Any]:
    """``images_<f>/`` from ``stage_downscaled`` unchanged, then its file set compared with
    ``images/``'s (§5.3 5). ``{mode: "none", rule: None, folder: None}`` for factor 1."""
    if factor == 1:
        return {"mode": "none", "rule": None, "folder": None}
    staged = stage_downscaled(ti, names, factor)
    if staged is None:  # pragma: no cover - stage_downscaled returns None only for factor 1
        raise ContractError(f"stage_downscaled gave no downscale for data_factor {factor}")
    folder = ti / str(staged["folder"])
    images_dir = ti / IMAGES_DIR
    _require_sets_equal(relative_files(folder), relative_files(images_dir), folder, str(images_dir))
    return dict(staged)


def build_trainer_input(
    ti_dir: str | Path,
    fs_dir: str | Path,
    rec_fs: FrameSetRecord,
    model: ColmapModel,
    rec_sfm: SfmRecord,
    data_factor: int,
) -> TrainerInputFacts:
    """Write ``ti_dir`` (``images/``, ``sparse/0/*.bin``, ``images_<f>/``) and return its facts.

    ``model`` is ``check_sfm_model``'s TXT model of ``rec_sfm``; ``rec_fs`` and ``fs_dir`` passed
    ``check_frameset`` and are bound to ``rec_sfm``. ``ti_dir`` must not exist. ``data_factor`` is
    the value already resolved for the frame set's kind. Refused before anything is written: a
    data_factor outside 1, 2, 4, a camera size it does not divide, a model image that is not a
    frame set image. Refused while writing (the caller removes its ``.partial``): an image whose
    copy does not hash to its record digest, a binary model that reads back differently from the
    TXT model, ``stage_downscaled``'s own refusals, and ``images_<f>/`` holding another file set
    than ``images/``.
    """
    ti = Path(ti_dir)
    factor = _require_data_factor(data_factor)
    if ti.exists() or ti.is_symlink():
        raise ContractError(
            f"{ti} already exists; a trainer input is written once, into a new path"
        )
    check_divisible(model, factor)
    names = [e.name for e in rec_fs.images]
    unknown = sorted({im.name for im in model.images.values()} - set(names))
    if unknown:
        raise ContractError(
            f"SfM {rec_sfm.sfm_id} registered images {unknown[:5]} that are not in frame set "
            f"{rec_fs.frameset_id} ({_REF} §5.3 1, 3); nothing was written"
        )

    try:
        link_mode = _write_images(ti / IMAGES_DIR, fs_dir, rec_fs)
        as_read, bins = _write_sparse(ti / SPARSE_DIR, model, rec_sfm)
        downscale = _write_downscaled(ti, names, factor)
    except OSError as e:
        raise ContractError(f"{ti}: cannot write the trainer input ({e})") from e

    facts = TrainerInputFacts(
        path=ti,
        images=len(names),
        link_mode=link_mode,
        data_factor=factor,
        downscale=downscale,
        sparse_txt_model_sha256=rec_sfm.model_sha256,
        sparse_bin_sha256=bins,
        cameras_as_read=[
            {
                "camera_id": c.id,
                "model": c.model,
                "width": c.width,
                "height": c.height,
                "params": [float(v) for v in c.params],
            }
            for c in sorted(as_read.cameras.values(), key=lambda c: c.id)
        ],
        crop_intrinsics_drift=crop_intrinsics_drift(rec_fs, as_read),
        model_as_read=as_read,
    )
    try:
        facts.block()
    except ValidationError as e:
        raise ContractError(f"{ti}: the trainer input does not fit the record ({e})") from e
    return facts


def verify_upstream_png_set(ti_dir: str | Path, factor: int, names: list[str]) -> None:
    """``.jpg`` mode, once the trainer has run: upstream's ``images_<f>_png/`` must hold exactly
    ``images/``'s files with the suffix ``.png`` (§5.3 5, §7), and ``images/`` the record's.

    Upstream resized every file of ``images/`` into that folder itself and pairs the two by sorted
    lists; any other set means some image trained on another image's pixels.
    """
    ti = Path(ti_dir)
    if factor <= 1:
        raise ContractError(f"data_factor {factor}: there is no upstream resize to check")
    images_dir = ti / IMAGES_DIR
    _require_sets_equal(relative_files(images_dir), set(names), images_dir, "the record's images")
    png_dir = ti / f"images_{factor}_png"
    want = {posixpath.splitext(n)[0] + ".png" for n in names}
    got = relative_files(png_dir) if png_dir.is_dir() else set()
    _require_sets_equal(got, want, png_dir, f"{images_dir} with the suffix .png")


__all__ = [
    "FRAMES_TXT",
    "IMAGES_DIR",
    "MODEL_DIR_MARKERS",
    "RECORD_DATA_FACTORS",
    "SPARSE_DIR",
    "SPARSE_SOURCE",
    "TRAINER_CAMERA_MODELS",
    "TrainerInputFacts",
    "build_trainer_input",
    "check_divisible",
    "check_sfm_model",
    "count_model_dirs",
    "crop_intrinsics_drift",
    "model_differences",
    "relative_files",
    "rig_frames",
    "verify_upstream_png_set",
]
