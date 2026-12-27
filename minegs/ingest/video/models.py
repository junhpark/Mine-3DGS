"""The frame-set artifact (§Phase 3 C1) — what an SfM reconstruction was actually fed.

Before this existed, `minegs ingest video select` wrote a list of decisions that nothing read
and `minegs ingest video sfm` feature-extracted every image in a directory. The two were not
connected, so a frame the selector rejected went into the reconstruction anyway, and a
reconstruction could not say afterwards which bytes it had seen.

``FrameSetRecord`` closes that. It is the identity of one SfM input set: which video (by
digest, not by name), with which extraction settings, which frames survived selection and why,
for 360 which crop came from which panorama at which yaw and pitch, which masks cover which
images, and the digest of every image in the set. ``check_frameset`` re-reads all of it from
disk, so an edited frame or a swapped crop is a different frame set rather than the same one
with different contents.

Two rules are worth stating outright, because both were holes the Phase 3 audit found:

* **A crop's orientation is the record, not its filename.** ``p0y03/`` is a convenience. The
  yaw, pitch and intrinsics live here, bound to the crop's digest, and the rig configuration is
  derived from *this* rather than from a directory listing. A crop whose bytes change is caught
  even when its path does not.
* **A 360 video's panorama convention has to be declared.** The library default names E57 as
  its source, which is true of a scanner's panorama and false of a camera's. An unmeasured
  convention presented as measured is fabricated evidence, so the video path requires one
  explicitly.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, ClassVar, Literal, NoReturn

from pydantic import BaseModel, ConfigDict, Field, field_validator

from minegs.core.config import MigrationRegistry, VersionedModel
from minegs.core.errors import ContractError
from minegs.core.provenance import ProvenanceRecord, sha256_file
from minegs.ingest.common.geometry import PanoConvention

FRAMESET_FILE = "frameset.json"

#: Suffixes a frame set reads, matched case-insensitively. Defined here rather than beside the
#: builder because the check that the SfM input set is *exactly* the record has to enumerate the
#: directory the same way the builder filled it; two lists would mean a file one of them counts
#: and the other does not.
IMAGE_SUFFIXES = frozenset({".png", ".jpg", ".jpeg"})

#: What kind of input a frame set was made from. ``video360`` is the only kind that carries
#: crops and a panorama convention; ``image_set`` skips extraction entirely.
FrameSetKind = Literal["video", "video360", "image_set"]

#: How the frames got onto disk. ``copy`` is the substitution used where ffmpeg is absent — it
#: is recorded rather than hidden, because a frame set assembled by copying files is not
#: evidence that this project can decode that operator's video.
ExtractionMethod = Literal["ffmpeg", "copy", "none"]

MaskMethod = Literal["nadir_crop", "nadir_equirect", "box"]

#: How the kept frames were chosen. ``threshold``: a blur floor and dHash removal over the
#: extracted frames (every input but a ``--kind video`` file, and every 1.0 record).
#: ``interval_max_blur``: one frame per window, the largest ``blur_score`` of a fixed-rate
#: sample (Phase 10 P10-33, PO Q48 (b) of 2026-12-22; a ``--kind video`` file).
SelectionMethod = Literal["threshold", "interval_max_blur"]

#: The window method's name in ``SelectionRecord.method``.
INTERVAL_METHOD: SelectionMethod = "interval_max_blur"


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ImageEntry(_Strict):
    """One image in the set handed to SfM, by name and by content."""

    name: str
    sha256: str = Field(min_length=1)

    @field_validator("name")
    @classmethod
    def _relative(cls, v: str) -> str:
        p = Path(v)
        if p.is_absolute() or ".." in p.parts:
            raise ValueError(f"image name must be relative to the frame set, got {v!r}")
        return v


class FrameDecision(_Strict):
    """Why one extracted frame is in the set or is not.

    Rejected frames stay in the record. Which frames were dropped, and on which threshold, is
    part of what a reconstruction rests on — a set that kept 40 of 400 is a different kind of
    evidence from one that kept 390, and the numbers are gone if only the survivors are listed.
    """

    name: str
    blur: float
    phash: str = Field(min_length=1)
    keep: bool
    reason: str = ""
    #: The window method only (1.1): the 0-based index of the candidate in the sample, in
    #: decoder order, and its window. ``sample`` is an index, not a pts: the sample reaches
    #: Phase 3 through a pipe that carries no timestamps, and its nominal time is sample / fps.
    #: None for the threshold method.
    sample: int | None = Field(default=None, ge=0)
    window: int | None = Field(default=None, ge=0)


class SelectionRecord(_Strict):
    #: The window method records the switched-off rules as 0.0 and -1 (AD-24), and ``method``
    #: says what they mean.
    blur_threshold: float
    hamming_threshold: int
    max_frames: int | None = None
    method: SelectionMethod = "threshold"
    #: The window method only (1.1); None for the threshold method. ``interval_s`` is the
    #: window length; ``windows`` the number of windows from window 0 to the last candidate's;
    #: ``empty_windows`` the windows with no candidate as inclusive runs ``[first, last]``
    #: (``[]`` when there are none), so the record grows with the candidates and not with the
    #: windows; ``max_gap_s`` the longest nominal time between two consecutive kept frames
    #: (None with fewer than two).
    interval_s: float | None = None
    windows: int | None = Field(default=None, ge=0)
    empty_windows: list[tuple[int, int]] | None = None
    max_gap_s: float | None = None
    considered: int = Field(ge=0)
    kept: int = Field(ge=0)
    decisions: list[FrameDecision] = Field(default_factory=list)


class ExtractionRecord(_Strict):
    method: ExtractionMethod
    argv: list[str] = Field(default_factory=list)
    fps: float | None = None
    scale_width: int | None = None
    start_s: float | None = None
    duration_s: float | None = None
    pattern: str | None = None
    tool_version: str | None = None
    #: False when the frames were produced by something other than the real decoder. The Phase
    #: 3 report reads this; a substituted extraction cannot support a claim about a real survey.
    real_execution: bool = True


class CropRecord(_Strict):
    """One perspective crop of one equirectangular frame, with the geometry that made it."""

    name: str
    parent_frame: str
    view: str
    yaw_deg: float
    pitch_deg: float
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    fx: float = Field(gt=0)
    fy: float = Field(gt=0)
    cx: float
    cy: float
    sha256: str = Field(min_length=1)

    def camera_params(self) -> list[float]:
        """COLMAP ``PINHOLE`` parameters for this crop."""
        return [self.fx, self.fy, self.cx, self.cy]


class MaskRecord(_Strict):
    image: str
    mask_file: str
    method: MaskMethod
    parameters: dict[str, Any] = Field(default_factory=dict)
    sha256: str = Field(min_length=1)


#: FrameSetRecord's migrations. 1.1 (Phase 10 P10-33) adds the window method's fields, each
#: with a default that describes a threshold selection, so a 1.0 record reads unchanged as
#: method ``threshold``. Without this step a 1.0 frame set would fail to load (and ``visual
#: run`` would call its WORKDIR damaged instead of comparing it). 1.2 (P10-38) adds
#: ``camera_metadata``, null in every older record.
FRAMESET_MIGRATIONS = MigrationRegistry("frameset")


@FRAMESET_MIGRATIONS.register("1.0", "1.1")
def _frameset_1_0_to_1_1(data: dict[str, Any]) -> dict[str, Any]:
    """No-op: every 1.0 selection was the threshold method, which the 1.1 defaults describe."""
    return data


@FRAMESET_MIGRATIONS.register("1.1", "1.2")
def _frameset_1_1_to_1_2(data: dict[str, Any]) -> dict[str, Any]:
    """No-op: the 1.2 default (null) says that nobody read the key of a 1.1 record's video."""
    return data


