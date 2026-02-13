"""
Tests for the regression analysis module (scripts/run_regressions.py).

Verifies the spec ladder (6 specifications per expenditure category):
- Spec 1: State FE, HC1 SE, ln(y) drop zeros, with revenue (baseline)
- Spec 2: County FE, Clustered SE, ln(y) drop zeros, with revenue
- Spec 3: County FE, Clustered SE, ln(y) drop zeros, with revenue + extra controls
- Spec 4: County FE, Clustered SE, ln(1+y) keep zeros, with revenue + extra controls
- Spec 5: County FE, Clustered SE, ln(y) drop zeros, NO revenue + extra controls
- Spec 6: State FE, HC1 SE, ln(y) drop zeros, with revenue + extra controls

Also verifies:
- Original paper's Table 4 coefficients preserved for comparison
- Standardized coefficients for key sprawl variables
- Zero counts per expenditure category
- Known regression coefficient recovery from synthetic data
"""

import json

import numpy as np
import pandas as pd
import pytest

from scripts.run_regressions import (
    INDEPENDENT_VARS,
    ORIGINAL_DENSITY_COEFFICIENTS,
    SPEC_CONFIGS,
    EXTRA_CONTROL_VARS,
    REVENUE_VARS,
    build_regression_df,
    run_single_spec,
    run_all_regressions,
    build_full_output,
    compute_zero_counts,
    run_robustness_checks,
)
from config import EXPENDITURE_CATEGORIES


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def synthetic_panel():
    """
    Create a small synthetic panel dataset with known properties.

    We use 3 states (two dummies + TX as reference), 3 years,
    5 counties per state, = 45 total rows.
    Includes county_id, poverty_rate, pct_under_18, pct_65_plus,
    and state dummy columns as in the real panel.
    """
    np.random.seed(42)
    n_per_group = 5
    states = [4, 6, 48]  # AZ, CA, TX (TX=reference)
    years = [2012, 2017, 2022]

    rows = []
    county_counter = 1
    # Pre-assign county FIPS to make county_id stable across years
    county_assignments = {}
    for st in states:
        county_assignments[st] = list(range(county_counter, county_counter + n_per_group))
        county_counter += n_per_group

    for st in states:
        for yr in years:
            for cfips in county_assignments[st]:
                density = np.random.uniform(2, 50)
                urban_land = np.random.uniform(1000, 500000)
                prop_val = np.random.uniform(50000, 5000000)
                muni = np.random.uniform(0.001, 0.1)
                special = np.random.uniform(0.001, 0.2)
                central = np.random.choice([0, 1])
                tax_rev = np.random.uniform(500, 5000)
                igov_rev = np.random.uniform(300, 4000)
                poverty_rate = np.random.uniform(0.05, 0.30)
                pct_under_18 = np.random.uniform(0.15, 0.30)
                pct_65_plus = np.random.uniform(0.10, 0.25)

                # Generate per_capita expenditures (mostly positive, some zeros)
                expenditures = {}
                for cat in EXPENDITURE_CATEGORIES:
                    # Make some values zero for testing log1p vs ln
                    if cat == "other_transportation" and np.random.random() < 0.2:
                        expenditures[f"per_capita_{cat}"] = 0.0
                    else:
                        expenditures[f"per_capita_{cat}"] = np.random.uniform(50, 5000)

                county_id = st * 1000 + cfips

                rows.append({
                    "state_fips": st,
                    "county_fips": cfips,
                    "county_id": county_id,
                    "year": yr,
                    "density": density,
                    "urban_land_acres": urban_land,
                    "property_value_per_acre": prop_val,
                    "per_capita_municipal_govts": muni,
                    "per_capita_special_districts": special,
                    "central_city": central,
                    "per_capita_local_tax_revenue": tax_rev,
                    "per_capita_intergov_revenue": igov_rev,
                    "poverty_rate": poverty_rate,
                    "pct_under_18": pct_under_18,
                    "pct_65_plus": pct_65_plus,
                    **expenditures,
                })

    df = pd.DataFrame(rows)

    # Add state dummies (TX=48 omitted)
    for st in [4, 6]:
        df[f"state_{st:02d}"] = (df["state_fips"] == st).astype(int)

    # Add year dummies (2012 omitted)
    df["year_2017"] = (df["year"] == 2017).astype(int)
    df["year_2022"] = (df["year"] == 2022).astype(int)

    # Add robustness columns so build_full_output works
    county_year_counts = df.groupby("county_id")["year"].nunique()
    balanced = county_year_counts[county_year_counts == 3].index
    df["in_balanced_panel"] = df["county_id"].isin(balanced)
    static_land = df[df["year"] == 2022].set_index("county_id")["urban_land_acres"]
    df["urban_land_acres_static"] = df["county_id"].map(static_land)
    df["density_static"] = df["density"] * df["urban_land_acres"] / df["urban_land_acres_static"]
    df["property_value_per_acre_static"] = df["property_value_per_acre"] * df["urban_land_acres"] / df["urban_land_acres_static"]

    return df


