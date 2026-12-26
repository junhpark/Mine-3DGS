"""Phase 10 tags package: tag36h11 detection, tag sheets and tag triangulation (docs/PHASE10_CONTRACT.md).

cv2 is never imported at module level here: the CI jobs without the ``tags`` extra collect every
test module, and ``minegs --help`` must work without it. ``minegs.tags.cv2gate.require_cv2``
imports it, checks the pinned range and maps a missing or other version to exit 4.
"""
