"""
Tests for the government finance data fetch module (03_fetch_gov_finance.py).

Tests are written before implementation (TDD). They cover:
- Parsing the Census of Governments Individual Unit Finance fixed-width file
- Extracting state and county FIPS from the 12-character government ID
- Mapping item codes to the 12 expenditure categories
- Aggregating multiple government units within the same county
- Constructing all 12 expenditure categories
- Extracting local tax revenue and intergovernmental revenue
"""

from pathlib import Path

import pandas as pd
import pytest

import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fetch_gov_finance import (
    parse_finance_file,
    extract_state_county_from_gov_id,
    map_item_codes_to_categories,
    aggregate_to_county,
)
import config


class TestParseFinanceFile:
    """Tests for parsing the fixed-width Individual Unit Finance file."""

    @pytest.fixture
    def fixture_path(self, fixtures_dir: Path) -> Path:
        return fixtures_dir / "sample_gov_finance.txt"

    def test_parse_finance_file(self, fixture_path):
        """Given the fixture file, verify correct parsing of gov ID, item code, and amount."""
        df = parse_finance_file(fixture_path)
        assert "gov_id" in df.columns
        assert "item_code" in df.columns
        assert "amount" in df.columns
        assert "year" in df.columns
        assert len(df) > 0

    def test_gov_id_is_12_chars(self, fixture_path):
        """Government IDs should be exactly 12 characters."""
        df = parse_finance_file(fixture_path)
        assert (df["gov_id"].str.len() == 12).all(), (
            "All government IDs should be 12 characters"
        )

    def test_item_code_is_3_chars(self, fixture_path):
        """Item codes should be exactly 3 characters."""
        df = parse_finance_file(fixture_path)
        assert (df["item_code"].str.len() == 3).all(), (
            "All item codes should be 3 characters"
        )

    def test_amount_is_numeric(self, fixture_path):
        """Amount values should be numeric (integer, in thousands of dollars)."""
        df = parse_finance_file(fixture_path)
        assert pd.api.types.is_numeric_dtype(df["amount"]), (
            f"amount dtype is {df['amount'].dtype}, expected numeric"
        )

    def test_year_parsed_correctly(self, fixture_path):
        """Year should be parsed as a 4-digit integer."""
        df = parse_finance_file(fixture_path)
        assert (df["year"] == 2017).all(), "All fixture rows should be year 2017"

    def test_correct_row_count(self, fixture_path):
        """Fixture should have the expected number of rows."""
        df = parse_finance_file(fixture_path)
        # 82 lines in the fixture (some blank at end excluded)
        assert len(df) >= 80

    def test_first_row_values(self, fixture_path):
        """Verify the first row is parsed correctly."""
        df = parse_finance_file(fixture_path)
        row = df.iloc[0]
        assert row["gov_id"] == "481201100001"
        assert row["item_code"] == "E12"
        assert row["amount"] == 150000
        assert row["year"] == 2017

    def test_flag_column_present(self, fixture_path):
        """The data quality flag should be parsed."""
        df = parse_finance_file(fixture_path)
        assert "flag" in df.columns
        assert all(val in ("R", "I") for val in df["flag"].unique())


class TestExtractStateCounty:
    """Tests for extracting state and county FIPS from the government ID."""

    def test_extract_state_county_from_gov_id(self):
        """Verify state/county FIPS extraction from the 12-char government ID."""
        state, county = extract_state_county_from_gov_id("481201100001")
        assert state == "48"
        assert county == "201"

    def test_state_gov_id(self):
        """State government IDs have type=0 and county=000."""
        state, county = extract_state_county_from_gov_id("480000227541")
        assert state == "48"
        assert county == "000"

    def test_county_gov_id(self):
        """County government IDs have type=1."""
        state, county = extract_state_county_from_gov_id("061037123219")
        assert state == "06"
        assert county == "037"

    def test_municipal_gov_id(self):
        """Municipal government IDs have type=2."""
        state, county = extract_state_county_from_gov_id("062037300002")
        assert state == "06"
        assert county == "037"

    def test_school_district_gov_id(self):
        """School district government IDs have type=5."""
        state, county = extract_state_county_from_gov_id("065037200001")
        assert state == "06"
        assert county == "037"

    def test_different_states(self):
        """Verify extraction works for various state FIPS codes."""
        assert extract_state_county_from_gov_id("041001100025") == ("04", "001")
        assert extract_state_county_from_gov_id("121086200003") == ("12", "086")
        assert extract_state_county_from_gov_id("371001100001") == ("37", "001")


