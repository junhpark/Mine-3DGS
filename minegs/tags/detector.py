"""The tag36h11 detector behind one adapter (docs/PHASE10_CONTRACT.md TH5, TH6, §2.4, §6.2, AD-6,
AD-16, P10-T1, P10-T5, P10-T8, P10-T10).

* :class:`ArucoBackend` is OpenCV ``cv2.aruco`` 4.11 (``ArucoDetector``; 4.11 has no legacy
  ``detectMarkers`` function), configured with the TH6 constants set explicitly:
  ``maxCorrectionBits = 5`` on the tag36h11 dictionary (4.11's default is 0),
  ``errorCorrectionRate = 0.6``, ``CORNER_REFINE_SUBPIX``, ``detectInvertedMarker = False``, and
  ``minMarkerPerimeterRate = 80 / max(W, H)`` per image size (TH5: a square tag of 20 px). The
  values written to the record are read back from the OpenCV objects, so a constant that did not
  take is a record that does not validate, never a silent default.
* The other cv2.aruco AprilTag dictionaries (16h5, 25h9, 36h10) are run on the same image: what
  they read is another family's print, recorded as ``other_family`` and never accepted (P10-T1).
* :func:`adapt` is the one adapter for OpenCV's return shapes (P10-T8): ``ids`` as ``(N, 1)``,
  ``(N,)``, ``None`` or an empty ``(0,)`` array, ``corners`` as a sequence of ``(1, 4, 2)`` (or
  ``(4, 2)``) arrays. Corners stay in OpenCV's integer-centre convention here; the +0.5 px of AD-6
  is applied once, when the detection record is made (``minegs.tags.detect``).

A backend (``detect_tags(..., backend=...)``, Python API only, D7) has ``version``,
``config()`` and ``detect(gray, dictionary, perimeter_rate)``. A test stand-in records its own
``version`` (``"stub:<name>"``), so a stand-in run can never pass for an OpenCV run.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Protocol

import numpy as np

from minegs.core.errors import ContractError
from minegs.site.ids import DICTIONARY_SIZE, TAG_FAMILY

DICTIONARY = "DICT_APRILTAG_36h11"
#: TH6 constants (docs/PHASE10_CONTRACT.md §5.1); no option changes them.
MAX_CORRECTION_BITS = 5
ERROR_CORRECTION_RATE = 0.6
CORNER_REFINEMENT = "CORNER_REFINE_SUBPIX"
#: TH5: the shortest side of an accepted quadrilateral, and the perimeter (px) of a square of it.
MIN_SIDE_PX = 20
MIN_PERIMETER_PX = 80
#: The other AprilTag dictionaries of cv2.aruco, run to record other families' prints (P10-T1).
OTHER_FAMILIES: tuple[tuple[str, str], ...] = (
    ("tag16h5", "DICT_APRILTAG_16h5"),
    ("tag25h9", "DICT_APRILTAG_25h9"),
    ("tag36h10", "DICT_APRILTAG_36h10"),
)


def perimeter_rate(width: int, height: int) -> float:
    """TH5: ``minMarkerPerimeterRate = 80 / max(W, H)`` (OpenCV scales it by ``max(W, H)``)."""
    return MIN_PERIMETER_PX / max(width, height)


@dataclass(frozen=True)
class Quad:
    """One quadrilateral as the detector returned it: dictionary id and c0..c3 in OpenCV's
    integer-centre convention (pattern order: c0 the pattern's top-left, then clockwise)."""

    marker_id: int
    corners: tuple[tuple[float, float], ...]

    def side_px_min(self) -> float:
        c = np.asarray(self.corners, dtype=float)
        return float(np.min(np.linalg.norm(c - np.roll(c, -1, axis=0), axis=1)))


class Backend(Protocol):  # pragma: no cover - typing only
    version: str

    def config(self) -> dict[str, Any]: ...

    def detect(
        self, gray: np.ndarray, dictionary: str, perimeter_rate: float
    ) -> tuple[Any, Any]: ...


def adapt(corners: Any, ids: Any, what: str = "detector") -> list[Quad]:
    """OpenCV's ``(corners, ids)`` in any of its return shapes as a list of :class:`Quad` (P10-T8)."""
    if ids is None:
        id_list: list[int] = []
    else:
        a = np.asarray(ids)
        if a.size == 0:
            id_list = []
        else:
            if a.ndim not in (1, 2) or (a.ndim == 2 and a.shape[1] != 1):
                raise ContractError(
                    f"{what} returned ids of shape {a.shape}; expected (N,) or (N, 1)"
                )
            flat = a.reshape(-1)
            if not np.issubdtype(flat.dtype, np.integer):
                raise ContractError(f"{what} returned ids of dtype {flat.dtype}, not integers")
            id_list = [int(v) for v in flat]
    if corners is None:
        quads: list[Any] = []
    elif isinstance(corners, np.ndarray):
        quads = [] if corners.size == 0 else list(corners.reshape(-1, 4, 2))
    else:
        quads = list(corners)
    if len(quads) != len(id_list):
        raise ContractError(
            f"{what} returned {len(quads)} corner sets for {len(id_list)} ids; refused"
        )
    out: list[Quad] = []
    for marker_id, c in zip(id_list, quads, strict=True):
        arr = np.asarray(c, dtype=np.float64)
        if arr.size != 8:
            raise ContractError(f"{what} returned corners of shape {arr.shape}; expected 4 × 2")
        arr = arr.reshape(4, 2)
        if not np.all(np.isfinite(arr)):
            raise ContractError(f"{what} returned a corner that is not a finite number")
        if marker_id < 0:
            raise ContractError(f"{what} returned the id {marker_id}, which no dictionary has")
        out.append(Quad(marker_id, tuple((float(x), float(y)) for x, y in arr)))
    return out


class ArucoBackend:
    """``cv2.aruco`` with the TH6 constants. Build it with the module ``require_cv2()`` returned."""

    def __init__(self, cv2: Any) -> None:
        self._cv2 = cv2
        self._ar = cv2.aruco
        self.version = str(cv2.__version__)
        self._dicts: dict[str, Any] = {}
        self._detectors: dict[tuple[str, float], Any] = {}
        main = self._dictionary(DICTIONARY)
        main.maxCorrectionBits = MAX_CORRECTION_BITS

    def _dictionary(self, name: str) -> Any:
        if name not in self._dicts:
            self._dicts[name] = self._ar.getPredefinedDictionary(getattr(self._ar, name))
        return self._dicts[name]

    def _parameters(self, rate: float | None) -> Any:
        p = self._ar.DetectorParameters()
        p.errorCorrectionRate = ERROR_CORRECTION_RATE
        p.cornerRefinementMethod = getattr(self._ar, CORNER_REFINEMENT)
        p.detectInvertedMarker = False
        if rate is not None:
            p.minMarkerPerimeterRate = rate
        return p

    def config(self) -> dict[str, Any]:
        """The detector block of the record, read back from the OpenCV objects."""
        import numpy

        d = self._dictionary(DICTIONARY)
        p = self._parameters(None)
        refine = {
            int(getattr(self._ar, n)): n for n in dir(self._ar) if n.startswith("CORNER_REFINE_")
        }
        dump: dict[str, Any] = {}
        for name in sorted(dir(p)):
            if name.startswith("_"):
                continue
            value = getattr(p, name)
            if isinstance(value, (bool, int, float, str)):
                dump[name] = value
        # Per image size (detector.perimeter_rate_by_size), not one value.
        dump["minMarkerPerimeterRate"] = "perimeter_rate_by_size"
        return {
            "cv2_version": self.version,
            "numpy_version": numpy.__version__,
            "family": TAG_FAMILY,
            "dictionary": DICTIONARY,
            "dictionary_size": int(np.asarray(d.bytesList).shape[0]),
            "max_correction_bits": int(d.maxCorrectionBits),
            "error_correction_rate": float(p.errorCorrectionRate),
            "corner_refinement": refine.get(int(p.cornerRefinementMethod), "unknown"),
            "min_side_px": MIN_SIDE_PX,
            "detect_inverted": bool(p.detectInvertedMarker),
            "params_dump": {
                "DetectorParameters": dump,
                "Dictionary": {
                    "name": DICTIONARY,
                    "markerSize": int(d.markerSize),
                    "maxCorrectionBits": int(d.maxCorrectionBits),
                },
            },
        }

    def detect(self, gray: np.ndarray, dictionary: str, perimeter_rate: float) -> tuple[Any, Any]:
        key = (dictionary, perimeter_rate)
        det = self._detectors.get(key)
        if det is None:
            det = self._ar.ArucoDetector(
                self._dictionary(dictionary), self._parameters(perimeter_rate)
            )
            self._detectors[key] = det
        corners, ids, _rejected = det.detectMarkers(gray)
        return corners, ids


def in_dictionary(marker_id: int) -> bool:
    return 0 <= marker_id < DICTIONARY_SIZE


def detect_image(
    backend: Backend, gray: np.ndarray
) -> tuple[list[Quad], list[tuple[str, Quad]], list[Quad]]:
    """One image: tag36h11 quads, other families' quads, and tag36h11 quads of the left-right
    flipped image mapped back to this image's columns (AD-16; ``x → W − 1 − x`` in OpenCV's
    integer-centre convention)."""
    h, w = gray.shape
    rate = perimeter_rate(w, h)
    normal = adapt(*backend.detect(gray, DICTIONARY, rate))
    others: list[tuple[str, Quad]] = []
    for family, name in OTHER_FAMILIES:
        others.extend((family, q) for q in adapt(*backend.detect(gray, name, rate)))
    flipped = np.ascontiguousarray(gray[:, ::-1])
    mirrored = [
        Quad(q.marker_id, tuple((float(w - 1) - x, y) for x, y in q.corners))
        for q in adapt(*backend.detect(flipped, DICTIONARY, rate))
    ]
    return normal, others, mirrored


def sorted_quads(quads: Sequence[Quad]) -> list[Quad]:
    return sorted(quads, key=lambda q: (q.marker_id, q.corners))


__all__ = [
    "CORNER_REFINEMENT",
    "DICTIONARY",
    "ERROR_CORRECTION_RATE",
    "MAX_CORRECTION_BITS",
    "MIN_PERIMETER_PX",
    "MIN_SIDE_PX",
    "OTHER_FAMILIES",
    "ArucoBackend",
    "Backend",
    "Quad",
    "adapt",
    "detect_image",
    "in_dictionary",
    "perimeter_rate",
    "sorted_quads",
]