class CameraMetadata(_Strict):
    """What a video file says about the camera that made it. Nothing uses it but the focal
    diagnostic of the SfM record."""

    focal_35mm: float = Field(gt=0, allow_inf_nan=False)
    source: Literal["quicktime_mdta"]
    #: The metadata key the value stood under.
    key: str = Field(min_length=1)


class FrameSetRecord(VersionedModel):
    """``<frameset_dir>/frameset.json`` — the identity of one SfM input set."""

    SCHEMA_VERSION: ClassVar[str] = "1.2"
    MIGRATIONS: ClassVar[MigrationRegistry | None] = FRAMESET_MIGRATIONS

    #: Raised with ``SCHEMA_VERSION``: a record built in code says what it is, and loading it
    #: does not migrate it.
    schema_version: str = Field(default="1.2")

    frameset_id: str = Field(min_length=1)
    kind: FrameSetKind
    #: Name only, never a path: where the operator keeps their raw survey is not this record's
    #: business, and the digest below is what identifies it.
    source_name: str | None = None
    source_sha256: str | None = None
    #: Of a video file, read while the set is built: with no path here nothing can open the video
    #: again. Null for a folder, for a video without a readable value, and in a record from before
    #: 1.2, where nobody looked.
    camera_metadata: CameraMetadata | None = None
    extraction: ExtractionRecord
    selection: SelectionRecord | None = None
    #: Declared, never defaulted, for ``video360``. See the module docstring.
    pano_convention: PanoConvention | None = None
    crop_spec: dict[str, Any] | None = None
    crops: list[CropRecord] = Field(default_factory=list)
    masks: list[MaskRecord] = Field(default_factory=list)
    #: Relative to the frame set directory. Where the SfM backend is pointed.
    images_dir: str = "images"
    masks_dir: str | None = None
    #: Exactly the images SfM is given — the survivors of selection, or their crops.
    images: list[ImageEntry] = Field(min_length=1)
    #: Order-independent digest of the set above. What downstream artifacts name.
    images_sha256: str = Field(min_length=1)
    provenance: ProvenanceRecord

    @field_validator("images_dir", "masks_dir")
    @classmethod
    def _relative_dir(cls, v: str | None) -> str | None:
        if v is None:
            return None
        p = Path(v)
        if p.is_absolute() or ".." in p.parts:
            raise ValueError(f"directory must be relative to the frame set, got {v!r}")
        return v

    def image_root(self, frameset_dir: str | Path) -> Path:
        return Path(frameset_dir) / self.images_dir

    def mask_root(self, frameset_dir: str | Path) -> Path | None:
        return None if self.masks_dir is None else Path(frameset_dir) / self.masks_dir


