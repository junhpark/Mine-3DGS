"""A PLY without a frame comment that holds trained 3D Gaussians is not read in any frame.

``read_ply`` (``core/pointcloud.py``) gives frame ``UNKNOWN`` to a PLY whose header has no
``comment … frame=`` line, and the raw-PLY diagnostic paths have always assumed such a file is
a scanner cloud: ``eval geometry --diagnostic`` and ``eval sections`` read it as ``LOCAL_METRIC``
(``eval/geometry/evaluate.py`` ``to_tls``), ``dataset centerline-extract`` as ``TLS_GLOBAL``.
A Gaussian model that has lost its label (upstream gsplat writes none, a Phase 8 ``.ply``
export carries none, a visual model whose comment line was removed outside minegs) would then
have its coordinates read as metres. Phase 9 §5.1 2a (#14 (ii'), docs/PHASE9_CONTRACT.md) refuses it instead;
§5.1 2b applies the same judgement to the reference clouds of ``eval geometry --tls-ply`` and
``eval register --reference-ply``.

The judgement is made on the vertex property names ``read_ply`` keeps in ``PointCloud.extra``:
any one of ``f_dc_0``, ``opacity``, ``scale_0``, ``rot_0`` is enough (§13.4 F3, "하나라도").
``PointCloud.is_gaussian_cloud`` (``opacity`` and ``scale_0`` together) is a different, older
predicate and is deliberately not used here. A PLY without any of the four (an ``x y z`` cloud,
with or without colours and normals) keeps its old reading.

This module is neutral (``core``) so that ``eval/register`` can use it without importing
``eval/geometry`` (plan D33).
"""

from __future__ import annotations

from minegs.core.errors import ContractError
from minegs.core.pointcloud import PointCloud

__all__ = ["GAUSSIAN_PROPERTIES", "gaussian_properties", "refuse_commentless_gaussians"]

#: The four vertex properties that mark a trained 3D Gaussian (#14 (ii'), §5.1 2a). Order is
#: the order the refusal names them in.
GAUSSIAN_PROPERTIES = ("f_dc_0", "opacity", "scale_0", "rot_0")

#: The frame ``read_ply`` gives a PLY whose header names none.
_NO_FRAME_COMMENT = "UNKNOWN"


def gaussian_properties(pc: PointCloud) -> list[str]:
    """The names in ``GAUSSIAN_PROPERTIES`` that *pc* carries, in that order."""
    return [name for name in GAUSSIAN_PROPERTIES if name in pc.extra]


def refuse_commentless_gaussians(
    pc: PointCloud, where: str, *, reference: bool = False, diagnostic_clause: bool = False
) -> None:
    """Raise ``ContractError`` when *pc* has no frame comment and carries a Gaussian property.

    Does nothing for a cloud whose PLY named a frame, or for one without any of the four
    properties. *where* names the file (an empty string leaves the name out, for a caller that
    does not know it). ``reference=True`` gives the §5.1 2b wording for a comparison
    reference; ``diagnostic_clause`` then adds that ``--diagnostic`` does not change it.
    """
    if pc.frame != _NO_FRAME_COMMENT:
        return
    found = gaussian_properties(pc)
    if not found:
        return
    names = ", ".join(found)
    if reference:
        clause = ", with or without --diagnostic" if diagnostic_clause else ""
        raise ContractError(
            f"{where}: the reference cloud PLY has no frame comment and carries 3D Gaussian "
            f"properties ({names}): a trained Gaussian model cannot be the reference{clause} "
            "(docs/PHASE9_CONTRACT.md §5.1 2b)."
        )
    prefix = f"{where}: " if where else ""
    raise ContractError(
        f"{prefix}PLY has no frame comment and carries 3D Gaussian properties ({names}): it is "
        "a trained Gaussian model, not a scanner point cloud, so its coordinates are not read "
        "in any frame (docs/PHASE9_CONTRACT.md §5.1 2a)."
    )