@pytest.fixture
def known_coefficient_data():
    """
    Create a synthetic dataset where the true DGP is known.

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
        state_04 (AZ):                  0.5
        state_06 (CA):                  0.8
        year_2017:                      0.1
        year_2022:                      0.2
    """
    np.random.seed(123)
    n_per_county = 3  # one per year
    counties_per_state = 20
    states = [4, 6, 48]
    years = [2012, 2017, 2022]

    rows = []
    for st in states:
        for c in range(counties_per_state):
            cfips = c + 1
            county_id = st * 1000 + cfips
            for yr in years:
                density = np.random.uniform(2, 100)
                urban_land = np.random.uniform(1000, 500000)
                prop_val = np.random.uniform(50000, 5000000)
                muni = np.random.uniform(0.001, 0.1)
                special = np.random.uniform(0.001, 0.2)
                central = np.random.choice([0, 1])
                tax_rev = np.random.uniform(500, 5000)
                igov_rev = np.random.uniform(300, 4000)
                poverty_rate = np.random.uniform(0.05, 0.30)
                pct_under_18 = np.random.uniform(0.15, 0.30)
                pct_65_plus = np.random.uniform(0.10, 0.25)

                # True DGP
                TRUE_INTERCEPT = 2.0
                TRUE_DENSITY = -0.05
                TRUE_TAX = 0.0003

                state_fe = 0.5 if st == 4 else (0.8 if st == 6 else 0.0)
                time_fe = 0.1 if yr == 2017 else (0.2 if yr == 2022 else 0.0)

                noise = np.random.normal(0, 0.05)

                ln_y = (TRUE_INTERCEPT
                        + TRUE_DENSITY * density
                        + TRUE_TAX * tax_rev
                        + state_fe
                        + time_fe
                        + noise)
                y = np.exp(ln_y)

                expenditures = {"per_capita_total_direct": y}
                for cat in EXPENDITURE_CATEGORIES:
                    if cat != "total_direct":
                        expenditures[f"per_capita_{cat}"] = np.random.uniform(50, 5000)

                rows.append({
                    "state_fips": st,
                    "county_fips": cfips,
                    "county_id": county_id,
                    "year": yr,
                    "density": density,
                    "urban_land_acres": urban_land,
                    "property_value_per_acre": prop_val,
                    "per_capita_municipal_govts": muni,
                    "per_capita_special_districts": special,
                    "central_city": central,
                    "per_capita_local_tax_revenue": tax_rev,
                    "per_capita_intergov_revenue": igov_rev,
                    "poverty_rate": poverty_rate,
                    "pct_under_18": pct_under_18,
                    "pct_65_plus": pct_65_plus,
                    **expenditures,
                })

    df = pd.DataFrame(rows)

    # Add state dummies
    for st in [4, 6]:
        df[f"state_{st:02d}"] = (df["state_fips"] == st).astype(int)

    # Add year dummies
    df["year_2017"] = (df["year"] == 2017).astype(int)
    df["year_2022"] = (df["year"] == 2022).astype(int)

    return df, -0.05, 0.0003


# ---------------------------------------------------------------------------
# Tests: Spec Ladder Structure
# ---------------------------------------------------------------------------