def images_digest(images: list[ImageEntry]) -> str:
    """Order-independent digest of a set of (name, content) pairs."""
    import hashlib

    h = hashlib.sha256()
    for entry in sorted(images, key=lambda e: e.name):
        h.update(entry.name.encode())
        h.update(entry.sha256.encode())
    return h.hexdigest()


def find_frameset(path: str | Path) -> Path | None:
    """``frameset.json`` for *path*, or None when *path* is not a frame set artifact."""
    p = Path(path)
    if p.is_dir():
        j = p / FRAMESET_FILE
        return j if j.is_file() else None
    if p.is_file() and p.name == FRAMESET_FILE:
        return p
    return None


def load_frameset(path: str | Path) -> tuple[FrameSetRecord, Path]:
    """Load the artifact at *path* (directory or ``frameset.json``) and its directory."""
    found = find_frameset(path)
    if found is None:
        raise ContractError(f"{path}: not a frame set artifact (no {FRAMESET_FILE})")
    return FrameSetRecord.load(found), found.parent


def check_frameset(rec: FrameSetRecord, frameset_dir: str | Path) -> None:
    """Re-read the frame set off disk and refuse it if it is not what the record describes.

    Every consumer of a frame set — the SfM backend, the dataset builder through the SfM
    record — hangs off ``images_sha256``. That digest is only worth something if somebody
    recomputes it from the files, so this does, together with the crop and mask bindings that
    make a 360 set say where its geometry came from.
    """
    root = rec.image_root(frameset_dir)
    if not root.is_dir():
        raise ContractError(f"frame set {rec.frameset_id}: no images directory at {root}")

    for entry in rec.images:
        path = root / entry.name
        if not path.is_file():
            raise ContractError(
                f"frame set {rec.frameset_id}: {entry.name} is in the record and not on disk"
            )
        digest = sha256_file(path)
        if digest != entry.sha256:
            raise ContractError(
                f"frame set {rec.frameset_id}: {entry.name} hashes to {digest[:12]}, but the "
                f"record says {entry.sha256[:12]}. These are not the images that were selected."
            )

    recomputed = images_digest(rec.images)
    if recomputed != rec.images_sha256:
        raise ContractError(
            f"frame set {rec.frameset_id}: the image list digests to {recomputed[:12]}, but the "
            f"record says {rec.images_sha256[:12]}; the list was edited after it was written"
        )

    _check_no_stowaways(rec, root)
    _check_selection_consistency(rec)
    _check_window_choice(rec)
    _check_crops(rec, root)
    _check_masks(rec, frameset_dir)


