"""
Panel merge and variable construction module.

Merges the 6 raw data sources into a single analysis-ready panel dataset
and constructs all derived variables needed for the semilog regressions.

Data sources:
    1. acs_demographics.csv  — population, property values, poverty, age
    2. cbp_employment.csv    — county employment
    3. gov_finance.csv       — 12 expenditure categories + 2 revenue categories
    4. gov_org.csv           — municipal and special district counts
    5. land_area.csv         — total and urban land acres (time-varying with year)
    6. cbsa_defs.csv         — metro/micro status and CBSA codes (time-invariant)

Derived variables:
    - county_id = state_fips + county_fips (for county fixed effects)
    - density = (population + employment) / urban_land_acres
    - property_value_per_acre = deflated_agg_property_value / urban_land_acres
    - per_capita_municipal_govts = (municipal_count / population) * 1000
    - per_capita_special_districts = (special_district_count / population) * 1000
    - poverty_rate = poverty_count / poverty_universe
    - pct_under_18 = pop_under_18 / population
    - pct_65_plus = pop_65_plus / population
    - per_capita_{expenditure} = deflated({expenditure} * 1000) / population
    - per_capita_local_tax_revenue = deflated(local_tax_revenue * 1000) / population
    - per_capita_intergov_revenue = deflated(intergov_revenue * 1000) / population

CPI deflation:
    All dollar-denominated amounts are deflated to CPI_BASE_YEAR (2022) real
    dollars BEFORE computing per-capita or per-acre ratios.
    deflator = CPI_U[CPI_BASE_YEAR] / CPI_U[row_year]

Filters:
    - Keep only metro counties (inner join with cbsa_defs)
    - Drop rows where population = 0
    - Drop rows where urban_land_acres = 0
    - Do NOT drop zero expenditures (handled per-spec in regression step)
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Any

import pandas as pd

# Ensure project root is importable for config
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import CPI_U, CPI_BASE_YEAR, STATES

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

# All dollar-denominated columns that need CPI deflation
# (these are the raw columns from gov_finance.csv, stored in THOUSANDS)
DOLLAR_COLS_FINANCE: list[str] = EXPENDITURE_CATEGORIES + REVENUE_CATEGORIES

# Dollar-denominated column from demographics (NOT in thousands)
DOLLAR_COL_PROPERTY: str = "agg_property_value"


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

    # 5. Land area (now time-varying WITH year column)
    df = pd.read_csv(
        raw_dir / "land_area.csv",
        dtype={"state_fips": str, "county_fips": str},
    )
    df["year"] = df["year"].astype(int)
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

    Time-varying sources (demographics, employment, finance, org, land) are
    merged on (state_fips, county_fips, year).

    Time-invariant sources (cbsa) are merged on (state_fips, county_fips).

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

    # Merge land area (NOW time-varying, on year keys)
    panel = panel.merge(
        sources["land"],
        on=merge_keys_year,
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


def _apply_cpi_deflation(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Apply CPI deflation to all dollar-denominated columns.

    Finance columns are in THOUSANDS -- they are multiplied by 1000 first,
    then deflated. Property value (agg_property_value) is in actual dollars.

    The deflation converts nominal dollars to real CPI_BASE_YEAR dollars:
        deflator = CPI_U[CPI_BASE_YEAR] / CPI_U[year]

    Parameters
    ----------
    panel : DataFrame
        Merged panel with raw dollar amounts.

    Returns
    -------
    DataFrame with deflated dollar amounts.
    """
    df = panel.copy()

    # Compute deflator for each row based on its year
    df["_deflator"] = df["year"].map(
        lambda yr: CPI_U[CPI_BASE_YEAR] / CPI_U[yr]
    )

    # 1. Finance columns: multiply by 1000 (convert from thousands) then deflate
    for col in DOLLAR_COLS_FINANCE:
        df[col] = df[col] * 1000 * df["_deflator"]

    # 2. Property value: already in actual dollars, just deflate
    df[DOLLAR_COL_PROPERTY] = df[DOLLAR_COL_PROPERTY] * df["_deflator"]

    # Drop the temporary deflator column
    df = df.drop(columns=["_deflator"])

    return df