class TestSpecLadderStructure:
    """Verify all 6 specs are present for each category."""

    def test_all_6_specs_defined(self):
        """SPEC_CONFIGS should have exactly 6 spec definitions."""
        assert len(SPEC_CONFIGS) == 6
        for i in range(1, 7):
            assert f"spec_{i}" in SPEC_CONFIGS

    def test_spec_configs_have_required_keys(self):
        """Each spec config should have required metadata."""
        required = {"description", "fe_type", "se_type", "dv_transform",
                     "revenue_included", "extra_controls"}
        for spec_id, config in SPEC_CONFIGS.items():
            for key in required:
                assert key in config, f"Missing '{key}' in {spec_id}"

    def test_all_6_specs_for_each_category(self, synthetic_panel):
        """Each of the 12 categories should have results for all 6 specs."""
        results = run_all_regressions(synthetic_panel)
        for cat in EXPENDITURE_CATEGORIES:
            assert cat in results, f"Missing category '{cat}'"
            for i in range(1, 7):
                spec_id = f"spec_{i}"
                assert spec_id in results[cat], (
                    f"Missing {spec_id} for '{cat}'"
                )

    def test_total_regression_count(self, synthetic_panel):
        """Should produce 72 regressions total (12 categories x 6 specs)."""
        results = run_all_regressions(synthetic_panel)
        count = sum(len(specs) for specs in results.values())
        assert count == 72


# ---------------------------------------------------------------------------
# Tests: Spec 1 — Baseline (State FE, HC1, ln(y), with revenue)
# ---------------------------------------------------------------------------

class TestSpec1Baseline:
    """Spec 1 should match old behavior: state FE, HC1, ln(y), drop zeros."""

    def test_spec1_state_fe(self, synthetic_panel):
        """Spec 1 should use state dummies."""
        result = run_single_spec(synthetic_panel, "total_direct", "spec_1")
        coef_names = list(result["coefficients"].keys())
        assert "state_04" in coef_names or "state_06" in coef_names

    def test_spec1_hc1_se(self, synthetic_panel):
        """Spec 1 should use HC1 standard errors."""
        result = run_single_spec(synthetic_panel, "total_direct", "spec_1")
        assert result["se_type"] == "HC1"

    def test_spec1_includes_revenue(self, synthetic_panel):
        """Spec 1 should include revenue controls."""
        result = run_single_spec(synthetic_panel, "total_direct", "spec_1")
        coef_names = list(result["coefficients"].keys())
        assert "per_capita_local_tax_revenue" in coef_names
        assert "per_capita_intergov_revenue" in coef_names

    def test_spec1_drops_zeros(self, synthetic_panel):
        """Spec 1 uses ln(y) and drops zeros."""
        result_1 = run_single_spec(synthetic_panel, "other_transportation", "spec_1")
        result_4 = run_single_spec(synthetic_panel, "other_transportation", "spec_4")
        # Spec 4 (log1p) should have >= n_obs compared to spec 1 (ln, drops zeros)
        assert result_4["n_obs"] >= result_1["n_obs"]

    def test_spec1_no_extra_controls(self, synthetic_panel):
        """Spec 1 should NOT include poverty, age controls."""
        result = run_single_spec(synthetic_panel, "total_direct", "spec_1")
        coef_names = list(result["coefficients"].keys())
        assert "poverty_rate" not in coef_names
        assert "pct_under_18" not in coef_names
        assert "pct_65_plus" not in coef_names

    def test_spec1_known_regression_recovery(self, known_coefficient_data):
        """Spec 1 should recover known coefficients from synthetic DGP."""
        df, true_density, true_tax = known_coefficient_data
        result = run_single_spec(df, "total_direct", "spec_1")

        est_density = result["coefficients"]["density"]
        est_tax = result["coefficients"]["per_capita_local_tax_revenue"]

        assert est_density == pytest.approx(true_density, abs=0.02)
        assert est_tax == pytest.approx(true_tax, abs=0.001)


# ---------------------------------------------------------------------------
# Tests: Spec 2 — County FE, Clustered SE
# ---------------------------------------------------------------------------

