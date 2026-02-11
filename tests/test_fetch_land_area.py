"""
Tests for the land area data fetch module (05_fetch_land_area.py).

Tests are written before implementation (TDD). They cover:
- Parsing of Census Gazetteer files (total land area)
- Parsing of Census Urban/Rural relationship files (urban land area)
- Conversion from square meters to acres
- Output schema validation
- Filtering to 14 analysis states
"""

from pathlib import Path

import pandas as pd
import pytest

# We need to be able to import from scripts/
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from fetch_land_area import (
    parse_gazetteer,
    parse_urban_rural,
    sqm_to_acres,
    build_land_area,
)


# ---------------------------------------------------------------------------
# Constants used in tests
# ---------------------------------------------------------------------------
SQM_TO_ACRES = 0.000247105


class TestParseGazetteer:
    """Tests for parse_gazetteer(filepath)."""

    @pytest.fixture
    def gazetteer_df(self, fixtures_dir: Path) -> pd.DataFrame:
        """Parse the sample gazetteer fixture."""
        return parse_gazetteer(fixtures_dir / "sample_gazetteer.csv")

    def test_returns_dataframe(self, gazetteer_df):
        """parse_gazetteer should return a pandas DataFrame."""
        assert isinstance(gazetteer_df, pd.DataFrame)

    def test_correct_row_count(self, gazetteer_df):
        """The fixture has 5 counties; DataFrame should have 5 rows."""
        assert len(gazetteer_df) == 5

    def test_has_state_fips(self, gazetteer_df):
        """Output must have a state_fips column."""
        assert "state_fips" in gazetteer_df.columns

    def test_has_county_fips(self, gazetteer_df):
        """Output must have a county_fips column."""
        assert "county_fips" in gazetteer_df.columns

    def test_has_total_land_area_sqm(self, gazetteer_df):
        """Output must have a total_land_area_sqm column."""
        assert "total_land_area_sqm" in gazetteer_df.columns

    def test_state_fips_values(self, gazetteer_df):
        """State FIPS should be two-character strings extracted from GEOID."""
        assert "04" in gazetteer_df["state_fips"].values
        assert "06" in gazetteer_df["state_fips"].values
        assert "48" in gazetteer_df["state_fips"].values

    def test_county_fips_values(self, gazetteer_df):
        """County FIPS should be three-character strings extracted from GEOID."""
        assert "013" in gazetteer_df["county_fips"].values
        assert "037" in gazetteer_df["county_fips"].values
        assert "201" in gazetteer_df["county_fips"].values

    def test_fips_are_strings(self, gazetteer_df):
        """FIPS codes must be strings to preserve leading zeros."""
        assert pd.api.types.is_string_dtype(gazetteer_df["state_fips"])
        assert pd.api.types.is_string_dtype(gazetteer_df["county_fips"])

    def test_total_land_area_is_numeric(self, gazetteer_df):
        """Total land area should be numeric (int or float)."""
        assert pd.api.types.is_numeric_dtype(gazetteer_df["total_land_area_sqm"])

    def test_total_land_area_positive(self, gazetteer_df):
        """Total land area should be positive for all counties."""
        assert (gazetteer_df["total_land_area_sqm"] > 0).all()

    def test_maricopa_land_area(self, gazetteer_df):
        """Maricopa County (04013) should have ALAND = 23828259338 sq meters."""
        row = gazetteer_df[
            (gazetteer_df["state_fips"] == "04")
            & (gazetteer_df["county_fips"] == "013")
        ]
        assert len(row) == 1
        assert row.iloc[0]["total_land_area_sqm"] == 23828259338


