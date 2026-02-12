"""
fetch_land_area.py - Fetch and process county-level land area data.

Downloads Census Bureau files for BOTH 2010 and 2020 vintages:
1. Gazetteer county files: total land area per county (ALAND in sq meters)
2. Urban Area to County relationship files: urban land area per county

Builds a time-varying panel where each county appears once per panel year.
Panel years are mapped to UA vintages via config.YEAR_TO_UA_VINTAGE:
    2012 -> 2010 UA data
    2017 -> 2010 UA data
    2022 -> 2020 UA data

Merges gazetteer and UA data, converts from square meters to acres, and
optionally filters to the 14 analysis states.

Conversion factor: 1 square meter = 0.000247105 acres

Functions are importable for testing; the entry point script
(05_fetch_land_area.py) handles the full download-parse-save pipeline.
"""

import io
import sys
import zipfile
from pathlib import Path

import pandas as pd
import requests

# Allow importing config from project root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
SQM_TO_ACRES_FACTOR: float = 0.000247105

# 2020 vintage URLs
GAZETTEER_URL: str = (
    "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/"
    "2020_Gazetteer/2020_Gaz_counties_national.zip"
)
GAZETTEER_FILENAME: str = "2020_Gaz_counties_national.txt"

URBAN_RURAL_URL: str = (
    "https://www2.census.gov/geo/docs/maps-data/data/rel2020/"
    "ua/tab20_ua20_county20_natl.txt"
)

# 2010 vintage URLs (from config)
GAZETTEER_URL_2010: str = config.GAZETTEER_URL_2010
GAZETTEER_FILENAME_2010: str = "Gaz_counties_national.txt"

URBAN_RURAL_URL_2010: str = config.URBAN_RURAL_URL_2010


# ---------------------------------------------------------------------------
# Conversion
# ---------------------------------------------------------------------------
def sqm_to_acres(sqm):
    """
    Convert square meters to acres.

    Parameters
    ----------
    sqm : numeric or pd.Series
        Area in square meters.

    Returns
    -------
    numeric or pd.Series
        Area in acres.
    """
    return sqm * SQM_TO_ACRES_FACTOR


# ---------------------------------------------------------------------------
# Parsing — 2020 vintage
# ---------------------------------------------------------------------------
def parse_gazetteer(filepath: Path) -> pd.DataFrame:
    """
    Parse a Census Gazetteer county file into a DataFrame.

    Works for both 2010 and 2020 Gazetteer files (same tab-delimited format
    with columns: USPS, GEOID, ANSICODE, NAME, ALAND, AWATER, ...).

    GEOID is a 5-digit code: first 2 digits = state FIPS, last 3 = county FIPS.
    ALAND is total land area in square meters.

    Parameters
    ----------
    filepath : Path
        Path to the gazetteer tab-delimited text file.

    Returns
    -------
    pd.DataFrame
        DataFrame with columns: state_fips, county_fips, total_land_area_sqm.
    """
    df = pd.read_csv(filepath, sep="\t", dtype=str, encoding="latin-1")

    # Strip whitespace from column names (gazetteer files have trailing spaces)
    df.columns = df.columns.str.strip()

    # Extract state and county FIPS from GEOID
    df["state_fips"] = df["GEOID"].str[:2]
    df["county_fips"] = df["GEOID"].str[2:5]

    # Convert ALAND to numeric
    df["total_land_area_sqm"] = pd.to_numeric(df["ALAND"], errors="coerce")

    # Select only the columns we need
    result = df[["state_fips", "county_fips", "total_land_area_sqm"]].copy()

    return result


