"""
Tests for the panel merge and variable construction module.

TDD tests: written BEFORE the implementation in scripts/build_panel.py.
All tests use small fixture CSVs in data/fixtures/sample_panel_inputs/
so they run without network access and produce hand-verifiable results.

Fixture design (8 counties, 3 years = up to 24 rows before filtering):
  Metro counties (in cbsa_defs):
    48,201 Harris   - pop 480k/500k/520k, normal metro county
    48,113 Dallas   - pop 290k/300k/310k, normal metro county
    48,029 Bexar    - pop 190k/200k/210k, normal metro county (sewerage=0 in 2012)
    06,037 LA       - pop 1.02M/1M/980k, normal metro county
    06,073 San Diego - pop 390k/400k/410k, normal metro county
    48,999 Empty    - pop 0, metro but should be DROPPED (zero population)
    06,555 NoUrban  - pop 48k/50k/52k, metro but urban_land_acres=0 -> DROPPED

  Non-metro (NOT in cbsa_defs):
    48,777 Rural    - pop 95k/100k/105k, should be DROPPED (non-metro)

After filtering: 5 counties x 3 years = 15 rows expected.

CPI deflators (from config.py):
    2012: 296.171 / 229.594 = 1.29003...
    2017: 296.171 / 245.120 = 1.20828...
    2022: 296.171 / 296.171 = 1.00000

Land area is now time-varying:
    2012/2017: use 2010 UA values (same)
    2022: use 2020 UA values (slightly different)
"""

from pathlib import Path

import pandas as pd
import pytest

# We import the module under test -- will fail until implementation exists
from scripts.build_panel import (
    load_all_sources,
    merge_panel,
    construct_variables,
    apply_filters,
    build_panel,
)


# ---------------------------------------------------------------------------
# CPI constants for hand-calculating expected values
# ---------------------------------------------------------------------------
CPI_U = {2012: 229.594, 2017: 245.120, 2022: 296.171}
CPI_BASE_YEAR = 2022
DEFLATOR_2012 = CPI_U[CPI_BASE_YEAR] / CPI_U[2012]  # ~1.2900
DEFLATOR_2017 = CPI_U[CPI_BASE_YEAR] / CPI_U[2017]  # ~1.2083
DEFLATOR_2022 = CPI_U[CPI_BASE_YEAR] / CPI_U[2022]  # 1.0


# ---------------------------------------------------------------------------
# Path to fixture data
# ---------------------------------------------------------------------------

FIXTURE_DIR = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "fixtures"
    / "sample_panel_inputs"
)


# ---------------------------------------------------------------------------
# Helper: build a complete panel from fixtures for reuse across tests
# ---------------------------------------------------------------------------

@pytest.fixture
def panel() -> pd.DataFrame:
    """Build the full analysis panel from fixture data."""
    return build_panel(raw_dir=FIXTURE_DIR)


@pytest.fixture
def unfiltered_merged() -> pd.DataFrame:
    """Merge all sources WITHOUT filtering -- for testing filters."""
    sources = load_all_sources(raw_dir=FIXTURE_DIR)
    merged = merge_panel(sources)
    return construct_variables(merged)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestMergeAllSources:
    """Verify the merge produces the expected number of rows."""

    def test_merge_row_count(self, panel: pd.DataFrame):
        """After filtering, expect 5 metro counties x 3 years = 15 rows."""
        assert len(panel) == 15

    def test_merge_keys_present(self, panel: pd.DataFrame):
        """All merge key columns must be present."""
        for col in ["state_fips", "county_fips", "year"]:
            assert col in panel.columns

    def test_no_duplicate_rows(self, panel: pd.DataFrame):
        """No duplicate (state_fips, county_fips, year) rows."""
        dupes = panel.duplicated(subset=["state_fips", "county_fips", "year"])
        assert dupes.sum() == 0

    def test_three_years_present(self, panel: pd.DataFrame):
        """All 3 panel years must be present."""
        assert sorted(panel["year"].unique()) == [2012, 2017, 2022]


