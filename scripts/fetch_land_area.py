"""
fetch_land_area.py - Fetch and process county-level land area data.

Downloads two Census Bureau files:
1. 2020 Gazetteer county file: total land area per county (ALAND in sq meters)
2. 2020 Urban Area to County relationship file: urban land area per county

Merges them on county FIPS, converts from square meters to acres, and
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

GAZETTEER_URL: str = (
    "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/"
    "2020_Gazetteer/2020_Gaz_counties_national.zip"
)
GAZETTEER_FILENAME: str = "2020_Gaz_counties_national.txt"

URBAN_RURAL_URL: str = (
    "https://www2.census.gov/geo/docs/maps-data/data/rel2020/"
    "ua/tab20_ua20_county20_natl.txt"
)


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
# Parsing
# ---------------------------------------------------------------------------
def parse_gazetteer(filepath: Path) -> pd.DataFrame:
    """
    Parse a Census Gazetteer county file into a DataFrame.

    The gazetteer file is tab-delimited with columns including:
    USPS, GEOID, ANSICODE, NAME, ALAND, AWATER, ...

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
    df = pd.read_csv(filepath, sep="\t", dtype=str)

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
    Parse a Census Urban Area to County relationship file.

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
# Merge and build output
# ---------------------------------------------------------------------------
def build_land_area(
    gazetteer_path: Path,
    urban_rural_path: Path,
    filter_states: bool = True,
) -> pd.DataFrame:
    """
    Build a merged land area DataFrame from gazetteer and urban/rural files.

    Parameters
    ----------
    gazetteer_path : Path
        Path to the gazetteer tab-delimited file.
    urban_rural_path : Path
        Path to the urban/rural pipe-delimited relationship file.
    filter_states : bool
        If True, filter to the 14 analysis states from config.STATES.

    Returns
    -------
    pd.DataFrame
        DataFrame with columns: state_fips, county_fips, total_land_acres,
        urban_land_acres.
    """
    gaz = parse_gazetteer(gazetteer_path)
    ur = parse_urban_rural(urban_rural_path)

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
# Download helpers
# ---------------------------------------------------------------------------
def download_gazetteer(output_path: Path) -> Path:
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
    print(f"Downloading gazetteer from {GAZETTEER_URL} ...")
    response = requests.get(GAZETTEER_URL)
    response.raise_for_status()

    with zipfile.ZipFile(io.BytesIO(response.content)) as zf:
        zf.extract(GAZETTEER_FILENAME, output_path)

    extracted_path = output_path / GAZETTEER_FILENAME
    print(f"  Extracted to {extracted_path}")
    return extracted_path


def download_urban_rural(output_path: Path) -> Path:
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
    print(f"Downloading urban/rural file from {URBAN_RURAL_URL} ...")
    response = requests.get(URBAN_RURAL_URL)
    response.raise_for_status()

    filename = "tab20_ua20_county20_natl.txt"
    file_path = output_path / filename
    file_path.write_bytes(response.content)

    print(f"  Saved to {file_path}")
    return file_path


def fetch_land_area() -> pd.DataFrame:
    """
    Download both data files, parse, merge, and return the land area DataFrame.

    Returns
    -------
    pd.DataFrame
        Land area data for the 14 analysis states with columns:
        state_fips, county_fips, total_land_acres, urban_land_acres.
    """
    # Ensure download directory exists
    config.RAW_DIR.mkdir(parents=True, exist_ok=True)

    # Download both files
    gazetteer_path = download_gazetteer(config.RAW_DIR)
    urban_rural_path = download_urban_rural(config.RAW_DIR)

    # Build the merged output
    df = build_land_area(gazetteer_path, urban_rural_path, filter_states=True)

    return df
