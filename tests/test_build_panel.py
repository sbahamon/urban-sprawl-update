"""
Tests for the panel merge and variable construction module.

TDD tests: written BEFORE the implementation in scripts/build_panel.py.
All tests use small fixture CSVs in data/fixtures/sample_panel_inputs/
so they run without network access and produce hand-verifiable results.

Fixture design (8 counties, 2 years = up to 16 rows before filtering):
  Metro counties (in cbsa_defs):
    48,201 Harris   - pop 500k/520k, normal metro county
    48,113 Dallas   - pop 300k/310k, normal metro county
    48,029 Bexar    - pop 200k/210k, normal metro county
    06,037 LA       - pop 1M/980k, normal metro county
    06,073 San Diego - pop 400k/410k, normal metro county
    48,999 Empty    - pop 0, metro but should be DROPPED (zero population)
    06,555 NoUrban  - pop 50k/52k, metro but urban_land_acres=0 -> DROPPED

  Non-metro (NOT in cbsa_defs):
    48,777 Rural    - pop 100k/105k, should be DROPPED (non-metro)

After filtering: 5 counties x 2 years = 10 rows expected.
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
        """After filtering, expect 5 metro counties x 2 years = 10 rows."""
        assert len(panel) == 10

    def test_merge_keys_present(self, panel: pd.DataFrame):
        """All merge key columns must be present."""
        for col in ["state_fips", "county_fips", "year"]:
            assert col in panel.columns

    def test_no_duplicate_rows(self, panel: pd.DataFrame):
        """No duplicate (state_fips, county_fips, year) rows."""
        dupes = panel.duplicated(subset=["state_fips", "county_fips", "year"])
        assert dupes.sum() == 0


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
        # (980000 + 490000) / 200000 = 7.35
        assert pytest.approx(row["density"].iloc[0], rel=1e-6) == 7.35


class TestPropertyValuePerAcre:
    """property_value_per_acre = agg_property_value / urban_land_acres"""

    def test_harris_2017(self, panel: pd.DataFrame):
        row = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "201")
            & (panel["year"] == 2017)
        ]
        # 50_000_000_000 / 100_000 = 500_000
        assert pytest.approx(row["property_value_per_acre"].iloc[0], rel=1e-6) == 500_000.0

    def test_san_diego_2022(self, panel: pd.DataFrame):
        row = panel[
            (panel["state_fips"] == "06")
            & (panel["county_fips"] == "073")
            & (panel["year"] == 2022)
        ]
        # 42_000_000_000 / 120_000 = 350_000
        assert pytest.approx(row["property_value_per_acre"].iloc[0], rel=1e-6) == 350_000.0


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
    """per_capita_{category} = {category} * 1000 / population
    (finance amounts are in thousands of dollars)
    """

    def test_harris_2017_total_direct(self, panel: pd.DataFrame):
        row = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "201")
            & (panel["year"] == 2017)
        ]
        # total_direct=2000000 (thousands) -> actual=2,000,000,000
        # per_capita = 2,000,000,000 / 500,000 = 4000.0
        assert pytest.approx(row["per_capita_total_direct"].iloc[0], rel=1e-6) == 4000.0

    def test_harris_2017_roadways(self, panel: pd.DataFrame):
        row = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "201")
            & (panel["year"] == 2017)
        ]
        # roadways=150000 (thousands) -> actual=150,000,000
        # per_capita = 150,000,000 / 500,000 = 300.0
        assert pytest.approx(row["per_capita_roadways"].iloc[0], rel=1e-6) == 300.0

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
        # police_protection=66000 (thousands) -> 66,000,000
        # per_capita = 66,000,000 / 310,000 = 212.903225...
        expected = 66000 * 1000 / 310000
        assert pytest.approx(row["per_capita_police_protection"].iloc[0], rel=1e-4) == expected

    def test_bexar_2017_education(self, panel: pd.DataFrame):
        row = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "029")
            & (panel["year"] == 2017)
        ]
        # education=240000 (thousands) -> 240,000,000
        # per_capita = 240,000,000 / 200,000 = 1200.0
        assert pytest.approx(row["per_capita_education"].iloc[0], rel=1e-6) == 1200.0


class TestPerCapitaRevenue:
    """per_capita_local_tax_revenue = local_tax_revenue * 1000 / population
       per_capita_intergov_revenue = intergov_revenue * 1000 / population
    """

    def test_harris_2017_tax(self, panel: pd.DataFrame):
        row = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "201")
            & (panel["year"] == 2017)
        ]
        # local_tax_revenue=900000 (thousands) -> 900,000,000
        # per_capita = 900,000,000 / 500,000 = 1800.0
        assert pytest.approx(row["per_capita_local_tax_revenue"].iloc[0], rel=1e-6) == 1800.0

    def test_harris_2017_intergov(self, panel: pd.DataFrame):
        row = panel[
            (panel["state_fips"] == "48")
            & (panel["county_fips"] == "201")
            & (panel["year"] == 2017)
        ]
        # intergov_revenue=600000 (thousands) -> 600,000,000
        # per_capita = 600,000,000 / 500,000 = 1200.0
        assert pytest.approx(row["per_capita_intergov_revenue"].iloc[0], rel=1e-6) == 1200.0

    def test_la_2022_tax(self, panel: pd.DataFrame):
        row = panel[
            (panel["state_fips"] == "06")
            & (panel["county_fips"] == "037")
            & (panel["year"] == 2022)
        ]
        # local_tax_revenue=2475000 (thousands) -> 2,475,000,000
        # per_capita = 2,475,000,000 / 980,000 = 2525.510204...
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
        """All 5 valid metro counties should be in the panel."""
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
            assert len(match) == 2, f"Expected 2 years for ({sfips},{cfips}), got {len(match)}"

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


class TestOutputSchema:
    """Verify all required columns are present in the final panel."""

    REQUIRED_COLUMNS = [
        # Merge keys
        "state_fips", "county_fips", "year",
        # Raw variables
        "population", "employment", "agg_property_value",
        "total_land_acres", "urban_land_acres",
        "municipal_count", "special_district_count",
        # CBSA metadata
        "is_metro", "central_city", "cbsa_code", "cbsa_title",
        # Derived: density and property value
        "density", "property_value_per_acre",
        # Derived: per capita government counts
        "per_capita_municipal_govts", "per_capita_special_districts",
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
    ]

    def test_all_columns_present(self, panel: pd.DataFrame):
        missing = [c for c in self.REQUIRED_COLUMNS if c not in panel.columns]
        assert missing == [], f"Missing columns: {missing}"

    def test_no_all_null_columns(self, panel: pd.DataFrame):
        """No derived column should be entirely NaN."""
        derived = [c for c in self.REQUIRED_COLUMNS if c.startswith("per_capita") or c in ("density", "property_value_per_acre")]
        for col in derived:
            assert panel[col].notna().any(), f"Column {col} is entirely NaN"

    def test_state_fips_is_string(self, panel: pd.DataFrame):
        assert pd.api.types.is_string_dtype(panel["state_fips"])

    def test_county_fips_is_string(self, panel: pd.DataFrame):
        assert pd.api.types.is_string_dtype(panel["county_fips"])

    def test_year_is_int(self, panel: pd.DataFrame):
        assert panel["year"].dtype in ("int64", "int32", "Int64")