class TestDensityCalculation:
    """density = (population + employment) / urban_land_acres"""

    def test_harris_2017(self, panel: pd.DataFrame):
        row = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "201")
            & (panel["year"] == 2017)
        ]
        assert len(row) == 1
        # (500000 + 250000) / 100000 = 7.5
        assert pytest.approx(row["density"].iloc[0], rel=1e-6) == 7.5

    def test_la_2022(self, panel: pd.DataFrame):
        row = panel[
            (panel["state_fips"] == "06")
            & (panel["county_fips"] == "037")
            & (panel["year"] == 2022)
        ]
        assert len(row) == 1
        # 2022 uses different urban_land_acres (210000 vs 200000)
        # (980000 + 490000) / 210000 = 7.0
        assert pytest.approx(row["density"].iloc[0], rel=1e-6) == 7.0

    def test_harris_2012(self, panel: pd.DataFrame):
        """2012 uses same land area as 2017 (2010 UA vintage)."""
        row = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "201")
            & (panel["year"] == 2012)
        ]
        assert len(row) == 1
        # (480000 + 240000) / 100000 = 7.2
        assert pytest.approx(row["density"].iloc[0], rel=1e-6) == 7.2


class TestPropertyValuePerAcre:
    """property_value_per_acre = deflated_agg_property_value / urban_land_acres"""

    def test_harris_2017(self, panel: pd.DataFrame):
        row = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "201")
            & (panel["year"] == 2017)
        ]
        # agg_property_value = 50_000_000_000 * DEFLATOR_2017 / 100_000
        expected = 50_000_000_000 * DEFLATOR_2017 / 100_000
        assert pytest.approx(row["property_value_per_acre"].iloc[0], rel=1e-4) == expected

    def test_san_diego_2022(self, panel: pd.DataFrame):
        row = panel[
            (panel["state_fips"] == "06")
            & (panel["county_fips"] == "073")
            & (panel["year"] == 2022)
        ]
        # 2022: deflator=1.0, urban_land_acres=125000
        # 42_000_000_000 / 125_000 = 336_000
        assert pytest.approx(row["property_value_per_acre"].iloc[0], rel=1e-6) == 336_000.0


class TestPerCapitaGovts:
    """per_capita_municipal_govts = (municipal_count / population) * 1000
       per_capita_special_districts = (special_district_count / population) * 1000
    """

    def test_harris_2017_municipal(self, panel: pd.DataFrame):
        row = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "201")
            & (panel["year"] == 2017)
        ]
        # (30 / 500000) * 1000 = 0.06
        assert pytest.approx(row["per_capita_municipal_govts"].iloc[0], rel=1e-6) == 0.06

    def test_harris_2017_special(self, panel: pd.DataFrame):
        row = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "201")
            & (panel["year"] == 2017)
        ]
        # (50 / 500000) * 1000 = 0.1
        assert pytest.approx(row["per_capita_special_districts"].iloc[0], rel=1e-6) == 0.1

    def test_la_2022_municipal(self, panel: pd.DataFrame):
        row = panel[
            (panel["state_fips"] == "06")
            & (panel["county_fips"] == "037")
            & (panel["year"] == 2022)
        ]
        # (82 / 980000) * 1000 = 0.083673...
        expected = (82 / 980000) * 1000
        assert pytest.approx(row["per_capita_municipal_govts"].iloc[0], rel=1e-6) == expected