def _check_no_stowaways(rec: FrameSetRecord, root: Path) -> None:
    """``images/`` must hold the record's images and nothing else.

    The record's digests prove that every image it names is unchanged. They say nothing about a
    file it does not name, and the SfM backend is pointed at this directory rather than at the
    list: it globs. So a frame dropped by selection, or one from another survey entirely,
    reaches the reconstruction by being copied in afterwards, with every recorded digest still
    matching. Enumerating the directory is what closes that, and it is why the check reads the
    world instead of the record.
    """
    on_disk = {
        p.relative_to(root).as_posix()
        for p in root.rglob("*")
        if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES
    }
    surplus = sorted(on_disk - {e.name for e in rec.images})
    if surplus:
        raise ContractError(
            f"frame set {rec.frameset_id}: {len(surplus)} image(s) under {root} are not in the "
            f"record (e.g. {surplus[:5]}). SfM is given this directory, not the list, so a file "
            "put here afterwards would be reconstructed from without appearing anywhere."
        )


def _check_selection_consistency(rec: FrameSetRecord) -> None:
    """The set must be the frames selection kept — no more, no fewer.

    This is the hole the artifact exists to close: a rejected frame reaching the reconstruction
    anyway. For a 360 set the images are crops of the kept panoramas, so the comparison runs
    through ``crops`` rather than over the names directly.
    """
    if rec.selection is None:
        return
    kept = {d.name for d in rec.selection.decisions if d.keep}
    dropped = {d.name for d in rec.selection.decisions if not d.keep}
    if not rec.selection.decisions:
        return
    if rec.crops:
        used_parents = {c.parent_frame for c in rec.crops}
        stowaways = sorted(used_parents & dropped)
        if stowaways:
            raise ContractError(
                f"frame set {rec.frameset_id}: crops were taken from {stowaways[:5]}, which "
                "selection rejected. A frame the selector dropped cannot reach the "
                "reconstruction through its crops."
            )
        missing = sorted(kept - used_parents)
        if missing:
            raise ContractError(
                f"frame set {rec.frameset_id}: selection kept {missing[:5]} but no crop names "
                "them as a parent; the set is not the selection's result"
            )
        return
    names = {e.name for e in rec.images}
    stowaways = sorted(names & dropped)
    if stowaways:
        raise ContractError(
            f"frame set {rec.frameset_id}: {stowaways[:5]} are in the SfM input set and "
            "selection rejected them"
        )
    missing = sorted(kept - names)
    if missing:
        raise ContractError(
            f"frame set {rec.frameset_id}: selection kept {missing[:5]}, which are not in the "
            "SfM input set; the set is not the selection's result"
        )


