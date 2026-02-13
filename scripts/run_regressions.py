"""
Regression analysis module for the Urban Sprawl Replication project.

Implements a spec ladder of 6 regression specifications for each of the
12 expenditure categories from Carruthers & Ulfarsson (2003).

Spec Ladder:
    Spec 1: State FE + Year FE, HC1 SE, ln(y) drop zeros, with revenue (baseline)
    Spec 2: County FE + Year FE, Clustered SE, ln(y) drop zeros, with revenue
    Spec 3: County FE + Year FE, Clustered SE, ln(y) drop zeros, with revenue + extra controls
    Spec 4: County FE + Year FE, Clustered SE, ln(1+y) keep zeros, with revenue + extra controls
    Spec 5: County FE + Year FE, Clustered SE, ln(y) drop zeros, NO revenue + extra controls
    Spec 6: State FE + Year FE, HC1 SE, ln(y) drop zeros, with revenue + extra controls

Model specification (equation 2 from the paper):
    ln(e_it) = a + FE + beta * x_it + epsilon_it

Where FE is either state or county fixed effects + year fixed effects.
"""

import json
import logging
import warnings
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import statsmodels.api as sm

from config import EXPENDITURE_CATEGORIES

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# The 6 base independent variables (always included)
BASE_VARS: list[str] = [
    "density",
    "urban_land_acres",
    "property_value_per_acre",
    "per_capita_municipal_govts",
    "per_capita_special_districts",
    "central_city",
]

# Revenue control variables (included in specs 1-4, 6; excluded from spec 5)
REVENUE_VARS: list[str] = [
    "per_capita_local_tax_revenue",
    "per_capita_intergov_revenue",
]

# Extra control variables (included in specs 3-6)
EXTRA_CONTROL_VARS: list[str] = [
    "poverty_rate",
    "pct_under_18",
    "pct_65_plus",
]

# Full set of 8 independent variables from the original paper
INDEPENDENT_VARS: list[str] = BASE_VARS + REVENUE_VARS

# Key sprawl variables for standardized coefficient computation
STANDARDIZED_VARS: list[str] = ["density", "urban_land_acres"]

# Reference categories for fixed effects
REFERENCE_STATE_FIPS: int = 48   # TX is omitted
REFERENCE_YEAR: int = 2012       # First period is omitted

# Year dummy columns already in the panel
YEAR_DUMMY_COLS: list[str] = ["year_2017", "year_2022"]

# Robustness check configuration
ROBUSTNESS_CATEGORIES = ["total_direct", "roadways", "sewerage", "police_protection"]
ROBUSTNESS_SPECS = ["spec_1", "spec_3"]
MIN_URBAN_LAND_THRESHOLD = 640  # 1 square mile in acres

# ---------------------------------------------------------------------------
# Spec Ladder Configuration
# ---------------------------------------------------------------------------

SPEC_CONFIGS: dict[str, dict[str, Any]] = {
    "spec_1": {
        "description": "Baseline: State FE, HC1 SE, ln(y) drop zeros, with revenue",
        "fe_type": "state",
        "se_type": "HC1",
        "dv_transform": "ln",
        "revenue_included": True,
        "extra_controls": False,
    },
    "spec_2": {
        "description": "County FE upgrade: County FE, Clustered SE, ln(y) drop zeros, with revenue",
        "fe_type": "county",
        "se_type": "cluster",
        "dv_transform": "ln",
        "revenue_included": True,
        "extra_controls": False,
    },
    "spec_3": {
        "description": "With need controls: County FE, Clustered SE, ln(y) drop zeros, with revenue + extra controls",
        "fe_type": "county",
        "se_type": "cluster",
        "dv_transform": "ln",
        "revenue_included": True,
        "extra_controls": True,
    },
    "spec_4": {
        "description": "Zero-inclusive: County FE, Clustered SE, ln(1+y) keep zeros, with revenue + extra controls",
        "fe_type": "county",
        "se_type": "cluster",
        "dv_transform": "log1p",
        "revenue_included": True,
        "extra_controls": True,
    },
    "spec_5": {
        "description": "Revenue exogeneity test: County FE, Clustered SE, ln(y) drop zeros, NO revenue + extra controls",
        "fe_type": "county",
        "se_type": "cluster",
        "dv_transform": "ln",
        "revenue_included": False,
        "extra_controls": True,
    },
    "spec_6": {
        "description": "State FE + new controls: State FE, HC1 SE, ln(y) drop zeros, with revenue + extra controls",
        "fe_type": "state",
        "se_type": "HC1",
        "dv_transform": "ln",
        "revenue_included": True,
        "extra_controls": True,
    },
}