class TestPerCapitaExpenditures:
    """per_capita_{category} = ({category} * 1000 * deflator) / population
    (finance amounts are in thousands of dollars, deflated to 2022 dollars)
    """

    def test_harris_2022_total_direct(self, panel: pd.DataFrame):
        """2022 deflator=1.0, so values unchanged from old logic."""
        row = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "201")
            & (panel["year"] == 2022)
        ]
        # total_direct=2200000 (thousands) * 1000 * 1.0 / 520000 = 4230769.23...
        expected = 2200000 * 1000 / 520000
        assert pytest.approx(row["per_capita_total_direct"].iloc[0], rel=1e-4) == expected

    def test_harris_2017_total_direct_deflated(self, panel: pd.DataFrame):
        """2017 values should be deflated by DEFLATOR_2017."""
        row = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "201")
            & (panel["year"] == 2017)
        ]
        # total_direct=2000000 (thousands) * 1000 * DEFLATOR_2017 / 500000
        expected = 2000000 * 1000 * DEFLATOR_2017 / 500000
        assert pytest.approx(row["per_capita_total_direct"].iloc[0], rel=1e-4) == expected

    def test_harris_2017_roadways_deflated(self, panel: pd.DataFrame):
        row = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "201")
            & (panel["year"] == 2017)
        ]
        # roadways=150000 (thousands) * 1000 * DEFLATOR_2017 / 500000
        expected = 150000 * 1000 * DEFLATOR_2017 / 500000
        assert pytest.approx(row["per_capita_roadways"].iloc[0], rel=1e-4) == expected

    def test_all_12_categories_present(self, panel: pd.DataFrame):
        """All 12 per_capita expenditure columns must exist."""
        categories = [
            "total_direct", "capital_facilities", "roadways",
            "other_transportation", "sewerage", "trash_collection",
            "housing_community_dev", "police_protection", "fire_protection",
            "parks_recreation", "education", "libraries",
        ]
        for cat in categories:
            col = f"per_capita_{cat}"
            assert col in panel.columns, f"Missing column: {col}"

    def test_dallas_2022_police(self, panel: pd.DataFrame):
        row = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "113")
            & (panel["year"] == 2022)
        ]
        # police_protection=66000 (thousands) * 1000 * 1.0 / 310000
        expected = 66000 * 1000 / 310000
        assert pytest.approx(row["per_capita_police_protection"].iloc[0], rel=1e-4) == expected

    def test_bexar_2017_education_deflated(self, panel: pd.DataFrame):
        row = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "029")
            & (panel["year"] == 2017)
        ]
        # education=240000 (thousands) * 1000 * DEFLATOR_2017 / 200000
        expected = 240000 * 1000 * DEFLATOR_2017 / 200000
        assert pytest.approx(row["per_capita_education"].iloc[0], rel=1e-4) == expected


class TestPerCapitaRevenue:
    """per_capita_local_tax_revenue = local_tax_revenue * 1000 * deflator / population
       per_capita_intergov_revenue = intergov_revenue * 1000 * deflator / population
    """

    def test_harris_2017_tax_deflated(self, panel: pd.DataFrame):
        row = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "201")
            & (panel["year"] == 2017)
        ]
        # local_tax_revenue=900000 (thousands) * 1000 * DEFLATOR_2017 / 500000
        expected = 900000 * 1000 * DEFLATOR_2017 / 500000
        assert pytest.approx(row["per_capita_local_tax_revenue"].iloc[0], rel=1e-4) == expected

    def test_harris_2017_intergov_deflated(self, panel: pd.DataFrame):
        row = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "201")
            & (panel["year"] == 2017)
        ]
        # intergov_revenue=600000 (thousands) * 1000 * DEFLATOR_2017 / 500000
        expected = 600000 * 1000 * DEFLATOR_2017 / 500000
        assert pytest.approx(row["per_capita_intergov_revenue"].iloc[0], rel=1e-4) == expected

    def test_la_2022_tax(self, panel: pd.DataFrame):
        row = panel[
            (panel["state_fips"] == "06")
            & (panel["county_fips"] == "037")
            & (panel["year"] == 2022)
        ]
        # 2022 deflator=1.0: local_tax_revenue=2475000 * 1000 / 980000
        expected = 2475000 * 1000 / 980000
        assert pytest.approx(row["per_capita_local_tax_revenue"].iloc[0], rel=1e-4) == expected


class TestMetroFilter:
    """Only counties in cbsa_defs (metro) should survive."""

    def test_rural_county_excluded(self, panel: pd.DataFrame):
        """County 48,777 is NOT in cbsa_defs -> should be dropped."""
        rural = panel[
            (panel["state_fips"] == "48") & (panel["county_fips"] == "777")
        ]
        assert len(rural) == 0

    def test_metro_counties_present(self, panel: pd.DataFrame):
        """All 5 valid metro counties should be in the panel with 3 years each."""
        metro_keys = [
            ("48", "201"),
            ("48", "113"),
            ("48", "029"),
            ("06", "037"),
            ("06", "073"),
        ]
        for sfips, cfips in metro_keys:
            match = panel[
                (panel["state_fips"] == sfips) & (panel["county_fips"] == cfips)
            ]
            assert len(match) == 3, f"Expected 3 years for ({sfips},{cfips}), got {len(match)}"

    def test_cbsa_columns_present(self, panel: pd.DataFrame):
        """CBSA metadata columns should be in the panel."""
        for col in ["is_metro", "central_city", "cbsa_code", "cbsa_title"]:
            assert col in panel.columns


