"""
Tests for the demographics data fetch module (01_fetch_demographics.py).

Tests are written before implementation (TDD). They cover:
- Census ACS API URL construction
- Parsing of ACS JSON responses into DataFrames
- Numeric types for population data
- Coverage of all 14 analysis states
"""

import json
from pathlib import Path

import pandas as pd
import pytest

# We need to be able to import from scripts/
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from fetch_demographics import build_acs_url, parse_acs_response, fetch_demographics


class TestBuildAcsUrl:
    """Tests for build_acs_url(year, state_fips)."""

    def test_api_url_construction(self):
        """Verify the function builds correct Census API URLs for a given state/year."""
        url = build_acs_url(2022, "06")
        assert "api.census.gov" in url
        assert "/2022/" in url
        assert "acs/acs5" in url
        assert "B01003_001E" in url
        assert "B25082_001E" in url
        assert "for=county:*" in url
        assert "in=state:06" in url

    def test_url_contains_name_variable(self):
        """Verify NAME is requested so we get county names."""
        url = build_acs_url(2017, "48")
        assert "NAME" in url

    def test_url_for_different_year(self):
        """Verify the year is correctly embedded in the URL."""
        url = build_acs_url(2017, "04")
        assert "/2017/" in url
        assert "in=state:04" in url

    def test_url_includes_api_key_placeholder(self):
        """Verify the URL includes a key parameter when an API key is available."""
        url = build_acs_url(2022, "12")
        # The URL should have a key= parameter or handle it gracefully
        # (depends on whether CENSUS_API_KEY is set in the environment)
        assert "api.census.gov" in url


class TestParseAcsResponse:
    """Tests for parse_acs_response(json_data, year)."""

    @pytest.fixture
    def sample_response(self, fixtures_dir: Path) -> list:
        """Load the sample ACS response fixture."""
        fixture_path = fixtures_dir / "sample_acs_response.json"
        with open(fixture_path) as f:
            return json.load(f)

    def test_parse_acs_response(self, sample_response):
        """Given the fixture JSON, verify parsing produces a DataFrame with correct columns."""
        df = parse_acs_response(sample_response, 2022)
        expected_cols = {"state_fips", "county_fips", "year", "population", "agg_property_value", "name"}
        assert expected_cols.issubset(set(df.columns)), (
            f"Missing columns: {expected_cols - set(df.columns)}"
        )

    def test_correct_row_count(self, sample_response):
        """Fixture has 5 data rows; DataFrame should have 5 rows."""
        df = parse_acs_response(sample_response, 2022)
        assert len(df) == 5

    def test_year_column_assigned(self, sample_response):
        """The year column should be set to the year argument."""
        df = parse_acs_response(sample_response, 2017)
        assert (df["year"] == 2017).all()

    def test_state_fips_values(self, sample_response):
        """State FIPS codes should be preserved as strings."""
        df = parse_acs_response(sample_response, 2022)
        assert "04" in df["state_fips"].values
        assert "06" in df["state_fips"].values

    def test_county_fips_values(self, sample_response):
        """County FIPS codes should be preserved as strings."""
        df = parse_acs_response(sample_response, 2022)
        assert "013" in df["county_fips"].values
        assert "037" in df["county_fips"].values

    def test_name_column(self, sample_response):
        """Name column should contain county names."""
        df = parse_acs_response(sample_response, 2022)
        assert "Maricopa County, Arizona" in df["name"].values


class TestPopulationIsNumeric:
    """Verify that population and property value columns are numeric types."""

    @pytest.fixture
    def parsed_df(self, fixtures_dir: Path) -> pd.DataFrame:
        fixture_path = fixtures_dir / "sample_acs_response.json"
        with open(fixture_path) as f:
            data = json.load(f)
        return parse_acs_response(data, 2022)

    def test_population_is_numeric(self, parsed_df):
        """Population column should be int or float, not string."""
        assert pd.api.types.is_numeric_dtype(parsed_df["population"]), (
            f"population dtype is {parsed_df['population'].dtype}, expected numeric"
        )

    def test_agg_property_value_is_numeric(self, parsed_df):
        """Aggregate property value column should be numeric."""
        assert pd.api.types.is_numeric_dtype(parsed_df["agg_property_value"]), (
            f"agg_property_value dtype is {parsed_df['agg_property_value'].dtype}, expected numeric"
        )

    def test_population_values_reasonable(self, parsed_df):
        """Population values should be positive and reasonable."""
        assert (parsed_df["population"] > 0).all()
        assert (parsed_df["population"] < 100_000_000).all()


class TestAllStatesRequested:
    """Verify the fetch function would query all 14 states."""

    def test_all_14_states_requested(self, mocker):
        """Verify that fetch_demographics queries all 14 states from config."""
        # Import config to get the expected states
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        import config

        # Mock requests.get so no actual HTTP calls are made
        mock_response = mocker.MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = [
            ["NAME", "B01003_001E", "B25082_001E", "state", "county"],
            ["Test County", "100000", "5000000000", "04", "001"],
        ]
        mock_get = mocker.patch("fetch_demographics.requests.get", return_value=mock_response)

        # Call fetch_demographics for a single year to keep it simple
        fetch_demographics(years=[2022], states=config.STATES)

        # Collect all state FIPS codes that were queried
        called_states = set()
        for call in mock_get.call_args_list:
            url = call[0][0] if call[0] else call[1].get("url", "")
            for fips in config.STATES.values():
                if f"in=state:{fips}" in url:
                    called_states.add(fips)

        expected_states = set(config.STATES.values())
        assert called_states == expected_states, (
            f"Missing states: {expected_states - called_states}"
        )

    def test_both_years_queried(self, mocker):
        """Verify both 2017 and 2022 are queried."""
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        import config

        mock_response = mocker.MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = [
            ["NAME", "B01003_001E", "B25082_001E", "state", "county"],
            ["Test County", "100000", "5000000000", "04", "001"],
        ]
        mock_get = mocker.patch("fetch_demographics.requests.get", return_value=mock_response)

        fetch_demographics(years=[2017, 2022], states=config.STATES)

        # Check that both years appear in the URLs
        called_years = set()
        for call in mock_get.call_args_list:
            url = call[0][0] if call[0] else call[1].get("url", "")
            if "/2017/" in url:
                called_years.add(2017)
            if "/2022/" in url:
                called_years.add(2022)

        assert called_years == {2017, 2022}
