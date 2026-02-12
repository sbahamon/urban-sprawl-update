"""
Tests for the employment data fetch module (02_fetch_employment.py).

Tests are written before implementation (TDD). They cover:
- Census CBP API URL construction
- Parsing of CBP JSON responses into DataFrames
- Graceful handling of suppressed/null employment values
- Numeric type enforcement for the employment column
"""

import json
from pathlib import Path

import pandas as pd
import pytest

# We need to be able to import from scripts/
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from fetch_employment import build_cbp_url, parse_cbp_response, fetch_employment


class TestBuildCbpUrl:
    """Tests for build_cbp_url(year, state_fips)."""

    def test_cbp_url_construction(self):
        """Verify the function builds correct Census CBP API URLs."""
        url = build_cbp_url(2022, "06")
        assert "api.census.gov" in url
        assert "/2022/" in url
        assert "cbp" in url
        assert "EMP" in url
        assert "ESTAB" in url
        assert "for=county:*" in url
        assert "in=state:06" in url

    def test_url_requests_all_industries(self):
        """Verify the URL filters for NAICS=00 (all industries total)."""
        url = build_cbp_url(2022, "48")
        assert "NAICS2017=00" in url

    def test_url_for_different_year(self):
        """Verify the year is correctly embedded in the URL."""
        url = build_cbp_url(2017, "04")
        assert "/2017/" in url
        assert "in=state:04" in url

    def test_url_for_different_state(self):
        """Verify different state FIPS codes are handled."""
        url = build_cbp_url(2022, "32")
        assert "in=state:32" in url


class TestParseCbpResponse:
    """Tests for parse_cbp_response(json_data, year)."""

    @pytest.fixture
    def sample_response(self, fixtures_dir: Path) -> list:
        """Load the sample CBP response fixture."""
        fixture_path = fixtures_dir / "sample_cbp_response.json"
        with open(fixture_path) as f:
            return json.load(f)

    def test_parse_cbp_response(self, sample_response):
        """Given the fixture JSON, verify parsing produces a DataFrame with correct columns."""
        df = parse_cbp_response(sample_response, 2022)
        expected_cols = {"state_fips", "county_fips", "year", "employment"}
        assert expected_cols.issubset(set(df.columns)), (
            f"Missing columns: {expected_cols - set(df.columns)}"
        )

    def test_correct_row_count(self, sample_response):
        """Fixture has 5 data rows; DataFrame should have 5 rows."""
        df = parse_cbp_response(sample_response, 2022)
        assert len(df) == 5

    def test_year_column_assigned(self, sample_response):
        """The year column should be set to the year argument."""
        df = parse_cbp_response(sample_response, 2017)
        assert (df["year"] == 2017).all()

    def test_state_fips_values(self, sample_response):
        """State FIPS codes should be preserved as strings."""
        df = parse_cbp_response(sample_response, 2022)
        assert "04" in df["state_fips"].values
        assert "06" in df["state_fips"].values

    def test_county_fips_values(self, sample_response):
        """County FIPS codes should be preserved as strings."""
        df = parse_cbp_response(sample_response, 2022)
        assert "013" in df["county_fips"].values
        assert "037" in df["county_fips"].values


class TestHandlesSuppressedData:
    """Verify that null/suppressed employment values are handled gracefully."""

    @pytest.fixture
    def sample_response(self, fixtures_dir: Path) -> list:
        """Load the sample CBP response fixture."""
        fixture_path = fixtures_dir / "sample_cbp_response.json"
        with open(fixture_path) as f:
            return json.load(f)

    def test_handles_suppressed_data(self, sample_response):
        """Verify that null/suppressed employment values produce NaN, not crash."""
        df = parse_cbp_response(sample_response, 2022)
        # The fixture has one row with "null" employment (state=16, county=023)
        suppressed_row = df[(df["state_fips"] == "16") & (df["county_fips"] == "023")]
        assert len(suppressed_row) == 1
        assert pd.isna(suppressed_row["employment"].iloc[0])

    def test_non_suppressed_rows_have_values(self, sample_response):
        """Verify that non-suppressed rows have valid numeric employment values."""
        df = parse_cbp_response(sample_response, 2022)
        non_suppressed = df[df["state_fips"] != "16"]
        assert non_suppressed["employment"].notna().all()
        assert (non_suppressed["employment"] > 0).all()


