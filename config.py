"""
Configuration for Urban Sprawl Replication Project.

Contains FIPS codes, Census API variable mappings, expenditure item codes,
and path constants used throughout the pipeline.
"""

import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Census API key (set via environment variable)
# ---------------------------------------------------------------------------
CENSUS_API_KEY: str = os.environ.get("CENSUS_API_KEY", "")

# ---------------------------------------------------------------------------
# 14 fast-growing US states used in the analysis (abbreviation -> FIPS code)
# ---------------------------------------------------------------------------
STATES: dict[str, str] = {
    "AZ": "04",
    "CA": "06",
    "CO": "08",
    "FL": "12",
    "GA": "13",
    "ID": "16",
    "NV": "32",
    "NM": "35",
    "NC": "37",
    "OR": "41",
    "TN": "47",
    "TX": "48",
    "UT": "49",
    "WA": "53",
}

# ---------------------------------------------------------------------------
# Census of Governments: Expenditure item codes
#
# These map the 12 dependent-variable categories from Table 4 of
# Carruthers & Ulfarsson (2003) to Census of Governments Individual Unit
# Finance file item codes.
#
# Item code reference:
#   https://www2.census.gov/programs-surveys/gov-finances/technical-documentation/
# ---------------------------------------------------------------------------
EXPENDITURE_ITEM_CODES: dict[str, list[str]] = {
    # Total direct expenditure = all current ops (E) + capital outlay (F, G) +
    # interest (I) + assistance (J) + insurance (X, Y).
    # We sum ALL non-intergovernmental codes found in the file.
    # This is a special aggregation handled in code rather than by listing
    # every possible item code. We mark it with a sentinel list.
    "total_direct":          ["__TOTAL_DIRECT__"],

    # Capital outlay = construction (F) + other capital outlay (G)
    "capital_facilities":    ["__CAPITAL_OUTLAY__"],

    # Function-specific: E## (current ops) + F## (construction) + G## (other capital)
    "roadways":              ["E44", "F44", "G44", "E45", "F45", "G45"],
    "other_transportation":  ["E01", "F01", "G01", "E60", "F60", "G60",
                              "E87", "F87", "G87", "E94", "F94", "G94"],
    "sewerage":              ["E80", "F80", "G80"],
    "trash_collection":      ["E81", "F81", "G81"],
    "housing_community_dev": ["E50", "F50", "G50"],
    "police_protection":     ["E62", "F62", "G62"],
    "fire_protection":       ["E24", "F24", "G24"],
    "parks_recreation":      ["E61", "F61", "G61"],
    "education":             ["E12", "F12", "G12"],
    "libraries":             ["E52", "F52", "G52"],
}

# Revenue item codes used for control variables
# T01 = property tax; all T-codes = total taxes; B-codes = federal intergov;
# C-codes = state intergov; D-codes = local intergov
REVENUE_ITEM_CODES: dict[str, list[str]] = {
    "local_tax_revenue":         ["T01", "T09", "T10", "T11", "T12", "T13",
                                  "T14", "T15", "T16", "T19", "T20", "T21",
                                  "T22", "T23", "T24", "T25", "T27", "T28",
                                  "T29", "T40", "T41", "T50", "T51", "T53",
                                  "T99"],
    "intergov_revenue":          ["B01", "B21", "B22", "B30", "B42", "B46",
                                  "B50", "B59", "B79", "B80", "B89", "B91",
                                  "B92", "B93", "B94",
                                  "C21", "C30", "C42", "C46", "C50", "C79",
                                  "C80", "C89", "C91", "C92", "C93", "C94",
                                  "D21", "D30", "D42", "D46", "D50", "D79",
                                  "D80", "D89", "D91", "D92", "D93", "D94"],
}

# ---------------------------------------------------------------------------
# ACS (American Community Survey) 5-Year API variable codes
#
# API docs: https://api.census.gov/data/{year}/acs/acs5/variables.html
# ---------------------------------------------------------------------------
ACS_VARIABLES: dict[str, str] = {
    "population":            "B01003_001E",  # Total population
    "agg_property_value":    "B25082_001E",  # Aggregate value of owner-occupied housing
    "median_hh_income":      "B19013_001E",  # Median household income
    "housing_units":         "B25001_001E",  # Total housing units
    "poverty_universe":      "B17001_001E",  # Poverty status universe (total)
    "poverty_count":         "B17001_002E",  # Income below poverty level
    "pop_under_18":          "B09001_001E",  # Population under 18 years
}

# Male 65+ age cells (B01001_020E through B01001_025E)
ACS_MALE_65_PLUS: list[str] = [
    "B01001_020E", "B01001_021E", "B01001_022E",
    "B01001_023E", "B01001_024E", "B01001_025E",
]

# Female 65+ age cells (B01001_044E through B01001_049E)
ACS_FEMALE_65_PLUS: list[str] = [
    "B01001_044E", "B01001_045E", "B01001_046E",
    "B01001_047E", "B01001_048E", "B01001_049E",
]

# All 12 cells that sum to population 65+
ACS_65_PLUS_CELLS: list[str] = ACS_MALE_65_PLUS + ACS_FEMALE_65_PLUS

# ---------------------------------------------------------------------------
# The 12 expenditure categories (dependent variables in the regressions)
# ---------------------------------------------------------------------------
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

# ---------------------------------------------------------------------------
# Panel years — the 3 Census of Governments / ACS waves in our analysis
# ---------------------------------------------------------------------------
YEARS: list[int] = [2012, 2017, 2022]

