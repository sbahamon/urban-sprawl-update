"""
01_fetch_demographics.py - Fetch county-level demographics from the Census ACS API.

Queries the American Community Survey (ACS) 5-Year API for county-level data
in the 14 fast-growing states used in the Urban Sprawl analysis.

Variables fetched:
    - B01003_001E: Total population
    - B25082_001E: Aggregate value of owner-occupied housing

Functions are importable for testing; the if __name__ == "__main__" block
runs the full fetch and saves to data/raw/acs_demographics.csv.
"""

import os
import sys
import time
from pathlib import Path

import pandas as pd
import requests

# Allow importing config from project root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config


def build_acs_url(year: int, state_fips: str) -> str:
    """
    Build a Census ACS 5-Year API URL for a given year and state.

    Parameters
    ----------
    year : int
        The ACS year (e.g. 2017 or 2022).
    state_fips : str
        Two-digit state FIPS code (e.g. "06" for California).

    Returns
    -------
    str
        The fully-formed API URL.
    """
    base = config.ACS_API_BASE.format(year=year)
    variables = "NAME,B01003_001E,B25082_001E"
    url = f"{base}?get={variables}&for=county:*&in=state:{state_fips}"

    api_key = os.environ.get("CENSUS_API_KEY", "")
    if api_key:
        url += f"&key={api_key}"

    return url


def parse_acs_response(json_data: list, year: int) -> pd.DataFrame:
    """
    Parse a Census ACS API JSON response into a DataFrame.

    The Census API returns a JSON array where the first row is column headers
    and subsequent rows are data.

    Parameters
    ----------
    json_data : list
        The JSON response from the Census API (list of lists).
    year : int
        The year to assign to all rows.

    Returns
    -------
    pd.DataFrame
        DataFrame with columns: state_fips, county_fips, year, population,
        agg_property_value, name.
    """
    headers = json_data[0]
    rows = json_data[1:]

    df = pd.DataFrame(rows, columns=headers)

    # Rename columns to our conventions
    df = df.rename(columns={
        "NAME": "name",
        "B01003_001E": "population",
        "B25082_001E": "agg_property_value",
        "state": "state_fips",
        "county": "county_fips",
    })

    # Convert numeric columns from strings to numbers
    df["population"] = pd.to_numeric(df["population"], errors="coerce")
    df["agg_property_value"] = pd.to_numeric(df["agg_property_value"], errors="coerce")

    # Add year column
    df["year"] = year

    # Select and order columns
    df = df[["state_fips", "county_fips", "year", "population", "agg_property_value", "name"]]

    return df


def fetch_demographics(
    years: list[int] | None = None,
    states: dict[str, str] | None = None,
) -> pd.DataFrame:
    """
    Fetch county-level demographics from the Census ACS API for all
    specified states and years.

    Parameters
    ----------
    years : list[int], optional
        Years to fetch. Defaults to config.ACS_YEARS.
    states : dict[str, str], optional
        State abbreviation -> FIPS mapping. Defaults to config.STATES.

    Returns
    -------
    pd.DataFrame
        Combined DataFrame with demographics for all states and years.
    """
    if years is None:
        years = config.ACS_YEARS
    if states is None:
        states = config.STATES

    all_frames = []

    for year in years:
        for abbr, fips in states.items():
            url = build_acs_url(year, fips)
            print(f"Fetching ACS {year} for {abbr} (FIPS {fips})...")

            response = requests.get(url)

            if response.status_code != 200:
                print(f"  WARNING: HTTP {response.status_code} for {abbr} {year}, skipping.")
                continue

            try:
                data = response.json()
            except Exception as e:
                print(f"  WARNING: Failed to parse JSON for {abbr} {year}: {e}")
                continue

            if not data or len(data) < 2:
                print(f"  WARNING: Empty response for {abbr} {year}, skipping.")
                continue

            df = parse_acs_response(data, year)
            all_frames.append(df)
            print(f"  Got {len(df)} counties.")

            # Be polite to the API
            time.sleep(0.2)

    if not all_frames:
        print("WARNING: No data fetched.")
        return pd.DataFrame(
            columns=["state_fips", "county_fips", "year", "population", "agg_property_value", "name"]
        )

    result = pd.concat(all_frames, ignore_index=True)
    return result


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