class TestZeroPopulationDropped:
    """Counties with population=0 must be excluded."""

    def test_empty_county_excluded(self, panel: pd.DataFrame):
        """County 48,999 has population=0 -> should be dropped."""
        empty = panel[
            (panel["state_fips"] == "48") & (panel["county_fips"] == "999")
        ]
        assert len(empty) == 0

    def test_no_zero_pop_rows(self, panel: pd.DataFrame):
        """No rows with population=0 in the final panel."""
        assert (panel["population"] == 0).sum() == 0


class TestZeroUrbanAcresDropped:
    """Counties with urban_land_acres=0 must be excluded."""

    def test_nourban_county_excluded(self, panel: pd.DataFrame):
        """County 06,555 has urban_land_acres=0 -> should be dropped."""
        nourban = panel[
            (panel["state_fips"] == "06") & (panel["county_fips"] == "555")
        ]
        assert len(nourban) == 0

    def test_no_zero_urban_acres(self, panel: pd.DataFrame):
        """No rows with urban_land_acres=0 in the final panel."""
        assert (panel["urban_land_acres"] == 0).sum() == 0


class TestCPIDeflation:
    """Verify CPI deflation is applied correctly to dollar amounts."""

    def test_2012_expenditure_deflated(self, panel: pd.DataFrame):
        """2012 roadways should be inflated by deflator ~1.29."""
        row = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "201")
            & (panel["year"] == 2012)
        ]
        # roadways=135000 (thousands) * 1000 * DEFLATOR_2012 / 480000
        raw_dollars = 135000 * 1000
        deflated = raw_dollars * DEFLATOR_2012
        expected = deflated / 480000
        assert pytest.approx(row["per_capita_roadways"].iloc[0], rel=1e-4) == expected

    def test_2017_expenditure_deflated(self, panel: pd.DataFrame):
        """2017 total_direct should be inflated by deflator ~1.21."""
        row = panel[
            (panel["state_fips"] == "06")
            & (panel["county_fips"] == "037")
            & (panel["year"] == 2017)
        ]
        # total_direct=5000000 * 1000 * DEFLATOR_2017 / 1000000
        raw_dollars = 5000000 * 1000
        deflated = raw_dollars * DEFLATOR_2017
        expected = deflated / 1000000
        assert pytest.approx(row["per_capita_total_direct"].iloc[0], rel=1e-4) == expected

    def test_2022_expenditure_not_deflated(self, panel: pd.DataFrame):
        """2022 values should have deflator=1.0 (no change)."""
        row = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "113")
            & (panel["year"] == 2022)
        ]
        # roadways=82500 * 1000 * 1.0 / 310000
        expected = 82500 * 1000 / 310000
        assert pytest.approx(row["per_capita_roadways"].iloc[0], rel=1e-4) == expected

    def test_deflation_ratio_2012_vs_2022(self, panel: pd.DataFrame):
        """For the same county, 2012 per-capita values should reflect the
        higher deflator relative to 2022 (all else roughly equal)."""
        harris_2012 = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "201")
            & (panel["year"] == 2012)
        ].iloc[0]
        harris_2022 = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "201")
            & (panel["year"] == 2022)
        ].iloc[0]
        # Raw roadways ratio: 135000/165000 = 0.818
        # After deflation the ratio should be larger (2012 inflated by 1.29)
        # Deflated ratio: (135000*1.29*1000/480000) / (165000*1.0*1000/520000)
        ratio = harris_2012["per_capita_roadways"] / harris_2022["per_capita_roadways"]
        # Should be > 1.0 because 2012 raw amount * 1.29 > the nominal ratio
        assert ratio > 1.0


