"""
Tests for the metro definitions fetch module (06_fetch_metro_defs.py).

Tests are written before implementation (TDD). They cover:
- Parsing of the CBSA delineation file
- Filtering to Metropolitan Statistical Areas only (not Micropolitan)
- Central city indicator assignment (Central = 1, Outlying = 0)
- Output schema validation
- Filtering to 14 analysis states
"""

from pathlib import Path

import pandas as pd
import pytest

# We need to be able to import from scripts/
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from fetch_metro_defs import (
    parse_cbsa_delineation,
    filter_metro,
    build_metro_defs,
)


class TestParseCbsaDelineation:
    """Tests for parse_cbsa_delineation(filepath)."""

    @pytest.fixture
    def cbsa_df(self, fixtures_dir: Path) -> pd.DataFrame:
        """Parse the sample CBSA delineation fixture."""
        return parse_cbsa_delineation(fixtures_dir / "sample_cbsa_delineation.csv")

    def test_returns_dataframe(self, cbsa_df):
        """parse_cbsa_delineation should return a pandas DataFrame."""
        assert isinstance(cbsa_df, pd.DataFrame)

    def test_correct_row_count(self, cbsa_df):
        """The fixture has 15 rows; DataFrame should have 15 rows."""
        assert len(cbsa_df) == 15

    def test_has_state_fips(self, cbsa_df):
        """Output must have a state_fips column."""
        assert "state_fips" in cbsa_df.columns

    def test_has_county_fips(self, cbsa_df):
        """Output must have a county_fips column."""
        assert "county_fips" in cbsa_df.columns

    def test_has_cbsa_code(self, cbsa_df):
        """Output must have a cbsa_code column."""
        assert "cbsa_code" in cbsa_df.columns

    def test_has_cbsa_title(self, cbsa_df):
        """Output must have a cbsa_title column."""
        assert "cbsa_title" in cbsa_df.columns

    def test_has_metro_micro(self, cbsa_df):
        """Output must have a metro_micro column."""
        assert "metro_micro" in cbsa_df.columns

    def test_has_central_outlying(self, cbsa_df):
        """Output must have a central_outlying column."""
        assert "central_outlying" in cbsa_df.columns

    def test_fips_are_strings(self, cbsa_df):
        """FIPS codes must be strings to preserve leading zeros."""
        assert pd.api.types.is_string_dtype(cbsa_df["state_fips"])
        assert pd.api.types.is_string_dtype(cbsa_df["county_fips"])

    def test_state_fips_two_chars(self, cbsa_df):
        """State FIPS should be two-character strings."""
        assert (cbsa_df["state_fips"].str.len() == 2).all()

    def test_county_fips_three_chars(self, cbsa_df):
        """County FIPS should be three-character strings."""
        assert (cbsa_df["county_fips"].str.len() == 3).all()

    def test_cbsa_code_is_string(self, cbsa_df):
        """CBSA code should be a string."""
        assert pd.api.types.is_string_dtype(cbsa_df["cbsa_code"])

    def test_maricopa_present(self, cbsa_df):
        """Maricopa County (04, 013) should be in the parsed data."""
        row = cbsa_df[
            (cbsa_df["state_fips"] == "04") & (cbsa_df["county_fips"] == "013")
        ]
        assert len(row) == 1

    def test_metro_micro_values(self, cbsa_df):
        """metro_micro column should contain Metropolitan and Micropolitan entries."""
        values = cbsa_df["metro_micro"].unique()
        assert "Metropolitan Statistical Area" in values
        assert "Micropolitan Statistical Area" in values

    def test_central_outlying_values(self, cbsa_df):
        """central_outlying column should contain Central and Outlying entries."""
        values = cbsa_df["central_outlying"].unique()
        assert "Central" in values
        assert "Outlying" in values


