# AI Handoff Document — Urban Sprawl Replication Project

## What This Is
A modern replication of the 2003 academic paper "Urban Sprawl and the Cost of Public Services" (Carruthers & Ulfarsson). The original paper analyzed how urban development patterns affect 12 categories of public expenditure across 283 US metropolitan counties using 1982-92 data. We replicated this with 2017-2022 Census data.

## Project Status: COMPLETE (all 10 steps done)
- 227 tests passing (`uv run pytest tests/ -v`)
- All data fetched and processed
- Regressions run
- Interactive HTML dashboard generated

## Key Files

### Configuration & Docs
- `CLAUDE.md` — Project conventions for AI agents (read this first)
- `config.py` — FIPS codes, item code mappings, API variables, path constants
- `pyproject.toml` — uv-managed Python project (all deps declared here)
- `~/.claude/plans/melodic-dancing-breeze.md` — Full implementation plan
- `urban-sprawl.pdf` — The original 2003 paper (20 pages)

### Data Pipeline Scripts (in `scripts/`)
Each has an importable module + numbered entry point:

| Script | Module | Purpose | Output |
|--------|--------|---------|--------|
| `01_fetch_demographics.py` | `fetch_demographics.py` | Census ACS API: population, property values | `data/raw/acs_demographics.csv` (2,020 rows) |
| `02_fetch_employment.py` | `fetch_employment.py` | Census CBP API: county employment | `data/raw/cbp_employment.csv` (2,018 rows) |
| `03_fetch_gov_finance.py` | `fetch_gov_finance.py` | Census of Govts bulk files: 12 expenditure + 2 revenue categories | `data/raw/gov_finance.csv` (2,048 rows) |
| `04_fetch_gov_org.py` | `fetch_gov_org.py` | Census of Govts org files: municipal + special district counts | `data/raw/gov_org.csv` (2,020 rows) |
| `05_fetch_land_area.py` | `fetch_land_area.py` | Census Gazetteer + Urban/Rural files: land area in acres | `data/raw/land_area.csv` (1,010 rows) |
| `06_fetch_metro_defs.py` | `fetch_metro_defs.py` | CBSA delineation: metro classification + central city indicator | `data/raw/cbsa_defs.csv` (425 rows) |
| `10_build_panel.py` | `build_panel.py` | Merges all 6 sources, constructs derived variables | `data/final/analysis_panel.csv` + `.parquet` (724 rows, 47 cols) |
| `20_run_regressions.py` | `run_regressions.py` | 12 semilog OLS models with HC1 robust SEs | `data/final/regression_results.json` |
| `30_build_dashboard.py` | `build_dashboard.py` | Generates interactive HTML dashboard | `output/dashboard.html` |

### Tests (in `tests/`, 227 total)
| Test File | Count | What It Tests |
|-----------|-------|---------------|
| `test_fetch_demographics.py` | 15 | ACS API URL construction, response parsing, data types |
| `test_fetch_employment.py` | 15 | CBP API, suppressed data handling |
| `test_fetch_gov_finance.py` | 43 | Fixed-width file parsing, gov ID extraction, item code mapping, county aggregation |
| `test_fetch_gov_org.py` | 20 | Org file parsing, government type counts |
| `test_fetch_land_area.py` | 41 | Gazetteer + Urban/Rural parsing, sqm-to-acres conversion |
| `test_fetch_metro_defs.py` | 44 | CBSA delineation parsing, metro filter, central city indicator |
| `test_build_panel.py` | 30 | Merge logic, all derived variable calculations, filtering |
| `test_run_regressions.py` | 14 | Semilog spec, 12 models, HC1 SEs, synthetic data recovery |
| `test_build_dashboard.py` | 5 | HTML output, Plotly presence, all 12 models in dashboard |

### Test Fixtures (in `data/fixtures/`)
Small sample files for offline testing — no network needed:
- `sample_acs_response.json`, `sample_cbp_response.json`
- `sample_gov_finance.txt`, `sample_gov_org.csv`
- `sample_gazetteer.csv`, `sample_urban_rural.csv`
- `sample_cbsa_delineation.csv`
- `sample_panel_inputs/` (directory with 6 mini CSVs for panel merge tests)

## Environment
- Python managed by `uv` — NEVER install to system Python
- `uv run pytest tests/ -v` to run all tests
- `uv run python scripts/XX_name.py` to run any script
- Census API key: `CENSUS_API_KEY` env var (set in `~/.claude/settings.json`)

## The 14 States
AZ(04) CA(06) CO(08) FL(12) GA(13) ID(16) NV(32) NM(35) NC(37) OR(41) TN(47) TX(48) UT(49) WA(53)

## Key Research Finding
The paper's central claim — that density reduces per capita public service costs — **does not replicate** with 2017-2022 data. Density coefficients are near-zero or slightly positive for most services. The one exception: **other transportation** still rises with density (coef: +0.105, virtually identical to original +0.10). Revenue variables remain robustly positive across all 12 models.

## The Model (for reference)
```
ln(per_capita_expenditure_it) = a + state_FE_j + time_FE_t + beta * X_it + epsilon_it
```
- 12 dependent variables (expenditure categories), each gets its own OLS regression
- Independent variables: density, urban_land_acres, property_value_per_acre, per_capita_municipal_govts, per_capita_special_districts, central_city, per_capita_local_tax_revenue, per_capita_intergov_revenue
- State fixed effects (TX omitted as reference), time fixed effects (2017 omitted)
- White's HC1 heteroscedasticity-consistent standard errors

## Recent Changes
- Fixed dashboard stat card: "HC1 (White's heteroscedasticity-consistent)" was too long for the 2rem font-size stat box. Changed to "HC1 (Robust)" in both `scripts/build_dashboard.py` and `output/dashboard.html`.

## Known Limitations
1. Property values: ACS self-reported market value vs. original's assessed value
2. Urbanized land area: Census Urban/Rural classification vs. original's USDA NRI
3. Employment: CBP single-week snapshot vs. original's likely annual average
4. Time period: 2017-2022 vs. 1982-92 (this is the point of the update)
5. County sample: 362 metro counties in modern CBSA defs vs. original's 283 in 1990s defs
6. Gov finance amounts are in thousands of dollars in raw Census files — the panel build script multiplies by 1000

## Potential Next Steps (not started)
- Add maps (choropleth of density/expenditure by county)
- Add robustness checks (alternative density measures, clustered SEs)
- Compare to Harvard Dataverse Government Finance Database for validation
- Improve dashboard styling/layout
- Git init and commit