class TestCPIDeflationPropertyValue:
    """Verify property values are also deflated."""

    def test_2012_property_value_deflated(self, panel: pd.DataFrame):
        """agg_property_value should be deflated before dividing by acres."""
        row = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "201")
            & (panel["year"] == 2012)
        ]
        # agg_property_value = 45_000_000_000 * DEFLATOR_2012 / 100_000
        expected = 45_000_000_000 * DEFLATOR_2012 / 100_000
        assert pytest.approx(row["property_value_per_acre"].iloc[0], rel=1e-4) == expected

    def test_2022_property_value_not_deflated(self, panel: pd.DataFrame):
        """2022 property value should not be changed (deflator=1.0)."""
        row = panel[
            (panel["state_fips"] == "06")
            & (panel["county_fips"] == "073")
            & (panel["year"] == 2022)
        ]
        # 42_000_000_000 / 125_000 = 336_000
        assert pytest.approx(row["property_value_per_acre"].iloc[0], rel=1e-6) == 336_000.0


class TestPovertyRateCalculation:
    """poverty_rate = poverty_count / poverty_universe"""

    def test_harris_2017(self, panel: pd.DataFrame):
        row = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "201")
            & (panel["year"] == 2017)
        ]
        # 73500 / 490000 = 0.15
        assert pytest.approx(row["poverty_rate"].iloc[0], rel=1e-6) == 73500 / 490000

    def test_la_2012(self, panel: pd.DataFrame):
        row = panel[
            (panel["state_fips"] == "06")
            & (panel["county_fips"] == "037")
            & (panel["year"] == 2012)
        ]
        # 150000 / 1000000 = 0.15
        assert pytest.approx(row["poverty_rate"].iloc[0], rel=1e-6) == 0.15

    def test_poverty_rate_column_exists(self, panel: pd.DataFrame):
        assert "poverty_rate" in panel.columns


class TestPctUnder18Calculation:
    """pct_under_18 = pop_under_18 / population"""

    def test_harris_2017(self, panel: pd.DataFrame):
        row = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "201")
            & (panel["year"] == 2017)
        ]
        # 125000 / 500000 = 0.25
        assert pytest.approx(row["pct_under_18"].iloc[0], rel=1e-6) == 0.25

    def test_san_diego_2022(self, panel: pd.DataFrame):
        row = panel[
            (panel["state_fips"] == "06")
            & (panel["county_fips"] == "073")
            & (panel["year"] == 2022)
        ]
        # 102500 / 410000 = 0.25
        assert pytest.approx(row["pct_under_18"].iloc[0], rel=1e-6) == 0.25

    def test_pct_under_18_column_exists(self, panel: pd.DataFrame):
        assert "pct_under_18" in panel.columns


class TestPct65PlusCalculation:
    """pct_65_plus = pop_65_plus / population"""

    def test_harris_2017(self, panel: pd.DataFrame):
        row = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "201")
            & (panel["year"] == 2017)
        ]
        # 62500 / 500000 = 0.125
        assert pytest.approx(row["pct_65_plus"].iloc[0], rel=1e-6) == 0.125

    def test_bexar_2012(self, panel: pd.DataFrame):
        row = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "029")
            & (panel["year"] == 2012)
        ]
        # 23750 / 190000 = 0.125
        assert pytest.approx(row["pct_65_plus"].iloc[0], rel=1e-6) == 0.125

    def test_pct_65_plus_column_exists(self, panel: pd.DataFrame):
        assert "pct_65_plus" in panel.columns


class TestCountyIdColumn:
    """county_id = state_fips + county_fips (e.g. '48201')"""

    def test_harris(self, panel: pd.DataFrame):
        row = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "201")
            & (panel["year"] == 2017)
        ]
        assert row["county_id"].iloc[0] == "48201"

    def test_la(self, panel: pd.DataFrame):
        row = panel[
            (panel["state_fips"] == "06")
            & (panel["county_fips"] == "037")
            & (panel["year"] == 2022)
        ]
        assert row["county_id"].iloc[0] == "06037"

    def test_county_id_column_exists(self, panel: pd.DataFrame):
        assert "county_id" in panel.columns

    def test_county_id_is_string(self, panel: pd.DataFrame):
        assert pd.api.types.is_string_dtype(panel["county_id"])


