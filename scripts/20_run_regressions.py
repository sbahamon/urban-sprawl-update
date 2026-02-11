#!/usr/bin/env python
"""
Entry point: Run the 12 semilog OLS regressions.

Loads the analysis panel from data/final/analysis_panel.csv, runs 12
separate OLS regressions (one for each expenditure category), and saves
the results to data/final/regression_results.json.

Usage:
    uv run python scripts/20_run_regressions.py

Model specification (Carruthers & Ulfarsson, 2003, eq. 2):
    ln(per_capita_expenditure) = a + state_FE + time_FE + beta*X + eps
    with HC1 (White's) heteroscedasticity-consistent standard errors.
"""

import json
import sys
from pathlib import Path

import pandas as pd

# Ensure project root is importable
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from config import FINAL_DIR, EXPENDITURE_CATEGORIES
from scripts.run_regressions import (
    build_full_output,
    print_density_summary,
)


def main() -> None:
    """Load data, run regressions, print summary, save results."""
    # ---- Load the analysis panel ----
    panel_path = FINAL_DIR / "analysis_panel.csv"
    if not panel_path.exists():
        print(f"ERROR: Analysis panel not found at {panel_path}")
        print("Run 'uv run python scripts/10_build_panel.py' first.")
        sys.exit(1)

    print(f"Loading analysis panel from {panel_path} ...")
    panel = pd.read_csv(panel_path)
    print(f"  Shape: {panel.shape[0]} rows x {panel.shape[1]} columns")
    print(f"  Years: {sorted(panel['year'].unique())}")
    print(f"  States: {len(panel['state_fips'].unique())}")
    n_counties = panel.drop_duplicates(["state_fips", "county_fips"]).shape[0]
    print(f"  Counties: {n_counties}")
    print()

    # ---- Run all 12 regressions ----
    print("Running 12 semilog OLS regressions with HC1 robust SEs ...\n")
    full_output = build_full_output(panel)

    # ---- Print density coefficient summary ----
    print_density_summary(full_output["regressions"])
    print()

    # ---- Print full coefficient table for each model ----
    print("\n" + "=" * 80)
    print("Full Regression Results")
    print("=" * 80)
    for cat in EXPENDITURE_CATEGORIES:
        res = full_output["regressions"][cat]
        print(f"\n--- {cat} (N={res['n_obs']}, R²={res['r_squared']:.4f}, "
              f"adj R²={res['r_squared_adj']:.4f}) ---")
        print(f"  {'Variable':<35} {'Coef':>10} {'Std Err':>10} "
              f"{'t-stat':>8} {'p-val':>8}")
        print(f"  {'-'*71}")
        for var in res["coefficients"]:
            coef = res["coefficients"][var]
            se = res["std_errors"][var]
            t = res["t_stats"][var]
            p = res["p_values"][var]
            sig = ""
            if p < 0.01:
                sig = "***"
            elif p < 0.05:
                sig = "**"
            elif p < 0.10:
                sig = "*"
            print(f"  {var:<35} {coef:>10.5f} {se:>10.5f} "
                  f"{t:>8.2f} {p:>8.4f} {sig}")

    # ---- Save to JSON ----
    output_path = FINAL_DIR / "regression_results.json"
    with open(output_path, "w") as f:
        json.dump(full_output, f, indent=2)
    print(f"\nResults saved to {output_path}")


if __name__ == "__main__":
    main()
