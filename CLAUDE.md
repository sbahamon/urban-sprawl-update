# Urban Sprawl Replication Project

## What this is
Modern replication of Carruthers & Ulfarsson (2003) "Urban Sprawl and the Cost of Public Services".
Updating the analysis from 1982-92 data to 2012-2022 using Census Bureau data.
Built by a non-academic researcher with Claude Code and curiosity.
Original paper: urban-sprawl.pdf in project root.

For comprehensive architecture and reproducibility guide, see `reproducibility.md`.

## Python environment
- ALL Python must run through uv. NEVER install to system Python.
- `uv run python <script>` to run scripts
- `uv run pytest` to run tests
- `uv add <package>` to add dependencies

## TDD workflow
For every module:
1. Write tests first in tests/test_<module>.py
2. Create test fixtures in data/fixtures/ (small sample data, no network needed)
3. Implement in scripts/<module>.py
4. Verify: uv run pytest tests/test_<module>.py -v

## Key files
- config.py: FIPS codes, item code mappings, API variable codes
- Census API key: available as CENSUS_API_KEY env var (set in ~/.claude/settings.json)
- reproducibility.md: comprehensive architecture and reproduction guide

## Data flow
scripts/01-06 fetch raw data → data/raw/
scripts/10 merges into panel → data/final/analysis_panel.parquet
scripts/20 runs regressions → data/final/regression_results.json
scripts/30 builds dashboard → output/dashboard.html

## The 14 states (FIPS)
AZ(04) CA(06) CO(08) FL(12) GA(13) ID(16) NV(32) NM(35) NC(37) OR(41) TN(47) TX(48) UT(49) WA(53)

## The 12 expenditure categories
total_direct, capital_facilities, roadways, other_transportation, sewerage,
trash_collection, housing_community_dev, police_protection, fire_protection,
parks_recreation, education, libraries

## Conventions
- DataFrames use columns: state_fips, county_fips, year (string FIPS, int year)
- Per capita = value / population
- Density = (population + employment) / urbanized_acres
- Semilog model: ln(per_capita_expenditure) as dependent variable
- Fixed effects: state dummies (TX omitted), time dummies (first period omitted)
- Robust SEs: statsmodels cov_type='HC1'
