"""README figure 1 (draft): the steps of defending a cross, from the tagged cross runners.

Needs 07 (confirmation_runs.parquet). Run from the repo root:
    PYTHONPATH=. python notebooks/12_figure_three_steps.py
"""
from pathlib import Path

import polars as pl

from src.data.loading import PROCESSED_DIR
from src.visualization.figures import three_steps

runs = pl.read_parquet(PROCESSED_DIR / "crosses" / "confirmation_runs.parquet")
nums = three_steps(runs, Path("figures/fig1_three_steps.png"))
pl.Config.set_tbl_hide_dataframe_shape(True)
pl.Config.set_tbl_hide_column_data_types(True)
pl.Config.set_tbl_rows(20)
print(nums.with_columns(pl.col("rate", "lo", "hi").round(3)))
print("written: figures/fig1_three_steps.png")
