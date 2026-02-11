"""
Panel merge and variable construction module.

Merges the 6 raw data sources into a single analysis-ready panel dataset
and constructs all derived variables needed for the semilog regressions.

Data sources:
    1. acs_demographics.csv  — population, property values
    2. cbp_employment.csv    — county employment
    3. gov_finance.csv       — 12 expenditure categories + 2 revenue categories
    4. gov_org.csv           — municipal and special district counts
    5. land_area.csv         — total and urban land acres (time-invariant)
    6. cbsa_defs.csv         — metro/micro status and CBSA codes (time-invariant)

Derived variables:
    - density = (population + employment) / urban_land_acres
    - property_value_per_acre = agg_property_value / urban_land_acres
    - per_capita_municipal_govts = (municipal_count / population) * 1000
    - per_capita_special_districts = (special_district_count / population) * 1000
    - per_capita_{expenditure} = {expenditure} * 1000 / population
      (gov finance amounts are in THOUSANDS of dollars)
    - per_capita_local_tax_revenue = local_tax_revenue * 1000 / population
    - per_capita_intergov_revenue = intergov_revenue * 1000 / population

Filters:
    - Keep only metro counties (inner join with cbsa_defs)
    - Drop rows where population = 0
    - Drop rows where urban_land_acres = 0
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import pandas as pd

logger = logging.getLogger(__name__)

# The 12 expenditure categories from the paper
EXPENDITURE_CATEGORIES: list[str] = [
    "total_direct",
    "capital_facilities",
    "roadways",
    "other_transportation",
    "sewerage",
    "trash_collection",
    "housing_community_dev",
    "police_protection",
    "fire_protection",
    "parks_recreation",
    "education",
    "libraries",
]

# Revenue categories
REVENUE_CATEGORIES: list[str] = [
    "local_tax_revenue",
    "intergov_revenue",
]


def load_all_sources(raw_dir: Path) -> dict[str, pd.DataFrame]:
    """
    Load all 6 raw CSV files from the given directory.

    Parameters
    ----------
    raw_dir : Path
        Directory containing the 6 raw CSV files.

    Returns
    -------
    dict mapping source name to DataFrame.
    """
    raw_dir = Path(raw_dir)

    sources: dict[str, pd.DataFrame] = {}

    # 1. ACS demographics
    df = pd.read_csv(
        raw_dir / "acs_demographics.csv",
        dtype={"state_fips": str, "county_fips": str},
    )
    df["year"] = df["year"].astype(int)
    sources["demographics"] = df
    logger.info("Loaded demographics: %d rows", len(df))

    # 2. CBP employment
    df = pd.read_csv(
        raw_dir / "cbp_employment.csv",
        dtype={"state_fips": str, "county_fips": str},
    )
    df["year"] = df["year"].astype(int)
    sources["employment"] = df
    logger.info("Loaded employment: %d rows", len(df))

    # 3. Government finance
    df = pd.read_csv(
        raw_dir / "gov_finance.csv",
        dtype={"state_fips": str, "county_fips": str},
    )
    df["year"] = df["year"].astype(int)
    sources["finance"] = df
    logger.info("Loaded gov finance: %d rows", len(df))

    # 4. Government organization
    df = pd.read_csv(
        raw_dir / "gov_org.csv",
        dtype={"state_fips": str, "county_fips": str},
    )
    df["year"] = df["year"].astype(int)
    sources["org"] = df
    logger.info("Loaded gov org: %d rows", len(df))

    # 5. Land area (no year column)
    df = pd.read_csv(
        raw_dir / "land_area.csv",
        dtype={"state_fips": str, "county_fips": str},
    )
    sources["land"] = df
    logger.info("Loaded land area: %d rows", len(df))

    # 6. CBSA definitions (no year column)
    df = pd.read_csv(
        raw_dir / "cbsa_defs.csv",
        dtype={"state_fips": str, "county_fips": str},
    )
    sources["cbsa"] = df
    logger.info("Loaded CBSA defs: %d rows", len(df))

    return sources


def merge_panel(sources: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """
    Merge all 6 data sources into a single panel DataFrame.

    Time-varying sources (demographics, employment, finance, org) are merged
    on (state_fips, county_fips, year).

    Time-invariant sources (land, cbsa) are merged on (state_fips, county_fips).

    Only metro counties are kept (inner join with cbsa_defs).

    Parameters
    ----------
    sources : dict
        Output of load_all_sources().

    Returns
    -------
    Merged DataFrame.
    """
    merge_keys_year = ["state_fips", "county_fips", "year"]
    merge_keys_geo = ["state_fips", "county_fips"]

    # Start with demographics as the base
    panel = sources["demographics"].copy()

    # Merge employment (time-varying)
    panel = panel.merge(
        sources["employment"],
        on=merge_keys_year,
        how="left",
    )
    logger.info("After employment merge: %d rows", len(panel))

    # Merge government finance (time-varying)
    panel = panel.merge(
        sources["finance"],
        on=merge_keys_year,
        how="left",
    )
    logger.info("After finance merge: %d rows", len(panel))

    # Merge government organization (time-varying)
    panel = panel.merge(
        sources["org"],
        on=merge_keys_year,
        how="left",
    )
    logger.info("After org merge: %d rows", len(panel))

    # Merge land area (time-invariant, on geo keys only)
    panel = panel.merge(
        sources["land"],
        on=merge_keys_geo,
        how="left",
    )
    logger.info("After land merge: %d rows", len(panel))

    # Merge CBSA definitions (time-invariant, INNER join to keep only metro)
    panel = panel.merge(
        sources["cbsa"],
        on=merge_keys_geo,
        how="inner",
    )
    logger.info("After CBSA inner merge (metro filter): %d rows", len(panel))

    return panel


def construct_variables(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Construct all derived variables on the merged panel.

    IMPORTANT: Gov finance amounts are stored in THOUSANDS of dollars.
    They must be multiplied by 1000 before computing per capita values.

    Parameters
    ----------
    panel : DataFrame
        Output of merge_panel().

    Returns
    -------
    DataFrame with derived variables added.
    """
    df = panel.copy()

    # -- Density --
    df["density"] = (df["population"] + df["employment"]) / df["urban_land_acres"]

    # -- Property value per acre --
    df["property_value_per_acre"] = df["agg_property_value"] / df["urban_land_acres"]

    # -- Per capita government counts (per 1000 population) --
    df["per_capita_municipal_govts"] = (df["municipal_count"] / df["population"]) * 1000
    df["per_capita_special_districts"] = (df["special_district_count"] / df["population"]) * 1000

    # -- Per capita expenditures (finance amounts are in thousands) --
    for cat in EXPENDITURE_CATEGORIES:
        df[f"per_capita_{cat}"] = (df[cat] * 1000) / df["population"]

    # -- Per capita revenue (finance amounts are in thousands) --
    for rev in REVENUE_CATEGORIES:
        df[f"per_capita_{rev}"] = (df[rev] * 1000) / df["population"]

    return df