# Original paper's Table 4 density coefficients for comparison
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
# Helper Functions
# ---------------------------------------------------------------------------

def _get_state_dummy_cols(df: pd.DataFrame) -> list[str]:
    """Find state dummy columns (state_XX) in the DataFrame."""
    return sorted([c for c in df.columns if c.startswith("state_") and c != "state_fips"
                   and len(c) <= 8])  # state_XX format


def build_regression_df(
    panel: pd.DataFrame,
    category: str,
    spec_config: dict[str, Any],
) -> pd.DataFrame:
    """
    Prepare a regression-ready DataFrame for a single expenditure category
    and specification.

    Parameters
    ----------
    panel : pd.DataFrame
        The full analysis panel with all columns.
    category : str
        One of the 12 expenditure categories.
    spec_config : dict
        The specification configuration from SPEC_CONFIGS.

    Returns
    -------
    pd.DataFrame
        Regression-ready DataFrame with dependent variable, independent
        variables, fixed effects, and metadata in attrs.
    """
    dep_col = f"per_capita_{category}"
    ln_dep_col = f"ln_per_capita_{category}"

    df = panel.copy()

    # --- Dependent variable transform ---
    if spec_config["dv_transform"] == "ln":
        # Drop rows where DV <= 0, then take log
        df = df[df[dep_col] > 0].reset_index(drop=True)
        df[ln_dep_col] = np.log(df[dep_col])
    elif spec_config["dv_transform"] == "log1p":
        # Keep ALL rows (including zeros), use log(1+y)
        df = df[df[dep_col] >= 0].reset_index(drop=True)
        df[ln_dep_col] = np.log1p(df[dep_col])
    else:
        raise ValueError(f"Unknown dv_transform: {spec_config['dv_transform']}")

    # --- Build RHS variable list ---
    rhs_vars = list(BASE_VARS)

    if spec_config["revenue_included"]:
        rhs_vars.extend(REVENUE_VARS)

    if spec_config["extra_controls"]:
        rhs_vars.extend(EXTRA_CONTROL_VARS)

    # --- Fixed effects ---
    fe_cols = []
    if spec_config["fe_type"] == "state":
        # Use state dummy columns already in the panel
        state_dummies = _get_state_dummy_cols(df)
        fe_cols.extend(state_dummies)
    elif spec_config["fe_type"] == "county":
        # Create county dummies using pandas get_dummies
        # Drop first to avoid perfect multicollinearity
        county_ids = df["county_id"].astype(str)
        county_dummies = pd.get_dummies(county_ids, prefix="county", drop_first=True, dtype=int)
        # Join all county dummies at once (avoid fragmentation warning)
        df = pd.concat([df, county_dummies], axis=1)
        fe_cols.extend(sorted(county_dummies.columns.tolist()))

    # Year FE: use the pre-built year dummy columns
    year_fe_cols = [c for c in YEAR_DUMMY_COLS if c in df.columns]
    fe_cols.extend(year_fe_cols)

    # Store metadata
    df.attrs["rhs_vars"] = rhs_vars
    df.attrs["fe_cols"] = fe_cols
    df.attrs["ln_dep_col"] = ln_dep_col

    return df


