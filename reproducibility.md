# Reproducibility Guide

A comprehensive walkthrough for reproducing the entire Urban Sprawl Replication project from zero. This project was built by a non-academic researcher using [Claude Code](https://claude.ai/claude-code) and curiosity — every step is documented for full transparency and reproducibility.

---

## 1. Overview

This project is a modern replication of Carruthers & Ulfarsson (2003) "Urban Sprawl and the Cost of Public Services," published in the *Journal of Planning Education and Research*. The original paper analyzed how urban development patterns are associated with per capita public service costs across 283 metropolitan counties in 14 fast-growing US states, using 1982-1992 data.

This replication updates the analysis to 2012-2022 using Census Bureau data from the American Community Survey, County Business Patterns, Census of Governments, and Urban Area relationship files.

**Key finding:** The density-spending relationship is specification-sensitive. The original paper's negative density coefficients (higher density associated with lower costs) do not consistently replicate with modern data and alternative specifications.

**Produces:**
- Analysis panel: 1,148 county-year observations (394 unique counties: 393 in 2012/2017, 362 in 2022) across 3 waves
- 104 regressions: 72 main (12 expenditure categories x 6 specifications) + 32 robustness checks (4 categories x 2 specs x 4 checks)
- Interactive HTML dashboard with Plotly charts and comparison tables
- Methodology page documenting the full approach

---

## 2. Project Architecture

```
urban-sprawl-update/
├── config.py                        # Single source of truth: FIPS, URLs, CPI, item codes
├── CLAUDE.md                        # AI agent conventions and project rules
├── reproducibility.md               # This file
├── pyproject.toml                   # uv/Python dependencies
├── uv.lock                          # Locked dependency versions
├── urban-sprawl.pdf                 # Original paper (Carruthers & Ulfarsson 2003)
├── scripts/
│   ├── __init__.py
│   ├── 01_fetch_demographics.py     # Numbered entry point
│   ├── fetch_demographics.py        # Importable module
│   ├── 02_fetch_employment.py
│   ├── fetch_employment.py
│   ├── 03_fetch_gov_finance.py
│   ├── fetch_gov_finance.py
│   ├── 04_fetch_gov_org.py
│   ├── fetch_gov_org.py
│   ├── 05_fetch_land_area.py
│   ├── fetch_land_area.py
│   ├── 06_fetch_metro_defs.py
│   ├── fetch_metro_defs.py
│   ├── 10_build_panel.py            # Merge + variable construction
│   ├── build_panel.py
│   ├── 20_run_regressions.py        # 6-spec ladder + robustness
│   ├── run_regressions.py
│   ├── 30_build_dashboard.py        # Interactive HTML dashboard
│   ├── build_dashboard.py
│   └── build_methodology.py         # Static methodology page
├── tests/
│   ├── __init__.py
│   ├── conftest.py                  # Shared fixtures (sample DataFrames)
│   ├── test_fetch_demographics.py
│   ├── test_fetch_employment.py
│   ├── test_fetch_gov_finance.py
│   ├── test_fetch_gov_org.py
│   ├── test_fetch_land_area.py
│   ├── test_fetch_metro_defs.py
│   ├── test_build_panel.py
│   ├── test_run_regressions.py
│   ├── test_build_dashboard.py
│   └── test_build_methodology.py
├── data/
│   ├── raw/                         # Fetched CSV data from Census sources
│   ├── fixtures/                    # Small sample data for tests (no network)
│   ├── processed/                   # Intermediate outputs
│   └── final/                       # analysis_panel.parquet + regression_results.json
└── output/                          # dashboard.html + methodology.html
```

### Naming conventions

- **Numbered scripts** (`01_fetch_demographics.py` through `30_build_dashboard.py`) are entry points. Run them with `uv run python scripts/XX_name.py`.
- **Un-numbered scripts** (`fetch_demographics.py`, `build_panel.py`, etc.) are importable modules containing the actual logic. The numbered scripts import from these.
- **Test files** mirror modules: `test_fetch_demographics.py` tests `fetch_demographics.py`, and so on.
- `config.py` lives at the project root, not inside `scripts/`.

---

## 3. Environment Setup

### Prerequisites

- Python 3.12 or higher
- `uv` package manager (https://docs.astral.sh/uv/)
- Census API key from https://api.census.gov/data/key_signup.html

### Installation

```bash
# Install uv if not already present
curl -LsSf https://astral.sh/uv/install.sh | sh

# Clone/enter the project
cd urban-sprawl-update

# Install all dependencies from pyproject.toml
uv sync
```

### Environment variable

Set the Census API key before running any fetch scripts:

```bash
export CENSUS_API_KEY=your_key_here
```

Never hard-code the API key in source files. The key is read from the environment in `config.py`:

```python
CENSUS_API_KEY: str = os.environ.get("CENSUS_API_KEY", "")
```

### Running commands

Always use `uv run` -- never system Python or `pip`:

```bash
uv run python scripts/01_fetch_demographics.py   # Run a script
uv run pytest tests/ -v                           # Run all tests
uv run pytest tests/test_build_panel.py -v        # Run one test file
uv add some-package                               # Add a dependency
```

---

## 4. Config Reference

`config.py` is the single source of truth for all project constants. Every script imports from it.

### STATES dict

14 fast-growing US states used in the analysis (abbreviation to FIPS code):

| State | FIPS | State | FIPS | State | FIPS |
|-------|------|-------|------|-------|------|
| AZ    | 04   | GA    | 13   | NC    | 37   |
| CA    | 06   | ID    | 16   | OR    | 41   |
| CO    | 08   | NV    | 32   | TN    | 47   |
| FL    | 12   | NM    | 35   | TX    | 48   |
|       |      |       |      | UT    | 49   |
|       |      |       |      | WA    | 53   |

### EXPENDITURE_ITEM_CODES

Maps 12 expenditure categories to Census of Governments item codes:

| Category | Item Codes | Notes |
|----------|-----------|-------|
| `total_direct` | `__TOTAL_DIRECT__` sentinel | Special aggregation of all E/F/G/I/J/X/Y prefixes |
| `capital_facilities` | `__CAPITAL_OUTLAY__` sentinel | All F and G prefix codes |
| `roadways` | E44, F44, G44, E45, F45, G45 | Highways + streets |
| `other_transportation` | E01, F01, G01, E60, F60, G60, E87, F87, G87, E94, F94, G94 | Transit, airports, ports |
| `sewerage` | E80, F80, G80 | |
| `trash_collection` | E81, F81, G81 | |
| `housing_community_dev` | E50, F50, G50 | |
| `police_protection` | E62, F62, G62 | |
| `fire_protection` | E24, F24, G24 | |
| `parks_recreation` | E61, F61, G61 | |
| `education` | E12, F12, G12 | |
| `libraries` | E52, F52, G52 | |

Item code prefix meanings: E = current operations, F = construction, G = other capital outlay, I = interest, J = assistance, X/Y = insurance.

### REVENUE_ITEM_CODES

Two revenue categories used as control variables:

- `local_tax_revenue`: T01 (property tax) + all other T-codes (sales, income, license, etc.)
- `intergov_revenue`: B-codes (federal), C-codes (state), D-codes (local intergovernmental)

### ACS_VARIABLES

Census API variable codes for demographics:

| Variable | API Code | Description |
|----------|----------|-------------|
| `population` | B01003_001E | Total population |
| `agg_property_value` | B25082_001E | Aggregate value of owner-occupied housing |
| `median_hh_income` | B19013_001E | Median household income |
| `housing_units` | B25001_001E | Total housing units |
| `poverty_universe` | B17001_001E | Poverty status total |
| `poverty_count` | B17001_002E | Below poverty level |
| `pop_under_18` | B09001_001E | Population under 18 |

Population 65+ is computed by summing 12 cells: B01001_020E through B01001_025E (male 65+) and B01001_044E through B01001_049E (female 65+).

### CPI-U deflators

```python
CPI_U = {2012: 229.594, 2017: 245.120, 2022: 296.171}
CPI_BASE_YEAR = 2022
```

Deflator formula: `CPI_U[2022] / CPI_U[year]`

- 2012: 296.171 / 229.594 = 1.2900
- 2017: 296.171 / 245.120 = 1.2083
- 2022: 1.0000 (base year)

### Path constants

```python
BASE_DIR = Path(__file__).resolve().parent      # Project root
DATA_DIR = BASE_DIR / "data"
RAW_DIR  = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
FINAL_DIR = DATA_DIR / "final"
FIXTURES_DIR = DATA_DIR / "fixtures"
OUTPUT_DIR = BASE_DIR / "output"
SCRIPTS_DIR = BASE_DIR / "scripts"
TESTS_DIR = BASE_DIR / "tests"
```

### API URLs

```python
ACS_API_BASE = "https://api.census.gov/data/{year}/acs/acs5"
CBP_API_BASE = "https://api.census.gov/data/{year}/cbp"
```

### COG_FINANCE_URLS

Year-specific download URLs for Census of Governments Individual Unit Finance files:

- 2012: `https://www2.census.gov/programs-surveys/gov-finances/datasets/2012/public-use-datasets/2012_Individual_Unit_File.zip`
- 2017: `https://www2.census.gov/programs-surveys/gov-finances/datasets/2017/public-use-datasets/2017_Individual_Unit_File.zip`
- 2022: `https://www2.census.gov/programs-surveys/gov-finances/tables/2022/2022_Individual_Unit_File.zip`

### COG_ORG_URLS

Year-specific URLs for Government Units Survey Excel files (zip archives containing `Govt_Units_YYYY_Final.xlsx`).

### YEAR_TO_UA_VINTAGE

Maps panel years to the Urban Area vintage used for land area data:

```python
YEAR_TO_UA_VINTAGE = {2012: 2010, 2017: 2010, 2022: 2020}
```

### How to extend

- **Add states:** Add entries to the `STATES` dict in `config.py`.
- **Add expenditure categories:** Add item code mappings to `EXPENDITURE_ITEM_CODES` and add the category name to the `EXPENDITURE_CATEGORIES` list.
- **Change years:** Update the `YEARS`, `COG_YEARS`, and `ACS_YEARS` lists, add CPI values to `CPI_U`, add finance/org URLs, and update `YEAR_TO_UA_VINTAGE`.

---

## 5. Data Pipeline (Step by Step)

Run scripts in order. Each script writes to `data/raw/`, and the panel builder merges everything.

### 01_fetch_demographics.py / fetch_demographics.py

**Purpose:** Fetches ACS 5-Year data via Census API for all 14 states and 3 years.

**Variables fetched:** Population, aggregate property value, median household income, housing units, poverty counts, age composition (under 18, 65+).

**Output:** `data/raw/acs_demographics.csv`

**Gotcha:** The Census API returns all values as strings. They must be converted to numeric types. Some values may be returned as negative numbers (Census suppression flags) and need to be handled.

```bash
uv run python scripts/01_fetch_demographics.py
```

### 02_fetch_employment.py / fetch_employment.py

**Purpose:** Fetches County Business Patterns employment data via Census API.

**Output:** `data/raw/cbp_employment.csv`

**Gotcha:** The 2012 CBP API uses `NAICS2012=00` for all-industry totals, while 2017 and 2022 use `NAICS2017=00`. The script must handle this year-specific parameter.

```bash
uv run python scripts/02_fetch_employment.py
```

### 03_fetch_gov_finance.py / fetch_gov_finance.py

**Purpose:** Downloads Census of Governments Individual Unit files (fixed-width format) as zip archives. Parses item codes, maps government units to counties, and aggregates expenditures and revenues by county-year.

**Output:** `data/raw/gov_finance.csv`

**Gotchas:**
- **Amounts are in THOUSANDS.** Raw values must be multiplied by 1000 during panel construction (not here -- this script stores the raw thousands).
- **2012 uses 14-character government IDs** (not the standard 12-character format). This requires the `Fin_GID_2012.txt` crosswalk file to map government IDs to FIPS codes.
- Each year has a different filename inside the zip (specified in `COG_FINANCE_DATA_FILES`).
- `total_direct` and `capital_facilities` use sentinel values (`__TOTAL_DIRECT__`, `__CAPITAL_OUTLAY__`) and are computed by summing all item codes with the relevant prefixes (E/F/G/I/J/X/Y for total direct; F/G for capital outlay).

```bash
uv run python scripts/03_fetch_gov_finance.py
```

### 04_fetch_gov_org.py / fetch_gov_org.py

**Purpose:** Downloads Government Units Survey Excel files. Counts the number of municipal governments (type 2) and special districts (type 4) per county.

**Output:** `data/raw/gov_org.csv`

**Gotcha:** Column names differ across years. 2012/2017 use `NAME`, `STATE_AB`, `CENSUS_ID`, while 2022 uses `UNIT_NAME`, `STATE`, `CENSUS_ID_GIDID`. The `COG_ORG_COLUMN_MAP` in config handles these mappings.

```bash
uv run python scripts/04_fetch_gov_org.py
```

### 05_fetch_land_area.py / fetch_land_area.py

**Purpose:** Fetches UA-County relationship files (2010 and 2020 vintages) and Gazetteer files to compute urbanized land area and total land area per county. Uses `YEAR_TO_UA_VINTAGE` to assign each panel year to the correct UA vintage.

**Output:** `data/raw/land_area.csv` (with a `year` column -- time-varying)

**Gotchas:**
- **2010 file is comma-delimited; 2020 file is pipe-delimited**, and they have different column names.
- Output includes one row per county per year (not per county alone), because different panel years use different UA vintages.

```bash
uv run python scripts/05_fetch_land_area.py
```

### 06_fetch_metro_defs.py / fetch_metro_defs.py

**Purpose:** Downloads the CBSA delineation file from OMB. Identifies which counties are in metropolitan statistical areas.

**Output:** `data/raw/cbsa_defs.csv`

**Note:** Uses 2023 CBSA delineations applied uniformly to all panel years. Counties are not reclassified across years.

```bash
uv run python scripts/06_fetch_metro_defs.py
```

### 10_build_panel.py / build_panel.py

**Purpose:** Merges all 6 raw data sources into a single analysis-ready panel dataset. Constructs all derived variables needed for the semilog regressions.

**Key operations (in order):**

1. Load all 6 CSV files from `data/raw/`
2. Merge time-varying sources (demographics, employment, finance, org, land) on `(state_fips, county_fips, year)`
3. Inner join with CBSA definitions on `(state_fips, county_fips)` to keep only metro counties
4. **CPI deflation BEFORE per-capita computation:**
   - Finance columns (expenditure + revenue): multiply by 1000, then multiply by deflator
   - Property value: already in actual dollars, just multiply by deflator
5. Construct derived variables: county_id, density, property_value_per_acre, per_capita rates, demographic rates
6. Add state fixed effects (13 dummies, TX/48 omitted) and year fixed effects (year_2017, year_2022; 2012 omitted)
7. Filter: drop rows with population=0 or urban_land_acres=0
8. Add robustness columns: balanced panel indicator, static UA vintage columns (computed after filtering so the balanced panel flag reflects the final sample)

**Output:** `data/final/analysis_panel.parquet` (1,148 rows, 74 columns)

```bash
uv run python scripts/10_build_panel.py
```

### 20_run_regressions.py / run_regressions.py

**Purpose:** Runs the 6-specification ladder across all 12 expenditure categories (72 regressions), plus 32 robustness checks.

**Key operations:**

1. Load panel from `data/final/analysis_panel.parquet`
2. For each category x spec combination:
   - Build regression DataFrame (apply DV transform, construct RHS, add FE dummies)
   - Run OLS via `statsmodels` with appropriate SE type (HC1 or clustered)
   - Extract coefficients, SEs, t-stats, p-values, R-squared, N, standardized effects
3. Compute zero counts per category
4. Run 4 robustness checks x 4 categories x 2 specs = 32 regressions
5. Package all results with spec definitions, original paper comparison, and metadata

**Output:** `data/final/regression_results.json`

```bash
uv run python scripts/20_run_regressions.py
```

### 30_build_dashboard.py / build_dashboard.py

**Purpose:** Generates an interactive HTML dashboard with Plotly charts. Loads `regression_results.json` and produces a self-contained HTML file.

**Dashboard sections:**
- Summary statistics grid
- Specification ladder comparison table (core deliverable)
- Density coefficient bar chart (Original vs Updated, with 95% CI error bars)
- Standardized effects (+1 SD density change)
- Zero-value expenditure counts table
- Original vs Updated coefficient comparison (all 8 variables, color-coded)
- Robustness checks (4 checks, interactive dropdown)
- Key findings narrative

**Output:** `output/dashboard.html`

```bash
uv run python scripts/30_build_dashboard.py
```

**Note on methodology page:** `build_methodology.py` generates `output/methodology.html` as a static reference page. It is invoked as part of the dashboard build or can be run independently.

---

## 6. Panel Schema

The analysis panel (`data/final/analysis_panel.parquet`) contains approximately 74 columns, grouped as follows:

### Identifiers (6 columns)

| Column | Type | Description |
|--------|------|-------------|
| `state_fips` | str | 2-digit state FIPS code (e.g., "06" for CA) |
| `county_fips` | str | 3-digit county FIPS code |
| `year` | int | Panel year (2012, 2017, or 2022) |
| `county_id` | str | Concatenation of state_fips + county_fips (5 digits) |
| `county_name` | str | County name |
| `state_name` | str | State name or abbreviation |

### Per-capita expenditures (12 columns)

`per_capita_{category}` for each of the 12 expenditure categories. Units: real 2022 dollars per person.

Categories: `total_direct`, `capital_facilities`, `roadways`, `other_transportation`, `sewerage`, `trash_collection`, `housing_community_dev`, `police_protection`, `fire_protection`, `parks_recreation`, `education`, `libraries`.

### Per-capita revenue (2 columns)

| Column | Units |
|--------|-------|
| `per_capita_local_tax_revenue` | Real 2022 dollars per person |
| `per_capita_intergov_revenue` | Real 2022 dollars per person |

### Density and land (4 columns)

| Column | Definition |
|--------|-----------|
| `density` | (population + employment) / urban_land_acres |
| `urban_land_acres` | Urbanized land area in acres (time-varying by UA vintage) |
| `total_land_area_sqmi` | Total county land area in square miles |
| `pct_urbanized` | Fraction of county land that is urbanized |

### Demographics (5 columns)

| Column | Definition |
|--------|-----------|
| `population` | Total county population |
| `employment` | County employment (CBP reference week) |
| `poverty_rate` | poverty_count / poverty_universe (0 to 1) |
| `pct_under_18` | pop_under_18 / population (0 to 1) |
| `pct_65_plus` | pop_65_plus / population (0 to 1) |

### Property (2 columns)

| Column | Definition |
|--------|-----------|
| `agg_property_value` | Aggregate value of owner-occupied housing (real 2022 dollars) |
| `property_value_per_acre` | agg_property_value / urban_land_acres (real 2022 dollars per urban acre) |

### Governance (5 columns)

| Column | Definition |
|--------|-----------|
| `municipal_count` | Number of municipal governments in the county |
| `special_district_count` | Number of special districts in the county |
| `per_capita_municipal_govts` | (municipal_count / population) * 1000 |
| `per_capita_special_districts` | (special_district_count / population) * 1000 |
| `central_city` | 1 if county contains a CBSA principal city, 0 otherwise |

### State fixed effect dummies (13 columns)

`state_04`, `state_06`, `state_08`, `state_12`, `state_13`, `state_16`, `state_32`, `state_35`, `state_37`, `state_41`, `state_47`, `state_49`, `state_53`

Texas (`state_48`) is omitted as the reference category.

### Year fixed effect dummies (2 columns)

| Column | Definition |
|--------|-----------|
| `year_2017` | 1 if year == 2017, else 0 |
| `year_2022` | 1 if year == 2022, else 0 |

2012 is omitted as the reference period.

### Robustness columns (varies)

| Column | Definition |
|--------|-----------|
| `in_balanced_panel` | bool: True if county appears in all 3 years |
| `urban_land_acres_static` | Urban land acres using 2020 UA vintage for all years |
| `density_static` | (population + employment) / urban_land_acres_static |
| `property_value_per_acre_static` | agg_property_value / urban_land_acres_static |

---

## 7. Regression Engine

### SPEC_CONFIGS

The `SPEC_CONFIGS` dict in `run_regressions.py` defines the 6-specification ladder. Each entry has:

```python
SPEC_CONFIGS = {
    "spec_1": {
        "description": "Baseline: State FE, HC1 SE, ln(y) drop zeros, with revenue",
        "fe_type": "state",        # "state" or "county"
        "se_type": "HC1",          # "HC1" or "cluster"
        "dv_transform": "ln",      # "ln" (drop zeros) or "log1p" (keep zeros)
        "revenue_included": True,  # Include per_capita_local_tax_revenue + per_capita_intergov_revenue
        "extra_controls": False,   # Include poverty_rate, pct_under_18, pct_65_plus
    },
    # ... spec_2 through spec_6
}
```

| Spec | FE | SE | DV | Revenue | Extra Controls | Purpose |
|------|-----|------|------|---------|----------------|---------|
| 1 | State | HC1 | ln(y) | Yes | No | Baseline (matches original paper) |
| 2 | County | Cluster | ln(y) | Yes | No | County FE absorbs time-invariant confounders |
| 3 | County | Cluster | ln(y) | Yes | Yes | Adds demographic need/demand controls |
| 4 | County | Cluster | ln(1+y) | Yes | Yes | Keeps zero-expenditure observations |
| 5 | County | Cluster | ln(y) | No | Yes | Revenue exogeneity test |
| 6 | State | HC1 | ln(y) | Yes | Yes | State FE with modern controls |

### Independent variables

- **BASE_VARS** (always included, all 6 specs): `density`, `urban_land_acres`, `property_value_per_acre`, `per_capita_municipal_govts`, `per_capita_special_districts`, `central_city`
- **REVENUE_VARS** (specs 1-4, 6): `per_capita_local_tax_revenue`, `per_capita_intergov_revenue`
- **EXTRA_CONTROL_VARS** (specs 3-6): `poverty_rate`, `pct_under_18`, `pct_65_plus`

### run_single_spec()

Takes the panel DataFrame, a category string, and a spec_id string. Steps:

1. Call `build_regression_df()` to prepare the regression DataFrame:
   - Apply DV transform: `ln` drops rows with per_capita <= 0, then takes `np.log`; `log1p` keeps all rows and uses `np.log1p`
   - Build RHS variable list from BASE_VARS + optionally REVENUE_VARS + optionally EXTRA_CONTROL_VARS
   - Add fixed effects: state dummies (pre-built columns) or county dummies (`pd.get_dummies` with `drop_first=True`)
   - Always add year dummies (`year_2017`, `year_2022`)
2. Fit OLS with `sm.add_constant(X)`:
   - HC1: `model.fit(cov_type="HC1")`
   - Cluster: `model.fit(cov_type="cluster", cov_kwds={"groups": county_id_array})`
3. Return dict with: coefficients, std_errors, t_stats, p_values, r_squared, r_squared_adj, n_obs, fe_type, se_type, dv_transform, standardized_effects

### build_full_output()

The top-level function that runs everything and packages the output:

1. `run_all_regressions(panel)` -- iterates categories x specs (72 regressions)
2. `compute_zero_counts(panel)` -- counts zero/non-positive per-capita values per category
3. `run_robustness_checks(panel)` -- 4 checks x 4 categories x 2 specs = 32 regressions
4. Returns a dict with keys: `specs`, `results`, `original_coefficients`, `zero_counts`, `robustness`, `metadata`

### run_robustness_checks()

Runs 4 checks on 4 key categories (total_direct, roadways, sewerage, police_protection) using Specs 1 and 3:

1. **balanced_panel:** Filter to `in_balanced_panel == True`
2. **min_land_threshold:** Exclude rows where `urban_land_acres < 640` (1 square mile)
3. **winsorized_density:** Clip density at 1st and 99th percentiles
4. **static_ua_vintage:** Replace density/land/property with static (2020 UA) versions

### How to add Spec 7

Add a new entry to `SPEC_CONFIGS`:

```python
"spec_7": {
    "description": "Your new specification description",
    "fe_type": "county",
    "se_type": "cluster",
    "dv_transform": "ln",
    "revenue_included": True,
    "extra_controls": True,
},
```

It will automatically be included in `run_all_regressions()` since that function iterates over all keys in `SPEC_CONFIGS`.

### How to add a new robustness check

Add a new block in `run_robustness_checks()` following the pattern of existing checks: create a subset of the panel, then call `_run_specs(subset)` which runs the `ROBUSTNESS_SPECS` x `ROBUSTNESS_CATEGORIES` grid.

---

## 8. HTML Generation

The project uses two distinct patterns for HTML generation:

### Raw string pattern (methodology page)

Used by `build_methodology.py`:

```python
_METHODOLOGY_HTML = r"""<!DOCTYPE html>
<html lang="en">
...
</html>"""
```

- The `r"""..."""` raw string means no Python interpolation occurs.
- Single curly braces `{` and `}` are used directly for CSS and JavaScript.
- The HTML content is completely static -- no data injection.
- The function `generate_methodology_html()` simply returns `_METHODOLOGY_HTML`.

### F-string pattern (dashboard)

Used by `build_dashboard.py`:

```python
html = f"""<!DOCTYPE html>
<html lang="en">
...
var comparisonTableData = {comparison_table_json};
...
</html>"""
```

- **Double braces `{{` and `}}` are required** for all CSS and JavaScript curly braces. Python f-strings use `{` and `}` for interpolation, so literal braces must be escaped.
- Data is serialized to JSON strings (e.g., `json.dumps(data, indent=2)`) and injected into `<script>` blocks.
- Helper functions build data structures from the regression results before injection.

### Shared design system

Both HTML pages use the same visual design:

- **Fonts:** Newsreader (headings), Outfit (body text), JetBrains Mono (code/numbers). Loaded from Google Fonts.
- **CSS variables:** `--bg`, `--ink`, `--accent`, `--card`, `--border`, etc. defined in `:root`.
- **Layout:** Card-based with consistent border radius, shadows, and spacing.
- **Color coding:** Green (match-sig), yellow/amber (match-insig), red (flipped) for coefficient comparisons.

### Test constraints for HTML pages

Tests verify:
- All expected section IDs are present in the HTML
- Links work (e.g., dashboard links to methodology and vice versa)
- Pages are self-contained: no external CSS/JS dependencies except Google Fonts
- File size is reasonable (not suspiciously small)
- Valid HTML structure (`<html>`, `<head>`, `<body>` tags present)

---

## 9. Testing Patterns

### TDD workflow

For every module:

1. Write tests first in `tests/test_<module>.py`
2. Create test fixtures in `data/fixtures/` (small sample data, no network needed)
3. Implement the module in `scripts/<module>.py`
4. Verify: `uv run pytest tests/test_<module>.py -v`

### conftest.py

The `tests/conftest.py` file provides shared pytest fixtures used across multiple test files, including sample panel DataFrames with realistic column structures.

### Mocking external calls

Fetch scripts make network requests (Census API calls, file downloads). Tests mock these with `pytest-mock`:

```python
def test_fetch_demographics(mocker):
    mocker.patch("scripts.fetch_demographics.requests.get", return_value=mock_response)
    # ... test the parsing logic without hitting the network
```

### Testing HTML pages

Both the dashboard and methodology page have dedicated test files that verify:

- Section IDs are present (e.g., `id="spec-ladder-section"`, `id="original-study"`)
- Internal links reference correct targets
- No external CSS/JS dependencies (except font imports)
- File size is above a minimum threshold
- Valid HTML structure

### Running tests

```bash
# All tests
uv run pytest tests/ -v

# Single module
uv run pytest tests/test_build_panel.py -v

# With output on failure
uv run pytest tests/ -v --tb=short
```

The full test suite contains 393 tests.

---

## 10. Common Pitfalls

### F-string brace escaping

The dashboard uses Python f-strings. All JavaScript and CSS curly braces must be doubled:

```python
# WRONG -- will crash with KeyError
html = f"""
<style>
  .card { background: white; }
</style>
"""

# CORRECT
html = f"""
<style>
  .card {{ background: white; }}
</style>
"""
```

The methodology page avoids this entirely by using a raw string (`r"""..."""`).

### Causal language

Always use associational language: "associated with," "correlated with," "conditional on." Never use "causes," "reduces," "increases," or other causal verbs. All results are conditional correlations, not causal estimates.

### System Python

Never use `pip`, `python`, or system Python directly. Always use `uv run`:

```bash
# WRONG
python scripts/10_build_panel.py
pip install pandas

# CORRECT
uv run python scripts/10_build_panel.py
uv add pandas
```

### CPI order-of-operations

Deflation must happen BEFORE per-capita computation. The `_apply_cpi_deflation()` function in `build_panel.py` handles this:

1. Multiply finance columns by 1000 (convert from thousands)
2. Multiply by deflator (`CPI_U[2022] / CPI_U[year]`)
3. THEN compute per-capita by dividing by population

If you reverse steps 2 and 3, per-capita amounts in earlier years will be systematically understated.

### Government finance amounts

Raw values in the Census of Governments Individual Unit files are recorded in THOUSANDS of dollars. The panel builder multiplies by 1000 during CPI deflation. Do not multiply again elsewhere.

### Static CBSA definitions

The 2023 OMB CBSA delineations are applied uniformly to all panel years. Counties that gained or lost metropolitan status between 2012 and 2022 are not reclassified. This is a known limitation.

### Revenue endogeneity

Per capita local tax revenue and intergovernmental revenue are jointly determined with expenditure through the budget identity. Including them as RHS controls creates endogeneity. Spec 5 tests sensitivity by excluding them. Do not interpret revenue coefficients causally.

### Zero-expenditure handling

- `ln(y)` (Specs 1-3, 5-6): Drops all rows where per_capita_expenditure <= 0 for that category. This changes the sample size across categories.
- `ln(1+y)` (Spec 4): Keeps all observations, including zeros. Important for categories with many zeros (e.g., Other Transportation at ~17.9%).

### 2012 finance IDs

The 2012 Census of Governments finance file uses 14-character government IDs instead of the standard 12-character format. The `Fin_GID_2012.txt` crosswalk file maps these to standard FIPS codes. Without this crosswalk, 2012 finance data cannot be properly linked to counties.

### 2012 CBP

The 2012 County Business Patterns API requires `NAICS2012=00` for all-industry totals. Using `NAICS2017=00` (which works for 2017 and 2022) will return no data for 2012.

### UA file formats

- 2010 UA-County relationship file: **comma-delimited**, specific column names
- 2020 UA-County relationship file: **pipe-delimited**, different column names

The fetch_land_area module handles both formats. If adding a new UA vintage, verify the delimiter and column names before parsing.

### Time-varying land area

Urban land area is NOT constant across panel years:

- 2012 and 2017 use the **2010 UA vintage**
- 2022 uses the **2020 UA vintage**

This means density varies over time through both numerator changes (population + employment) and denominator changes (urban land area). Under county fixed effects, a time-invariant denominator would be absorbed, leaving no identifying variation from land area changes. The static UA vintage robustness check tests sensitivity to this choice.

---

## Full Reproduction Sequence

To reproduce the entire project from scratch:

```bash
# 1. Set up environment
export CENSUS_API_KEY=your_key_here
uv sync

# 2. Fetch all raw data (requires internet + API key)
uv run python scripts/01_fetch_demographics.py
uv run python scripts/02_fetch_employment.py
uv run python scripts/03_fetch_gov_finance.py
uv run python scripts/04_fetch_gov_org.py
uv run python scripts/05_fetch_land_area.py
uv run python scripts/06_fetch_metro_defs.py

# 3. Build the analysis panel
uv run python scripts/10_build_panel.py

# 4. Run all regressions
uv run python scripts/20_run_regressions.py

# 5. Build the dashboard and methodology page
uv run python scripts/30_build_dashboard.py

# 6. Verify with tests
uv run pytest tests/ -v

# 7. Open the dashboard
open output/dashboard.html
```

Steps 2-5 must be run in order. Step 6 can be run at any time (tests use fixtures, not live data). The final dashboard will be at `output/dashboard.html` and the methodology page at `output/methodology.html`.