def parse_urban_rural(filepath: Path) -> pd.DataFrame:
    """
    Parse a 2020 Census Urban Area to County relationship file.

    The file is pipe-delimited with one row per UA-county combination.
    Rows where GEOID_UA_20 is empty represent the rural portion of a county.
    Rows where GEOID_UA_20 is populated represent urban portions.

    We sum AREALAND_PART for all urban rows (non-empty GEOID_UA_20) grouped
    by county GEOID to get total urban land area per county.

    Parameters
    ----------
    filepath : Path
        Path to the pipe-delimited relationship file.

    Returns
    -------
    pd.DataFrame
        DataFrame with columns: state_fips, county_fips, urban_land_area_sqm.
    """
    df = pd.read_csv(filepath, sep="|", dtype=str)

    # Convert AREALAND_PART to numeric
    df["AREALAND_PART"] = pd.to_numeric(df["AREALAND_PART"], errors="coerce")

    # Get all unique counties (from all rows, urban + rural)
    all_counties = df[["GEOID_COUNTY_20"]].drop_duplicates().copy()
    all_counties = all_counties[all_counties["GEOID_COUNTY_20"].notna()].copy()

    # Filter to urban rows only (where UA GEOID is populated)
    urban_rows = df[df["GEOID_UA_20"].notna() & (df["GEOID_UA_20"] != "")]

    # Sum urban land area per county
    if len(urban_rows) > 0:
        urban_by_county = (
            urban_rows.groupby("GEOID_COUNTY_20")["AREALAND_PART"]
            .sum()
            .reset_index()
        )
        urban_by_county = urban_by_county.rename(
            columns={"AREALAND_PART": "urban_land_area_sqm"}
        )
    else:
        urban_by_county = pd.DataFrame(
            columns=["GEOID_COUNTY_20", "urban_land_area_sqm"]
        )

    # Merge with all counties so that fully-rural counties get 0
    result = all_counties.merge(urban_by_county, on="GEOID_COUNTY_20", how="left")
    result["urban_land_area_sqm"] = result["urban_land_area_sqm"].fillna(0)

    # Extract state and county FIPS from GEOID_COUNTY_20
    result["state_fips"] = result["GEOID_COUNTY_20"].str[:2]
    result["county_fips"] = result["GEOID_COUNTY_20"].str[2:5]

    # Select only the columns we need
    result = result[["state_fips", "county_fips", "urban_land_area_sqm"]].copy()

    return result


# ---------------------------------------------------------------------------
# Parsing — 2010 vintage
# ---------------------------------------------------------------------------
def parse_urban_rural_2010(filepath: Path) -> pd.DataFrame:
    """
    Parse a 2010 Census Urban Area to County relationship file.

    The 2010 file is comma-delimited with columns:
        UA, UANAME, STATE, COUNTY, GEOID, CNAME, ..., AREALANDPT, ...

    Every row has a UA value. Rows with UA=99999 represent the rural portion
    of a county ("Not in a 2010 urban area"). We exclude these and sum
    AREALANDPT for the remaining urban rows to get urban land area per county.

    Counties that have no urban area get 0 urban land area.

    Parameters
    ----------
    filepath : Path
        Path to the comma-delimited 2010 relationship file.

    Returns
    -------
    pd.DataFrame
        DataFrame with columns: state_fips, county_fips, urban_land_area_sqm.
    """
    df = pd.read_csv(filepath, dtype=str, encoding="latin-1")

    # Convert AREALANDPT to numeric
    df["AREALANDPT"] = pd.to_numeric(df["AREALANDPT"], errors="coerce")

    # Get all unique counties (from all rows, including rural)
    all_counties = df[["GEOID"]].drop_duplicates().copy()
    all_counties = all_counties[all_counties["GEOID"].notna()].copy()

    # Filter to urban rows only -- exclude UA=99999 (rural portion)
    urban_rows = df[
        df["UA"].notna()
        & (df["UA"] != "")
        & (df["UA"] != "99999")
    ]

    # Sum urban land area per county GEOID
    if len(urban_rows) > 0:
        urban_by_county = (
            urban_rows.groupby("GEOID")["AREALANDPT"]
            .sum()
            .reset_index()
        )
        urban_by_county = urban_by_county.rename(
            columns={"AREALANDPT": "urban_land_area_sqm"}
        )
    else:
        urban_by_county = pd.DataFrame(
            columns=["GEOID", "urban_land_area_sqm"]
        )

    # Merge with all counties so that fully-rural counties get 0
    result = all_counties.merge(urban_by_county, on="GEOID", how="left")
    result["urban_land_area_sqm"] = result["urban_land_area_sqm"].fillna(0)

    # Extract state and county FIPS from GEOID (5-char string)
    result["state_fips"] = result["GEOID"].str[:2]
    result["county_fips"] = result["GEOID"].str[2:5]

    # Select only the columns we need
    result = result[
        ["state_fips", "county_fips", "urban_land_area_sqm"]
    ].copy()

    return result


