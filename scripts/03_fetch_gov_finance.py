"""
Entry point script for fetching Census of Governments finance data.

This simply delegates to the fetch_gov_finance module so that functions
are importable for testing while this file follows the naming convention
(03_fetch_gov_finance.py) expected by the pipeline.

Usage:
    uv run python scripts/03_fetch_gov_finance.py
"""

import sys
from pathlib import Path

# Allow importing sibling modules and config from project root
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fetch_gov_finance import fetch_gov_finance
import config


if __name__ == "__main__":
    print("=" * 60)
    print("Fetching Census of Governments Finance Data")
    print("=" * 60)

    df = fetch_gov_finance()

    # Ensure output directory exists
    config.RAW_DIR.mkdir(parents=True, exist_ok=True)

    output_path = config.RAW_DIR / "gov_finance.csv"
    df.to_csv(output_path, index=False)

    print()
    print(f"Saved {len(df)} rows to {output_path}")
    print(f"States: {df['state_fips'].nunique()}")
    print(f"Years:  {sorted(df['year'].unique())}")
    print()

    # Print summary statistics
    print("Summary by year:")
    for year in sorted(df["year"].unique()):
        year_df = df[df["year"] == year]
        print(f"  {year}: {len(year_df)} counties, "
              f"{year_df['state_fips'].nunique()} states")

    print()
    print("Sample (first 10 rows):")
    cols_to_show = ["state_fips", "county_fips", "year",
                    "total_direct", "roadways", "police_protection",
                    "education", "local_tax_revenue", "intergov_revenue"]
    cols_avail = [c for c in cols_to_show if c in df.columns]
    print(df[cols_avail].head(10).to_string(index=False))
