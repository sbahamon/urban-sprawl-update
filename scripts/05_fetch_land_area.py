"""
Entry point script for fetching county-level land area data.

Downloads Census Bureau Gazetteer and Urban/Rural relationship files,
parses and merges them, converts to acres, filters to the 14 analysis
states, and saves to data/raw/land_area.csv.

Usage:
    uv run python scripts/05_fetch_land_area.py
"""

import sys
from pathlib import Path

# Allow importing sibling modules and config from project root
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fetch_land_area import fetch_land_area
import config


if __name__ == "__main__":
    print("=" * 60)
    print("Fetching land area data for Urban Sprawl Replication")
    print("=" * 60)

    df = fetch_land_area()

    # Ensure output directory exists
    config.RAW_DIR.mkdir(parents=True, exist_ok=True)

    output_path = config.RAW_DIR / "land_area.csv"
    df.to_csv(output_path, index=False)

    print()
    print(f"Saved {len(df)} rows to {output_path}")
    print(f"States: {df['state_fips'].nunique()}")
    print(f"Counties: {len(df)}")
    print()
    print("Sample data:")
    print(df.head(10).to_string(index=False))
    print()
    print("Summary statistics:")
    print(df[["total_land_acres", "urban_land_acres"]].describe().to_string())