class TestEmploymentIsNumeric:
    """Verify that the employment column is numeric."""

    @pytest.fixture
    def parsed_df(self, fixtures_dir: Path) -> pd.DataFrame:
        """Parse the fixture into a DataFrame."""
        fixture_path = fixtures_dir / "sample_cbp_response.json"
        with open(fixture_path) as f:
            data = json.load(f)
        return parse_cbp_response(data, 2022)

    def test_employment_is_numeric(self, parsed_df):
        """Employment column should be int or float, not string."""
        assert pd.api.types.is_numeric_dtype(parsed_df["employment"]), (
            f"employment dtype is {parsed_df['employment'].dtype}, expected numeric"
        )

    def test_employment_values_reasonable(self, parsed_df):
        """Non-null employment values should be positive and reasonable."""
        valid = parsed_df["employment"].dropna()
        assert (valid > 0).all()
        assert (valid < 100_000_000).all()


class TestFetchEmployment:
    """Verify the fetch_employment function queries correct states/years."""

    def test_all_14_states_requested(self, mocker):
        """Verify that fetch_employment queries all 14 states from config."""
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        import config

        mock_response = mocker.MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = [
            ["EMP", "ESTAB", "state", "county"],
            ["100000", "5000", "04", "001"],
        ]
        mock_get = mocker.patch("fetch_employment.requests.get", return_value=mock_response)

        fetch_employment(years=[2022], states=config.STATES)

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
            ["EMP", "ESTAB", "state", "county"],
            ["100000", "5000", "04", "001"],
        ]
        mock_get = mocker.patch("fetch_employment.requests.get", return_value=mock_response)

        fetch_employment(years=[2017, 2022], states=config.STATES)

        called_years = set()
        for call in mock_get.call_args_list:
            url = call[0][0] if call[0] else call[1].get("url", "")
            if "/2017/" in url:
                called_years.add(2017)
            if "/2022/" in url:
                called_years.add(2022)

        assert called_years == {2017, 2022}


class TestYear2012Support:
    """Tests for 2012 CBP support with correct NAICS vintage parameter."""

    def test_2012_included_in_config_years(self):
        """2012 should be in the configured years list."""
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        import config
        assert 2012 in config.COG_YEARS
        assert 2012 in config.YEARS

    def test_url_for_2012_uses_naics2012(self):
        """The CBP URL for 2012 should use NAICS2012=00, not NAICS2017=00."""
        url = build_cbp_url(2012, "06")
        assert "NAICS2012=00" in url, f"2012 URL should contain NAICS2012=00, got: {url}"
        assert "NAICS2017" not in url, f"2012 URL should NOT contain NAICS2017, got: {url}"

    def test_url_for_2017_uses_naics2017(self):
        """The CBP URL for 2017 should use NAICS2017=00."""
        url = build_cbp_url(2017, "06")
        assert "NAICS2017=00" in url, f"2017 URL should contain NAICS2017=00, got: {url}"
        assert "NAICS2012" not in url, f"2017 URL should NOT contain NAICS2012, got: {url}"

    def test_url_for_2022_uses_naics2017(self):
        """The CBP URL for 2022 should use NAICS2017=00."""
        url = build_cbp_url(2022, "48")
        assert "NAICS2017=00" in url, f"2022 URL should contain NAICS2017=00, got: {url}"
        assert "NAICS2012" not in url, f"2022 URL should NOT contain NAICS2012, got: {url}"

    def test_2012_url_has_correct_base(self):
        """The 2012 CBP URL should point to the 2012 data endpoint."""
        url = build_cbp_url(2012, "04")
        assert "/2012/" in url
        assert "api.census.gov" in url
        assert "cbp" in url
        assert "for=county:*" in url
        assert "in=state:04" in url

    def test_all_three_years_queried(self, mocker):
        """Verify that 2012, 2017, and 2022 are all queried when using config.YEARS."""
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        import config

        mock_response = mocker.MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = [
            ["EMP", "ESTAB", "state", "county"],
            ["100000", "5000", "04", "001"],
        ]
        mock_get = mocker.patch("fetch_employment.requests.get", return_value=mock_response)

        fetch_employment(years=[2012, 2017, 2022], states={"AZ": "04"})

        called_years = set()
        for call in mock_get.call_args_list:
            url = call[0][0] if call[0] else call[1].get("url", "")
            if "/2012/" in url:
                called_years.add(2012)
            if "/2017/" in url:
                called_years.add(2017)
            if "/2022/" in url:
                called_years.add(2022)

        assert called_years == {2012, 2017, 2022}

    def test_2012_url_uses_naics2012_in_fetch(self, mocker):
        """Verify that during fetch, the 2012 API call uses NAICS2012=00."""
        mock_response = mocker.MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = [
            ["EMP", "ESTAB", "state", "county"],
            ["100000", "5000", "04", "001"],
        ]
        mock_get = mocker.patch("fetch_employment.requests.get", return_value=mock_response)

        fetch_employment(years=[2012], states={"AZ": "04"})

        # Get the URL that was called
        assert mock_get.call_count == 1
        called_url = mock_get.call_args_list[0][0][0]
        assert "NAICS2012=00" in called_url
        assert "NAICS2017" not in called_url