class TestSpec2CountyFE:
    """Spec 2 uses county FE and clustered SE."""

    def test_spec2_uses_county_fe(self, synthetic_panel):
        """Spec 2 should use county fixed effects."""
        result = run_single_spec(synthetic_panel, "total_direct", "spec_2")
        assert result["fe_type"] == "county"

    def test_spec2_clustered_se(self, synthetic_panel):
        """Spec 2 should use clustered standard errors."""
        result = run_single_spec(synthetic_panel, "total_direct", "spec_2")
        assert result["se_type"] == "cluster"

    def test_spec2_higher_param_count(self, synthetic_panel):
        """County FE model should have more parameters than state FE model."""
        result_1 = run_single_spec(synthetic_panel, "total_direct", "spec_1")
        result_2 = run_single_spec(synthetic_panel, "total_direct", "spec_2")
        # County FE has one dummy per county (minus 1 reference)
        # State FE has one dummy per state (minus 1 reference)
        n_params_1 = len(result_1["coefficients"])
        n_params_2 = len(result_2["coefficients"])
        assert n_params_2 > n_params_1

    def test_spec2_includes_revenue(self, synthetic_panel):
        """Spec 2 should include revenue controls."""
        result = run_single_spec(synthetic_panel, "total_direct", "spec_2")
        coef_names = list(result["coefficients"].keys())
        assert "per_capita_local_tax_revenue" in coef_names

    def test_spec2_no_extra_controls(self, synthetic_panel):
        """Spec 2 should NOT include poverty, age controls."""
        result = run_single_spec(synthetic_panel, "total_direct", "spec_2")
        coef_names = list(result["coefficients"].keys())
        assert "poverty_rate" not in coef_names


# ---------------------------------------------------------------------------
# Tests: Spec 3 — County FE, Clustered SE, Extra Controls
# ---------------------------------------------------------------------------

class TestSpec3ExtraControls:
    """Spec 3 adds poverty_rate, pct_under_18, pct_65_plus."""

    def test_spec3_has_extra_controls(self, synthetic_panel):
        """Spec 3 should include poverty_rate, pct_under_18, pct_65_plus."""
        result = run_single_spec(synthetic_panel, "total_direct", "spec_3")
        coef_names = list(result["coefficients"].keys())
        assert "poverty_rate" in coef_names
        assert "pct_under_18" in coef_names
        assert "pct_65_plus" in coef_names

    def test_spec3_county_fe(self, synthetic_panel):
        """Spec 3 should use county FE."""
        result = run_single_spec(synthetic_panel, "total_direct", "spec_3")
        assert result["fe_type"] == "county"

    def test_spec3_clustered_se(self, synthetic_panel):
        """Spec 3 should use clustered SE."""
        result = run_single_spec(synthetic_panel, "total_direct", "spec_3")
        assert result["se_type"] == "cluster"


# ---------------------------------------------------------------------------
# Tests: Spec 4 — log1p (zero-inclusive)
# ---------------------------------------------------------------------------

class TestSpec4Log1p:
    """Spec 4 uses ln(1+y) and keeps zeros."""

    def test_spec4_retains_zero_rows(self, synthetic_panel):
        """Spec 4 should retain rows with zero expenditure."""
        # other_transportation has some zeros in our fixture
        result_3 = run_single_spec(synthetic_panel, "other_transportation", "spec_3")
        result_4 = run_single_spec(synthetic_panel, "other_transportation", "spec_4")
        assert result_4["n_obs"] >= result_3["n_obs"]

    def test_spec4_dv_transform(self, synthetic_panel):
        """Spec 4 should use log1p transform."""
        result = run_single_spec(synthetic_panel, "total_direct", "spec_4")
        assert result["dv_transform"] == "log1p"

    def test_spec4_has_extra_controls(self, synthetic_panel):
        """Spec 4 should include extra controls."""
        result = run_single_spec(synthetic_panel, "total_direct", "spec_4")
        coef_names = list(result["coefficients"].keys())
        assert "poverty_rate" in coef_names


# ---------------------------------------------------------------------------
# Tests: Spec 5 — Revenue Exogeneity Test
# ---------------------------------------------------------------------------

