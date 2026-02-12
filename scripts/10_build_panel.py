#!/usr/bin/env python
"""
Entry point: build the analysis-ready panel dataset.

Reads all 6 raw CSV files from data/raw/, merges them into a single
panel, constructs derived variables, applies filters, and saves the
result to data/final/analysis_panel.csv and analysis_panel.parquet.

Usage:
    uv run python scripts/10_build_panel.py
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

# Add project root to path so we can import config
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
from scripts.build_panel import build_panel

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    """Build and save the analysis panel."""

    raw_dir = config.RAW_DIR
    final_dir = config.FINAL_DIR

    logger.info("Building panel from raw data in %s", raw_dir)

    # Build the panel
    panel = build_panel(raw_dir=raw_dir)

    # Create output directory if needed
    final_dir.mkdir(parents=True, exist_ok=True)

    # Save as CSV
    csv_path = final_dir / "analysis_panel.csv"
    panel.to_csv(csv_path, index=False)
    logger.info("Saved CSV: %s (%d rows, %d columns)", csv_path, len(panel), len(panel.columns))

    # Save as Parquet
    parquet_path = final_dir / "analysis_panel.parquet"
    panel.to_parquet(parquet_path, index=False)
    logger.info("Saved Parquet: %s", parquet_path)

    # Print summary statistics
    print("\n" + "=" * 70)
    print("PANEL SUMMARY")
    print("=" * 70)
    print(f"Rows:    {len(panel)}")
    print(f"Columns: {len(panel.columns)}")
    print(f"Years:   {sorted(panel['year'].unique())}")
    print(f"States:  {sorted(panel['state_fips'].unique())}")
    print(f"Counties per year:")
    for yr in sorted(panel["year"].unique()):
        n = panel[panel["year"] == yr].shape[0]
        print(f"  {yr}: {n} counties")

    print("\n--- Key Variable Statistics ---")
    key_vars = [
        "population", "employment", "density",
        "property_value_per_acre",
        "per_capita_municipal_govts", "per_capita_special_districts",
        "poverty_rate", "pct_under_18", "pct_65_plus",
        "per_capita_total_direct", "per_capita_roadways",
        "per_capita_police_protection", "per_capita_education",
        "per_capita_local_tax_revenue", "per_capita_intergov_revenue",
    ]
    stats = panel[key_vars].describe().T[["mean", "50%", "min", "max"]]
    stats.columns = ["mean", "median", "min", "max"]
    print(stats.to_string())

    print("\nAll columns:")
    for col in sorted(panel.columns):
        print(f"  {col}")

    print("\n" + "=" * 70)
    print("Panel build complete.")
    print("=" * 70)


if __name__ == "__main__":
    main()
