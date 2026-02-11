"""
fetch_gov_finance.py - Fetch and parse Census of Governments finance data.

Downloads the Individual Unit Finance files from the Census Bureau for the
Census of Governments years (2017, 2022), parses the fixed-width text format,
maps item codes to the 12 expenditure categories and 2 revenue categories,
aggregates across all government units within each county, and filters to
the 14 analysis states.

File format (32 characters per line, fixed-width):
    Positions 1-12:  Government ID (12 chars)
    Positions 13-15: Item Code (3 chars)
    Positions 16-27: Amount in thousands of dollars (12 chars, right-justified)
    Positions 28-31: Year (4 chars)
    Position  32:    Data quality flag (1 char: R=revised, I=imputed)

Government ID breakdown (12 chars):
    Positions 1-2: State FIPS (2 chars)
    Position  3:   Government type (0=state, 1=county, 2=municipal,
                   3=township, 4=special district, 5=school district)
    Positions 4-6: County FIPS (3 chars)
    Positions 7-12: Unit identification (6 chars)

Functions are importable for testing; the entry point script
(03_fetch_gov_finance.py) handles the full download-parse-save workflow.
"""

import io
import os
import sys
import zipfile
from pathlib import Path

import pandas as pd
import requests

# Allow importing config from project root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config


def parse_finance_file(filepath: Path | str) -> pd.DataFrame:
    """
    Parse a Census of Governments Individual Unit Finance fixed-width file.

    Parameters
    ----------
    filepath : Path or str
        Path to the fixed-width text file.

    Returns
    -------
    pd.DataFrame
        DataFrame with columns: gov_id, item_code, amount, year, flag.
    """
    filepath = Path(filepath)

    records = []
    with open(filepath, "r") as f:
        for line in f:
            line = line.rstrip("\n\r")
            if len(line) < 32:
                continue

            gov_id = line[0:12]
            item_code = line[12:15]
            amount_str = line[15:27].strip()
            year_str = line[27:31]
            flag = line[31] if len(line) > 31 else ""

            try:
                amount = int(amount_str)
            except (ValueError, IndexError):
                continue

            try:
                year = int(year_str)
            except (ValueError, IndexError):
                continue

            records.append({
                "gov_id": gov_id,
                "item_code": item_code,
                "amount": amount,
                "year": year,
                "flag": flag,
            })

    df = pd.DataFrame(records)
    return df


def parse_finance_bytes(data: bytes) -> pd.DataFrame:
    """
    Parse finance data from bytes (e.g., from an extracted zip file).

    Parameters
    ----------
    data : bytes
        The raw bytes of the fixed-width text file.

    Returns
    -------
    pd.DataFrame
        DataFrame with columns: gov_id, item_code, amount, year, flag.
    """
    records = []
    text = data.decode("utf-8", errors="replace")

    for line in text.splitlines():
        line = line.rstrip()
        if len(line) < 32:
            continue

        gov_id = line[0:12]
        item_code = line[12:15]
        amount_str = line[15:27].strip()
        year_str = line[27:31]
        flag = line[31] if len(line) > 31 else ""

        try:
            amount = int(amount_str)
        except (ValueError, IndexError):
            continue

        try:
            year = int(year_str)
        except (ValueError, IndexError):
            continue

        records.append({
            "gov_id": gov_id,
            "item_code": item_code,
            "amount": amount,
            "year": year,
            "flag": flag,
        })

    df = pd.DataFrame(records)
    return df


def extract_state_county_from_gov_id(gov_id: str) -> tuple[str, str]:
    """
    Extract state FIPS and county FIPS from a 12-character government ID.

    Government ID format:
        SS T CCC UUUUUU
        State(2) Type(1) County(3) UnitID(6)

    Parameters
    ----------
    gov_id : str
        12-character government identification code.

    Returns
    -------
    tuple[str, str]
        (state_fips, county_fips) as zero-padded strings.
    """
    state_fips = gov_id[0:2]
    county_fips = gov_id[3:6]
    return state_fips, county_fips