class TestZerosNotDropped:
    """Rows with zero expenditures should NOT be dropped in the panel build.
    The regression script handles zero-dropping per specification."""

    def test_bexar_2012_zero_sewerage_kept(self, panel: pd.DataFrame):
        """Bexar County 2012 has sewerage=0 -- row should still be in panel."""
        row = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "029")
            & (panel["year"] == 2012)
        ]
        assert len(row) == 1
        assert row["per_capita_sewerage"].iloc[0] == 0.0

    def test_zero_expenditure_rows_not_excluded(self, panel: pd.DataFrame):
        """Panel should have 15 rows even with zero-expenditure rows present."""
        assert len(panel) == 15


class TestTimeVaryingLandArea:
    """Land area is now time-varying: 2012/2017 use 2010 UA, 2022 uses 2020 UA."""

    def test_harris_2012_2017_same_land(self, panel: pd.DataFrame):
        """2012 and 2017 should have the same urban_land_acres (2010 UA vintage)."""
        h2012 = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "201")
            & (panel["year"] == 2012)
        ].iloc[0]
        h2017 = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "201")
            & (panel["year"] == 2017)
        ].iloc[0]
        assert h2012["urban_land_acres"] == h2017["urban_land_acres"]
        assert h2012["urban_land_acres"] == 100_000.0

    def test_harris_2022_different_land(self, panel: pd.DataFrame):
        """2022 should have different urban_land_acres (2020 UA vintage)."""
        h2017 = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "201")
            & (panel["year"] == 2017)
        ].iloc[0]
        h2022 = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "201")
            & (panel["year"] == 2022)
        ].iloc[0]
        # 2022 has 105000 vs 2017 has 100000
        assert h2022["urban_land_acres"] == 105_000.0
        assert h2017["urban_land_acres"] != h2022["urban_land_acres"]

    def test_la_2022_uses_2020_ua(self, panel: pd.DataFrame):
        """LA 2022 should use 2020 UA land area (210000 acres)."""
        row = panel[
            (panel["state_fips"] == "06")
            & (panel["county_fips"] == "037")
            & (panel["year"] == 2022)
        ]
        assert row["urban_land_acres"].iloc[0] == 210_000.0


class TestTimeFE:
    """Time fixed effects: year_2017 and year_2022 dummies (2012 is reference)."""

    def test_year_2017_dummy_exists(self, panel: pd.DataFrame):
        assert "year_2017" in panel.columns

    def test_year_2022_dummy_exists(self, panel: pd.DataFrame):
        assert "year_2022" in panel.columns

    def test_year_2012_is_reference(self, panel: pd.DataFrame):
        """2012 is the omitted reference category -- no year_2012 column."""
        assert "year_2012" not in panel.columns

    def test_year_2017_values(self, panel: pd.DataFrame):
        """year_2017 should be 1 for 2017 rows and 0 otherwise."""
        rows_2017 = panel[panel["year"] == 2017]
        rows_other = panel[panel["year"] != 2017]
        assert (rows_2017["year_2017"] == 1).all()
        assert (rows_other["year_2017"] == 0).all()

    def test_year_2022_values(self, panel: pd.DataFrame):
        """year_2022 should be 1 for 2022 rows and 0 otherwise."""
        rows_2022 = panel[panel["year"] == 2022]
        rows_other = panel[panel["year"] != 2022]
        assert (rows_2022["year_2022"] == 1).all()
        assert (rows_other["year_2022"] == 0).all()


