# Urban Sprawl & the Cost of Public Services

Modern replication and update of Carruthers & Ulfarsson (2003) "Urban Sprawl and the Cost of Public Services," published in the *Journal of Planning Education and Research*.

This project re-estimates the relationship between urban density and per capita public service costs using 2012–2022 Census Bureau data across 14 fast-growing US states (~394 metropolitan counties, 1,148 county-year observations).

Built by a non-academic researcher with [Claude Code](https://claude.ai/claude-code) and curiosity.

## Key Finding

The density–spending relationship is **specification-sensitive**. The original paper found higher density associated with lower per capita costs for most services. In the updated 2012–2022 panel, the density coefficient varies substantially across a 6-specification robustness ladder — highlighting the importance of testing multiple model configurations rather than relying on a single specification.

## Quick Start

```bash
git clone <repo-url> && cd urban-sprawl-update
export CENSUS_API_KEY=your_key_here   # Get one at https://api.census.gov/data/key_signup.html
uv sync                                # Install dependencies
uv run python scripts/10_build_panel.py        # Build analysis panel (requires raw data)
uv run python scripts/20_run_regressions.py    # Run 104 regressions
uv run python scripts/30_build_dashboard.py    # Generate interactive dashboard
```

To fetch raw data from scratch (requires Census API key):
```bash
uv run python scripts/01_fetch_demographics.py
uv run python scripts/02_fetch_employment.py
uv run python scripts/03_fetch_gov_finance.py
uv run python scripts/04_fetch_gov_org.py
uv run python scripts/05_fetch_land_area.py
uv run python scripts/06_fetch_metro_defs.py
```

## Outputs

| File | Description |
|------|-------------|
| `output/dashboard.html` | Interactive results dashboard with spec ladder, density charts, and robustness checks |
| `output/methodology.html` | Detailed methodology documentation (model, specs, data sources, limitations) |
| `output/reproducibility.html` | Reproducibility guide for human researchers |
| `data/final/analysis_panel.parquet` | Analysis-ready panel dataset (1,148 rows, 74 columns) |
| `data/final/regression_results.json` | Full regression output (72 main + 32 robustness regressions) |

## Data Sources

All data is drawn from US Census Bureau public sources:

- **American Community Survey (ACS) 5-Year** — population, property values, poverty, age composition
- **County Business Patterns (CBP)** — county employment
- **Census of Governments Finance** — 12 expenditure categories, 2 revenue categories
- **Census of Governments Organization** — municipal and special district counts
- **Urban Area–County Relationship Files** — urbanized land area (2010 + 2020 vintages)
- **CBSA Delineation File** — metropolitan county classification

## The 14 States

Arizona, California, Colorado, Florida, Georgia, Idaho, Nevada, New Mexico, North Carolina, Oregon, Tennessee, Texas, Utah, Washington

## Testing

```bash
uv run pytest tests/ -v    # 383+ tests
```

## Citation

> Carruthers, J. I., & Ulfarsson, G. F. (2003). Urban sprawl and the cost of public services. *Journal of Planning Education and Research*, 23(1), 53–71.

## How This Was Built

This entire project — data pipeline, panel construction, 104 regressions, interactive dashboard, and documentation — was built by a non-academic researcher through human–AI collaboration using [Claude Code](https://claude.ai/claude-code). Every methodological choice, specification design, and interpretation was made with careful attention to the original paper's approach and the conventions of applied economics. The code, data, and results are fully reproducible and open for scrutiny.

## For AI Agents

This project is designed for reproducibility by both humans and AI agents:

- **`CLAUDE.md`** — Concise project conventions loaded every session
- **`reproducibility.md`** — Comprehensive step-by-step architecture and reproduction guide for AI agents