def _check_window_choice(rec: FrameSetRecord) -> None:
    """A window method record must re-derive from its own rows; a threshold record must carry
    none of the window method's fields.

    This works from the record alone: the rows' blur scores are bound to the kept images by the
    digests checked above, and re-scoring every image would cost a 4K blur score per kept frame
    on every load. What it re-derives is the choice: each candidate's window from its sample
    index, one kept frame per window (the largest ``blur_score``, the earlier sample on a tie),
    ``max_frames``, the window counts, the empty windows and the longest gap.
    """
    sel = rec.selection
    if sel is None:
        return
    fid = rec.frameset_id
    if sel.method != INTERVAL_METHOD:
        stray = [
            name
            for name in ("interval_s", "windows", "empty_windows", "max_gap_s")
            if getattr(sel, name) is not None
        ]
        rows = [d.name for d in sel.decisions if d.sample is not None or d.window is not None]
        if rows:
            stray.append(f"sample/window on {len(rows)} row(s), e.g. {rows[:3]}")
        if stray:
            raise ContractError(
                f"frame set {fid}: its selection is the threshold method and also carries the "
                f"window method's fields ({'; '.join(stray)}). A record of one method with the "
                "other's fields is not a selection that ran."
            )
        return

    from minegs.ingest.video.dedup_blur import (
        MAX_FRAMES_REACHED,
        empty_window_runs,
        max_gap_s,
        samples_per_window,
        window_of,
    )

    def refuse(what: str) -> NoReturn:
        raise ContractError(
            f"frame set {fid}: {what}. The window method's record does not re-derive from its "
            "own rows, so it is not the selection that ran."
        )

    if rec.kind != "video" or rec.source_sha256 is None:
        refuse(
            f"it is a {rec.kind} set {'without' if rec.source_sha256 is None else 'with'} a "
            "source video, and the window method is for a --kind video file only"
        )
    rate = rec.extraction.fps
    if rate is None or isinstance(rate, bool) or not math.isfinite(rate) or rate <= 0:
        refuse(f"its extraction rate is {rate!r}, and the windows are counted in that rate")
    if sel.interval_s is None or not math.isfinite(sel.interval_s) or sel.interval_s <= 0:
        refuse(f"its window length interval_s is {sel.interval_s!r}")
    if (sel.blur_threshold, sel.hamming_threshold) != (0.0, -1):
        refuse(
            f"it records blur_threshold {sel.blur_threshold!r} and hamming_threshold "
            f"{sel.hamming_threshold!r}; the window method has no blur floor and no duplicate "
            "removal, recorded as 0.0 and -1"
        )
    if sel.windows is None or sel.empty_windows is None:
        refuse("it does not record windows and empty_windows")
    rows = sel.decisions
    if not rows:
        refuse("it records no candidate")
    kept_rows = sum(1 for d in rows if d.keep)
    if (sel.considered, sel.kept) != (len(rows), kept_rows):
        refuse(
            f"it says {sel.kept} kept of {sel.considered} candidates, and its rows are "
            f"{kept_rows} kept of {len(rows)}"
        )
    per_window = samples_per_window(rate, sel.interval_s)
    for i, d in enumerate(rows):
        if d.sample != i:
            refuse(f"row {i} ({d.name}) carries sample {d.sample!r}, where the rows are 0, 1, ...")
        expected = window_of(i, per_window)
        if d.window != expected:
            refuse(
                f"row {i} ({d.name}) is in window {d.window!r}, where sample {i} of a "
                f"{rate:g} per second sample lies in window {expected} of {sel.interval_s:g} s"
            )

    # The rows' samples are 0, 1, ... (checked above), so a row's index is its sample and the
    # rows of one window are consecutive.
    kept_samples: list[int] = []
    start = 0
    while start < len(rows):
        window = rows[start].window
        end = start
        while end < len(rows) and rows[end].window == window:
            end += 1
        c = start
        for j in range(start + 1, end):
            if rows[j].blur > rows[c].blur:
                c = j
        choice = rows[c]
        keeps = [d for d in rows[start:end] if d.keep]
        if sel.max_frames is not None and len(kept_samples) >= sel.max_frames:
            if keeps:
                refuse(
                    f"window {window} keeps {[d.name for d in keeps]} past max_frames "
                    f"{sel.max_frames}"
                )
            if choice.reason != MAX_FRAMES_REACHED:
                refuse(
                    f"window {window}'s choice {choice.name} is past max_frames "
                    f"{sel.max_frames} and is not recorded as {MAX_FRAMES_REACHED!r}"
                )
        else:
            if len(keeps) != 1 or keeps[0] is not choice:
                refuse(
                    f"window {window} keeps {[d.name for d in keeps]}, where its largest "
                    f"blur_score (the earlier sample on a tie) is {choice.name}"
                )
            kept_samples.append(c)
        start = end

    last = window_of(len(rows) - 1, per_window)
    if sel.windows != last + 1:
        refuse(f"it records {sel.windows} windows, and its last candidate is in window {last}")
    runs = empty_window_runs(window_of(i, per_window) for i in range(len(rows)))
    if [tuple(r) for r in sel.empty_windows] != runs:
        refuse(f"it records empty_windows {sel.empty_windows!r}, and its rows leave {runs!r}")
    gap = max_gap_s(kept_samples, rate)
    if sel.max_gap_s != gap:
        refuse(f"it records max_gap_s {sel.max_gap_s!r}, and its kept rows give {gap!r}")


