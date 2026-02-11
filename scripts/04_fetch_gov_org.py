"""
Entry point script for fetching Census of Governments Organization data.

This simply delegates to the fetch_gov_org module so that functions
are importable for testing while this file follows the naming convention
(04_fetch_gov_org.py) expected by the pipeline.

Usage:
    uv run python scripts/04_fetch_gov_org.py
"""

import sys
from pathlib import Path

# Allow importing sibling modules and config from project root
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fetch_gov_org import fetch_gov_org
import config


if __name__ == "__main__":
    print("=" * 60)
    print("Fetching Census of Governments Organization Data")
    print("=" * 60)

    df = fetch_gov_org()

    # Ensure output directory exists
    config.RAW_DIR.mkdir(parents=True, exist_ok=True)

    output_path = config.RAW_DIR / "gov_org.csv"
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
              f"{year_df['state_fips'].nunique()} states, "
              f"avg {year_df['municipal_count'].mean():.1f} municipalities, "
              f"avg {year_df['special_district_count'].mean():.1f} special districts")

    print()
    print("Sample (first 10 rows):")
    print(df.head(10).to_string(index=False))

    print()
    print("Counties with most municipalities:")
    top_munic = df.nlargest(5, "municipal_count")
    print(top_munic[["state_fips", "county_fips", "year",
                      "municipal_count", "special_district_count"]].to_string(index=False))

    print()
    print("Counties with most special districts:")
    top_sd = df.nlargest(5, "special_district_count")
    print(top_sd[["state_fips", "county_fips", "year",
                   "municipal_count", "special_district_count"]].to_string(index=False))
