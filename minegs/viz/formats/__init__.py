"""Distribution formats for a run's 3DGS model (docs/PHASE8_CONTRACT.md §5.4).

Each module holds one writer and its own reader. Nothing here is read back by minegs evaluation;
``viz/export.py`` binds the source run and records what was written in ``export.json``.
"""
