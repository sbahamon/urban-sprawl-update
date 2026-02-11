"""
Regression analysis module for the Urban Sprawl Replication project.

Replicates the 12 semilog OLS models from Carruthers & Ulfarsson (2003)
with modern data (2017-2022).

Model specification (equation 2 from the paper):
    ln(e_it) = a + lambda_j + tau_t + beta * x_it + epsilon_it

Where:
    e_it      = per capita expenditure for county i in year t
    lambda_j  = state fixed effects (13 dummies, TX omitted)
    tau_t     = time fixed effects (1 dummy for 2022, 2017 is reference)
    x_it      = independent variables
    epsilon   = error term with White's HC1 robust standard errors

The 8 independent variables:
    density, urban_land_acres, property_value_per_acre,
    per_capita_municipal_govts, per_capita_special_districts,
    central_city, per_capita_local_tax_revenue, per_capita_intergov_revenue

The 12 dependent variables (per capita expenditures):
    total_direct, capital_facilities, roadways, other_transportation,
    sewerage, trash_collection, housing_community_dev, police_protection,
    fire_protection, parks_recreation, education, libraries
"""

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import statsmodels.api as sm

from config import EXPENDITURE_CATEGORIES

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# The 8 independent variables from the paper
INDEPENDENT_VARS: list[str] = [
    "density",
    "urban_land_acres",
    "property_value_per_acre",
    "per_capita_municipal_govts",
    "per_capita_special_districts",
    "central_city",
    "per_capita_local_tax_revenue",
    "per_capita_intergov_revenue",
]

# Reference categories for fixed effects
REFERENCE_STATE_FIPS: int = 48   # TX is omitted
REFERENCE_YEAR: int = 2017       # First period is omitted

# Original paper's Table 4 density coefficients for comparison
# From Carruthers & Ulfarsson (2003), Table 4
ORIGINAL_DENSITY_COEFFICIENTS: dict[str, dict[str, float]] = {
    "total_direct": {
        "coefficient": -0.03,
        "t_stat": -2.52,
    },
    "capital_facilities": {
        "coefficient": -0.03,
        "t_stat": -1.86,
    },
    "roadways": {
        "coefficient": -0.06,
        "t_stat": -7.09,
    },
    "other_transportation": {
        "coefficient": 0.10,
        "t_stat": 3.41,
    },
    "sewerage": {
        "coefficient": 0.03,
        "t_stat": 1.12,
    },
    "trash_collection": {
        "coefficient": -0.02,
        "t_stat": -0.71,
    },
    "housing_community_dev": {
        "coefficient": 0.01,
        "t_stat": 0.31,
    },
    "police_protection": {
        "coefficient": -0.02,
        "t_stat": -1.87,
    },
    "fire_protection": {
        "coefficient": -0.02,
        "t_stat": -0.78,
    },
    "parks_recreation": {
        "coefficient": -0.005,
        "t_stat": -0.28,
    },
    "education": {
        "coefficient": -0.04,
        "t_stat": -4.48,
    },
    "libraries": {
        "coefficient": -0.01,
        "t_stat": -0.49,
    },
}


# ---------------------------------------------------------------------------
# Functions
# ---------------------------------------------------------------------------

def build_regression_df(
    panel: pd.DataFrame,
    category: str,
) -> pd.DataFrame:
    """
    Prepare a regression-ready DataFrame for a single expenditure category.

    Steps:
    1. Drop rows where per_capita_{category} <= 0 (cannot take ln)
    2. Create ln_per_capita_{category} as the dependent variable
    3. Create state dummies (TX omitted) and time dummy (2017 omitted)
    4. Keep only the columns needed for regression

    Parameters
    ----------
    panel : pd.DataFrame
        The full analysis panel with all columns.
    category : str
        One of the 12 expenditure categories.

    Returns
    -------
    pd.DataFrame
        Regression-ready DataFrame with dependent variable, independent
        variables, state dummies, and time dummy.
    """
    dep_col = f"per_capita_{category}"
    ln_dep_col = f"ln_per_capita_{category}"

    # Work on a copy to avoid modifying the original
    df = panel.copy()

    # Drop rows where the dependent variable is non-positive
    df = df[df[dep_col] > 0].reset_index(drop=True)

    # Create log-transformed dependent variable
    df[ln_dep_col] = np.log(df[dep_col])

    # Create state dummies (omit TX = 48 as reference)
    # Use "state_" prefix with numeric suffix; these are tracked via
    # STATE_DUMMY_PREFIX to avoid collision with "state_fips" column.
    unique_states = sorted(df["state_fips"].unique())
    state_dummy_cols = []
    for st in unique_states:
        if st != REFERENCE_STATE_FIPS:
            col_name = f"state_{st}"
            df[col_name] = (df["state_fips"] == st).astype(int)
            state_dummy_cols.append(col_name)

    # Create time dummy (omit 2017 as reference)
    unique_years = sorted(df["year"].unique())
    time_dummy_cols = []
    for yr in unique_years:
        if yr != REFERENCE_YEAR:
            col_name = f"year_{yr}"
            df[col_name] = (df["year"] == yr).astype(int)
            time_dummy_cols.append(col_name)

    # Store the dummy column names as DataFrame attributes for downstream use
    df.attrs["state_dummy_cols"] = state_dummy_cols
    df.attrs["time_dummy_cols"] = time_dummy_cols

    return df


