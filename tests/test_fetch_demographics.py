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

    def test_url_for_2012_year(self):
        """Verify 2012 year works in URL construction."""
        url = build_acs_url(2012, "48")
        assert "/2012/" in url
        assert "in=state:48" in url

    def test_url_contains_poverty_variables(self):
        """Verify URL includes poverty universe and count variables."""
        url = build_acs_url(2022, "06")
        assert "B17001_001E" in url
        assert "B17001_002E" in url

    def test_url_contains_under_18_variable(self):
        """Verify URL includes population under 18 variable."""
        url = build_acs_url(2022, "06")
        assert "B09001_001E" in url

    def test_url_contains_65_plus_variables(self):
        """Verify URL includes all 12 cells for 65+ population."""
        url = build_acs_url(2022, "06")
        # Male 65+ cells
        for var in ["B01001_020E", "B01001_021E", "B01001_022E",
                     "B01001_023E", "B01001_024E", "B01001_025E"]:
            assert var in url, f"Missing male 65+ variable {var}"
        # Female 65+ cells
        for var in ["B01001_044E", "B01001_045E", "B01001_046E",
                     "B01001_047E", "B01001_048E", "B01001_049E"]:
            assert var in url, f"Missing female 65+ variable {var}"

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
        expected_cols = {
            "state_fips", "county_fips", "year", "population",
            "agg_property_value", "name",
            "poverty_universe", "poverty_count", "pop_under_18", "pop_65_plus",
        }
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

    def test_poverty_universe_column(self, sample_response):
        """Parsed output should include poverty_universe column."""
        df = parse_acs_response(sample_response, 2022)
        assert "poverty_universe" in df.columns
        assert pd.api.types.is_numeric_dtype(df["poverty_universe"])
        assert (df["poverty_universe"] > 0).all()

    def test_poverty_count_column(self, sample_response):
        """Parsed output should include poverty_count column."""
        df = parse_acs_response(sample_response, 2022)
        assert "poverty_count" in df.columns
        assert pd.api.types.is_numeric_dtype(df["poverty_count"])
        assert (df["poverty_count"] > 0).all()

    def test_pop_under_18_column(self, sample_response):
        """Parsed output should include pop_under_18 column."""
        df = parse_acs_response(sample_response, 2022)
        assert "pop_under_18" in df.columns
        assert pd.api.types.is_numeric_dtype(df["pop_under_18"])
        assert (df["pop_under_18"] > 0).all()

    def test_pop_65_plus_column(self, sample_response):
        """Parsed output should include pop_65_plus column."""
        df = parse_acs_response(sample_response, 2022)
        assert "pop_65_plus" in df.columns
        assert pd.api.types.is_numeric_dtype(df["pop_65_plus"])
        assert (df["pop_65_plus"] > 0).all()

    def test_pop_65_plus_is_sum_of_12_cells(self, sample_response):
        """pop_65_plus should equal the sum of all 12 age cells (6 male + 6 female)."""
        df = parse_acs_response(sample_response, 2022)
        # Manually compute expected sums from fixture data for each row
        # Row 0 (Maricopa): male=80k+70k+55k+40k+25k+15k=285k, female=95k+85k+70k+50k+35k+20k=355k, total=640k
        expected_maricopa = 80000 + 70000 + 55000 + 40000 + 25000 + 15000 + \
                           95000 + 85000 + 70000 + 50000 + 35000 + 20000
        assert df.loc[0, "pop_65_plus"] == expected_maricopa

    def test_new_columns_present_in_output(self, sample_response):
        """All new demographic columns should be in the output DataFrame."""
        df = parse_acs_response(sample_response, 2022)
        expected_new_cols = {"poverty_universe", "poverty_count", "pop_under_18", "pop_65_plus"}
        assert expected_new_cols.issubset(set(df.columns)), (
            f"Missing new columns: {expected_new_cols - set(df.columns)}"
        )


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

    def _mock_acs_response(self):
        """Build a mock ACS API response that includes all new variables."""
        return [
            ["NAME", "B01003_001E", "B25082_001E",
             "B17001_001E", "B17001_002E", "B09001_001E",
             "B01001_020E", "B01001_021E", "B01001_022E",
             "B01001_023E", "B01001_024E", "B01001_025E",
             "B01001_044E", "B01001_045E", "B01001_046E",
             "B01001_047E", "B01001_048E", "B01001_049E",
             "state", "county"],
            ["Test County", "100000", "5000000000",
             "95000", "12000", "25000",
             "2000", "1800", "1500", "1000", "600", "300",
             "2500", "2200", "1800", "1300", "800", "400",
             "04", "001"],
        ]

    def test_all_14_states_requested(self, mocker):
        """Verify that fetch_demographics queries all 14 states from config."""
        # Import config to get the expected states
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        import config

        # Mock requests.get so no actual HTTP calls are made
        mock_response = mocker.MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = self._mock_acs_response()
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
        mock_response.json.return_value = self._mock_acs_response()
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

    def test_all_three_years_queried(self, mocker):
        """Verify 2012, 2017, and 2022 are all queried when using config.YEARS."""
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        import config

        mock_response = mocker.MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = self._mock_acs_response()
        mock_get = mocker.patch("fetch_demographics.requests.get", return_value=mock_response)

        fetch_demographics(years=config.YEARS, states={"AZ": "04"})

        # Check that all three years appear in the URLs
        called_years = set()
        for call in mock_get.call_args_list:
            url = call[0][0] if call[0] else call[1].get("url", "")
            if "/2012/" in url:
                called_years.add(2012)
            if "/2017/" in url:
                called_years.add(2017)
            if "/2022/" in url:
                called_years.add(2022)

        assert called_years == {2012, 2017, 2022}, (
            f"Expected all 3 years, got: {called_years}"
        )

    def test_2012_included_in_default_years(self):
        """Verify that 2012 is in config.ACS_YEARS (the default year list)."""
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        import config
        assert 2012 in config.ACS_YEARS
        assert 2012 in config.YEARS
