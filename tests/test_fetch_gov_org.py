"""
Tests for the government organization data fetch module (04_fetch_gov_org.py).

Tests are written before implementation (TDD). They cover:
- Parsing the Census of Governments Organization CSV/Excel data
- Counting municipalities (type 2) and special districts (type 4) per county
- Filtering to the 14 analysis states
- Output schema validation (state_fips, county_fips, year, municipal_count, special_district_count)
- 2012 Census of Governments year support
"""

from pathlib import Path

import pandas as pd
import pytest

import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fetch_gov_org import (
    parse_org_file,
    count_by_type,
)
import config


class TestParseOrgFile:
    """Tests for parsing the Census of Governments Organization data."""

    @pytest.fixture
    def fixture_path(self, fixtures_dir: Path) -> Path:
        return fixtures_dir / "sample_gov_org.csv"

    def test_parse_org_file(self, fixture_path):
        """Given the fixture file, verify correct parsing with expected columns."""
        df = parse_org_file(fixture_path)
        assert "fips_state" in df.columns
        assert "fips_county" in df.columns
        assert "unit_type" in df.columns
        assert len(df) > 0

    def test_correct_row_count(self, fixture_path):
        """Fixture should have the expected number of rows (15 total)."""
        df = parse_org_file(fixture_path)
        assert len(df) == 15

    def test_fips_state_is_string(self, fixture_path):
        """State FIPS should be zero-padded strings (e.g. '06' not 6)."""
        df = parse_org_file(fixture_path)
        assert pd.api.types.is_string_dtype(df["fips_state"])
        # California should be "06" not "6"
        assert "06" in df["fips_state"].values

    def test_fips_county_is_string(self, fixture_path):
        """County FIPS should be zero-padded strings (e.g. '037' not 37)."""
        df = parse_org_file(fixture_path)
        assert pd.api.types.is_string_dtype(df["fips_county"])
        # LA County should be "037" not "37"
        assert "037" in df["fips_county"].values

    def test_unit_type_values(self, fixture_path):
        """Unit type should contain county, municipal, and special district types."""
        df = parse_org_file(fixture_path)
        types = df["unit_type"].unique()
        # Should have at least county, municipal, and special district
        assert any("COUNTY" in t.upper() for t in types)
        assert any("MUNICIPAL" in t.upper() for t in types)
        assert any("SPECIAL" in t.upper() for t in types)


class TestCountByType:
    """Tests for counting municipalities and special districts per county."""

    @pytest.fixture
    def parsed_df(self, fixtures_dir: Path) -> pd.DataFrame:
        return parse_org_file(fixtures_dir / "sample_gov_org.csv")

    def test_count_by_type_returns_dataframe(self, parsed_df):
        """count_by_type should return a DataFrame."""
        result = count_by_type(parsed_df, year=2017)
        assert isinstance(result, pd.DataFrame)

    def test_count_by_type_tx_201(self, parsed_df):
        """TX Harris County (48/201) should have 3 municipalities and 2 special districts."""
        result = count_by_type(parsed_df, year=2017)
        tx_201 = result[
            (result["state_fips"] == "48") & (result["county_fips"] == "201")
        ]
        assert len(tx_201) == 1, "Should have exactly one row per county"
        assert tx_201.iloc[0]["municipal_count"] == 3
        assert tx_201.iloc[0]["special_district_count"] == 2

    def test_count_by_type_ca_037(self, parsed_df):
        """CA LA County (06/037) should have 2 municipalities and 3 special districts."""
        result = count_by_type(parsed_df, year=2017)
        ca_037 = result[
            (result["state_fips"] == "06") & (result["county_fips"] == "037")
        ]
        assert len(ca_037) == 1
        assert ca_037.iloc[0]["municipal_count"] == 2
        assert ca_037.iloc[0]["special_district_count"] == 3

    def test_count_by_type_fl_086(self, parsed_df):
        """FL Miami-Dade County (12/086) should have 1 municipality and 1 special district."""
        result = count_by_type(parsed_df, year=2017)
        fl_086 = result[
            (result["state_fips"] == "12") & (result["county_fips"] == "086")
        ]
        assert len(fl_086) == 1
        assert fl_086.iloc[0]["municipal_count"] == 1
        assert fl_086.iloc[0]["special_district_count"] == 1

    def test_filter_non_14_states(self, parsed_df):
        """State 20 (Kansas) should be filtered out."""
        result = count_by_type(parsed_df, year=2017)
        state_20 = result[result["state_fips"] == "20"]
        assert len(state_20) == 0, "Kansas (state 20) should be filtered out"

    def test_only_14_states_remain(self, parsed_df):
        """Only counties in the 14 analysis states should remain."""
        result = count_by_type(parsed_df, year=2017)
        valid_states = set(config.STATES.values())
        result_states = set(result["state_fips"].unique())
        assert result_states.issubset(valid_states), (
            f"Unexpected states: {result_states - valid_states}"
        )

    def test_year_column(self, parsed_df):
        """Output should include the year column."""
        result = count_by_type(parsed_df, year=2017)
        assert "year" in result.columns
        assert (result["year"] == 2017).all()

    def test_counties_not_counted_as_municipal(self, parsed_df):
        """County governments (type 1) should NOT be counted as municipalities."""
        result = count_by_type(parsed_df, year=2017)
        # TX Harris has 1 county + 3 municipalities -- only 3 should count
        tx_201 = result[
            (result["state_fips"] == "48") & (result["county_fips"] == "201")
        ]
        assert tx_201.iloc[0]["municipal_count"] == 3  # not 4