def run_single_regression(
    panel: pd.DataFrame,
    category: str,
) -> dict[str, Any]:
    """
    Run a single semilog OLS regression for one expenditure category.

    Model: ln(per_capita_{category}) = a + state_FE + time_FE + beta*X + eps
    With HC1 (White's) heteroscedasticity-consistent standard errors.

    Parameters
    ----------
    panel : pd.DataFrame
        The full analysis panel.
    category : str
        One of the 12 expenditure categories.

    Returns
    -------
    dict
        Dictionary with:
        - coefficients: {var_name: coefficient}
        - std_errors: {var_name: std_error}
        - t_stats: {var_name: t_statistic}
        - p_values: {var_name: p_value}
        - r_squared: float
        - r_squared_adj: float
        - n_obs: int
        - cov_type: str ("HC1")
        - dep_var: str
    """
    df = build_regression_df(panel, category)
    ln_dep_col = f"ln_per_capita_{category}"

    # Build the list of RHS variable names
    rhs_vars = list(INDEPENDENT_VARS)  # copy

    # Add state and time dummies (tracked explicitly to avoid picking up
    # unrelated columns like "state_fips" or "year")
    state_dummy_cols = df.attrs.get("state_dummy_cols", [])
    time_dummy_cols = df.attrs.get("time_dummy_cols", [])
    rhs_vars.extend(sorted(state_dummy_cols))
    rhs_vars.extend(sorted(time_dummy_cols))

    # Dependent variable
    y = df[ln_dep_col]

    # Independent variables with constant
    X = sm.add_constant(df[rhs_vars])

    # Fit OLS with HC1 robust standard errors
    model = sm.OLS(y, X)
    results = model.fit(cov_type="HC1")

    # Extract results
    coef_names = results.params.index.tolist()

    return {
        "dep_var": ln_dep_col,
        "coefficients": {
            name: float(results.params[name]) for name in coef_names
        },
        "std_errors": {
            name: float(results.bse[name]) for name in coef_names
        },
        "t_stats": {
            name: float(results.tvalues[name]) for name in coef_names
        },
        "p_values": {
            name: float(results.pvalues[name]) for name in coef_names
        },
        "r_squared": float(results.rsquared),
        "r_squared_adj": float(results.rsquared_adj),
        "n_obs": int(results.nobs),
        "cov_type": "HC1",
    }


def run_all_regressions(
    panel: pd.DataFrame,
) -> dict[str, dict[str, Any]]:
    """
    Run all 12 semilog OLS regressions.

    Parameters
    ----------
    panel : pd.DataFrame
        The full analysis panel.

    Returns
    -------
    dict
        {category_name: regression_result_dict} for all 12 categories.
    """
    results = {}
    for category in EXPENDITURE_CATEGORIES:
        results[category] = run_single_regression(panel, category)
    return results


def build_full_output(
    panel: pd.DataFrame,
) -> dict[str, Any]:
    """
    Run all regressions and package results with original paper comparison.

    Returns
    -------
    dict
        Full output dict with 'regressions' and 'original_paper' keys.
    """
    regression_results = run_all_regressions(panel)

    return {
        "regressions": regression_results,
        "original_paper": {
            "source": "Carruthers & Ulfarsson (2003), Table 4",
            "density_coefficients": ORIGINAL_DENSITY_COEFFICIENTS,
        },
        "metadata": {
            "n_states": len(panel["state_fips"].unique()),
            "n_counties": int(
                panel.drop_duplicates(["state_fips", "county_fips"]).shape[0]
            ),
            "years": sorted(panel["year"].unique().tolist()),
            "total_observations": len(panel),
            "reference_state": "TX (FIPS 48)",
            "reference_year": REFERENCE_YEAR,
            "cov_type": "HC1 (White's heteroscedasticity-consistent)",
        },
    }


def print_density_summary(
    regression_results: dict[str, dict[str, Any]],
) -> None:
    """
    Print a summary table comparing density coefficients to the original paper.
    """
    header = (
        f"{'Category':<30} {'Coef':>8} {'t-stat':>8} {'p-val':>8} "
        f"{'R-sq':>8} {'N':>6}  "
        f"{'Orig Coef':>10} {'Orig t':>8} {'Sign Match':>10}"
    )
    print("=" * len(header))
    print("Density Coefficient Comparison: Updated vs. Original Paper")
    print("=" * len(header))
    print(header)
    print("-" * len(header))

    for cat in EXPENDITURE_CATEGORIES:
        res = regression_results[cat]
        coef = res["coefficients"].get("density", float("nan"))
        t_stat = res["t_stats"].get("density", float("nan"))
        p_val = res["p_values"].get("density", float("nan"))
        r_sq = res["r_squared"]
        n = res["n_obs"]

        orig = ORIGINAL_DENSITY_COEFFICIENTS[cat]
        orig_coef = orig["coefficient"]
        orig_t = orig["t_stat"]

        # Check if signs match
        if coef == 0 or orig_coef == 0:
            sign_match = "N/A"
        elif (coef > 0 and orig_coef > 0) or (coef < 0 and orig_coef < 0):
            sign_match = "YES"
        else:
            sign_match = "NO"

        print(
            f"{cat:<30} {coef:>8.4f} {t_stat:>8.2f} {p_val:>8.4f} "
            f"{r_sq:>8.4f} {n:>6d}  "
            f"{orig_coef:>10.3f} {orig_t:>8.2f} {sign_match:>10}"
        )

    print("=" * len(header))
    print(
        "Note: Original coefficients from Carruthers & Ulfarsson (2003), "
        "Table 4"
    )
    print("Reference state: TX (omitted). Reference year: 2017 (omitted).")
    print("Standard errors: HC1 (White's heteroscedasticity-consistent).")
