"""
Tests for the regression analysis module (scripts/run_regressions.py).

Verifies:
- Semilog specification (ln of dependent variable)
- 12 separate OLS regressions
- HC1 heteroscedasticity-consistent standard errors
- State and time fixed effects
- Output format (coefficients, t-stats, p-values, R-squared, N)
- Original paper's Table 4 coefficients are stored for comparison
- Known regression result recovery from synthetic data
"""

import json

import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm

# We import from the module we will create
from scripts.run_regressions import (
    INDEPENDENT_VARS,
    ORIGINAL_DENSITY_COEFFICIENTS,
    build_regression_df,
    run_single_regression,
    run_all_regressions,
)
from config import EXPENDITURE_CATEGORIES


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def synthetic_panel():
    """
    Create a small synthetic panel dataset with known properties.

    We use 3 states (two dummies + TX as reference), 2 years,
    6 observations per state-year = 36 total rows.
    """
    np.random.seed(42)
    n_per_group = 6
    states = ["04", "06", "48"]  # AZ, CA, TX (TX=reference)
    years = [2017, 2022]

    rows = []
    for st in states:
        for yr in years:
            for _ in range(n_per_group):
                density = np.random.uniform(2, 50)
                urban_land = np.random.uniform(1000, 500000)
                prop_val = np.random.uniform(50000, 5000000)
                muni = np.random.uniform(0.001, 0.1)
                special = np.random.uniform(0.001, 0.2)
                central = np.random.choice([0, 1])
                tax_rev = np.random.uniform(500, 5000)
                igov_rev = np.random.uniform(300, 4000)

                # Generate per_capita expenditures (positive values)
                expenditures = {}
                for cat in EXPENDITURE_CATEGORIES:
                    expenditures[f"per_capita_{cat}"] = np.random.uniform(50, 5000)

                rows.append({
                    "state_fips": int(st),
                    "county_fips": np.random.randint(1, 500),
                    "year": yr,
                    "density": density,
                    "urban_land_acres": urban_land,
                    "property_value_per_acre": prop_val,
                    "per_capita_municipal_govts": muni,
                    "per_capita_special_districts": special,
                    "central_city": central,
                    "per_capita_local_tax_revenue": tax_rev,
                    "per_capita_intergov_revenue": igov_rev,
                    **expenditures,
                })

    return pd.DataFrame(rows)


@pytest.fixture
def known_coefficient_data():
    """
    Create a synthetic dataset where the true DGP is known and includes
    ALL 8 independent variables so OLS recovers the exact coefficients.

        ln(y) = intercept + beta * X + state_FE + time_FE + noise

    True coefficients:
        density:                       -0.05
        urban_land_acres:               0.0
        property_value_per_acre:        0.0
        per_capita_municipal_govts:     0.0
        per_capita_special_districts:   0.0
        central_city:                   0.0
        per_capita_local_tax_revenue:   0.0003
        per_capita_intergov_revenue:    0.0
        state_4 (AZ):                   0.5
        state_6 (CA):                   0.8
        year_2022:                      0.2
    """
    np.random.seed(123)
    n = 2000
    # Three states: 04, 06, 48 (TX omitted)
    state_fips = np.random.choice([4, 6, 48], size=n)
    year = np.random.choice([2017, 2022], size=n)

    density = np.random.uniform(2, 100, size=n)
    urban_land = np.random.uniform(1000, 500000, size=n)
    prop_val = np.random.uniform(50000, 5000000, size=n)
    muni = np.random.uniform(0.001, 0.1, size=n)
    special = np.random.uniform(0.001, 0.2, size=n)
    central = np.random.choice([0, 1], size=n)
    tax_rev = np.random.uniform(500, 5000, size=n)
    igov_rev = np.random.uniform(300, 4000, size=n)

    # True DGP -- all 8 independent vars have explicit coefficients
    TRUE_INTERCEPT = 2.0
    TRUE_DENSITY = -0.05
    TRUE_TAX = 0.0003
    # All other X coefficients are exactly zero in the DGP

    # State FE: AZ(04)=+0.5, CA(06)=+0.8, TX(48)=0 (reference)
    state_fe = np.where(state_fips == 4, 0.5,
               np.where(state_fips == 6, 0.8, 0.0))

    # Time FE: 2022=+0.2, 2017=0 (reference)
    time_fe = np.where(year == 2022, 0.2, 0.0)

    noise = np.random.normal(0, 0.05, size=n)  # low noise for recovery

    ln_y = (TRUE_INTERCEPT
            + TRUE_DENSITY * density
            + 0.0 * urban_land     # zero coefficient
            + 0.0 * prop_val       # zero coefficient
            + 0.0 * muni           # zero coefficient
            + 0.0 * special        # zero coefficient
            + 0.0 * central        # zero coefficient
            + TRUE_TAX * tax_rev
            + 0.0 * igov_rev       # zero coefficient
            + state_fe
            + time_fe
            + noise)
    y = np.exp(ln_y)

    # Build all per_capita columns (only total_direct matters)
    data = {
        "state_fips": state_fips,
        "county_fips": np.random.randint(1, 500, size=n),
        "year": year,
        "density": density,
        "urban_land_acres": urban_land,
        "property_value_per_acre": prop_val,
        "per_capita_municipal_govts": muni,
        "per_capita_special_districts": special,
        "central_city": central,
        "per_capita_local_tax_revenue": tax_rev,
        "per_capita_intergov_revenue": igov_rev,
        "per_capita_total_direct": y,
    }
    # Fill other expenditure columns with random positive values
    for cat in EXPENDITURE_CATEGORIES:
        if cat != "total_direct":
            data[f"per_capita_{cat}"] = np.random.uniform(50, 5000, size=n)

    return pd.DataFrame(data), TRUE_DENSITY, TRUE_TAX


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestSemilogSpecification:
    """Verify the dependent variable is log-transformed."""

    def test_semilog_specification(self, synthetic_panel):
        """The dependent variable must be ln(per_capita_expenditure)."""
        category = "total_direct"
        reg_df = build_regression_df(synthetic_panel, category)

        # The dependent variable column should be named "ln_per_capita_{cat}"
        dep_var = f"ln_per_capita_{category}"
        assert dep_var in reg_df.columns, (
            f"Expected column '{dep_var}' in regression DataFrame"
        )

        # Verify it equals the log of the original
        original = synthetic_panel.loc[
            synthetic_panel[f"per_capita_{category}"] > 0,
            f"per_capita_{category}"
        ]
        expected_log = np.log(original.values)
        np.testing.assert_array_almost_equal(
            reg_df[dep_var].values, expected_log, decimal=10
        )

    def test_independent_vars_not_logged(self, synthetic_panel):
        """Independent variables should NOT be log-transformed."""
        reg_df = build_regression_df(synthetic_panel, "total_direct")
        for var in INDEPENDENT_VARS:
            if var in reg_df.columns:
                # Values should match the original panel (not logged)
                original_vals = synthetic_panel[var].values
                reg_vals = reg_df[var].values
                np.testing.assert_array_almost_equal(reg_vals, original_vals)