def run_single_spec(
    panel: pd.DataFrame,
    category: str,
    spec_id: str,
) -> dict[str, Any]:
    """
    Run a single OLS regression for one expenditure category and specification.

    Parameters
    ----------
    panel : pd.DataFrame
        The full analysis panel.
    category : str
        One of the 12 expenditure categories.
    spec_id : str
        One of "spec_1" through "spec_6".

    Returns
    -------
    dict
        Regression results including coefficients, std_errors, t_stats,
        p_values, r_squared, n_obs, standardized_effects, and spec metadata.
    """
    spec_config = SPEC_CONFIGS[spec_id]

    try:
        df = build_regression_df(panel, category, spec_config)
    except Exception as e:
        logger.warning(f"Failed to build regression df for {category}/{spec_id}: {e}")
        return _empty_result(spec_config)

    ln_dep_col = df.attrs["ln_dep_col"]
    rhs_vars = df.attrs["rhs_vars"]
    fe_cols = df.attrs["fe_cols"]

    all_rhs = rhs_vars + fe_cols

    # Dependent variable
    y = df[ln_dep_col]

    # Independent variables with constant
    X = sm.add_constant(df[all_rhs])

    # Check we have enough observations
    if len(y) < len(X.columns) + 1:
        logger.warning(
            f"Insufficient observations for {category}/{spec_id}: "
            f"{len(y)} obs vs {len(X.columns)} params"
        )
        return _empty_result(spec_config)

    try:
        model = sm.OLS(y, X)

        # Choose SE type
        if spec_config["se_type"] == "HC1":
            results = model.fit(cov_type="HC1")
        elif spec_config["se_type"] == "cluster":
            # Groups array must be aligned with the (possibly filtered) data
            groups = df["county_id"].values
            results = model.fit(
                cov_type="cluster",
                cov_kwds={"groups": groups},
            )
        else:
            raise ValueError(f"Unknown se_type: {spec_config['se_type']}")
    except Exception as e:
        logger.warning(f"Regression failed for {category}/{spec_id}: {e}")
        return _empty_result(spec_config)

    # Extract results
    coef_names = results.params.index.tolist()

    # Compute standardized coefficients for key sprawl variables
    standardized_effects = {}
    for var in STANDARDIZED_VARS:
        if var in rhs_vars and var in results.params.index:
            raw_coeff = float(results.params[var])
            std_x = float(df[var].std())
            standardized_effects[var] = raw_coeff * std_x
        else:
            standardized_effects[var] = None

    return {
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
        "fe_type": spec_config["fe_type"],
        "se_type": spec_config["se_type"],
        "dv_transform": spec_config["dv_transform"],
        "standardized_effects": standardized_effects,
    }


def _empty_result(spec_config: dict[str, Any]) -> dict[str, Any]:
    """Return an empty result dict for failed regressions."""
    return {
        "coefficients": {},
        "std_errors": {},
        "t_stats": {},
        "p_values": {},
        "r_squared": None,
        "r_squared_adj": None,
        "n_obs": 0,
        "fe_type": spec_config["fe_type"],
        "se_type": spec_config["se_type"],
        "dv_transform": spec_config["dv_transform"],
        "standardized_effects": {},
        "error": "Regression failed — see logs",
    }


def run_all_regressions(
    panel: pd.DataFrame,
) -> dict[str, dict[str, dict[str, Any]]]:
    """
    Run all 12 categories x 6 specs = 72 regressions.

    Returns
    -------
    dict
        {category: {spec_id: result_dict}}
    """
    results: dict[str, dict[str, dict[str, Any]]] = {}
    for category in EXPENDITURE_CATEGORIES:
        results[category] = {}
        for spec_id in SPEC_CONFIGS:
            results[category][spec_id] = run_single_spec(panel, category, spec_id)
    return results


