"""
Tests for the land area data fetch module (05_fetch_land_area.py).

Tests are written before implementation (TDD). They cover:
- Parsing of Census Gazetteer files (total land area) — both 2010 and 2020
- Parsing of Census Urban/Rural relationship files (urban land area) — both 2010 and 2020
- Conversion from square meters to acres
- Output schema validation
- Filtering to 14 analysis states
- Time-varying land area (year column, 3 rows per county, vintage mapping)
"""

from pathlib import Path

import pandas as pd
import pytest

# We need to be able to import from scripts/
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fetch_land_area import (
    parse_gazetteer,
    parse_urban_rural,
    parse_urban_rural_2010,
    sqm_to_acres,
    build_land_area,
    build_time_varying_land_area,
)
import config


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


class TestParseUrbanRural2010:
    """Tests for parsing the 2010 Urban Area to County relationship file.

    The 2010 file is comma-delimited with columns: UA, GEOID, AREALANDPT, etc.
    Every row has a UA value (no rural-only rows). Urban land area per county
    is the sum of AREALANDPT grouped by GEOID.
    """

    @pytest.fixture
    def urban_rural_2010_df(self, fixtures_dir: Path) -> pd.DataFrame:
        """Parse the sample 2010 urban/rural fixture."""
        return parse_urban_rural_2010(fixtures_dir / "sample_urban_rural_2010.csv")

    def test_returns_dataframe(self, urban_rural_2010_df):
        """parse_urban_rural_2010 should return a pandas DataFrame."""
        assert isinstance(urban_rural_2010_df, pd.DataFrame)

    def test_has_required_columns(self, urban_rural_2010_df):
        """Output must have state_fips, county_fips, urban_land_area_sqm."""
        for col in ["state_fips", "county_fips", "urban_land_area_sqm"]:
            assert col in urban_rural_2010_df.columns

    def test_correct_row_count(self, urban_rural_2010_df):
        """Fixture has 5 counties; should produce 5 rows."""
        assert len(urban_rural_2010_df) == 5

    def test_fips_are_strings(self, urban_rural_2010_df):
        """FIPS codes must be strings."""
        assert pd.api.types.is_string_dtype(urban_rural_2010_df["state_fips"])
        assert pd.api.types.is_string_dtype(urban_rural_2010_df["county_fips"])

    def test_urban_land_area_is_numeric(self, urban_rural_2010_df):
        """Urban land area should be numeric."""
        assert pd.api.types.is_numeric_dtype(
            urban_rural_2010_df["urban_land_area_sqm"]
        )

    def test_maricopa_2010_urban_area(self, urban_rural_2010_df):
        """Maricopa County (04013) urban land should be 8500000000 sq m from 2010 fixture."""
        row = urban_rural_2010_df[
            (urban_rural_2010_df["state_fips"] == "04")
            & (urban_rural_2010_df["county_fips"] == "013")
        ]
        assert len(row) == 1
        assert row.iloc[0]["urban_land_area_sqm"] == 8500000000

    def test_harris_county_2010_urban_area(self, urban_rural_2010_df):
        """Harris County (48201) urban land should be 3200000000 sq m from 2010 fixture."""
        row = urban_rural_2010_df[
            (urban_rural_2010_df["state_fips"] == "48")
            & (urban_rural_2010_df["county_fips"] == "201")
        ]
        assert len(row) == 1
        assert row.iloc[0]["urban_land_area_sqm"] == 3200000000