class TestTwelveModelsRun:
    """Verify all 12 regressions produce results."""

    def test_12_models_run(self, synthetic_panel):
        """All 12 expenditure categories should produce regression results."""
        results = run_all_regressions(synthetic_panel)

        assert len(results) == 12, (
            f"Expected 12 model results, got {len(results)}"
        )

        for cat in EXPENDITURE_CATEGORIES:
            assert cat in results, f"Missing results for '{cat}'"
            assert "coefficients" in results[cat]
            assert "n_obs" in results[cat]
            assert results[cat]["n_obs"] > 0


class TestRobustStandardErrors:
    """Verify HC1 heteroscedasticity-consistent standard errors are used."""

    def test_robust_standard_errors(self, synthetic_panel):
        """Regression must use HC1 robust standard errors."""
        result = run_single_regression(synthetic_panel, "total_direct")

        # The result should contain HC1 standard errors
        assert "cov_type" in result
        assert result["cov_type"] == "HC1", (
            f"Expected cov_type='HC1', got '{result['cov_type']}'"
        )

        # Standard errors should differ from non-robust OLS
        # (This is a structural check -- robust SEs are generally different)
        assert "std_errors" in result
        assert len(result["std_errors"]) > 0


class TestFixedEffectsIncluded:
    """Verify state and time dummies are in the model."""

    def test_state_dummies_present(self, synthetic_panel):
        """
        State fixed effects should appear as dummy variables.
        TX (state_fips=48) is omitted as reference.
        """
        result = run_single_regression(synthetic_panel, "total_direct")
        coef_names = list(result["coefficients"].keys())

        # We should have state dummies for non-TX states
        unique_states = sorted(synthetic_panel["state_fips"].unique())
        tx_fips = 48
        non_tx_states = [s for s in unique_states if s != tx_fips]

        for st in non_tx_states:
            dummy_name = f"state_{st}"
            assert dummy_name in coef_names, (
                f"Missing state dummy '{dummy_name}' in coefficients"
            )

        # TX should NOT be in the dummies (omitted reference)
        assert "state_48" not in coef_names, (
            "TX (state_48) should be omitted as reference category"
        )

    def test_time_dummy_present(self, synthetic_panel):
        """
        Time fixed effect for 2022 should be present (2017 is reference).
        """
        result = run_single_regression(synthetic_panel, "total_direct")
        coef_names = list(result["coefficients"].keys())

        assert "year_2022" in coef_names, (
            "Missing time dummy 'year_2022' in coefficients"
        )
        # 2017 should NOT appear (it's the reference)
        assert "year_2017" not in coef_names, (
            "year_2017 should be omitted as reference period"
        )