def compute_zero_counts(
    panel: pd.DataFrame,
) -> dict[str, dict[str, Any]]:
    """
    For each expenditure category, count zero/non-positive per-capita values.

    Returns
    -------
    dict
        {category: {"n_zero": int, "pct_zero": float, "n_total": int}}
    """
    counts = {}
    n_total = len(panel)
    for category in EXPENDITURE_CATEGORIES:
        col = f"per_capita_{category}"
        n_zero = int((panel[col] <= 0).sum())
        pct_zero = (n_zero / n_total * 100) if n_total > 0 else 0.0
        counts[category] = {
            "n_zero": n_zero,
            "pct_zero": round(pct_zero, 2),
            "n_total": n_total,
        }
    return counts


def run_robustness_checks(
    panel: pd.DataFrame,
) -> dict[str, Any]:
    """
    Run 4 robustness checks, each re-running Specs 1 and 3 on 4 key categories.

    Checks:
    1. balanced_panel: Filter to in_balanced_panel == True
    2. min_land_threshold: Exclude rows where urban_land_acres < 640
    3. winsorized_density: Clip density at 1st/99th percentiles
    4. static_ua_vintage: Replace density/land/property with static versions

    Parameters
    ----------
    panel : pd.DataFrame
        The full analysis panel with robustness columns.

    Returns
    -------
    dict
        {check_name: {description, n_counties, results, ...}}
    """
    robustness_results: dict[str, Any] = {}

    def _run_specs(subset: pd.DataFrame) -> dict[str, dict[str, Any]]:
        """Run ROBUSTNESS_SPECS on ROBUSTNESS_CATEGORIES for a given subset."""
        results: dict[str, dict[str, Any]] = {}
        for cat in ROBUSTNESS_CATEGORIES:
            results[cat] = {}
            for spec_id in ROBUSTNESS_SPECS:
                results[cat][spec_id] = run_single_spec(subset, cat, spec_id)
        return results

    # 1. Balanced panel
    bp_subset = panel[panel["in_balanced_panel"] == True].copy()
    robustness_results["balanced_panel"] = {
        "description": "Restricted to counties appearing in all 3 years",
        "n_counties": int(bp_subset["county_id"].nunique()),
        "results": _run_specs(bp_subset),
    }

    # 2. Minimum land threshold
    excluded_mask = panel["urban_land_acres"] < MIN_URBAN_LAND_THRESHOLD
    ml_subset = panel[~excluded_mask].copy()
    robustness_results["min_land_threshold"] = {
        "description": f"Excluded counties with urban_land_acres < {MIN_URBAN_LAND_THRESHOLD} acres (1 sq mile)",
        "n_counties": int(ml_subset["county_id"].nunique()),
        "n_excluded": int(excluded_mask.sum()),
        "results": _run_specs(ml_subset),
    }

    # 3. Winsorized density
    wd_subset = panel.copy()
    p1 = float(np.percentile(wd_subset["density"].dropna(), 1))
    p99 = float(np.percentile(wd_subset["density"].dropna(), 99))
    wd_subset["density"] = wd_subset["density"].clip(lower=p1, upper=p99)
    robustness_results["winsorized_density"] = {
        "description": "Density clipped at 1st and 99th percentiles",
        "n_counties": int(wd_subset["county_id"].nunique()),
        "cutoffs": {"p1": p1, "p99": p99},
        "results": _run_specs(wd_subset),
    }

    # 4. Static UA vintage
    sua_subset = panel.copy()
    sua_subset["density"] = sua_subset["density_static"]
    sua_subset["urban_land_acres"] = sua_subset["urban_land_acres_static"]
    sua_subset["property_value_per_acre"] = sua_subset["property_value_per_acre_static"]
    sua_subset = sua_subset.dropna(
        subset=["density", "urban_land_acres", "property_value_per_acre"]
    ).copy()
    # Also remove rows with inf values (e.g., density_static = inf when urban_land_acres_static = 0)
    sua_subset = sua_subset[
        np.isfinite(sua_subset["density"])
        & np.isfinite(sua_subset["urban_land_acres"])
        & np.isfinite(sua_subset["property_value_per_acre"])
    ].copy()
    robustness_results["static_ua_vintage"] = {
        "description": "Using 2020 UA vintage (2022 values) for density, land area, and property value per acre",
        "n_counties": int(sua_subset["county_id"].nunique()),
        "results": _run_specs(sua_subset),
    }

    return robustness_results