class TestItemCodeMapping:
    """Tests for mapping item codes to expenditure/revenue categories."""

    def test_e44_maps_to_roadways(self):
        """E44 (current ops - highways) should map to roadways."""
        mapping = map_item_codes_to_categories()
        assert mapping.get("E44") == "roadways"

    def test_f44_maps_to_roadways(self):
        """F44 (construction - highways) should also map to roadways."""
        mapping = map_item_codes_to_categories()
        assert mapping.get("F44") == "roadways"

    def test_e62_maps_to_police(self):
        """E62 should map to police_protection."""
        mapping = map_item_codes_to_categories()
        assert mapping.get("E62") == "police_protection"

    def test_e24_maps_to_fire(self):
        """E24 should map to fire_protection."""
        mapping = map_item_codes_to_categories()
        assert mapping.get("E24") == "fire_protection"

    def test_e80_maps_to_sewerage(self):
        """E80 should map to sewerage."""
        mapping = map_item_codes_to_categories()
        assert mapping.get("E80") == "sewerage"

    def test_e81_maps_to_trash(self):
        """E81 should map to trash_collection."""
        mapping = map_item_codes_to_categories()
        assert mapping.get("E81") == "trash_collection"

    def test_e12_maps_to_education(self):
        """E12 should map to education."""
        mapping = map_item_codes_to_categories()
        assert mapping.get("E12") == "education"

    def test_e52_maps_to_libraries(self):
        """E52 should map to libraries."""
        mapping = map_item_codes_to_categories()
        assert mapping.get("E52") == "libraries"

    def test_e61_maps_to_parks(self):
        """E61 should map to parks_recreation."""
        mapping = map_item_codes_to_categories()
        assert mapping.get("E61") == "parks_recreation"

    def test_e50_maps_to_housing(self):
        """E50 should map to housing_community_dev."""
        mapping = map_item_codes_to_categories()
        assert mapping.get("E50") == "housing_community_dev"

    def test_t01_maps_to_tax(self):
        """T01 (property tax) should map to local_tax_revenue."""
        mapping = map_item_codes_to_categories()
        assert mapping.get("T01") == "local_tax_revenue"

    def test_b21_maps_to_intergov(self):
        """B21 (federal intergov) should map to intergov_revenue."""
        mapping = map_item_codes_to_categories()
        assert mapping.get("B21") == "intergov_revenue"


class TestCountyAggregation:
    """Tests for aggregating multiple government units to the county level."""

    @pytest.fixture
    def parsed_df(self, fixtures_dir: Path) -> pd.DataFrame:
        """Parse the fixture and add state/county columns."""
        df = parse_finance_file(fixtures_dir / "sample_gov_finance.txt")
        return df

    def test_county_aggregation(self, parsed_df):
        """Multiple gov units in same county should be summed correctly."""
        result = aggregate_to_county(parsed_df, year=2017)
        # TX county 201 has 3 government units
        tx_201 = result[
            (result["state_fips"] == "48") & (result["county_fips"] == "201")
        ]
        assert len(tx_201) == 1, "Should have exactly one row per county"

    def test_tx_201_roadways_sum(self, parsed_df):
        """TX county 201 roadways: unit1 E44(20000)+E45(3000)+F44(15000)+G44(2000) +
        unit2 E44(35000)+F44(25000) + unit3 E44(8000) = 108000."""
        result = aggregate_to_county(parsed_df, year=2017)
        tx_201 = result[
            (result["state_fips"] == "48") & (result["county_fips"] == "201")
        ]
        expected_roadways = 20000 + 3000 + 15000 + 2000 + 35000 + 25000 + 8000
        assert tx_201.iloc[0]["roadways"] == expected_roadways

    def test_tx_201_education_sum(self, parsed_df):
        """TX county 201 education: E12 + F12 + G12 across all units."""
        result = aggregate_to_county(parsed_df, year=2017)
        tx_201 = result[
            (result["state_fips"] == "48") & (result["county_fips"] == "201")
        ]
        # unit1: E12=150000 + F12=10000 + G12=3000
        # unit2: E12=200000 + F12=50000
        # unit3: E12=30000
        expected_education = 150000 + 10000 + 3000 + 200000 + 50000 + 30000
        assert tx_201.iloc[0]["education"] == expected_education

    def test_ca_037_aggregation(self, parsed_df):
        """CA county 037 should aggregate two gov units."""
        result = aggregate_to_county(parsed_df, year=2017)
        ca_037 = result[
            (result["state_fips"] == "06") & (result["county_fips"] == "037")
        ]
        assert len(ca_037) == 1

    def test_ca_037_police_sum(self, parsed_df):
        """CA county 037 police: unit1 E62(200000)+F62(400) + unit2 E62(100000)."""
        result = aggregate_to_county(parsed_df, year=2017)
        ca_037 = result[
            (result["state_fips"] == "06") & (result["county_fips"] == "037")
        ]
        # unit1: E62=200000 + F62=400
        # unit2: E62=100000 (note: 1000000 -> wait let me re-check the fixture)
        # Actually from fixture: 065037200001E62=200000, F62=400 (not 400 but F62=400*1000?)
        # No: the fixture has amounts in thousands already
        # unit1: E62=200000, F62=400
        # unit2: E62=100000
        # Wait - the fixture shows '065037200001F62       400002017R' which is F62=40000
        # And '062037300002E62      1000002017R' which is E62=100000
        expected_police = 200000 + 40000 + 100000
        assert ca_037.iloc[0]["police_protection"] == expected_police

    def test_filter_non_14_states(self, parsed_df):
        """State 20 (Kansas) should be filtered out."""
        result = aggregate_to_county(parsed_df, year=2017)
        state_20 = result[result["state_fips"] == "20"]
        assert len(state_20) == 0, "Kansas (state 20) should be filtered out"

    def test_only_14_states_remain(self, parsed_df):
        """Only counties in the 14 analysis states should remain."""
        result = aggregate_to_county(parsed_df, year=2017)
        valid_states = set(config.STATES.values())
        result_states = set(result["state_fips"].unique())
        assert result_states.issubset(valid_states), (
            f"Unexpected states: {result_states - valid_states}"
        )


