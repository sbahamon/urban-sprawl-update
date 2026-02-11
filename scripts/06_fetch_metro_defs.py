"""
Entry point script for fetching CBSA metropolitan area definitions.

Downloads the OMB/Census Bureau CBSA delineation file, parses it,
filters to Metropolitan Statistical Areas and the 14 analysis states,
creates the central city indicator, and saves to data/raw/cbsa_defs.csv.

Usage:
    uv run python scripts/06_fetch_metro_defs.py
"""

import sys
from pathlib import Path

# Allow importing sibling modules and config from project root
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fetch_metro_defs import fetch_metro_defs
import config


if __name__ == "__main__":
    print("=" * 60)
    print("Fetching CBSA metro definitions for Urban Sprawl Replication")
    print("=" * 60)

    df = fetch_metro_defs()

    # Ensure output directory exists
    config.RAW_DIR.mkdir(parents=True, exist_ok=True)

    output_path = config.RAW_DIR / "cbsa_defs.csv"
    df.to_csv(output_path, index=False)

    print()
    print(f"Saved {len(df)} rows to {output_path}")
    print(f"States: {df['state_fips'].nunique()}")
    print(f"Counties: {len(df)}")
    print()

    # Summary stats
    metro_count = (df["is_metro"] == 1).sum()
    central_count = (df["central_city"] == 1).sum()
    outlying_count = (df["central_city"] == 0).sum()

    print(f"Metro counties: {metro_count}")
    print(f"Central city counties (central_city=1): {central_count}")
    print(f"Outlying counties (central_city=0): {outlying_count}")
    print()
    print("Sample data:")
    print(df.head(15).to_string(index=False))
    print()
    print("Central city counts by state:")
    state_summary = (
        df.groupby("state_fips")
        .agg(
            total_counties=("county_fips", "count"),
            central_counties=("central_city", "sum"),
        )
        .reset_index()
    )
    print(state_summary.to_string(index=False))
