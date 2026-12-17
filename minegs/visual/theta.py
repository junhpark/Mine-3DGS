"""The Ricoh THETA preset of the visual path (docs/PHASE9_CONTRACT.md §5.5, AD-8, #5).

The preset fills a ``PanoConvention`` and its source string; both stay in
``FrameSetRecord.pano_convention`` unchanged (no schema change). Its values are inferred, not
confirmed by a maker's sentence or by a real THETA file (§5.5 "근거"), so everything that shows
it says "unverified" until the PO's first run with a real file amends §5.5 (§9 사람 gate).

Only the constants live here for now; the projection evidence read from the SOURCE file (§5.5
"입력 검사") is added by a later work package.
"""

from __future__ import annotations

from minegs.ingest.common.geometry import PanoConvention

#: The fixed source string of the preset (§5.5): it names "theta preset" and "unverified".
THETA_PRESET_SOURCE = "theta preset v1 (unverified; docs/PHASE9_CONTRACT.md §5.5)"
#: The preset's convention, all five fields (§5.5 "값"). A frame set carries the preset only when
#: its ``pano_convention`` equals this in every field.
THETA_PRESET = PanoConvention(
    az_sign=-1,
    el_flip=False,
    az_offset_deg=180.0,
    source=THETA_PRESET_SOURCE,
    vendor="RICOH THETA",
)
#: ``VisualRunRecord.source.camera_preset`` / ``preset_status`` for a THETA run (§4.2).
THETA_CAMERA_PRESET = "theta"
PRESET_UNVERIFIED = "unverified"

__all__ = ["PRESET_UNVERIFIED", "THETA_CAMERA_PRESET", "THETA_PRESET", "THETA_PRESET_SOURCE"]