class TestOutputSchema:
    """Verify all required columns are present in the final panel."""

    REQUIRED_COLUMNS = [
        # Merge keys
        "state_fips", "county_fips", "year",
        # Identifiers
        "county_id",
        # Raw variables
        "population", "employment", "agg_property_value",
        "total_land_acres", "urban_land_acres",
        "municipal_count", "special_district_count",
        # Demographics
        "poverty_universe", "poverty_count",
        "pop_under_18", "pop_65_plus",
        # CBSA metadata
        "is_metro", "central_city", "cbsa_code", "cbsa_title",
        # Derived: density and property value
        "density", "property_value_per_acre",
        # Derived: per capita government counts
        "per_capita_municipal_govts", "per_capita_special_districts",
        # Derived: demographic rates
        "poverty_rate", "pct_under_18", "pct_65_plus",
        # Derived: per capita expenditures (12 categories)
        "per_capita_total_direct",
        "per_capita_capital_facilities",
        "per_capita_roadways",
        "per_capita_other_transportation",
        "per_capita_sewerage",
        "per_capita_trash_collection",
        "per_capita_housing_community_dev",
        "per_capita_police_protection",
        "per_capita_fire_protection",
        "per_capita_parks_recreation",
        "per_capita_education",
        "per_capita_libraries",
        # Derived: per capita revenue
        "per_capita_local_tax_revenue",
        "per_capita_intergov_revenue",
        # Time fixed effects
        "year_2017", "year_2022",
        # Robustness columns
        "in_balanced_panel",
        "urban_land_acres_static",
        "density_static",
        "property_value_per_acre_static",
    ]

    def test_all_columns_present(self, panel: pd.DataFrame):
        missing = [c for c in self.REQUIRED_COLUMNS if c not in panel.columns]
        assert missing == [], f"Missing columns: {missing}"

    def test_no_all_null_columns(self, panel: pd.DataFrame):
        """No derived column should be entirely NaN."""
        derived = [c for c in self.REQUIRED_COLUMNS if c.startswith("per_capita") or c in ("density", "property_value_per_acre", "poverty_rate", "pct_under_18", "pct_65_plus")]
        for col in derived:
            assert panel[col].notna().any(), f"Column {col} is entirely NaN"

    def test_state_fips_is_string(self, panel: pd.DataFrame):
        assert pd.api.types.is_string_dtype(panel["state_fips"])

    def test_county_fips_is_string(self, panel: pd.DataFrame):
        assert pd.api.types.is_string_dtype(panel["county_fips"])

    def test_year_is_int(self, panel: pd.DataFrame):
        assert panel["year"].dtype in ("int64", "int32", "Int64")


class TestBalancedPanelIndicator:
    """Verify in_balanced_panel column."""

    def test_in_balanced_panel_column_exists(self, panel: pd.DataFrame):
        assert "in_balanced_panel" in panel.columns

    def test_balanced_panel_values(self, panel: pd.DataFrame):
        """All 5 fixture counties appear in all 3 years, so all should be True."""
        assert panel["in_balanced_panel"].all()

    def test_balanced_panel_dtype(self, panel: pd.DataFrame):
        assert panel["in_balanced_panel"].dtype == bool


class TestStaticUAColumns:
    """Verify static UA vintage columns (2020 UA for all years)."""

    def test_urban_land_acres_static_exists(self, panel: pd.DataFrame):
        assert "urban_land_acres_static" in panel.columns

    def test_density_static_exists(self, panel: pd.DataFrame):
        assert "density_static" in panel.columns

    def test_property_value_per_acre_static_exists(self, panel: pd.DataFrame):
        assert "property_value_per_acre_static" in panel.columns

    def test_static_land_uses_2022_values(self, panel: pd.DataFrame):
        """For Harris (48,201), static land should equal 2022 land (105000),
        and should be the same for all 3 years."""
        harris = panel[
            (panel["state_fips"] == "48") & (panel["county_fips"] == "201")
        ]
        assert len(harris) == 3
        assert (harris["urban_land_acres_static"] == 105_000.0).all()

    def test_density_static_computation(self, panel: pd.DataFrame):
        """For Harris 2017: (500000 + 250000) / 105000 = 7.142857..."""
        row = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "201")
            & (panel["year"] == 2017)
        ]
        expected = (500_000 + 250_000) / 105_000
        assert pytest.approx(row["density_static"].iloc[0], rel=1e-6) == expected

    def test_property_value_per_acre_static_computation(self, panel: pd.DataFrame):
        """For Harris 2017: 50_000_000_000 * DEFLATOR_2017 / 105000"""
        row = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "201")
            & (panel["year"] == 2017)
        ]
        expected = 50_000_000_000 * DEFLATOR_2017 / 105_000
        assert pytest.approx(row["property_value_per_acre_static"].iloc[0], rel=1e-4) == expected