class TestParseGazetteer2010:
    """Tests for parsing the 2010 Gazetteer file.

    The 2010 Gazetteer has the same column structure as 2020
    (GEOID, ALAND, etc.), so parse_gazetteer should work directly.
    """

    @pytest.fixture
    def gazetteer_2010_df(self, fixtures_dir: Path) -> pd.DataFrame:
        """Parse the sample 2010 gazetteer fixture."""
        return parse_gazetteer(fixtures_dir / "sample_gazetteer_2010.csv")

    def test_returns_dataframe(self, gazetteer_2010_df):
        """parse_gazetteer should work on 2010 format."""
        assert isinstance(gazetteer_2010_df, pd.DataFrame)

    def test_correct_row_count(self, gazetteer_2010_df):
        """Fixture has 5 counties."""
        assert len(gazetteer_2010_df) == 5

    def test_has_required_columns(self, gazetteer_2010_df):
        """Output must have state_fips, county_fips, total_land_area_sqm."""
        for col in ["state_fips", "county_fips", "total_land_area_sqm"]:
            assert col in gazetteer_2010_df.columns

    def test_maricopa_land_area_2010(self, gazetteer_2010_df):
        """Maricopa County land area should match 2010 fixture value."""
        row = gazetteer_2010_df[
            (gazetteer_2010_df["state_fips"] == "04")
            & (gazetteer_2010_df["county_fips"] == "013")
        ]
        assert len(row) == 1
        assert row.iloc[0]["total_land_area_sqm"] == 23828259338