class TestParseUrbanRural:
    """Tests for parse_urban_rural(filepath)."""

    @pytest.fixture
    def urban_rural_df(self, fixtures_dir: Path) -> pd.DataFrame:
        """Parse the sample urban/rural fixture."""
        return parse_urban_rural(fixtures_dir / "sample_urban_rural.csv")

    def test_returns_dataframe(self, urban_rural_df):
        """parse_urban_rural should return a pandas DataFrame."""
        assert isinstance(urban_rural_df, pd.DataFrame)

    def test_correct_row_count(self, urban_rural_df):
        """Fixture has 5 counties; the parsed output should have 5 rows."""
        assert len(urban_rural_df) == 5

    def test_has_state_fips(self, urban_rural_df):
        """Output must have a state_fips column."""
        assert "state_fips" in urban_rural_df.columns

    def test_has_county_fips(self, urban_rural_df):
        """Output must have a county_fips column."""
        assert "county_fips" in urban_rural_df.columns

    def test_has_urban_land_area_sqm(self, urban_rural_df):
        """Output must have an urban_land_area_sqm column."""
        assert "urban_land_area_sqm" in urban_rural_df.columns

    def test_urban_land_area_is_numeric(self, urban_rural_df):
        """Urban land area should be numeric."""
        assert pd.api.types.is_numeric_dtype(urban_rural_df["urban_land_area_sqm"])

    def test_urban_land_area_non_negative(self, urban_rural_df):
        """Urban land area should be >= 0 for all counties."""
        assert (urban_rural_df["urban_land_area_sqm"] >= 0).all()

    def test_maricopa_urban_area(self, urban_rural_df):
        """Maricopa County (04013) urban land should be 9000000000 sq m from fixture."""
        row = urban_rural_df[
            (urban_rural_df["state_fips"] == "04")
            & (urban_rural_df["county_fips"] == "013")
        ]
        assert len(row) == 1
        assert row.iloc[0]["urban_land_area_sqm"] == 9000000000

    def test_harris_county_urban_area(self, urban_rural_df):
        """Harris County (48201) urban land should be 3400000000 sq m from fixture."""
        row = urban_rural_df[
            (urban_rural_df["state_fips"] == "48")
            & (urban_rural_df["county_fips"] == "201")
        ]
        assert len(row) == 1
        assert row.iloc[0]["urban_land_area_sqm"] == 3400000000

    def test_fips_are_strings(self, urban_rural_df):
        """FIPS codes must be strings to preserve leading zeros."""
        assert pd.api.types.is_string_dtype(urban_rural_df["state_fips"])
        assert pd.api.types.is_string_dtype(urban_rural_df["county_fips"])


class TestUrbanizedAcresCalculation:
    """Tests for sqm_to_acres conversion."""

    def test_one_square_meter(self):
        """1 square meter = 0.000247105 acres."""
        assert abs(sqm_to_acres(1) - SQM_TO_ACRES) < 1e-10

    def test_one_acre_in_sqm(self):
        """4046.86 sq meters should equal ~1 acre."""
        result = sqm_to_acres(4046.86)
        assert abs(result - 1.0) < 0.001

    def test_zero(self):
        """Zero square meters should be zero acres."""
        assert sqm_to_acres(0) == 0.0

    def test_large_area(self):
        """Maricopa County ~23.8 billion sq m should be ~5.89 million acres."""
        result = sqm_to_acres(23828259338)
        # Maricopa is about 5.89 million acres
        assert 5_800_000 < result < 6_000_000

    def test_series_conversion(self):
        """sqm_to_acres should work on a pandas Series."""
        s = pd.Series([0, 4046.86, 23828259338])
        result = sqm_to_acres(s)
        assert isinstance(result, pd.Series)
        assert len(result) == 3
        assert abs(result.iloc[1] - 1.0) < 0.001


