"""
fetch_metro_defs.py - Fetch and process CBSA metropolitan area definitions.

Downloads the OMB/Census Bureau CBSA delineation file (list1_2023.xlsx),
which identifies which counties belong to Metropolitan or Micropolitan
Statistical Areas and whether each county is "Central" or "Outlying".

A county gets central_city = 1 if it is a "Central" county in a
Metropolitan Statistical Area.

Functions are importable for testing; the entry point script
(06_fetch_metro_defs.py) handles the full download-parse-save pipeline.
"""

import io
import sys
from pathlib import Path

import pandas as pd
import requests

# Allow importing config from project root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
CBSA_DELINEATION_URL: str = (
    "https://www2.census.gov/programs-surveys/metro-micro/geographies/"
    "reference-files/2023/delineation-files/list1_2023.xlsx"
)

# The Excel file has header rows at the top; data starts after a title row.
# Row 0 in Excel is typically a title; row 1 is blank; row 2 is the header.
CBSA_HEADER_ROW: int = 2

# Column names in the CBSA delineation Excel file
CBSA_COL_CODE: str = "CBSA Code"
CBSA_COL_TITLE: str = "CBSA Title"
CBSA_COL_METRO_MICRO: str = "Metropolitan/Micropolitan Statistical Area"
CBSA_COL_STATE_FIPS: str = "FIPS State Code"
CBSA_COL_COUNTY_FIPS: str = "FIPS County Code"
CBSA_COL_CENTRAL_OUTLYING: str = "Central/Outlying County"


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------
def parse_cbsa_delineation(filepath: Path) -> pd.DataFrame:
    """
    Parse a CBSA delineation file into a DataFrame.

    Accepts either an Excel (.xlsx/.xls) file or a CSV file (for testing
    with fixtures). The file must contain columns:
    - CBSA Code
    - CBSA Title
    - Metropolitan/Micropolitan Statistical Area
    - FIPS State Code
    - FIPS County Code
    - Central/Outlying County

    Parameters
    ----------
    filepath : Path
        Path to the delineation file (Excel or CSV).

    Returns
    -------
    pd.DataFrame
        DataFrame with columns: state_fips, county_fips, cbsa_code,
        cbsa_title, metro_micro, central_outlying.
    """
    filepath = Path(filepath)

    if filepath.suffix in (".xlsx", ".xls"):
        df = pd.read_excel(
            filepath,
            header=CBSA_HEADER_ROW,
            dtype=str,
        )
    else:
        # CSV for testing with fixtures
        df = pd.read_csv(filepath, dtype=str)

    # Strip whitespace from column names
    df.columns = df.columns.str.strip()

    # Select and rename the columns we need
    result = pd.DataFrame()
    result["state_fips"] = df[CBSA_COL_STATE_FIPS].str.strip().str.zfill(2)
    result["county_fips"] = df[CBSA_COL_COUNTY_FIPS].str.strip().str.zfill(3)
    result["cbsa_code"] = df[CBSA_COL_CODE].str.strip()
    result["cbsa_title"] = df[CBSA_COL_TITLE].str.strip()
    result["metro_micro"] = df[CBSA_COL_METRO_MICRO].str.strip()
    result["central_outlying"] = df[CBSA_COL_CENTRAL_OUTLYING].str.strip()

    # Drop rows with missing FIPS codes (header artifacts from Excel)
    result = result.dropna(subset=["state_fips", "county_fips"]).copy()
    result = result.reset_index(drop=True)

    return result


# ---------------------------------------------------------------------------
# Filtering
# ---------------------------------------------------------------------------
def filter_metro(df: pd.DataFrame) -> pd.DataFrame:
    """
    Filter a CBSA DataFrame to Metropolitan Statistical Areas only.

    Removes Micropolitan Statistical Areas from the dataset.

    Parameters
    ----------
    df : pd.DataFrame
        DataFrame with a metro_micro column.

    Returns
    -------
    pd.DataFrame
        Filtered DataFrame containing only Metropolitan rows.
    """
    result = df[df["metro_micro"] == "Metropolitan Statistical Area"].copy()
    result = result.reset_index(drop=True)
    return result


# ---------------------------------------------------------------------------
# Build output
# ---------------------------------------------------------------------------
def build_metro_defs(
    filepath: Path,
    filter_states: bool = True,
) -> pd.DataFrame:
    """
    Build metro definitions from a CBSA delineation file.

    Parses the file, filters to Metropolitan Statistical Areas,
    creates the central_city indicator (1 = Central county in a Metro area,
    0 = Outlying county), and optionally filters to the 14 analysis states.

    Parameters
    ----------
    filepath : Path
        Path to the CBSA delineation file (Excel or CSV).
    filter_states : bool
        If True, filter to the 14 analysis states from config.STATES.

    Returns
    -------
    pd.DataFrame
        DataFrame with columns: state_fips, county_fips, is_metro,
        central_city, cbsa_code, cbsa_title.
    """
    # Parse the raw file
    df = parse_cbsa_delineation(filepath)

    # Filter to Metropolitan only
    df = filter_metro(df)

    # Create indicator variables
    df["is_metro"] = 1
    df["central_city"] = (df["central_outlying"] == "Central").astype(int)

    # Filter to 14 analysis states if requested
    if filter_states:
        state_fips_set = set(config.STATES.values())
        df = df[df["state_fips"].isin(state_fips_set)].copy()

    # Select final columns
    result = df[
        ["state_fips", "county_fips", "is_metro", "central_city", "cbsa_code", "cbsa_title"]
    ].copy()

    result = result.reset_index(drop=True)

    return result


# ---------------------------------------------------------------------------
# Download helper
# ---------------------------------------------------------------------------
def download_cbsa_delineation(output_dir: Path) -> Path:
    """
    Download the CBSA delineation Excel file from the Census Bureau.

    Parameters
    ----------
    output_dir : Path
        Directory to save the downloaded file.

    Returns
    -------
    Path
        Path to the downloaded Excel file.
    """
    print(f"Downloading CBSA delineation file from {CBSA_DELINEATION_URL} ...")
    response = requests.get(CBSA_DELINEATION_URL)
    response.raise_for_status()

    filename = "list1_2023.xlsx"
    file_path = output_dir / filename
    file_path.write_bytes(response.content)

    print(f"  Saved to {file_path}")
    return file_path


def fetch_metro_defs() -> pd.DataFrame:
    """
    Download the CBSA delineation file, parse it, and return metro definitions.

    Returns
    -------
    pd.DataFrame
        Metro definitions for the 14 analysis states with columns:
        state_fips, county_fips, is_metro, central_city, cbsa_code, cbsa_title.
    """
    # Ensure download directory exists
    config.RAW_DIR.mkdir(parents=True, exist_ok=True)

    # Download the file
    xlsx_path = download_cbsa_delineation(config.RAW_DIR)

    # Build the output
    df = build_metro_defs(xlsx_path, filter_states=True)

    return df