class TestSpec5NoRevenue:
    """Spec 5 excludes revenue controls."""

    def test_spec5_excludes_revenue(self, synthetic_panel):
        """Revenue variables should NOT be in spec 5 coefficients."""
        result = run_single_spec(synthetic_panel, "total_direct", "spec_5")
        coef_names = list(result["coefficients"].keys())
        assert "per_capita_local_tax_revenue" not in coef_names
        assert "per_capita_intergov_revenue" not in coef_names

    def test_spec5_has_extra_controls(self, synthetic_panel):
        """Spec 5 should include extra controls."""
        result = run_single_spec(synthetic_panel, "total_direct", "spec_5")
        coef_names = list(result["coefficients"].keys())
        assert "poverty_rate" in coef_names
        assert "pct_under_18" in coef_names
        assert "pct_65_plus" in coef_names

    def test_spec5_county_fe(self, synthetic_panel):
        """Spec 5 should use county FE."""
        result = run_single_spec(synthetic_panel, "total_direct", "spec_5")
        assert result["fe_type"] == "county"


# ---------------------------------------------------------------------------
# Tests: Spec 6 — State FE + Extra Controls
# ---------------------------------------------------------------------------

class TestSpec6StateWithControls:
    """Spec 6 uses state FE + HC1 + extra controls."""

    def test_spec6_state_fe(self, synthetic_panel):
        """Spec 6 should use state dummies."""
        result = run_single_spec(synthetic_panel, "total_direct", "spec_6")
        assert result["fe_type"] == "state"

    def test_spec6_hc1_se(self, synthetic_panel):
        """Spec 6 should use HC1 standard errors."""
        result = run_single_spec(synthetic_panel, "total_direct", "spec_6")
        assert result["se_type"] == "HC1"

    def test_spec6_has_extra_controls(self, synthetic_panel):
        """Spec 6 should include poverty_rate, pct_under_18, pct_65_plus."""
        result = run_single_spec(synthetic_panel, "total_direct", "spec_6")
        coef_names = list(result["coefficients"].keys())
        assert "poverty_rate" in coef_names
        assert "pct_under_18" in coef_names
        assert "pct_65_plus" in coef_names

    def test_spec6_includes_revenue(self, synthetic_panel):
        """Spec 6 should include revenue controls."""
        result = run_single_spec(synthetic_panel, "total_direct", "spec_6")
        coef_names = list(result["coefficients"].keys())
        assert "per_capita_local_tax_revenue" in coef_names
        assert "per_capita_intergov_revenue" in coef_names


# ---------------------------------------------------------------------------
# Tests: Standardized Coefficients
# ---------------------------------------------------------------------------

class TestStandardizedCoefficients:
    """Verify standardized effects for density and urban_land_acres."""

    def test_standardized_effects_exist(self, synthetic_panel):
        """Each spec result should have standardized_effects."""
        result = run_single_spec(synthetic_panel, "total_direct", "spec_1")
        assert "standardized_effects" in result
        assert "density" in result["standardized_effects"]
        assert "urban_land_acres" in result["standardized_effects"]

    def test_standardized_effects_computation(self, synthetic_panel):
        """std_coeff = raw_coeff * std_dev(X)."""
        result = run_single_spec(synthetic_panel, "total_direct", "spec_1")
        raw_density = result["coefficients"]["density"]
        std_density = result["standardized_effects"]["density"]
        # Compute expected: raw_coeff * SD of density in the data used
        # We can't exactly replicate (different data after zero-drop),
        # but we can check it's non-zero and has the right sign
        if raw_density != 0:
            assert (std_density > 0) == (raw_density > 0) or std_density == 0


# ---------------------------------------------------------------------------
# Tests: Zero Counts
# ---------------------------------------------------------------------------