class TestOutputSchema:
    """Tests for build_land_area which merges gazetteer and urban/rural data."""

    @pytest.fixture
    def merged_df(self, fixtures_dir: Path) -> pd.DataFrame:
        """Build the merged land area DataFrame from fixtures."""
        gazetteer_path = fixtures_dir / "sample_gazetteer.csv"
        urban_rural_path = fixtures_dir / "sample_urban_rural.csv"
        return build_land_area(gazetteer_path, urban_rural_path, filter_states=False)

    def test_has_state_fips(self, merged_df):
        """Output must have state_fips column."""
        assert "state_fips" in merged_df.columns

    def test_has_county_fips(self, merged_df):
        """Output must have county_fips column."""
        assert "county_fips" in merged_df.columns

    def test_has_total_land_acres(self, merged_df):
        """Output must have total_land_acres column."""
        assert "total_land_acres" in merged_df.columns

    def test_has_urban_land_acres(self, merged_df):
        """Output must have urban_land_acres column."""
        assert "urban_land_acres" in merged_df.columns

    def test_all_columns_present(self, merged_df):
        """All required output columns should be present."""
        required = {"state_fips", "county_fips", "total_land_acres", "urban_land_acres"}
        assert required.issubset(set(merged_df.columns))

    def test_correct_row_count(self, merged_df):
        """Both fixtures have 5 matching counties; merge should produce 5 rows."""
        assert len(merged_df) == 5

    def test_acres_are_numeric(self, merged_df):
        """Both acre columns should be numeric."""
        assert pd.api.types.is_numeric_dtype(merged_df["total_land_acres"])
        assert pd.api.types.is_numeric_dtype(merged_df["urban_land_acres"])

    def test_total_land_acres_positive(self, merged_df):
        """Total land acres should be positive."""
        assert (merged_df["total_land_acres"] > 0).all()

    def test_urban_lte_total(self, merged_df):
        """Urban land acres should be <= total land acres for every county."""
        assert (merged_df["urban_land_acres"] <= merged_df["total_land_acres"]).all()

    def test_maricopa_total_acres(self, merged_df):
        """Maricopa County total should be 23828259338 * 0.000247105 acres."""
        row = merged_df[
            (merged_df["state_fips"] == "04") & (merged_df["county_fips"] == "013")
        ]
        expected = 23828259338 * SQM_TO_ACRES
        assert abs(row.iloc[0]["total_land_acres"] - expected) < 1.0

    def test_maricopa_urban_acres(self, merged_df):
        """Maricopa County urban should be 9000000000 * 0.000247105 acres."""
        row = merged_df[
            (merged_df["state_fips"] == "04") & (merged_df["county_fips"] == "013")
        ]
        expected = 9000000000 * SQM_TO_ACRES
        assert abs(row.iloc[0]["urban_land_acres"] - expected) < 1.0

    def test_fips_are_strings(self, merged_df):
        """FIPS codes must be strings."""
        assert pd.api.types.is_string_dtype(merged_df["state_fips"])
        assert pd.api.types.is_string_dtype(merged_df["county_fips"])


class TestFilterStates:
    """Tests for filtering to the 14 analysis states."""

    def test_filter_keeps_matching_states(self, fixtures_dir: Path):
        """Counties in the 14 states should be kept."""
        gazetteer_path = fixtures_dir / "sample_gazetteer.csv"
        urban_rural_path = fixtures_dir / "sample_urban_rural.csv"
        df = build_land_area(gazetteer_path, urban_rural_path, filter_states=True)
        # Fixture has AZ(04), CA(06), TX(48), FL(12), NY(36)
        # Of these, NY(36) is NOT in the 14 states
        assert "04" in df["state_fips"].values  # AZ
        assert "06" in df["state_fips"].values  # CA
        assert "48" in df["state_fips"].values  # TX
        assert "12" in df["state_fips"].values  # FL

    def test_filter_removes_non_analysis_states(self, fixtures_dir: Path):
        """Counties NOT in the 14 states should be removed."""
        gazetteer_path = fixtures_dir / "sample_gazetteer.csv"
        urban_rural_path = fixtures_dir / "sample_urban_rural.csv"
        df = build_land_area(gazetteer_path, urban_rural_path, filter_states=True)
        # NY (36) should be filtered out
        assert "36" not in df["state_fips"].values

    def test_filtered_row_count(self, fixtures_dir: Path):
        """After filtering, only 4 of 5 fixture rows should remain (NY removed)."""
        gazetteer_path = fixtures_dir / "sample_gazetteer.csv"
        urban_rural_path = fixtures_dir / "sample_urban_rural.csv"
        df = build_land_area(gazetteer_path, urban_rural_path, filter_states=True)
        assert len(df) == 4