def map_item_codes_to_categories() -> dict[str, str]:
    """
    Build a mapping from individual item codes to category names.

    Combines config.EXPENDITURE_ITEM_CODES and config.REVENUE_ITEM_CODES,
    skipping sentinel values like __TOTAL_DIRECT__ and __CAPITAL_OUTLAY__.

    Returns
    -------
    dict[str, str]
        Mapping from item code (e.g. "E44") to category name (e.g. "roadways").
    """
    mapping = {}

    for category, codes in config.EXPENDITURE_ITEM_CODES.items():
        for code in codes:
            if code.startswith("__"):
                continue
            mapping[code] = category

    for category, codes in config.REVENUE_ITEM_CODES.items():
        for code in codes:
            mapping[code] = category

    return mapping


def aggregate_to_county(
    df: pd.DataFrame,
    year: int,
    filter_states: bool = True,
) -> pd.DataFrame:
    """
    Aggregate individual government unit finance data to the county level.

    Steps:
    1. Extract state and county FIPS from government ID
    2. Optionally filter to the 14 analysis states
    3. Map item codes to expenditure/revenue categories
    4. Compute total_direct (sum of all direct expenditure codes) and
       capital_facilities (sum of F and G codes) as aggregations
    5. Sum amounts by (state_fips, county_fips) for each category

    Parameters
    ----------
    df : pd.DataFrame
        Parsed finance data with columns: gov_id, item_code, amount, year, flag.
    year : int
        The year to assign to all output rows.
    filter_states : bool
        If True (default), filter to the 14 states in config.STATES.

    Returns
    -------
    pd.DataFrame
        County-level aggregated data with columns: state_fips, county_fips,
        year, plus all 12 expenditure categories and 2 revenue categories.
    """
    if df.empty:
        cols = (
            ["state_fips", "county_fips", "year"]
            + config.EXPENDITURE_CATEGORIES
            + list(config.REVENUE_ITEM_CODES.keys())
        )
        return pd.DataFrame(columns=cols)

    # Extract state and county FIPS
    df = df.copy()
    state_county = df["gov_id"].apply(extract_state_county_from_gov_id)
    df["state_fips"] = state_county.apply(lambda x: x[0])
    df["county_fips"] = state_county.apply(lambda x: x[1])

    # Filter to 14 analysis states
    if filter_states:
        valid_states = set(config.STATES.values())
        df = df[df["state_fips"].isin(valid_states)]

    if df.empty:
        cols = (
            ["state_fips", "county_fips", "year"]
            + config.EXPENDITURE_CATEGORIES
            + list(config.REVENUE_ITEM_CODES.keys())
        )
        return pd.DataFrame(columns=cols)

    # Build the item code -> category mapping
    code_to_category = map_item_codes_to_categories()

    # Assign categories to each row
    df["category"] = df["item_code"].map(code_to_category)

    # Also determine if code is a direct expenditure code
    # (for total_direct: all E, F, G, I, J, X, Y prefix codes)
    df["is_direct_expend"] = df["item_code"].str[0].isin(
        set(config.DIRECT_EXPENDITURE_PREFIXES)
    )

    # Determine if code is capital outlay (F or G prefix)
    df["is_capital_outlay"] = df["item_code"].str[0].isin(
        set(config.CAPITAL_OUTLAY_PREFIXES)
    )

    # Group by county
    grouped = df.groupby(["state_fips", "county_fips"])

    results = []
    for (state, county), group in grouped:
        row = {
            "state_fips": state,
            "county_fips": county,
            "year": year,
        }

        # Total direct expenditure = sum of all direct expenditure codes
        direct_mask = group["is_direct_expend"]
        row["total_direct"] = int(group.loc[direct_mask, "amount"].sum())

        # Capital facilities = sum of F and G codes
        capital_mask = group["is_capital_outlay"]
        row["capital_facilities"] = int(group.loc[capital_mask, "amount"].sum())

        # Function-specific categories
        for cat in config.EXPENDITURE_CATEGORIES:
            if cat in ("total_direct", "capital_facilities"):
                continue
            cat_mask = group["category"] == cat
            row[cat] = int(group.loc[cat_mask, "amount"].sum())

        # Revenue categories
        for rev_cat in config.REVENUE_ITEM_CODES:
            rev_mask = group["category"] == rev_cat
            row[rev_cat] = int(group.loc[rev_mask, "amount"].sum())

        results.append(row)

    result_df = pd.DataFrame(results)
    return result_df


