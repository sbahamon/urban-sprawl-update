# AI Handoff Document — Urban Sprawl Replication Project

## What This Is
A modern replication of the 2003 academic paper "Urban Sprawl and the Cost of Public Services" (Carruthers & Ulfarsson). The original paper analyzed how urban development patterns affect 12 categories of public expenditure across 283 US metropolitan counties using 1982-92 data. We replicated this with 2017-2022 Census data.

## Project Status: Steps 1-6 COMPLETE (methodology upgrade complete)
- 359 tests passing, 0 failures
- Panel: 1,148 rows (393 counties x 3 years), 70 columns, CPI-deflated, time-varying land area
- Regressions: 72 regressions (12 categories x 6 spec ladder), all successful
- Dashboard: fully updated with spec ladder table, standardized effects, zero counts, associational language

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
| `10_build_panel.py` | `build_panel.py` | Merges all 6 sources, constructs derived variables | `data/final/analysis_panel.csv` + `.parquet` (1,148 rows, 70 cols) |
| `20_run_regressions.py` | `run_regressions.py` | 6-spec ladder x 12 categories = 72 OLS regressions | `data/final/regression_results.json` |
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
| `test_run_regressions.py` | 43 | Spec ladder (6 specs), county FE, clustered SE, log1p, revenue exclusion, standardized coefficients, zero counts |
| `test_build_dashboard.py` | 10 | HTML output, Plotly presence, all 12 models, spec ladder, zero counts, standardized effects, associational language |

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

## The Model — Spec Ladder (6 specifications)
```
ln(per_capita_expenditure_it) = a + FE + beta * X_it + epsilon_it
```
- 12 dependent variables (expenditure categories), each gets 6 OLS regression specs
- **Spec 1**: State FE + Year FE, HC1 SE, ln(y) drop zeros, with revenue (baseline — matches original paper)
- **Spec 2**: County FE + Year FE, Clustered SE, ln(y) drop zeros, with revenue
- **Spec 3**: County FE + Year FE, Clustered SE, ln(y) drop zeros, with revenue + extra controls (poverty, age)
- **Spec 4**: County FE + Year FE, Clustered SE, ln(1+y) keep zeros, with revenue + extra controls
- **Spec 5**: County FE + Year FE, Clustered SE, ln(y) drop zeros, NO revenue + extra controls (exogeneity test)
- **Spec 6**: State FE + Year FE, HC1 SE, ln(y) drop zeros, with revenue + extra controls
- Base IVs: density, urban_land_acres, property_value_per_acre, per_capita_municipal_govts, per_capita_special_districts, central_city
- Revenue controls (Specs 1-4, 6): per_capita_local_tax_revenue, per_capita_intergov_revenue
- Extra controls (Specs 3-6): poverty_rate, pct_under_18, pct_65_plus
- State FE: TX omitted as reference; County FE: ~394 county dummies
- Year FE: 2012 omitted as reference; year_2017, year_2022 dummies

## Recent Changes
- **Step 6 complete**: Rewrote `scripts/build_dashboard.py` to use the new regression output structure. Dashboard now includes: (1) spec ladder comparison table with category dropdown, (2) density coefficient bar chart with 95% CI error bars, (3) standardized effects section (+1 SD density change), (4) zero counts table, (5) original vs updated comparison table, (6) key findings with associational language only. All 359 tests pass.
- **Step 5 complete**: Rewrote `scripts/run_regressions.py` with 6-spec ladder. Now runs 72 regressions (12 categories x 6 specs). All 72 succeed on real data. Output format: `{specs: {...}, results: {cat: {spec_id: result}}, original_coefficients: {...}, zero_counts: {...}}`.

## Known Limitations
1. Property values: ACS self-reported market value vs. original's assessed value
2. Urbanized land area: Census Urban/Rural classification vs. original's USDA NRI
3. Employment: CBP single-week snapshot vs. original's likely annual average
4. Time period: 2017-2022 vs. 1982-92 (this is the point of the update)
5. County sample: 362 metro counties in modern CBSA defs vs. original's 283 in 1990s defs
6. Gov finance amounts are in thousands of dollars in raw Census files — the panel build script multiplies by 1000

## Potential Next Steps
- Add maps (choropleth of density/expenditure by county)
- Compare to Harvard Dataverse Government Finance Database for validation
- Git init and commit
