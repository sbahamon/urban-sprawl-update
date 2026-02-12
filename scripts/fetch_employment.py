"""
fetch_employment.py - Fetch county-level employment from the Census CBP API.

Queries the County Business Patterns (CBP) API for total employment (EMP)
by county in the 14 fast-growing states used in the Urban Sprawl analysis.

The CBP provides annual data on employees, establishments, and payroll
for all NAICS industries at the county level.

Variables fetched:
    - EMP: Total mid-March employees
    - ESTAB: Total number of establishments

Functions are importable for testing; the entry point is 02_fetch_employment.py.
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


def build_cbp_url(year: int, state_fips: str) -> str:
    """
    Build a Census CBP API URL for a given year and state.

    Requests total employment (all industries) for all counties within
    the specified state. The NAICS parameter vintage must match the data
    year: 2012 uses NAICS2012=00, while 2017 and 2022 use NAICS2017=00.

    Parameters
    ----------
    year : int
        The CBP year (e.g. 2012, 2017, or 2022).
    state_fips : str
        Two-digit state FIPS code (e.g. "06" for California).

    Returns
    -------
    str
        The fully-formed API URL.
    """
    base = config.CBP_API_BASE.format(year=year)
    variables = "EMP,ESTAB"

    # NAICS vintage must match the data year
    if year <= 2012:
        naics_param = "NAICS2012=00"
    else:
        naics_param = "NAICS2017=00"

    url = f"{base}?get={variables}&for=county:*&in=state:{state_fips}&{naics_param}"

    api_key = os.environ.get("CENSUS_API_KEY", "")
    if api_key:
        url += f"&key={api_key}"

    return url


def parse_cbp_response(json_data: list, year: int) -> pd.DataFrame:
    """
    Parse a Census CBP API JSON response into a DataFrame.

    The Census API returns a JSON array where the first row is column headers
    and subsequent rows are data. Employment values may be "null" or suppressed
    for small counties; these are converted to NaN.

    Parameters
    ----------
    json_data : list
        The JSON response from the Census API (list of lists).
    year : int
        The year to assign to all rows.

    Returns
    -------
    pd.DataFrame
        DataFrame with columns: state_fips, county_fips, year, employment.
    """
    headers = json_data[0]
    rows = json_data[1:]

    df = pd.DataFrame(rows, columns=headers)

    # Rename columns to our conventions
    df = df.rename(columns={
        "EMP": "employment",
        "ESTAB": "establishments",
        "state": "state_fips",
        "county": "county_fips",
    })

    # Convert employment from strings to numbers, handling "null" and suppressed values
    df["employment"] = pd.to_numeric(df["employment"], errors="coerce")

    # Convert establishments too (useful for diagnostics)
    df["establishments"] = pd.to_numeric(df["establishments"], errors="coerce")

    # Add year column
    df["year"] = year

    # Select and order columns
    df = df[["state_fips", "county_fips", "year", "employment"]]

    return df


def fetch_employment(
    years: list[int] | None = None,
    states: dict[str, str] | None = None,
) -> pd.DataFrame:
    """
    Fetch county-level employment from the Census CBP API for all
    specified states and years.

    Parameters
    ----------
    years : list[int], optional
        Years to fetch. Defaults to config.COG_YEARS (2012, 2017, 2022).
    states : dict[str, str], optional
        State abbreviation -> FIPS mapping. Defaults to config.STATES.

    Returns
    -------
    pd.DataFrame
        Combined DataFrame with employment for all states and years.
    """
    if years is None:
        years = config.COG_YEARS
    if states is None:
        states = config.STATES

    all_frames = []

    for year in years:
        for abbr, fips in states.items():
            url = build_cbp_url(year, fips)
            print(f"Fetching CBP {year} for {abbr} (FIPS {fips})...")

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

            df = parse_cbp_response(data, year)
            all_frames.append(df)
            print(f"  Got {len(df)} counties.")

            # Be polite to the API
            time.sleep(0.2)

    if not all_frames:
        print("WARNING: No data fetched.")
        return pd.DataFrame(
            columns=["state_fips", "county_fips", "year", "employment"]
        )

    result = pd.concat(all_frames, ignore_index=True)
    return result