def build_full_output(
    panel: pd.DataFrame,
) -> dict[str, Any]:
    """
    Run all regressions and package results with spec definitions,
    original paper comparison, and zero counts.

    Returns
    -------
    dict
        Full output dict with specs, results, original_coefficients, zero_counts,
        and metadata.
    """
    regression_results = run_all_regressions(panel)
    zero_counts = compute_zero_counts(panel)
    robustness = run_robustness_checks(panel)

    return {
        "specs": {
            spec_id: {
                "description": config["description"],
                "fe_type": config["fe_type"],
                "se_type": config["se_type"],
                "dv_transform": config["dv_transform"],
                "revenue_included": config["revenue_included"],
                "extra_controls": config["extra_controls"],
            }
            for spec_id, config in SPEC_CONFIGS.items()
        },
        "results": regression_results,
        "original_coefficients": {
            "source": "Carruthers & Ulfarsson (2003), Table 4",
            "density_coefficients": ORIGINAL_DENSITY_COEFFICIENTS,
        },
        "zero_counts": zero_counts,
        "robustness": robustness,
        "metadata": {
            "n_states": int(len(panel["state_fips"].unique())),
            "n_counties": int(
                panel.drop_duplicates(["state_fips", "county_fips"]).shape[0]
            ),
            "years": sorted(int(y) for y in panel["year"].unique()),
            "total_observations": len(panel),
            "reference_state": "TX (FIPS 48)",
            "reference_year": REFERENCE_YEAR,
            "n_specs": len(SPEC_CONFIGS),
            "n_categories": len(EXPENDITURE_CATEGORIES),
            "n_regressions": len(SPEC_CONFIGS) * len(EXPENDITURE_CATEGORIES),
        },
    }


def print_density_summary(
    regression_results: dict[str, dict[str, dict[str, Any]]],
) -> None:
    """
    Print a summary table comparing density coefficients across specs
    and to the original paper.
    """
    header = (
        f"{'Category':<25} {'Spec':>6} {'Coef':>8} {'t-stat':>8} {'p-val':>8} "
        f"{'R-sq':>8} {'N':>6}  "
        f"{'Orig':>8}"
    )
    print("=" * len(header))
    print("Density Coefficient Comparison Across Spec Ladder")
    print("=" * len(header))
    print(header)
    print("-" * len(header))

    for cat in EXPENDITURE_CATEGORIES:
        orig = ORIGINAL_DENSITY_COEFFICIENTS[cat]
        orig_coef = orig["coefficient"]
        for spec_id in SPEC_CONFIGS:
            res = regression_results[cat][spec_id]
            if res["n_obs"] == 0:
                print(f"{cat:<25} {spec_id:>6} {'FAILED':>8}")
                continue
            coef = res["coefficients"].get("density", float("nan"))
            t_stat = res["t_stats"].get("density", float("nan"))
            p_val = res["p_values"].get("density", float("nan"))
            r_sq = res["r_squared"]
            n = res["n_obs"]

            orig_str = f"{orig_coef:>8.3f}" if spec_id == "spec_1" else ""
            print(
                f"{cat:<25} {spec_id:>6} {coef:>8.4f} {t_stat:>8.2f} "
                f"{p_val:>8.4f} {r_sq:>8.4f} {n:>6d}  {orig_str}"
            )
        print()

    print("=" * len(header))
    print(
        "Note: Original coefficients from Carruthers & Ulfarsson (2003), "
        "Table 4 (shown with Spec 1 only)"
    )