def _check_crops(rec: FrameSetRecord, image_root: Path) -> None:
    if not rec.crops:
        if rec.kind == "video360":
            raise ContractError(
                f"frame set {rec.frameset_id} is a 360 set with no crop records; the rig and "
                "every camera in it are derived from those records, so there is nothing to "
                "derive them from"
            )
        return
    if rec.pano_convention is None:
        raise ContractError(
            f"frame set {rec.frameset_id}: crops were cut without a declared panorama "
            "convention. An unmeasured azimuth sign or elevation flip becomes a fixed "
            "geometric constraint on the reconstruction, so it has to be stated, not defaulted."
        )
    by_name = {e.name: e for e in rec.images}
    for crop in rec.crops:
        entry = by_name.get(crop.name)
        if entry is None:
            raise ContractError(
                f"frame set {rec.frameset_id}: crop {crop.name} is recorded but is not in the "
                "SfM input set"
            )
        if entry.sha256 != crop.sha256:
            raise ContractError(
                f"frame set {rec.frameset_id}: crop {crop.name} is recorded at yaw "
                f"{crop.yaw_deg:g}°/pitch {crop.pitch_deg:g}° with digest "
                f"{crop.sha256[:12]}, but the image in the set hashes to {entry.sha256[:12]}. "
                "The orientation of a crop is this record, not its path, so a crop whose bytes "
                "changed is a different view however it is named."
            )
        path = image_root / crop.name
        if path.is_file() and sha256_file(path) != crop.sha256:  # pragma: no cover - see above
            raise ContractError(f"frame set {rec.frameset_id}: crop {crop.name} moved on disk")


def _check_masks(rec: FrameSetRecord, frameset_dir: str | Path) -> None:
    """Masks must name images that exist, because COLMAP ignores the ones that do not.

    A mask whose filename does not line up with its image is not an error there: the feature
    extractor simply does not apply it, and the tripod it was meant to hide is matched like any
    other texture. The reconstruction succeeds and is quietly worse, which is exactly the class
    of failure this project refuses to leave silent.
    """
    if not rec.masks:
        return
    root = rec.mask_root(frameset_dir)
    if root is None:
        raise ContractError(
            f"frame set {rec.frameset_id}: masks are recorded but masks_dir is unset"
        )
    names = {e.name for e in rec.images}
    for mask in rec.masks:
        if mask.image not in names:
            raise ContractError(
                f"frame set {rec.frameset_id}: mask {mask.mask_file} is for {mask.image}, which "
                "is not in the SfM input set. COLMAP would ignore it without a word."
            )
        path = root / mask.mask_file
        if not path.is_file():
            raise ContractError(
                f"frame set {rec.frameset_id}: mask {mask.mask_file} is recorded and not on disk"
            )
        digest = sha256_file(path)
        if digest != mask.sha256:
            raise ContractError(
                f"frame set {rec.frameset_id}: mask {mask.mask_file} hashes to {digest[:12]}, "
                f"the record says {mask.sha256[:12]}"
            )


def expected_mask_name(image_name: str) -> str:
    """COLMAP looks for ``<mask_path>/<image_name>.png``, keeping the image's own extension."""
    return f"{image_name}.png"


__all__ = [
    "FRAMESET_FILE",
    "FRAMESET_MIGRATIONS",
    "IMAGE_SUFFIXES",
    "INTERVAL_METHOD",
    "CameraMetadata",
    "CropRecord",
    "ExtractionRecord",
    "FrameDecision",
    "FrameSetKind",
    "FrameSetRecord",
    "ImageEntry",
    "MaskRecord",
    "SelectionMethod",
    "SelectionRecord",
    "check_frameset",
    "expected_mask_name",
    "find_frameset",
    "images_digest",
    "load_frameset",
]