class TestMetroFilter:
    """Tests for filter_metro - verify only Metropolitan areas included."""

    @pytest.fixture
    def all_df(self, fixtures_dir: Path) -> pd.DataFrame:
        """Parse the full fixture with both metro and micro areas."""
        return parse_cbsa_delineation(fixtures_dir / "sample_cbsa_delineation.csv")

    @pytest.fixture
    def metro_df(self, all_df: pd.DataFrame) -> pd.DataFrame:
        """Filter to Metropolitan Statistical Areas only."""
        return filter_metro(all_df)

    def test_returns_dataframe(self, metro_df):
        """filter_metro should return a pandas DataFrame."""
        assert isinstance(metro_df, pd.DataFrame)

    def test_no_micropolitan(self, metro_df):
        """Micropolitan entries should be excluded."""
        assert "Micropolitan Statistical Area" not in metro_df["metro_micro"].values

    def test_only_metropolitan(self, metro_df):
        """All remaining rows should be Metropolitan."""
        assert (metro_df["metro_micro"] == "Metropolitan Statistical Area").all()

    def test_fewer_rows_than_input(self, all_df, metro_df):
        """Filtered DataFrame should have fewer rows than the input."""
        assert len(metro_df) < len(all_df)

    def test_metro_row_count(self, metro_df):
        """Fixture has 13 Metropolitan rows and 2 Micropolitan; result should be 13."""
        assert len(metro_df) == 13

    def test_bellingham_excluded(self, metro_df):
        """Bellingham, WA (Micropolitan) should not be in the filtered data."""
        row = metro_df[
            (metro_df["state_fips"] == "53") & (metro_df["county_fips"] == "073")
        ]
        assert len(row) == 0

    def test_lewiston_excluded(self, metro_df):
        """Lewiston, ID-WA (Micropolitan) should not be in the filtered data."""
        row = metro_df[
            (metro_df["state_fips"] == "16") & (metro_df["county_fips"] == "069")
        ]
        assert len(row) == 0

    def test_phoenix_still_present(self, metro_df):
        """Phoenix (Metropolitan) should still be present."""
        row = metro_df[
            (metro_df["state_fips"] == "04") & (metro_df["county_fips"] == "013")
        ]
        assert len(row) == 1


class TestCentralCityIndicator:
    """Tests for central_city indicator: Central=1, Outlying=0."""

    @pytest.fixture
    def result_df(self, fixtures_dir: Path) -> pd.DataFrame:
        """Build the full metro defs output from fixtures (no state filter)."""
        return build_metro_defs(
            fixtures_dir / "sample_cbsa_delineation.csv", filter_states=False
        )

    def test_central_city_column_exists(self, result_df):
        """Output must have a central_city column."""
        assert "central_city" in result_df.columns

    def test_central_city_is_integer(self, result_df):
        """central_city should be integer (0 or 1)."""
        assert result_df["central_city"].dtype in ("int64", "int32", "Int64")

    def test_central_city_values_only_0_or_1(self, result_df):
        """central_city should only contain 0 and 1."""
        assert set(result_df["central_city"].unique()).issubset({0, 1})

    def test_maricopa_is_central(self, result_df):
        """Maricopa County (04, 013) is Central in Metro -> central_city=1."""
        row = result_df[
            (result_df["state_fips"] == "04") & (result_df["county_fips"] == "013")
        ]
        assert row.iloc[0]["central_city"] == 1

    def test_pinal_is_outlying(self, result_df):
        """Pinal County (04, 021) is Outlying in Metro -> central_city=0."""
        row = result_df[
            (result_df["state_fips"] == "04") & (result_df["county_fips"] == "021")
        ]
        assert row.iloc[0]["central_city"] == 0

    def test_harris_is_central(self, result_df):
        """Harris County (48, 201) is Central in Houston Metro -> central_city=1."""
        row = result_df[
            (result_df["state_fips"] == "48") & (result_df["county_fips"] == "201")
        ]
        assert row.iloc[0]["central_city"] == 1

    def test_fort_bend_is_outlying(self, result_df):
        """Fort Bend County (48, 157) is Outlying in Houston Metro -> central_city=0."""
        row = result_df[
            (result_df["state_fips"] == "48") & (result_df["county_fips"] == "157")
        ]
        assert row.iloc[0]["central_city"] == 0

    def test_la_county_is_central(self, result_df):
        """Los Angeles County (06, 037) is Central -> central_city=1."""
        row = result_df[
            (result_df["state_fips"] == "06") & (result_df["county_fips"] == "037")
        ]
        assert row.iloc[0]["central_city"] == 1

    def test_is_metro_column_all_one(self, result_df):
        """After filtering to metro only, is_metro should be 1 for all rows."""
        assert (result_df["is_metro"] == 1).all()


