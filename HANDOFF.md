# AI Handoff Document — Urban Sprawl Replication Project

## What This Is
A modern replication of the 2003 academic paper "Urban Sprawl and the Cost of Public Services" (Carruthers & Ulfarsson). The original paper analyzed how urban development patterns affect 12 categories of public expenditure across 283 US metropolitan counties using 1982-92 data. We replicated this with 2012-2022 Census data and a 6-specification regression ladder, plus 4 robustness checks from a second external audit.

Built by a non-academic researcher with [Claude Code](https://claude.ai/claude-code) and curiosity.

## Project Status
- **393 tests passing** (`uv run pytest tests/ -v`)
- **Panel**: 1,148 rows (394 unique counties: 393 in 2012/2017, 362 in 2022, 361 in all 3 years), 74 columns, CPI-deflated to real 2022 dollars, time-varying land area
- **Regressions**: 72 main regressions (12 categories × 6 specs) + 32 robustness regressions (4 checks × 4 categories × 2 specs), all successful
- **Dashboard**: `output/dashboard.html` — spec ladder table, standardized effects, zero counts, robustness section, associational language
- **Methodology page**: `output/methodology.html` — 9 sections including robustness checks, notes non-academic + Claude Code authorship
- **Reproducibility guide**: `output/reproducibility.html` — 8-section human researcher guide
- **Agent guide**: `reproducibility.md` — comprehensive AI agent walkthrough
- **Git**: All work committed on `main` branch.

## Completed Work: Robustness Checks (from second audit)

A second external audit (`urban-sprawl-new-critiques.md`) was reviewed. All planned robustness checks and documentation fixes are now **implemented**:

### Code changes (completed):
1. **Balanced panel robustness** — `in_balanced_panel` column in panel; re-runs Specs 1 & 3 on counties in all 3 years for total_direct, roadways, sewerage, police_protection
2. **Density outlier handling** — Excludes counties with <640 urban acres (1 sq mi); winsorizes density at 1/99 percentiles
3. **Single-UA-vintage robustness** — `urban_land_acres_static`, `density_static`, `property_value_per_acre_static` columns use 2020 UA for all years

### Documentation fixes (completed):
4. **Static CBSA labeling** — Notes in dashboard summary stats and methodology limitations
5. **Property value naming** — Renamed to "Owner-Occupied Housing Value / Urban Acre" in dashboard and methodology
6. **Panel year consistency** — Fixed "2017-2022" to "2012-2022" in CLAUDE.md

### What we pushed back on (do NOT implement):
- Year-specific CBSA delineations (standard practice is single delineation)
- PPML estimator (log1p in Spec 4 is sufficient)
- NLCD raster processing (heavy GIS, rejected twice)
- Service output measures (would need crime data, road miles, etc.)
- IV/lagged revenue (no credible instruments)
- Adding 2007 panel year (format compatibility issues)
- Network/sprawl proxies (not in original paper)

## Key Files

### Configuration & Docs
- `CLAUDE.md` — Project conventions for AI agents (read this first)
- `reproducibility.md` — Comprehensive architecture and reproduction guide for AI agents
- `README.md` — Project landing page with quick start
- `config.py` — FIPS codes, item code mappings, API variables, CPI deflators, URLs, path constants
- `pyproject.toml` — uv-managed Python project (all deps declared here)
- `urban-sprawl.pdf` — The original 2003 paper (20 pages)
- `urban-sprawl-methods-audit.md` — First external methods audit (recommendations implemented)
- `urban-sprawl-new-critiques.md` — Second external audit (robustness checks implemented)

### Data Pipeline Scripts (in `scripts/`)
Each has an importable module + numbered entry point:

| Script | Module | Purpose | Output |
|--------|--------|---------|--------|
| `01_fetch_demographics.py` | `fetch_demographics.py` | Census ACS API: population, property values, poverty, age | `data/raw/acs_demographics.csv` (3,030 rows) |
| `02_fetch_employment.py` | `fetch_employment.py` | Census CBP API: county employment (NAICS2012 for 2012, NAICS2017 for 2017/2022) | `data/raw/cbp_employment.csv` (3,027 rows) |
| `03_fetch_gov_finance.py` | `fetch_gov_finance.py` | Census of Govts bulk files: 12 expenditure + 2 revenue categories (2012 uses crosswalk for FIPS) | `data/raw/gov_finance.csv` (3,072 rows) |
| `04_fetch_gov_org.py` | `fetch_gov_org.py` | Census of Govts org files: municipal + special district counts | `data/raw/gov_org.csv` (3,030 rows) |
| `05_fetch_land_area.py` | `fetch_land_area.py` | 2010+2020 Gazetteer + Urban/Rural files: time-varying land area | `data/raw/land_area.csv` (3,030 rows, with year column) |
| `06_fetch_metro_defs.py` | `fetch_metro_defs.py` | CBSA delineation: metro classification + central city indicator | `data/raw/cbsa_defs.csv` (425 rows) |
| `10_build_panel.py` | `build_panel.py` | Merges all 6 sources, CPI deflation, derived variables, robustness columns | `data/final/analysis_panel.csv` + `.parquet` (1,148 rows, 74 cols) |
| `20_run_regressions.py` | `run_regressions.py` | 6-spec ladder × 12 categories + 4 robustness checks | `data/final/regression_results.json` |
| `30_build_dashboard.py` | `build_dashboard.py` | Generates interactive HTML dashboard with robustness section | `output/dashboard.html` |
| — | `build_methodology.py` | Generates methodology reference page (9 sections) | `output/methodology.html` |
| `31_build_reproducibility.py` | `build_reproducibility.py` | Generates reproducibility guide (8 sections) | `output/reproducibility.html` |

### Tests (in `tests/`, 393 total)
| Test File | Count | What It Tests |
|-----------|-------|---------------|
| `test_fetch_demographics.py` | 27 | ACS API, 2012 year, poverty/age variables |
| `test_fetch_employment.py` | 22 | CBP API, NAICS2012 handling, suppressed data |
| `test_fetch_gov_finance.py` | 54 | Fixed-width parsing, 2012 format + crosswalk, county aggregation |
| `test_fetch_gov_org.py` | 27 | Org file parsing, 2012 format, government type counts |
| `test_fetch_land_area.py` | 70 | 2010+2020 UA parsing, time-varying output, Gazetteer |
| `test_fetch_metro_defs.py` | 44 | CBSA delineation parsing, metro filter, central city |
| `test_build_panel.py` | 71 | CPI deflation, time-varying land, poverty/age, balanced panel, static UA columns |
| `test_run_regressions.py` | 50 | Spec ladder (6 specs), county FE, clustered SE, log1p, robustness checks |
| `test_build_dashboard.py` | 12 | Spec ladder table, zero counts, standardized effects, robustness section |
| `test_build_methodology.py` | 6 | All 9 sections, spec descriptions, equation, links |
| `test_build_reproducibility.py` | 10 | 8 section IDs, links, self-contained, no secrets, pipeline commands |

### Test Fixtures (in `data/fixtures/`)
- `sample_acs_response.json` — ACS API mock (includes poverty/age variables)
- `sample_cbp_response.json` — CBP API mock
- `sample_gov_finance.txt` — Gov finance fixed-width mock
- `sample_gov_org.csv` — Gov org mock
- `sample_gazetteer.csv`, `sample_gazetteer_2010.csv` — 2020 and 2010 Gazetteer mocks
- `sample_urban_rural.csv`, `sample_urban_rural_2010.csv` — 2020 and 2010 UA-county mocks
- `sample_cbsa_delineation.csv` — CBSA mock
- `sample_panel_inputs/` — 6 mini CSVs for panel merge tests (all include 2012 + new columns)

## Environment
- Python managed by `uv` — NEVER install to system Python
- `uv run pytest tests/ -v` to run all tests
- `uv run python scripts/XX_name.py` to run any script
- Census API key: `CENSUS_API_KEY` env var (set in `~/.claude/settings.json`)

## The 14 States
AZ(04) CA(06) CO(08) FL(12) GA(13) ID(16) NV(32) NM(35) NC(37) OR(41) TN(47) TX(48) UT(49) WA(53)

## Key Research Findings
1. The original paper's central claim — that density reduces per capita public service costs — **does not replicate** with 2012-2022 data.
2. **Specification sensitivity**: Density coefficients are weakly negative with state FE (Spec 1) but flip positive or go to zero with county FE (Specs 2-3). This suggests the original finding was driven by unobserved county-level confounders, not density itself.
3. **Revenue endogeneity matters**: Excluding revenue controls (Spec 5) shifts density coefficients, confirming the audit's concern about budget simultaneity.
4. **Poverty controls**: Adding poverty_rate barely changes the density coefficient (Spec 2→3), meaning density and poverty are more orthogonal than expected. However, poverty IS significant for police and total spending in state FE specs.
5. **Robustness checks confirm fragility**: Balanced panel, outlier handling, and static-UA-vintage checks all show the density coefficient remains unstable across specifications.
6. All results use **associational language** — no causal claims without a credible identification strategy.

## The Model — Spec Ladder (6 specifications)
```
ln(per_capita_expenditure_it) = α + FE + β·X_it + ε_it
```
| Spec | FE | SE | DV | Revenue | Extra Controls | Purpose |
|------|----|----|----|----|----|----|
| 1 | State + Year | HC1 | ln(y), drop zeros | Yes | No | Baseline (original paper match) |
| 2 | County + Year | Clustered | ln(y), drop zeros | Yes | No | County FE upgrade |
| 3 | County + Year | Clustered | ln(y), drop zeros | Yes | Yes | With need controls |
| 4 | County + Year | Clustered | ln(1+y) | Yes | Yes | Zero-inclusive |
| 5 | County + Year | Clustered | ln(y), drop zeros | No | Yes | Revenue exogeneity test |
| 6 | State + Year | HC1 | ln(y), drop zeros | Yes | Yes | State FE + new controls |

- Base IVs: density, urban_land_acres, property_value_per_acre, per_capita_municipal_govts, per_capita_special_districts, central_city
- Revenue controls (Specs 1-4, 6): per_capita_local_tax_revenue, per_capita_intergov_revenue
- Extra controls (Specs 3-6): poverty_rate, pct_under_18, pct_65_plus
- State FE: TX omitted; County FE: up to 394 dummies; Year FE: 2012 omitted (year_2017, year_2022)

## Robustness Checks (4 checks × 4 categories × 2 specs = 32 regressions)

| Check | Description | Re-runs |
|-------|-------------|---------|
| Balanced panel | Restrict to 361 counties present in all 3 years | Specs 1 & 3 on total_direct, roadways, sewerage, police_protection |
| Min land threshold | Exclude counties with <640 urban acres (1 sq mi) | Same |
| Winsorized density | Clip density at 1st/99th percentiles | Same |
| Static UA vintage | Use 2020 UA land area for all years (time-invariant) | Same |

Panel columns added: `in_balanced_panel`, `urban_land_acres_static`, `density_static`, `property_value_per_acre_static`

## CPI Deflation
All dollar amounts deflated to real 2022 dollars before per-capita calculation.
- 2012: ×1.2900 (CPI-U 229.594)
- 2017: ×1.2083 (CPI-U 245.120)
- 2022: ×1.0000 (CPI-U 296.171)

## Time-Varying Land Area
- 2012/2017: 2010 Urban Area-County relationship file
- 2022: 2020 Urban Area-County relationship file
- 830 of 1,010 counties show different urban land values between vintages

## Known Limitations
1. Property values: ACS owner-occupied housing value (omits commercial/rental) vs original's assessed value
2. Urbanized land area: Census UA boundaries vs original's USDA NRI; 2010→2020 UA switch introduces definitional break
3. Employment: CBP single-week snapshot vs original's likely annual average
4. T=3 panel is thin for county FE identification
5. CBSA definitions: 2023 delineations applied uniformly to all years (counties may have changed metro status)
6. Unbalanced panel: 2022 has fewer counties (362) than 2012/2017 (393) due to different UA vintages
7. Gov finance amounts are in thousands of dollars in raw Census files — multiplied by 1000 in panel build
8. Revenue controls are endogenous (addressed via Spec 5 but not fully resolved)
9. No causal identification strategy — all results are conditional correlations