class TestBuildTimeVaryingLandArea:
    """Tests for the time-varying land area builder.

    This function creates a panel with year column, mapping each panel year
    to the appropriate UA vintage per config.YEAR_TO_UA_VINTAGE.
    """

    @pytest.fixture
    def time_varying_df(self, fixtures_dir: Path) -> pd.DataFrame:
        """Build the time-varying land area DataFrame from fixtures."""
        return build_time_varying_land_area(
            gaz_2010_path=fixtures_dir / "sample_gazetteer_2010.csv",
            ur_2010_path=fixtures_dir / "sample_urban_rural_2010.csv",
            gaz_2020_path=fixtures_dir / "sample_gazetteer.csv",
            ur_2020_path=fixtures_dir / "sample_urban_rural.csv",
            filter_states=False,
        )

    def test_has_year_column(self, time_varying_df):
        """Output must have a year column."""
        assert "year" in time_varying_df.columns

    def test_year_values(self, time_varying_df):
        """Output should have one row per county per panel year (2012, 2017, 2022)."""
        years = sorted(time_varying_df["year"].unique())
        assert years == [2012, 2017, 2022]

    def test_three_rows_per_county(self, time_varying_df):
        """Each county should appear exactly 3 times (once per panel year)."""
        counts = time_varying_df.groupby(["state_fips", "county_fips"]).size()
        assert (counts == 3).all(), "Every county should appear 3 times"

    def test_total_row_count(self, time_varying_df):
        """5 counties x 3 years = 15 rows."""
        assert len(time_varying_df) == 15

    def test_output_schema(self, time_varying_df):
        """Output must have all required columns."""
        required = {
            "state_fips", "county_fips", "year",
            "total_land_acres", "urban_land_acres",
        }
        assert required.issubset(set(time_varying_df.columns))

    def test_2012_uses_2010_vintage(self, time_varying_df):
        """2012 rows should use 2010 UA data for urban_land_acres."""
        row_2012 = time_varying_df[
            (time_varying_df["year"] == 2012)
            & (time_varying_df["state_fips"] == "04")
            & (time_varying_df["county_fips"] == "013")
        ]
        # 2010 fixture: Maricopa urban = 8500000000 sqm
        expected_acres = 8500000000 * SQM_TO_ACRES
        assert abs(row_2012.iloc[0]["urban_land_acres"] - expected_acres) < 1.0

    def test_2017_uses_2010_vintage(self, time_varying_df):
        """2017 rows should use 2010 UA data (same as 2012)."""
        row_2017 = time_varying_df[
            (time_varying_df["year"] == 2017)
            & (time_varying_df["state_fips"] == "04")
            & (time_varying_df["county_fips"] == "013")
        ]
        expected_acres = 8500000000 * SQM_TO_ACRES
        assert abs(row_2017.iloc[0]["urban_land_acres"] - expected_acres) < 1.0

    def test_2012_and_2017_same_urban_acres(self, time_varying_df):
        """2012 and 2017 should have identical urban_land_acres (both use 2010 UA)."""
        df_2012 = (
            time_varying_df[time_varying_df["year"] == 2012]
            .sort_values(["state_fips", "county_fips"])
            .reset_index(drop=True)
        )
        df_2017 = (
            time_varying_df[time_varying_df["year"] == 2017]
            .sort_values(["state_fips", "county_fips"])
            .reset_index(drop=True)
        )
        pd.testing.assert_series_equal(
            df_2012["urban_land_acres"].reset_index(drop=True),
            df_2017["urban_land_acres"].reset_index(drop=True),
        )

    def test_2022_uses_2020_vintage(self, time_varying_df):
        """2022 rows should use 2020 UA data for urban_land_acres."""
        row_2022 = time_varying_df[
            (time_varying_df["year"] == 2022)
            & (time_varying_df["state_fips"] == "04")
            & (time_varying_df["county_fips"] == "013")
        ]
        # 2020 fixture: Maricopa urban = 9000000000 sqm
        expected_acres = 9000000000 * SQM_TO_ACRES
        assert abs(row_2022.iloc[0]["urban_land_acres"] - expected_acres) < 1.0

    def test_2022_may_differ_from_2012(self, time_varying_df):
        """2022 urban_land_acres may differ from 2012 (different UA vintages)."""
        maricopa_2012 = time_varying_df[
            (time_varying_df["year"] == 2012)
            & (time_varying_df["state_fips"] == "04")
            & (time_varying_df["county_fips"] == "013")
        ].iloc[0]["urban_land_acres"]
        maricopa_2022 = time_varying_df[
            (time_varying_df["year"] == 2022)
            & (time_varying_df["state_fips"] == "04")
            & (time_varying_df["county_fips"] == "013")
        ].iloc[0]["urban_land_acres"]
        # The 2010 fixture has 8.5B sqm, 2020 has 9.0B sqm -- they should differ
        assert maricopa_2012 != maricopa_2022

    def test_year_to_ua_vintage_mapping(self, time_varying_df):
        """Verify the year-to-vintage mapping matches config.YEAR_TO_UA_VINTAGE."""
        assert config.YEAR_TO_UA_VINTAGE[2012] == 2010
        assert config.YEAR_TO_UA_VINTAGE[2017] == 2010
        assert config.YEAR_TO_UA_VINTAGE[2022] == 2020

    def test_fips_are_strings(self, time_varying_df):
        """FIPS codes must be strings."""
        assert pd.api.types.is_string_dtype(time_varying_df["state_fips"])
        assert pd.api.types.is_string_dtype(time_varying_df["county_fips"])

    def test_year_is_int(self, time_varying_df):
        """Year should be an integer."""
        assert pd.api.types.is_integer_dtype(time_varying_df["year"])

    def test_total_land_acres_positive(self, time_varying_df):
        """Total land acres should be positive for all rows."""
        assert (time_varying_df["total_land_acres"] > 0).all()

    def test_urban_lte_total(self, time_varying_df):
        """Urban land acres should be <= total land acres for every row."""
        assert (
            time_varying_df["urban_land_acres"]
            <= time_varying_df["total_land_acres"]
        ).all()


class TestBuildTimeVaryingLandAreaFiltered:
    """Tests for time-varying land area with state filtering."""

    @pytest.fixture
    def filtered_df(self, fixtures_dir: Path) -> pd.DataFrame:
        """Build time-varying land area with filter_states=True."""
        return build_time_varying_land_area(
            gaz_2010_path=fixtures_dir / "sample_gazetteer_2010.csv",
            ur_2010_path=fixtures_dir / "sample_urban_rural_2010.csv",
            gaz_2020_path=fixtures_dir / "sample_gazetteer.csv",
            ur_2020_path=fixtures_dir / "sample_urban_rural.csv",
            filter_states=True,
        )

    def test_ny_filtered_out(self, filtered_df):
        """NY (36) should be filtered out."""
        assert "36" not in filtered_df["state_fips"].values

    def test_filtered_row_count(self, filtered_df):
        """4 counties in 14 states x 3 years = 12 rows."""
        assert len(filtered_df) == 12

    def test_three_rows_per_county(self, filtered_df):
        """Each remaining county should appear 3 times."""
        counts = filtered_df.groupby(["state_fips", "county_fips"]).size()
        assert (counts == 3).all()