class TestOutputSchema:
    """Tests for the output schema of build_metro_defs."""

    @pytest.fixture
    def result_df(self, fixtures_dir: Path) -> pd.DataFrame:
        """Build the full metro defs output from fixtures (no state filter)."""
        return build_metro_defs(
            fixtures_dir / "sample_cbsa_delineation.csv", filter_states=False
        )

    def test_required_columns(self, result_df):
        """Output must have all required columns."""
        required = {
            "state_fips",
            "county_fips",
            "is_metro",
            "central_city",
            "cbsa_code",
            "cbsa_title",
        }
        assert required.issubset(set(result_df.columns))

    def test_column_count(self, result_df):
        """Output should have exactly 6 columns."""
        assert len(result_df.columns) == 6

    def test_state_fips_is_string(self, result_df):
        """state_fips must be string."""
        assert pd.api.types.is_string_dtype(result_df["state_fips"])

    def test_county_fips_is_string(self, result_df):
        """county_fips must be string."""
        assert pd.api.types.is_string_dtype(result_df["county_fips"])

    def test_cbsa_code_is_string(self, result_df):
        """cbsa_code must be string."""
        assert pd.api.types.is_string_dtype(result_df["cbsa_code"])

    def test_cbsa_title_is_string(self, result_df):
        """cbsa_title must be string."""
        assert pd.api.types.is_string_dtype(result_df["cbsa_title"])

    def test_is_metro_is_integer(self, result_df):
        """is_metro must be integer."""
        assert result_df["is_metro"].dtype in ("int64", "int32", "Int64")

    def test_central_city_is_integer(self, result_df):
        """central_city must be integer."""
        assert result_df["central_city"].dtype in ("int64", "int32", "Int64")

    def test_no_duplicate_counties(self, result_df):
        """Each county should appear at most once."""
        dupes = result_df.duplicated(subset=["state_fips", "county_fips"])
        assert not dupes.any()


class TestFilterStates:
    """Tests for filtering to the 14 analysis states."""

    def test_filter_keeps_matching_states(self, fixtures_dir: Path):
        """Counties in the 14 states should be kept."""
        df = build_metro_defs(
            fixtures_dir / "sample_cbsa_delineation.csv", filter_states=True
        )
        # AZ, CA, CO, FL, GA, TX, ID are in the 14 states
        assert "04" in df["state_fips"].values  # AZ
        assert "06" in df["state_fips"].values  # CA
        assert "08" in df["state_fips"].values  # CO
        assert "48" in df["state_fips"].values  # TX
        assert "13" in df["state_fips"].values  # GA

    def test_filter_removes_non_analysis_states(self, fixtures_dir: Path):
        """Counties NOT in the 14 states should be removed."""
        df = build_metro_defs(
            fixtures_dir / "sample_cbsa_delineation.csv", filter_states=True
        )
        # NY (36) should be filtered out
        assert "36" not in df["state_fips"].values

    def test_filtered_row_count(self, fixtures_dir: Path):
        """After filtering, NY row should be removed.

        Fixture has 15 total rows, 2 are Micropolitan (removed by metro filter),
        leaving 13 Metropolitan rows. Of those 13, 1 is NY (36) which is not in
        the 14 states. So 12 rows should remain.
        """
        df = build_metro_defs(
            fixtures_dir / "sample_cbsa_delineation.csv", filter_states=True
        )
        assert len(df) == 12