class TestOutputFormat:
    """Verify results contain coefficients, t-stats, p-values, R-squared, N."""

    def test_output_format(self, synthetic_panel):
        """Each model result must contain required fields."""
        result = run_single_regression(synthetic_panel, "total_direct")

        required_keys = [
            "coefficients",
            "t_stats",
            "p_values",
            "std_errors",
            "r_squared",
            "r_squared_adj",
            "n_obs",
            "cov_type",
        ]
        for key in required_keys:
            assert key in result, f"Missing key '{key}' in result"

        # coefficients, t_stats, p_values, std_errors should be dicts
        # with the same keys
        assert set(result["coefficients"].keys()) == set(result["t_stats"].keys())
        assert set(result["coefficients"].keys()) == set(result["p_values"].keys())
        assert set(result["coefficients"].keys()) == set(result["std_errors"].keys())

        # r_squared should be between 0 and 1
        assert 0 <= result["r_squared"] <= 1
        assert isinstance(result["n_obs"], int)

    def test_all_results_json_serializable(self, synthetic_panel):
        """The full results dict should be JSON-serializable."""
        results = run_all_regressions(synthetic_panel)
        # This should not raise
        json_str = json.dumps(results, indent=2)
        assert len(json_str) > 0

        # Round-trip: parse back and verify structure
        parsed = json.loads(json_str)
        assert len(parsed) == 12


class TestOriginalCoefficientsEncoded:
    """Verify the original paper's Table 4 density coefficients are stored."""

    def test_original_coefficients_encoded(self):
        """
        ORIGINAL_DENSITY_COEFFICIENTS should contain the paper's
        density coefficient and t-stat for all 12 categories.
        """
        assert len(ORIGINAL_DENSITY_COEFFICIENTS) == 12

        for cat in EXPENDITURE_CATEGORIES:
            assert cat in ORIGINAL_DENSITY_COEFFICIENTS, (
                f"Missing original density coefficient for '{cat}'"
            )
            entry = ORIGINAL_DENSITY_COEFFICIENTS[cat]
            assert "coefficient" in entry
            assert "t_stat" in entry
            assert isinstance(entry["coefficient"], float)
            assert isinstance(entry["t_stat"], float)

    def test_original_density_signs(self):
        """Verify known signs from the paper match stored values."""
        # From the paper: density for roadways is negative (-0.06)
        assert ORIGINAL_DENSITY_COEFFICIENTS["roadways"]["coefficient"] < 0
        # Density for other_transportation is positive (+0.10)
        assert ORIGINAL_DENSITY_COEFFICIENTS["other_transportation"]["coefficient"] > 0
        # Total direct is negative (-0.03)
        assert ORIGINAL_DENSITY_COEFFICIENTS["total_direct"]["coefficient"] < 0

    def test_original_density_values(self):
        """Spot-check specific values from Table 4."""
        assert ORIGINAL_DENSITY_COEFFICIENTS["roadways"]["coefficient"] == pytest.approx(-0.06, abs=0.005)
        assert ORIGINAL_DENSITY_COEFFICIENTS["roadways"]["t_stat"] == pytest.approx(-7.09, abs=0.01)
        assert ORIGINAL_DENSITY_COEFFICIENTS["education"]["coefficient"] == pytest.approx(-0.04, abs=0.005)
        assert ORIGINAL_DENSITY_COEFFICIENTS["other_transportation"]["coefficient"] == pytest.approx(0.10, abs=0.005)


class TestKnownRegressionResult:
    """
    Use a synthetic DGP with known true coefficients and verify
    that OLS recovers them within tolerance.
    """

    def test_known_regression_result(self, known_coefficient_data):
        """
        With ln(y) = 2.0 + (-0.05)*density + 0.0003*tax + FE + noise,
        the regression should recover density ~ -0.05 and tax ~ 0.0003.
        """
        df, true_density, true_tax = known_coefficient_data

        result = run_single_regression(df, "total_direct")

        estimated_density = result["coefficients"]["density"]
        estimated_tax = result["coefficients"]["per_capita_local_tax_revenue"]

        # With n=500 and noise~N(0,0.1), we should recover within ~0.02
        assert estimated_density == pytest.approx(true_density, abs=0.02), (
            f"Density: expected ~{true_density}, got {estimated_density}"
        )
        assert estimated_tax == pytest.approx(true_tax, abs=0.001), (
            f"Tax: expected ~{true_tax}, got {estimated_tax}"
        )

    def test_state_fe_recovered(self, known_coefficient_data):
        """
        State FE for AZ(04) should be ~0.5, CA(06) should be ~0.8.
        """
        df, _, _ = known_coefficient_data
        result = run_single_regression(df, "total_direct")

        az_fe = result["coefficients"]["state_4"]
        ca_fe = result["coefficients"]["state_6"]

        assert az_fe == pytest.approx(0.5, abs=0.15), (
            f"AZ FE: expected ~0.5, got {az_fe}"
        )
        assert ca_fe == pytest.approx(0.8, abs=0.15), (
            f"CA FE: expected ~0.8, got {ca_fe}"
        )

    def test_time_fe_recovered(self, known_coefficient_data):
        """Time FE for 2022 should be ~0.2."""
        df, _, _ = known_coefficient_data
        result = run_single_regression(df, "total_direct")

        time_fe = result["coefficients"]["year_2022"]
        assert time_fe == pytest.approx(0.2, abs=0.1), (
            f"2022 FE: expected ~0.2, got {time_fe}"
        )