def apply_filters(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Apply analysis filters to the panel.

    Removes:
    - Rows where population = 0 (cannot compute per capita)
    - Rows where urban_land_acres = 0 (cannot compute density)

    Parameters
    ----------
    panel : DataFrame
        Output of construct_variables().

    Returns
    -------
    Filtered DataFrame.
    """
    df = panel.copy()

    n_before = len(df)

    # Drop zero population
    zero_pop = df["population"] == 0
    if zero_pop.any():
        logger.info("Dropping %d rows with population=0", zero_pop.sum())
    df = df[~zero_pop]

    # Drop zero urban land acres
    zero_acres = df["urban_land_acres"] == 0
    if zero_acres.any():
        logger.info("Dropping %d rows with urban_land_acres=0", zero_acres.sum())
    df = df[~zero_acres]

    n_after = len(df)
    logger.info("Filtered %d -> %d rows (%d dropped)", n_before, n_after, n_before - n_after)

    df = df.reset_index(drop=True)
    return df


def build_panel(raw_dir: Path) -> pd.DataFrame:
    """
    End-to-end pipeline: load, merge, construct variables, filter.

    Parameters
    ----------
    raw_dir : Path
        Directory containing the 6 raw CSV files.

    Returns
    -------
    Analysis-ready panel DataFrame.
    """
    sources = load_all_sources(raw_dir)
    merged = merge_panel(sources)
    with_vars = construct_variables(merged)
    filtered = apply_filters(with_vars)
    return filtered