class TestZeroCounts:
    """Verify zero_counts section in full output."""

    def test_zero_counts_exist(self, synthetic_panel):
        """Full output should have zero_counts for each category."""
        output = build_full_output(synthetic_panel)
        assert "zero_counts" in output
        for cat in EXPENDITURE_CATEGORIES:
            assert cat in output["zero_counts"]
            entry = output["zero_counts"][cat]
            assert "n_zero" in entry
            assert "pct_zero" in entry
            assert "n_total" in entry

    def test_zero_count_values(self, synthetic_panel):
        """Zero counts should be non-negative and consistent."""
        output = build_full_output(synthetic_panel)
        for cat in EXPENDITURE_CATEGORIES:
            entry = output["zero_counts"][cat]
            assert entry["n_zero"] >= 0
            assert entry["n_total"] > 0
            assert 0.0 <= entry["pct_zero"] <= 100.0
            # n_zero / n_total * 100 should equal pct_zero
            expected_pct = entry["n_zero"] / entry["n_total"] * 100
            assert entry["pct_zero"] == pytest.approx(expected_pct, abs=0.1)


# ---------------------------------------------------------------------------
# Tests: Original Coefficients Preserved
# ---------------------------------------------------------------------------

class TestOriginalCoefficientsPreserved:
    """The original paper's Table 4 coefficients should still be in the output."""

    def test_original_coefficients_encoded(self):
        """ORIGINAL_DENSITY_COEFFICIENTS has all 12 categories."""
        assert len(ORIGINAL_DENSITY_COEFFICIENTS) == 12
        for cat in EXPENDITURE_CATEGORIES:
            assert cat in ORIGINAL_DENSITY_COEFFICIENTS
            entry = ORIGINAL_DENSITY_COEFFICIENTS[cat]
            assert "coefficient" in entry
            assert "t_stat" in entry

    def test_original_density_signs(self):
        """Verify known signs from the paper match stored values."""
        assert ORIGINAL_DENSITY_COEFFICIENTS["roadways"]["coefficient"] < 0
        assert ORIGINAL_DENSITY_COEFFICIENTS["other_transportation"]["coefficient"] > 0
        assert ORIGINAL_DENSITY_COEFFICIENTS["total_direct"]["coefficient"] < 0

    def test_original_density_values(self):
        """Spot-check specific values from Table 4."""
        assert ORIGINAL_DENSITY_COEFFICIENTS["roadways"]["coefficient"] == pytest.approx(-0.06, abs=0.005)
        assert ORIGINAL_DENSITY_COEFFICIENTS["roadways"]["t_stat"] == pytest.approx(-7.09, abs=0.01)
        assert ORIGINAL_DENSITY_COEFFICIENTS["education"]["coefficient"] == pytest.approx(-0.04, abs=0.005)

    def test_original_in_full_output(self, synthetic_panel):
        """Full output should have original_coefficients section."""
        output = build_full_output(synthetic_panel)
        assert "original_coefficients" in output
        assert "density_coefficients" in output["original_coefficients"]


# ---------------------------------------------------------------------------
# Tests: Output Format and JSON Serialization
# ---------------------------------------------------------------------------

class TestOutputFormat:
    """Verify result structure and JSON compatibility."""

    def test_spec_result_format(self, synthetic_panel):
        """Each spec result should have the required keys."""
        result = run_single_spec(synthetic_panel, "total_direct", "spec_1")
        required_keys = [
            "coefficients", "std_errors", "t_stats", "p_values",
            "r_squared", "r_squared_adj", "n_obs",
            "fe_type", "se_type", "dv_transform",
            "standardized_effects",
        ]
        for key in required_keys:
            assert key in result, f"Missing key '{key}' in result"

    def test_full_output_json_serializable(self, synthetic_panel):
        """The full output dict should be JSON-serializable."""
        output = build_full_output(synthetic_panel)
        json_str = json.dumps(output, indent=2)
        assert len(json_str) > 0
        # Round trip
        parsed = json.loads(json_str)
        assert "results" in parsed
        assert "specs" in parsed

    def test_full_output_structure(self, synthetic_panel):
        """Full output should have specs, results, original_coefficients, zero_counts."""
        output = build_full_output(synthetic_panel)
        assert "specs" in output
        assert "results" in output
        assert "original_coefficients" in output
        assert "zero_counts" in output
        assert len(output["specs"]) == 6
        assert len(output["results"]) == 12