# ---------------------------------------------------------------------------
# Merge and build output — single vintage
# ---------------------------------------------------------------------------
def build_land_area(
    gazetteer_path: Path,
    urban_rural_path: Path,
    filter_states: bool = True,
    urban_rural_parser=None,
) -> pd.DataFrame:
    """
    Build a merged land area DataFrame from gazetteer and urban/rural files.

    Parameters
    ----------
    gazetteer_path : Path
        Path to the gazetteer tab-delimited file.
    urban_rural_path : Path
        Path to the urban/rural relationship file.
    filter_states : bool
        If True, filter to the 14 analysis states from config.STATES.
    urban_rural_parser : callable, optional
        Parser function for the urban/rural file. Defaults to parse_urban_rural
        (2020 pipe-delimited format). Pass parse_urban_rural_2010 for 2010 files.

    Returns
    -------
    pd.DataFrame
        DataFrame with columns: state_fips, county_fips, total_land_acres,
        urban_land_acres.
    """
    if urban_rural_parser is None:
        urban_rural_parser = parse_urban_rural

    gaz = parse_gazetteer(gazetteer_path)
    ur = urban_rural_parser(urban_rural_path)

    # Merge on state_fips + county_fips
    merged = gaz.merge(ur, on=["state_fips", "county_fips"], how="inner")

    # Convert from square meters to acres
    merged["total_land_acres"] = sqm_to_acres(merged["total_land_area_sqm"])
    merged["urban_land_acres"] = sqm_to_acres(merged["urban_land_area_sqm"])

    # Filter to 14 analysis states if requested
    if filter_states:
        state_fips_set = set(config.STATES.values())
        merged = merged[merged["state_fips"].isin(state_fips_set)].copy()

    # Select final columns
    result = merged[
        ["state_fips", "county_fips", "total_land_acres", "urban_land_acres"]
    ].copy()

    result = result.reset_index(drop=True)

    return result


# ---------------------------------------------------------------------------
# Time-varying land area builder
# ---------------------------------------------------------------------------
def build_time_varying_land_area(
    gaz_2010_path: Path,
    ur_2010_path: Path,
    gaz_2020_path: Path,
    ur_2020_path: Path,
    filter_states: bool = True,
) -> pd.DataFrame:
    """
    Build a time-varying land area panel from 2010 and 2020 vintage data.

    Maps each panel year to the appropriate UA vintage using
    config.YEAR_TO_UA_VINTAGE:
        2012 -> 2010 data
        2017 -> 2010 data
        2022 -> 2020 data

    Each county appears once per panel year. 2012 and 2017 share the same
    urban land area values (both use 2010 UA); 2022 may differ (uses 2020 UA).

    Parameters
    ----------
    gaz_2010_path : Path
        Path to the 2010 gazetteer tab-delimited file.
    ur_2010_path : Path
        Path to the 2010 UA-county comma-delimited relationship file.
    gaz_2020_path : Path
        Path to the 2020 gazetteer tab-delimited file.
    ur_2020_path : Path
        Path to the 2020 UA-county pipe-delimited relationship file.
    filter_states : bool
        If True, filter to the 14 analysis states from config.STATES.

    Returns
    -------
    pd.DataFrame
        DataFrame with columns: state_fips, county_fips, year,
        total_land_acres, urban_land_acres.
    """
    # Build both vintages
    land_2010 = build_land_area(
        gaz_2010_path, ur_2010_path,
        filter_states=filter_states,
        urban_rural_parser=parse_urban_rural_2010,
    )
    land_2020 = build_land_area(
        gaz_2020_path, ur_2020_path,
        filter_states=filter_states,
        urban_rural_parser=parse_urban_rural,
    )

    vintage_data = {
        2010: land_2010,
        2020: land_2020,
    }

    # Map panel years to vintages and create rows
    all_frames = []
    for year in config.YEARS:
        vintage = config.YEAR_TO_UA_VINTAGE[year]
        df_vintage = vintage_data[vintage].copy()
        df_vintage["year"] = year
        all_frames.append(df_vintage)

    result = pd.concat(all_frames, ignore_index=True)

    # Ensure correct column order
    result = result[
        ["state_fips", "county_fips", "year", "total_land_acres", "urban_land_acres"]
    ].copy()

    return result


