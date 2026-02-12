#!/usr/bin/env python
"""
Entry point: Run the spec ladder regressions (6 specs x 12 categories = 72).

Loads the analysis panel from data/final/analysis_panel.csv, runs 72
OLS regressions (6 specifications for each of 12 expenditure categories),
and saves the results to data/final/regression_results.json.

Usage:
    uv run python scripts/20_run_regressions.py

Spec ladder:
    Spec 1: State FE, HC1 SE, ln(y) drop zeros, with revenue (baseline)
    Spec 2: County FE, Clustered SE, ln(y) drop zeros, with revenue
    Spec 3: County FE, Clustered SE, ln(y) drop zeros, with revenue + extra controls
    Spec 4: County FE, Clustered SE, ln(1+y) keep zeros, with revenue + extra controls
    Spec 5: County FE, Clustered SE, ln(y) drop zeros, NO revenue + extra controls
    Spec 6: State FE, HC1 SE, ln(y) drop zeros, with revenue + extra controls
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
    SPEC_CONFIGS,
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

    # ---- Run all 72 regressions (6 specs x 12 categories) ----
    n_specs = len(SPEC_CONFIGS)
    n_cats = len(EXPENDITURE_CATEGORIES)
    print(f"Running {n_specs} specs x {n_cats} categories = "
          f"{n_specs * n_cats} regressions ...\n")

    full_output = build_full_output(panel)

    # ---- Count successes/failures ----
    n_success = 0
    n_failed = 0
    failed_list = []
    for cat in EXPENDITURE_CATEGORIES:
        for spec_id in SPEC_CONFIGS:
            res = full_output["results"][cat][spec_id]
            if res["n_obs"] > 0:
                n_success += 1
            else:
                n_failed += 1
                failed_list.append(f"  {cat}/{spec_id}")

    print(f"Completed: {n_success} successful, {n_failed} failed")
    if failed_list:
        print("Failed regressions:")
        for f in failed_list:
            print(f)
    print()

    # ---- Print density coefficient summary across specs ----
    print_density_summary(full_output["results"])
    print()

    # ---- Print zero counts ----
    print("=" * 60)
    print("Zero/Non-Positive Per-Capita Expenditure Counts")
    print("=" * 60)
    print(f"{'Category':<30} {'N Zero':>8} {'Pct Zero':>10} {'N Total':>8}")
    print("-" * 60)
    for cat in EXPENDITURE_CATEGORIES:
        zc = full_output["zero_counts"][cat]
        print(f"{cat:<30} {zc['n_zero']:>8d} {zc['pct_zero']:>9.1f}% {zc['n_total']:>8d}")
    print()

    # ---- Print standardized effects for total_direct ----
    print("=" * 60)
    print("Standardized Effects: +1 SD Change in X -> Change in ln(y)")
    print("(total_direct, all 6 specs)")
    print("=" * 60)
    print(f"{'Spec':<10} {'Density Std Eff':>16} {'Land Acres Std Eff':>20}")
    print("-" * 60)
    for spec_id in SPEC_CONFIGS:
        res = full_output["results"]["total_direct"][spec_id]
        se = res.get("standardized_effects", {})
        d = se.get("density")
        u = se.get("urban_land_acres")
        d_str = f"{d:.4f}" if d is not None else "N/A"
        u_str = f"{u:.4f}" if u is not None else "N/A"
        print(f"{spec_id:<10} {d_str:>16} {u_str:>20}")
    print()

    # ---- Print full coefficient table for spec 1 of each model ----
    print("\n" + "=" * 80)
    print("Full Regression Results (Spec 1 — Baseline)")
    print("=" * 80)
    for cat in EXPENDITURE_CATEGORIES:
        res = full_output["results"][cat]["spec_1"]
        if res["n_obs"] == 0:
            print(f"\n--- {cat}: FAILED ---")
            continue
        print(f"\n--- {cat} (N={res['n_obs']}, R2={res['r_squared']:.4f}, "
              f"adj R2={res['r_squared_adj']:.4f}) ---")
        print(f"  {'Variable':<35} {'Coef':>10} {'Std Err':>10} "
              f"{'t-stat':>8} {'p-val':>8}")
        print(f"  {'-'*71}")
        for var in res["coefficients"]:
            # Skip county dummies and state dummies in the printout
            if var.startswith("county_") or var.startswith("state_") or var.startswith("year_"):
                continue
            if var == "const":
                continue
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