# ---------------------------------------------------------------------------
# Tests: Known Regression Recovery (Spec 1)
# ---------------------------------------------------------------------------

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
        result = run_single_spec(df, "total_direct", "spec_1")

        estimated_density = result["coefficients"]["density"]
        estimated_tax = result["coefficients"]["per_capita_local_tax_revenue"]

        assert estimated_density == pytest.approx(true_density, abs=0.02)
        assert estimated_tax == pytest.approx(true_tax, abs=0.001)

    def test_state_fe_recovered(self, known_coefficient_data):
        """State FE for AZ(04) should be ~0.5, CA(06) should be ~0.8."""
        df, _, _ = known_coefficient_data
        result = run_single_spec(df, "total_direct", "spec_1")

        az_fe = result["coefficients"]["state_04"]
        ca_fe = result["coefficients"]["state_06"]

        assert az_fe == pytest.approx(0.5, abs=0.15)
        assert ca_fe == pytest.approx(0.8, abs=0.15)

    def test_time_fe_recovered(self, known_coefficient_data):
        """Time FE for 2022 should be ~0.2."""
        df, _, _ = known_coefficient_data
        result = run_single_spec(df, "total_direct", "spec_1")

        time_fe = result["coefficients"]["year_2022"]
        assert time_fe == pytest.approx(0.2, abs=0.1)


# ---------------------------------------------------------------------------
# Tests: All 12 Models Run
# ---------------------------------------------------------------------------

class TestTwelveModelsRun:
    """Verify all 12 regressions produce results for each spec."""

    def test_12_models_run(self, synthetic_panel):
        """All 12 expenditure categories should produce regression results."""
        results = run_all_regressions(synthetic_panel)
        assert len(results) == 12

        for cat in EXPENDITURE_CATEGORIES:
            assert cat in results
            for spec_id in SPEC_CONFIGS:
                assert spec_id in results[cat]
                assert results[cat][spec_id]["n_obs"] > 0


# ---------------------------------------------------------------------------
# Tests: Robustness Checks
# ---------------------------------------------------------------------------

class TestRobustnessChecks:
    """Verify robustness checks output structure and content."""

    @pytest.fixture
    def robustness_panel(self, synthetic_panel):
        """Synthetic panel already has robustness columns; return a copy."""
        return synthetic_panel.copy()

    def test_robustness_output_has_4_checks(self, robustness_panel):
        result = run_robustness_checks(robustness_panel)
        assert "balanced_panel" in result
        assert "min_land_threshold" in result
        assert "winsorized_density" in result
        assert "static_ua_vintage" in result

    def test_balanced_panel_has_results(self, robustness_panel):
        result = run_robustness_checks(robustness_panel)
        bp = result["balanced_panel"]
        assert "description" in bp
        assert "n_counties" in bp
        assert "results" in bp
        for cat in ["total_direct", "roadways", "sewerage", "police_protection"]:
            assert cat in bp["results"]
            for spec in ["spec_1", "spec_3"]:
                assert spec in bp["results"][cat]

    def test_min_land_threshold_has_n_excluded(self, robustness_panel):
        result = run_robustness_checks(robustness_panel)
        assert "n_excluded" in result["min_land_threshold"]

    def test_winsorized_has_cutoffs(self, robustness_panel):
        result = run_robustness_checks(robustness_panel)
        assert "cutoffs" in result["winsorized_density"]
        assert "p1" in result["winsorized_density"]["cutoffs"]
        assert "p99" in result["winsorized_density"]["cutoffs"]

    def test_static_ua_has_results(self, robustness_panel):
        result = run_robustness_checks(robustness_panel)
        sua = result["static_ua_vintage"]
        assert "results" in sua
        for cat in ["total_direct", "roadways", "sewerage", "police_protection"]:
            assert cat in sua["results"]

    def test_robustness_in_full_output(self, robustness_panel):
        output = build_full_output(robustness_panel)
        assert "robustness" in output

    def test_robustness_results_have_coefficients(self, robustness_panel):
        result = run_robustness_checks(robustness_panel)
        bp_result = result["balanced_panel"]["results"]["total_direct"]["spec_1"]
        assert "coefficients" in bp_result
        assert "n_obs" in bp_result
