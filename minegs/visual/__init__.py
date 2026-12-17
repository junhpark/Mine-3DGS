"""The visual path (docs/PHASE9_CONTRACT.md): video, 360 video or photos → SfM → 3DGS, NOT METRIC.

Everything here lives in ``SFM_INTERNAL``: an SfM reconstruction's own coordinates, arbitrary in
scale and origin. Its results go under ``visual/<visual_id>/`` only (AD-1), carry
``metric: false`` (AD-2) and are refused by the evaluation, dataset and e2e entry points that
§2.3 lists (§5.1). Nothing in this package writes a dataset, a manifest or a run record.
"""