def download_and_parse(year: int) -> pd.DataFrame:
    """
    Download the Individual Unit Finance file for a given Census of
    Governments year, extract it from the zip archive, and parse it.

    Parameters
    ----------
    year : int
        Census of Governments year (e.g. 2017 or 2022).

    Returns
    -------
    pd.DataFrame
        Parsed finance data with columns: gov_id, item_code, amount, year, flag.
    """
    url = config.COG_FINANCE_URLS.get(year)
    if url is None:
        raise ValueError(f"No download URL configured for year {year}")

    print(f"Downloading {year} Individual Unit Finance file...")
    print(f"  URL: {url}")

    response = requests.get(url, timeout=120)
    response.raise_for_status()

    print(f"  Downloaded {len(response.content) / 1e6:.1f} MB")

    # Extract from zip
    data_filename = config.COG_FINANCE_DATA_FILES.get(year)
    with zipfile.ZipFile(io.BytesIO(response.content)) as zf:
        # List files in the archive
        names = zf.namelist()
        print(f"  Archive contains: {names}")

        # Find the data file
        target = None
        if data_filename and data_filename in names:
            target = data_filename
        else:
            # Try to find a file matching the pattern *FinEstDAT*.txt
            for name in names:
                if "FinEstDAT" in name and name.endswith(".txt"):
                    target = name
                    break

        if target is None:
            raise FileNotFoundError(
                f"Could not find finance data file in archive. Files: {names}"
            )

        print(f"  Extracting: {target}")
        data = zf.read(target)

    print(f"  Parsing {len(data) / 1e6:.1f} MB of data...")
    df = parse_finance_bytes(data)
    print(f"  Parsed {len(df):,} records")

    return df


def fetch_gov_finance(
    years: list[int] | None = None,
) -> pd.DataFrame:
    """
    Fetch, parse, and aggregate government finance data for all configured
    Census of Governments years.

    Parameters
    ----------
    years : list[int], optional
        Years to process. Defaults to config.COG_YEARS.

    Returns
    -------
    pd.DataFrame
        County-level aggregated finance data for all years combined.
    """
    if years is None:
        years = config.COG_YEARS

    all_frames = []

    for year in years:
        try:
            raw_df = download_and_parse(year)
            county_df = aggregate_to_county(raw_df, year=year)
            all_frames.append(county_df)
            print(f"  {year}: {len(county_df):,} counties")
        except Exception as e:
            print(f"  WARNING: Failed to process {year}: {e}")
            continue

    if not all_frames:
        print("WARNING: No data fetched.")
        cols = (
            ["state_fips", "county_fips", "year"]
            + config.EXPENDITURE_CATEGORIES
            + list(config.REVENUE_ITEM_CODES.keys())
        )
        return pd.DataFrame(columns=cols)

    result = pd.concat(all_frames, ignore_index=True)
    return result


if __name__ == "__main__":
    print("=" * 60)
    print("Fetching Census of Governments Finance Data")
    print("=" * 60)

    df = fetch_gov_finance()

    config.RAW_DIR.mkdir(parents=True, exist_ok=True)
    output_path = config.RAW_DIR / "gov_finance.csv"
    df.to_csv(output_path, index=False)

    print()
    print(f"Saved {len(df)} rows to {output_path}")
    print(f"States: {df['state_fips'].nunique()}")
    print(f"Years:  {sorted(df['year'].unique())}")
    print(f"Sample:")
    print(df.head(10).to_string(index=False))
