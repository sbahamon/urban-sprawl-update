"""
02_fetch_employment.py - Entry point for fetching county-level employment data.

Queries the Census County Business Patterns (CBP) API for total employment
by county in the 14 fast-growing states, for years 2012, 2017, and 2022.

Usage:
    uv run python scripts/02_fetch_employment.py

Output:
    data/raw/cbp_employment.csv
"""

import sys
from pathlib import Path

# Allow importing from project root and scripts/
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import config
from fetch_employment import fetch_employment


if __name__ == "__main__":
    print("=" * 60)
    print("Fetching CBP employment for Urban Sprawl Replication")
    print("=" * 60)

    df = fetch_employment()

    # Ensure output directory exists
    config.RAW_DIR.mkdir(parents=True, exist_ok=True)

    output_path = config.RAW_DIR / "cbp_employment.csv"
    df.to_csv(output_path, index=False)

    print()
    print(f"Saved {len(df)} rows to {output_path}")
    print(f"States: {df['state_fips'].nunique()}")
    print(f"Years:  {sorted(df['year'].unique())}")
    suppressed = df["employment"].isna().sum()
    print(f"Suppressed employment values: {suppressed}")
    print(f"Sample:")
    print(df.head(10).to_string(index=False))
