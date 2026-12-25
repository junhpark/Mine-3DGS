"""The one door to OpenCV (docs/PHASE10_CONTRACT.md TH6, §7.1, §7.2, P10-T9).

Phase 10 detects and prints tags only with ``opencv-python-headless`` 4.11.x, the ``tags`` extra
(``>=4.11,<4.12``). :func:`require_cv2` imports cv2 inside the call, never at module level, and
turns a missing module, one that fails to import, a version outside [4.11, 4.12) or a build
without ``cv2.aruco`` into ``MissingDependencyError`` (exit 4 through ``run_guarded``) whose
message ends with ``pip install 'minegs[tags]'``.
"""

from __future__ import annotations

import re
import sys
from types import ModuleType

from minegs.core.errors import MissingDependencyError

#: The pinned distribution and the [low, high) range of ``cv2.__version__`` (major, minor).
CV2_DISTRIBUTION = "opencv-python-headless"
CV2_RANGE: tuple[tuple[int, int], tuple[int, int]] = ((4, 11), (4, 12))
CV2_REQUIREMENT = "opencv-python-headless>=4.11,<4.12"
EXTRA = "tags"
PURPOSE = "tag detection and tag sheets"

_VERSION = re.compile(r"(\d+)\.(\d+)(?:\.\d+)?")


def _major_minor(version: object) -> tuple[int, int] | None:
    if not isinstance(version, str):
        return None
    m = _VERSION.match(version)
    return (int(m.group(1)), int(m.group(2))) if m else None


def require_cv2() -> ModuleType:
    """The cv2 module, when it is OpenCV 4.11.x with ``aruco``; ``MissingDependencyError`` else."""
    try:
        import cv2
    except Exception as e:  # ImportError, or a broken build failing while it loads
        raise MissingDependencyError(
            CV2_DISTRIBUTION,
            EXTRA,
            purpose=f"{PURPOSE} (cv2 could not be imported: {type(e).__name__})",
        ) from None
    version = getattr(cv2, "__version__", None)
    mm = _major_minor(version)
    low, high = CV2_RANGE
    if mm is None or not (low <= mm < high):
        raise MissingDependencyError(
            CV2_REQUIREMENT, EXTRA, purpose=f"{PURPOSE} (found cv2 {version!r})"
        )
    if not hasattr(cv2, "aruco"):
        raise MissingDependencyError(
            CV2_REQUIREMENT, EXTRA, purpose=f"{PURPOSE} (this cv2 {version} has no aruco module)"
        )
    return cv2


def cv2_loaded() -> bool:
    """Whether cv2 has been imported in this process (tests: nothing imports it at start-up)."""
    return "cv2" in sys.modules and sys.modules["cv2"] is not None


__all__ = [
    "CV2_DISTRIBUTION",
    "CV2_RANGE",
    "CV2_REQUIREMENT",
    "EXTRA",
    "cv2_loaded",
    "require_cv2",
]