def construct_variables(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Construct all derived variables on the merged panel.

    The order of operations is:
    1. CPI deflation (finance amounts * 1000, then deflate; property value deflate)
    2. county_id
    3. Density and property value per acre (using deflated property value)
    4. Per capita government counts
    5. Demographic rates (poverty, age shares)
    6. Per capita expenditures and revenue (using deflated amounts)
    7. Time fixed effects
    8. State fixed effects

    Parameters
    ----------
    panel : DataFrame
        Output of merge_panel().

    Returns
    -------
    DataFrame with derived variables added.
    """
    # Apply CPI deflation FIRST (before any per-capita or per-acre calculations)
    df = _apply_cpi_deflation(panel)

    # -- County ID (for county fixed effects) --
    df["county_id"] = df["state_fips"] + df["county_fips"]

    # -- Density --
    df["density"] = (df["population"] + df["employment"]) / df["urban_land_acres"]

    # -- Property value per acre (already deflated) --
    df["property_value_per_acre"] = df["agg_property_value"] / df["urban_land_acres"]

    # -- Per capita government counts (per 1000 population) --
    df["per_capita_municipal_govts"] = (df["municipal_count"] / df["population"]) * 1000
    df["per_capita_special_districts"] = (df["special_district_count"] / df["population"]) * 1000

    # -- Demographic rates --
    df["poverty_rate"] = df["poverty_count"] / df["poverty_universe"]
    df["pct_under_18"] = df["pop_under_18"] / df["population"]
    df["pct_65_plus"] = df["pop_65_plus"] / df["population"]

    # -- Per capita expenditures (amounts already deflated and in actual dollars) --
    for cat in EXPENDITURE_CATEGORIES:
        df[f"per_capita_{cat}"] = df[cat] / df["population"]

    # -- Per capita revenue (amounts already deflated and in actual dollars) --
    for rev in REVENUE_CATEGORIES:
        df[f"per_capita_{rev}"] = df[rev] / df["population"]

    # -- Time fixed effects: year_2017 and year_2022 (2012 is reference) --
    df["year_2017"] = (df["year"] == 2017).astype(int)
    df["year_2022"] = (df["year"] == 2022).astype(int)

    # -- State fixed effects (TX = "48" omitted as reference) --
    state_fips_values = sorted(STATES.values())
    omitted_state = "48"  # Texas
    for sfips in state_fips_values:
        if sfips != omitted_state:
            df[f"state_{sfips}"] = (df["state_fips"] == sfips).astype(int)

    return df


def apply_filters(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Apply analysis filters to the panel.

    Removes:
    - Rows where population = 0 (cannot compute per capita)
    - Rows where urban_land_acres = 0 (cannot compute density)

    Does NOT remove:
    - Rows with zero expenditures (handled per-spec in regression step)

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

    # -- Balanced panel indicator (must be after filtering) --
    county_year_counts = df.groupby("county_id")["year"].nunique()
    balanced_counties = county_year_counts[county_year_counts == 3].index
    df["in_balanced_panel"] = df["county_id"].isin(balanced_counties)
    logger.info(
        "Balanced panel: %d of %d counties appear in all 3 years",
        len(balanced_counties),
        df["county_id"].nunique(),
    )

    # -- Static UA vintage columns (2020 UA for all years, must be after filtering) --
    static_land = df[df["year"] == 2022].set_index("county_id")["urban_land_acres"]
    df["urban_land_acres_static"] = df["county_id"].map(static_land)
    df["density_static"] = (df["population"] + df["employment"]) / df["urban_land_acres_static"]
    df["property_value_per_acre_static"] = df["agg_property_value"] / df["urban_land_acres_static"]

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
