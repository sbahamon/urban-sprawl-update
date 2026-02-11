"""
Entry point script for fetching ACS demographics data.

This simply delegates to the fetch_demographics module so that functions
are importable for testing while this file follows the naming convention
(01_fetch_demographics.py) expected by the pipeline.

Usage:
    uv run python scripts/01_fetch_demographics.py
"""

import sys
from pathlib import Path

# Allow importing sibling modules and config from project root
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fetch_demographics import fetch_demographics
import config


if __name__ == "__main__":
    print("=" * 60)
    print("Fetching ACS demographics for Urban Sprawl Replication")
    print("=" * 60)

    df = fetch_demographics()

    # Ensure output directory exists
    config.RAW_DIR.mkdir(parents=True, exist_ok=True)

    output_path = config.RAW_DIR / "acs_demographics.csv"
    df.to_csv(output_path, index=False)

    print()
    print(f"Saved {len(df)} rows to {output_path}")
    print(f"States: {df['state_fips'].nunique()}")
    print(f"Years:  {sorted(df['year'].unique())}")
    print(f"Sample:")
    print(df.head(10).to_string(index=False))
