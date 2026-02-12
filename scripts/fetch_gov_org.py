"""
fetch_gov_org.py - Fetch and parse Census of Governments Organization data.

Downloads the Government Units Survey (GUS) Organization Public Use Files
from the Census Bureau for the Census of Governments years (2012, 2017, 2022),
parses the Excel files to extract government unit records, and counts the
number of municipalities (type 2) and special districts (type 4) per county.

These counts measure "political fragmentation" -- a key independent variable
in the Carruthers & Ulfarsson (2003) regression model.

File format: Excel (.xlsx) with sheets:
    2017/2022:
        - General Purpose: counties (type 1), municipalities (type 2), townships (type 3)
        - Special District: special districts (type 4)
        - School District: school districts (type 5)
        Key columns: FIPS_STATE, FIPS_COUNTY, UNIT_TYPE
    2012:
        - GeneralPurp: counties, municipalities, townships (no UNIT_TYPE column;
          type derived from 3rd char of CENSUS_ID: 1=county, 2=municipal, 3=township)
        - SpecialDist: special districts (type 4)
        Key columns: FIPS_STATE, FIPS_COUNTY, CENSUS_ID

Functions are importable for testing; the entry point script
(04_fetch_gov_org.py) handles the full download-parse-save workflow.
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


def parse_org_file(filepath: Path | str) -> pd.DataFrame:
    """
    Parse a Census of Governments Organization data file.

    Accepts either a CSV file (for fixtures/testing) or an Excel file
    (the actual Census data). Returns a normalized DataFrame with
    lowercase column names and zero-padded FIPS codes.

    Parameters
    ----------
    filepath : Path or str
        Path to the CSV or Excel (.xlsx) file.

    Returns
    -------
    pd.DataFrame
        DataFrame with columns: fips_state, fips_county, unit_type, name.
    """
    filepath = Path(filepath)

    if filepath.suffix == ".csv":
        df = pd.read_csv(filepath, dtype=str)
        # Normalize column names to lowercase
        df.columns = [c.lower() for c in df.columns]
    elif filepath.suffix == ".xlsx":
        df = _parse_excel_org_file(filepath)
    else:
        raise ValueError(f"Unsupported file format: {filepath.suffix}")

    # Ensure FIPS codes are zero-padded strings
    df["fips_state"] = df["fips_state"].apply(lambda x: str(int(x)).zfill(2))
    df["fips_county"] = df["fips_county"].apply(lambda x: str(int(x)).zfill(3))

    return df


def _parse_excel_org_file(filepath: Path, year: int | None = None) -> pd.DataFrame:
    """
    Parse an Excel Census of Governments Organization file.

    Reads both 'General Purpose' and 'Special District' sheets, extracts
    relevant columns, and combines them into a single DataFrame.

    Parameters
    ----------
    filepath : Path
        Path to the Excel file.
    year : int, optional
        Year to use for column name mapping. If None, auto-detects from columns.

    Returns
    -------
    pd.DataFrame
        Combined DataFrame with columns: fips_state, fips_county, unit_type, name.
    """
    all_frames = []

    # Read General Purpose sheet (contains counties, municipalities, townships)
    df_gp = pd.read_excel(filepath, sheet_name="General Purpose", dtype=str)
    # Detect year from column names
    if "UNIT_NAME" in df_gp.columns:
        name_col = "UNIT_NAME"
    else:
        name_col = "NAME"

    df_gp = df_gp[["FIPS_STATE", "FIPS_COUNTY", "UNIT_TYPE", name_col]].copy()
    df_gp.columns = ["fips_state", "fips_county", "unit_type", "name"]
    all_frames.append(df_gp)

    # Read Special District sheet
    df_sd = pd.read_excel(filepath, sheet_name="Special District", dtype=str)
    if "UNIT_NAME" in df_sd.columns:
        name_col = "UNIT_NAME"
    else:
        name_col = "NAME"

    df_sd = df_sd[["FIPS_STATE", "FIPS_COUNTY", name_col]].copy()
    df_sd.columns = ["fips_state", "fips_county", "name"]
    df_sd["unit_type"] = "4 - SPECIAL DISTRICT"
    all_frames.append(df_sd)

    df = pd.concat(all_frames, ignore_index=True)

    # Drop rows with missing FIPS codes
    df = df.dropna(subset=["fips_state", "fips_county"])

    return df


def _census_id_to_unit_type(census_id: str) -> str:
    """
    Derive a UNIT_TYPE string from a Census Government ID.

    The 3rd character of the CENSUS_ID encodes the government type:
        1 = County, 2 = Municipal, 3 = Township.
    This is used for the 2012 file which lacks a UNIT_TYPE column.

    Parameters
    ----------
    census_id : str
        The 14-character Census government unit ID.

    Returns
    -------
    str
        A unit type string compatible with count_by_type classification.
    """
    _TYPE_MAP = {
        "1": "1 - COUNTY",
        "2": "2 - MUNICIPAL",
        "3": "3 - TOWNSHIP",
    }
    if pd.isna(census_id) or len(str(census_id)) < 3:
        return "UNKNOWN"
    return _TYPE_MAP.get(str(census_id)[2], "UNKNOWN")


def parse_org_bytes(data: bytes, year: int) -> pd.DataFrame:
    """
    Parse organization data from bytes (e.g., from an extracted zip file).

    Handles format differences between years:
    - 2012: sheets named 'GeneralPurp' and 'SpecialDist'; no UNIT_TYPE column
      (type is derived from the 3rd character of CENSUS_ID).
    - 2017/2022: sheets named 'General Purpose' and 'Special District';
      UNIT_TYPE column present.

    Parameters
    ----------
    data : bytes
        The raw bytes of the Excel file.
    year : int
        The year for column name mapping.

    Returns
    -------
    pd.DataFrame
        DataFrame with columns: fips_state, fips_county, unit_type, name.
    """
    buf = io.BytesIO(data)
    all_frames = []

    col_map = config.COG_ORG_COLUMN_MAP.get(year, config.COG_ORG_COLUMN_MAP[2022])
    name_col = col_map["name"]

    # Determine sheet names based on year
    if year == 2012:
        gp_sheet = "GeneralPurp"
        sd_sheet = "SpecialDist"
    else:
        gp_sheet = "General Purpose"
        sd_sheet = "Special District"

    # --- General Purpose sheet ---
    df_gp = pd.read_excel(buf, sheet_name=gp_sheet, dtype=str)

    if name_col not in df_gp.columns:
        name_col = "NAME" if "NAME" in df_gp.columns else "UNIT_NAME"

    if "UNIT_TYPE" in df_gp.columns:
        # 2017/2022 format: UNIT_TYPE column present
        df_gp = df_gp[["FIPS_STATE", "FIPS_COUNTY", "UNIT_TYPE", name_col]].copy()
        df_gp.columns = ["fips_state", "fips_county", "unit_type", "name"]
    else:
        # 2012 format: derive unit_type from CENSUS_ID
        df_gp = df_gp[["FIPS_STATE", "FIPS_COUNTY", "CENSUS_ID", name_col]].copy()
        df_gp.columns = ["fips_state", "fips_county", "census_id", "name"]
        df_gp["unit_type"] = df_gp["census_id"].apply(_census_id_to_unit_type)
        df_gp = df_gp[["fips_state", "fips_county", "unit_type", "name"]]
    all_frames.append(df_gp)

    # --- Special District sheet ---
    buf.seek(0)
    df_sd = pd.read_excel(buf, sheet_name=sd_sheet, dtype=str)

    # Re-detect name column for this sheet
    if name_col not in df_sd.columns:
        name_col = "NAME" if "NAME" in df_sd.columns else "UNIT_NAME"

    df_sd = df_sd[["FIPS_STATE", "FIPS_COUNTY", name_col]].copy()
    df_sd.columns = ["fips_state", "fips_county", "name"]
    df_sd["unit_type"] = "4 - SPECIAL DISTRICT"
    all_frames.append(df_sd)

    df = pd.concat(all_frames, ignore_index=True)

    # Drop rows with missing FIPS codes
    df = df.dropna(subset=["fips_state", "fips_county"])

    # Ensure FIPS codes are zero-padded strings
    df["fips_state"] = df["fips_state"].apply(lambda x: str(int(float(x))).zfill(2))
    df["fips_county"] = df["fips_county"].apply(lambda x: str(int(float(x))).zfill(3))

    return df


def count_by_type(
    df: pd.DataFrame,
    year: int,
    filter_states: bool = True,
) -> pd.DataFrame:
    """
    Count municipalities and special districts per county.

    Parameters
    ----------
    df : pd.DataFrame
        Parsed organization data with columns: fips_state, fips_county, unit_type.
    year : int
        The year to assign to all output rows.
    filter_states : bool
        If True (default), filter to the 14 states in config.STATES.

    Returns
    -------
    pd.DataFrame
        County-level counts with columns: state_fips, county_fips, year,
        municipal_count, special_district_count.
    """
    if df.empty:
        return pd.DataFrame(
            columns=["state_fips", "county_fips", "year",
                      "municipal_count", "special_district_count"]
        )

    df = df.copy()

    # Filter to 14 analysis states
    if filter_states:
        valid_states = set(config.STATES.values())
        df = df[df["fips_state"].isin(valid_states)]

    if df.empty:
        return pd.DataFrame(
            columns=["state_fips", "county_fips", "year",
                      "municipal_count", "special_district_count"]
        )

    # Classify government types based on UNIT_TYPE string
    # Municipalities: type contains "MUNICIPAL" or starts with "2"
    # Special Districts: type contains "SPECIAL" or starts with "4"
    df["is_municipal"] = df["unit_type"].str.upper().str.contains("MUNICIPAL", na=False)
    df["is_special_district"] = df["unit_type"].str.upper().str.contains(
        "SPECIAL", na=False
    )

    # Group by county and count each type
    grouped = df.groupby(["fips_state", "fips_county"]).agg(
        municipal_count=("is_municipal", "sum"),
        special_district_count=("is_special_district", "sum"),
    ).reset_index()

    # Rename FIPS columns to match project convention
    grouped = grouped.rename(columns={
        "fips_state": "state_fips",
        "fips_county": "county_fips",
    })

    # Add year column
    grouped["year"] = year

    # Ensure integer types for counts
    grouped["municipal_count"] = grouped["municipal_count"].astype(int)
    grouped["special_district_count"] = grouped["special_district_count"].astype(int)

    # Select and order columns
    grouped = grouped[["state_fips", "county_fips", "year",
                        "municipal_count", "special_district_count"]]

    return grouped


def download_and_parse(year: int) -> pd.DataFrame:
    """
    Download the Organization Public Use File for a given Census of
    Governments year, extract it from the zip archive, and parse it.

    Parameters
    ----------
    year : int
        Census of Governments year (e.g. 2017 or 2022).

    Returns
    -------
    pd.DataFrame
        Parsed organization data with columns: fips_state, fips_county,
        unit_type, name.
    """
    url = config.COG_ORG_URLS.get(year)
    if url is None:
        raise ValueError(f"No download URL configured for year {year}")

    print(f"Downloading {year} Government Units Organization file...")
    print(f"  URL: {url}")

    response = requests.get(url, timeout=120)
    response.raise_for_status()

    print(f"  Downloaded {len(response.content) / 1e6:.1f} MB")

    # Extract from zip
    data_filename = config.COG_ORG_DATA_FILES.get(year)
    with zipfile.ZipFile(io.BytesIO(response.content)) as zf:
        names = zf.namelist()
        print(f"  Archive contains: {names}")

        # Find the data file
        target = None
        if data_filename and data_filename in names:
            target = data_filename
        else:
            # Try to find an xlsx file matching the pattern
            for name in names:
                if "Govt_Units" in name and name.endswith(".xlsx"):
                    target = name
                    break

        if target is None:
            raise FileNotFoundError(
                f"Could not find organization data file in archive. Files: {names}"
            )

        print(f"  Extracting: {target}")
        data = zf.read(target)

    print(f"  Parsing {len(data) / 1e6:.1f} MB of data...")
    df = parse_org_bytes(data, year)
    print(f"  Parsed {len(df):,} government unit records")

    return df


def fetch_gov_org(
    years: list[int] | None = None,
) -> pd.DataFrame:
    """
    Fetch, parse, and count government organizations for all configured
    Census of Governments years.

    Parameters
    ----------
    years : list[int], optional
        Years to process. Defaults to config.COG_YEARS.

    Returns
    -------
    pd.DataFrame
        County-level government counts for all years combined, with columns:
        state_fips, county_fips, year, municipal_count, special_district_count.
    """
    if years is None:
        years = config.COG_YEARS

    all_frames = []

    for year in years:
        try:
            raw_df = download_and_parse(year)
            county_df = count_by_type(raw_df, year=year)
            all_frames.append(county_df)
            print(f"  {year}: {len(county_df):,} counties")
        except Exception as e:
            print(f"  WARNING: Failed to process {year}: {e}")
            continue

    if not all_frames:
        print("WARNING: No data fetched.")
        return pd.DataFrame(
            columns=["state_fips", "county_fips", "year",
                      "municipal_count", "special_district_count"]
        )

    result = pd.concat(all_frames, ignore_index=True)
    return result


if __name__ == "__main__":
    print("=" * 60)
    print("Fetching Census of Governments Organization Data")
    print("=" * 60)

    df = fetch_gov_org()

    config.RAW_DIR.mkdir(parents=True, exist_ok=True)
    output_path = config.RAW_DIR / "gov_org.csv"
    df.to_csv(output_path, index=False)

    print()
    print(f"Saved {len(df)} rows to {output_path}")
    print(f"States: {df['state_fips'].nunique()}")
    print(f"Years:  {sorted(df['year'].unique())}")
    print(f"Sample:")
    print(df.head(10).to_string(index=False))