# ---------------------------------------------------------------------------
# Download helpers — 2020 vintage
# ---------------------------------------------------------------------------
def download_gazetteer_2020(output_path: Path) -> Path:
    """
    Download the 2020 Census Gazetteer county file.

    Downloads the ZIP archive and extracts the county text file.

    Parameters
    ----------
    output_path : Path
        Directory to save the extracted file.

    Returns
    -------
    Path
        Path to the extracted gazetteer text file.
    """
    print(f"Downloading 2020 gazetteer from {GAZETTEER_URL} ...")
    response = requests.get(GAZETTEER_URL, timeout=120)
    response.raise_for_status()

    with zipfile.ZipFile(io.BytesIO(response.content)) as zf:
        zf.extract(GAZETTEER_FILENAME, output_path)

    extracted_path = output_path / GAZETTEER_FILENAME
    print(f"  Extracted to {extracted_path}")
    return extracted_path


# Keep old name for backward compatibility
download_gazetteer = download_gazetteer_2020


def download_urban_rural_2020(output_path: Path) -> Path:
    """
    Download the 2020 Census Urban Area to County relationship file.

    Parameters
    ----------
    output_path : Path
        Directory to save the file.

    Returns
    -------
    Path
        Path to the downloaded file.
    """
    print(f"Downloading 2020 urban/rural file from {URBAN_RURAL_URL} ...")
    response = requests.get(URBAN_RURAL_URL, timeout=120)
    response.raise_for_status()

    filename = "tab20_ua20_county20_natl.txt"
    file_path = output_path / filename
    file_path.write_bytes(response.content)

    print(f"  Saved to {file_path}")
    return file_path


# Keep old name for backward compatibility
download_urban_rural = download_urban_rural_2020


# ---------------------------------------------------------------------------
# Download helpers — 2010 vintage
# ---------------------------------------------------------------------------
def download_gazetteer_2010(output_path: Path) -> Path:
    """
    Download the 2010 Census Gazetteer county file.

    Downloads the ZIP archive and extracts the county text file.

    Parameters
    ----------
    output_path : Path
        Directory to save the extracted file.

    Returns
    -------
    Path
        Path to the extracted gazetteer text file.
    """
    print(f"Downloading 2010 gazetteer from {GAZETTEER_URL_2010} ...")
    response = requests.get(GAZETTEER_URL_2010, timeout=120)
    response.raise_for_status()

    with zipfile.ZipFile(io.BytesIO(response.content)) as zf:
        zf.extract(GAZETTEER_FILENAME_2010, output_path)

    extracted_path = output_path / GAZETTEER_FILENAME_2010
    print(f"  Extracted to {extracted_path}")
    return extracted_path


def download_urban_rural_2010(output_path: Path) -> Path:
    """
    Download the 2010 Census Urban Area to County relationship file.

    Parameters
    ----------
    output_path : Path
        Directory to save the file.

    Returns
    -------
    Path
        Path to the downloaded file.
    """
    print(f"Downloading 2010 urban/rural file from {URBAN_RURAL_URL_2010} ...")
    response = requests.get(URBAN_RURAL_URL_2010, timeout=120)
    response.raise_for_status()

    filename = "ua_county_rel_10.txt"
    file_path = output_path / filename
    file_path.write_bytes(response.content)

    print(f"  Saved to {file_path}")
    return file_path


# ---------------------------------------------------------------------------
# Main entry points
# ---------------------------------------------------------------------------
def fetch_land_area() -> pd.DataFrame:
    """
    Download all data files, parse, and return a time-varying land area panel.

    Downloads both 2010 and 2020 vintages of Gazetteer and UA-County files,
    builds land area for each vintage, and maps panel years to vintages.

    Returns
    -------
    pd.DataFrame
        Time-varying land area data for the 14 analysis states with columns:
        state_fips, county_fips, year, total_land_acres, urban_land_acres.
    """
    # Ensure download directory exists
    config.RAW_DIR.mkdir(parents=True, exist_ok=True)

    # Download 2010 files
    gaz_2010_path = download_gazetteer_2010(config.RAW_DIR)
    ur_2010_path = download_urban_rural_2010(config.RAW_DIR)

    # Download 2020 files
    gaz_2020_path = download_gazetteer_2020(config.RAW_DIR)
    ur_2020_path = download_urban_rural_2020(config.RAW_DIR)

    # Build the time-varying panel
    df = build_time_varying_land_area(
        gaz_2010_path=gaz_2010_path,
        ur_2010_path=ur_2010_path,
        gaz_2020_path=gaz_2020_path,
        ur_2020_path=ur_2020_path,
        filter_states=True,
    )

    return df