COG_YEARS: list[int] = [2012, 2017, 2022]
ACS_YEARS: list[int] = [2012, 2017, 2022]

# ---------------------------------------------------------------------------
# CPI-U deflators (annual average, BLS series CUUR0000SA0)
# Used to convert nominal dollars to real dollars in CPI_BASE_YEAR terms.
# ---------------------------------------------------------------------------
CPI_U: dict[int, float] = {
    2012: 229.594,
    2017: 245.120,
    2022: 296.171,
}
CPI_BASE_YEAR: int = 2022

# ---------------------------------------------------------------------------
# Path constants
# ---------------------------------------------------------------------------
BASE_DIR: Path = Path(__file__).resolve().parent
DATA_DIR: Path = BASE_DIR / "data"
RAW_DIR: Path = DATA_DIR / "raw"
PROCESSED_DIR: Path = DATA_DIR / "processed"
FINAL_DIR: Path = DATA_DIR / "final"
FIXTURES_DIR: Path = DATA_DIR / "fixtures"
OUTPUT_DIR: Path = BASE_DIR / "output"
SCRIPTS_DIR: Path = BASE_DIR / "scripts"
TESTS_DIR: Path = BASE_DIR / "tests"

# ---------------------------------------------------------------------------
# Census API base URLs
# ---------------------------------------------------------------------------
ACS_API_BASE: str = "https://api.census.gov/data/{year}/acs/acs5"
CBP_API_BASE: str = "https://api.census.gov/data/{year}/cbp"
COG_FINANCE_BASE: str = (
    "https://www2.census.gov/programs-surveys/gov-finances/"
)

# Direct download URLs for the Individual Unit Finance files
COG_FINANCE_URLS: dict[int, str] = {
    2012: (
        "https://www2.census.gov/programs-surveys/gov-finances/datasets/"
        "2012/public-use-datasets/2012_Individual_Unit_File.zip"
    ),
    2017: (
        "https://www2.census.gov/programs-surveys/gov-finances/datasets/"
        "2017/public-use-datasets/2017_Individual_Unit_File.zip"
    ),
    2022: (
        "https://www2.census.gov/programs-surveys/gov-finances/tables/"
        "2022/2022_Individual_Unit_File.zip"
    ),
}

# Known filenames inside each year's zip archive
COG_FINANCE_DATA_FILES: dict[int, str] = {
    2012: "2012FinEstDAT_09302015modp_pu.txt",
    2017: "2017FinEstDAT_06122023modp_pu.txt",
    2022: "2022_Individual_Unit_File/2022FinEstDAT_06052025modp_pu.txt",
}

# Prefixes that indicate direct expenditure item codes (non-intergovernmental)
DIRECT_EXPENDITURE_PREFIXES: list[str] = [
    "E", "F", "G", "I", "J", "X", "Y",
]

# Prefixes that indicate capital outlay item codes
CAPITAL_OUTLAY_PREFIXES: list[str] = ["F", "G"]

# ---------------------------------------------------------------------------
# Census of Governments Organization (Government Units Survey) URLs
#
# These are Excel files containing one record per government unit.
# Each file has sheets: General Purpose, Special District, School District.
# Relevant columns: FIPS_STATE, FIPS_COUNTY, UNIT_TYPE
# Government types: 1=County, 2=Municipal, 3=Township, 4=Special District, 5=School District
# ---------------------------------------------------------------------------
COG_ORG_URLS: dict[int, str] = {
    2012: (
        "https://www2.census.gov/programs-surveys/gus/datasets/"
        "2012/govt_units_2012.zip"
    ),
    2017: (
        "https://www2.census.gov/programs-surveys/gus/datasets/"
        "2017/govt_units_2017.ZIP"
    ),
    2022: (
        "https://www2.census.gov/programs-surveys/gus/datasets/"
        "2022/govt_units_2022.ZIP"
    ),
}

# Known filenames inside each year's organization zip archive
COG_ORG_DATA_FILES: dict[int, str] = {
    2012: "Govt_Units_2012_Final.xlsx",
    2017: "Govt_Units_2017_Final.xlsx",
    2022: "Govt_Units_2022_Final.xlsx",
}

# Column name mappings that differ between 2017 and 2022 organization files
# 2017 uses NAME, STATE_AB; 2022 uses UNIT_NAME, STATE, CENSUS_ID_GIDID
COG_ORG_COLUMN_MAP: dict[int, dict[str, str]] = {
    2012: {
        "name": "NAME",
        "state_ab": "STATE_AB",
        "census_id": "CENSUS_ID",
    },
    2017: {
        "name": "NAME",
        "state_ab": "STATE_AB",
        "census_id": "CENSUS_ID",
    },
    2022: {
        "name": "UNIT_NAME",
        "state_ab": "STATE",
        "census_id": "CENSUS_ID_GIDID",
    },
}

# ---------------------------------------------------------------------------
# Urban Area / County Relationship Files and Gazetteer URLs
# ---------------------------------------------------------------------------
URBAN_RURAL_URL_2010: str = (
    "https://www2.census.gov/geo/docs/maps-data/data/rel/ua_county_rel_10.txt"
)

GAZETTEER_URL_2010: str = (
    "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/Gaz_counties_national.zip"
)

# Mapping of panel year to the UA vintage that should be used for land area
YEAR_TO_UA_VINTAGE: dict[int, int] = {
    2012: 2010,
    2017: 2010,
    2022: 2020,
}