class TestAllExpenditureCategories:
    """Verify all 12 expenditure categories are constructed."""

    @pytest.fixture
    def county_data(self, fixtures_dir: Path) -> pd.DataFrame:
        df = parse_finance_file(fixtures_dir / "sample_gov_finance.txt")
        return aggregate_to_county(df, year=2017)

    def test_12_expenditure_categories(self, county_data):
        """All 12 expenditure category columns should be present."""
        for cat in config.EXPENDITURE_CATEGORIES:
            assert cat in county_data.columns, f"Missing category: {cat}"

    def test_total_direct_positive(self, county_data):
        """Total direct expenditure should be positive for all counties."""
        assert (county_data["total_direct"] > 0).all()

    def test_capital_facilities_present(self, county_data):
        """Capital outlay (F+G codes) should be present."""
        assert "capital_facilities" in county_data.columns

    def test_all_categories_numeric(self, county_data):
        """All expenditure categories should be numeric."""
        for cat in config.EXPENDITURE_CATEGORIES:
            assert pd.api.types.is_numeric_dtype(county_data[cat]), (
                f"{cat} is not numeric: {county_data[cat].dtype}"
            )


class TestRevenueExtraction:
    """Verify local tax revenue and intergovernmental revenue are extracted."""

    @pytest.fixture
    def county_data(self, fixtures_dir: Path) -> pd.DataFrame:
        df = parse_finance_file(fixtures_dir / "sample_gov_finance.txt")
        return aggregate_to_county(df, year=2017)

    def test_revenue_extraction(self, county_data):
        """Revenue columns should be present and numeric."""
        assert "local_tax_revenue" in county_data.columns
        assert "intergov_revenue" in county_data.columns
        assert pd.api.types.is_numeric_dtype(county_data["local_tax_revenue"])
        assert pd.api.types.is_numeric_dtype(county_data["intergov_revenue"])

    def test_tx_201_tax_revenue(self, county_data):
        """TX county 201 tax revenue: sum of all T-codes across units."""
        tx_201 = county_data[
            (county_data["state_fips"] == "48")
            & (county_data["county_fips"] == "201")
        ]
        # unit1: T01=80000 + T09=20000
        # unit2: T01=120000 + T09=50000
        # unit3: T01=15000
        expected_tax = 80000 + 20000 + 120000 + 50000 + 15000
        assert tx_201.iloc[0]["local_tax_revenue"] == expected_tax

    def test_tx_201_intergov_revenue(self, county_data):
        """TX county 201 intergov revenue: sum of B + C + D codes across units."""
        tx_201 = county_data[
            (county_data["state_fips"] == "48")
            & (county_data["county_fips"] == "201")
        ]
        # unit1: B21=40000 + C46=30000
        # unit2: B21=60000 + B89=10000 + C89=20000
        # unit3: none
        expected_intergov = 40000 + 30000 + 60000 + 10000 + 20000
        assert tx_201.iloc[0]["intergov_revenue"] == expected_intergov

    def test_revenue_positive(self, county_data):
        """Revenue values should be non-negative."""
        assert (county_data["local_tax_revenue"] >= 0).all()
        assert (county_data["intergov_revenue"] >= 0).all()

    def test_output_has_year_column(self, county_data):
        """Output should have a year column."""
        assert "year" in county_data.columns

    def test_output_schema(self, county_data):
        """Output should have all required columns."""
        required = [
            "state_fips", "county_fips", "year",
            "local_tax_revenue", "intergov_revenue",
        ] + config.EXPENDITURE_CATEGORIES
        for col in required:
            assert col in county_data.columns, f"Missing column: {col}"