class TestOutputSchema:
    """Verify the output schema has all required columns."""

    @pytest.fixture
    def county_data(self, fixtures_dir: Path) -> pd.DataFrame:
        df = parse_org_file(fixtures_dir / "sample_gov_org.csv")
        return count_by_type(df, year=2017)

    def test_output_schema(self, county_data):
        """Output should have state_fips, county_fips, year, municipal_count, special_district_count."""
        required = [
            "state_fips",
            "county_fips",
            "year",
            "municipal_count",
            "special_district_count",
        ]
        for col in required:
            assert col in county_data.columns, f"Missing column: {col}"

    def test_state_fips_is_string(self, county_data):
        """state_fips should be a two-digit zero-padded string."""
        assert pd.api.types.is_string_dtype(county_data["state_fips"])
        assert (county_data["state_fips"].str.len() == 2).all()

    def test_county_fips_is_string(self, county_data):
        """county_fips should be a three-digit zero-padded string."""
        assert pd.api.types.is_string_dtype(county_data["county_fips"])
        assert (county_data["county_fips"].str.len() == 3).all()

    def test_year_is_int(self, county_data):
        """year should be an integer."""
        assert pd.api.types.is_integer_dtype(county_data["year"])

    def test_counts_are_int(self, county_data):
        """municipal_count and special_district_count should be integers."""
        assert pd.api.types.is_integer_dtype(county_data["municipal_count"])
        assert pd.api.types.is_integer_dtype(county_data["special_district_count"])

    def test_counts_non_negative(self, county_data):
        """Counts should be non-negative."""
        assert (county_data["municipal_count"] >= 0).all()
        assert (county_data["special_district_count"] >= 0).all()

    def test_one_row_per_county(self, county_data):
        """There should be exactly one row per state/county combination."""
        grouped = county_data.groupby(["state_fips", "county_fips"]).size()
        assert (grouped == 1).all(), "Should have exactly one row per county"


class TestYear2012:
    """Tests verifying 2012 Census of Governments year support."""

    @pytest.fixture
    def parsed_df(self, fixtures_dir: Path) -> pd.DataFrame:
        return parse_org_file(fixtures_dir / "sample_gov_org.csv")

    def test_count_by_type_year_2012(self, parsed_df):
        """count_by_type with year=2012 should set year column to 2012."""
        result = count_by_type(parsed_df, year=2012)
        assert (result["year"] == 2012).all()

    def test_2012_same_counts_as_other_years(self, parsed_df):
        """Counts should be identical across years for the same fixture data."""
        result_2012 = count_by_type(parsed_df, year=2012)
        result_2017 = count_by_type(parsed_df, year=2017)
        # Same fixture, so counts should match — only year column differs
        assert len(result_2012) == len(result_2017)
        for col in ["municipal_count", "special_district_count"]:
            pd.testing.assert_series_equal(
                result_2012[col].reset_index(drop=True),
                result_2017[col].reset_index(drop=True),
            )

    def test_2012_output_schema(self, parsed_df):
        """2012 output should have the same schema as other years."""
        result = count_by_type(parsed_df, year=2012)
        required = [
            "state_fips", "county_fips", "year",
            "municipal_count", "special_district_count",
        ]
        for col in required:
            assert col in result.columns, f"Missing column: {col}"

    def test_2012_in_config_cog_years(self):
        """2012 should be in config.COG_YEARS."""
        assert 2012 in config.COG_YEARS

    def test_2012_has_org_url(self):
        """config.COG_ORG_URLS should have a 2012 entry."""
        assert 2012 in config.COG_ORG_URLS
        assert config.COG_ORG_URLS[2012].startswith("https://")

    def test_2012_has_org_data_file(self):
        """config.COG_ORG_DATA_FILES should have a 2012 entry."""
        assert 2012 in config.COG_ORG_DATA_FILES

    def test_2012_has_column_map(self):
        """config.COG_ORG_COLUMN_MAP should have a 2012 entry."""
        assert 2012 in config.COG_ORG_COLUMN_MAP
        col_map = config.COG_ORG_COLUMN_MAP[2012]
        assert "name" in col_map
        assert "state_ab" in col_map
        assert "census_id" in col_map
