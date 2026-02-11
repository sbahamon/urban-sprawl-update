"""
Shared pytest fixtures for the Urban Sprawl Replication project.

Provides common paths, sample data, and helper objects used across
multiple test modules.  All fixtures avoid network access -- they
reference local fixture files under data/fixtures/.
"""

from pathlib import Path

import pytest

# ---------------------------------------------------------------------------
# Path fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def project_root() -> Path:
    """Return the project root directory."""
    return Path(__file__).resolve().parent.parent


@pytest.fixture
def fixtures_dir(project_root: Path) -> Path:
    """Return the path to the test fixtures directory."""
    return project_root / "data" / "fixtures"


@pytest.fixture
def raw_dir(project_root: Path) -> Path:
    """Return the path to the raw data directory."""
    return project_root / "data" / "raw"


@pytest.fixture
def processed_dir(project_root: Path) -> Path:
    """Return the path to the processed data directory."""
    return project_root / "data" / "processed"


@pytest.fixture
def final_dir(project_root: Path) -> Path:
    """Return the path to the final data directory."""
    return project_root / "data" / "final"


@pytest.fixture
def output_dir(project_root: Path) -> Path:
    """Return the path to the output directory."""
    return project_root / "output"


# ---------------------------------------------------------------------------
# Common test-data fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def state_fips_list() -> dict[str, str]:
    """The 14 state FIPS codes used in the analysis."""
    return {
        "AZ": "04", "CA": "06", "CO": "08", "FL": "12",
        "GA": "13", "ID": "16", "NV": "32", "NM": "35",
        "NC": "37", "OR": "41", "TN": "47", "TX": "48",
        "UT": "49", "WA": "53",
    }


@pytest.fixture
def expenditure_categories() -> list[str]:
    """The 12 expenditure categories (dependent variables)."""
    return [
        "total_direct",
        "capital_facilities",
        "roadways",
        "other_transportation",
        "sewerage",
        "trash_collection",
        "housing_community_dev",
        "police_protection",
        "fire_protection",
        "parks_recreation",
        "education",
        "libraries",
    ]


@pytest.fixture
def sample_county_row() -> dict:
    """A single sample county data row for quick unit tests."""
    return {
        "state_fips": "48",
        "county_fips": "201",
        "year": 2022,
        "population": 500_000,
        "employment": 250_000,
        "urbanized_acres": 100_000,
        "agg_property_value": 50_000_000_000,
        "total_direct": 1_200_000_000,
        "local_tax_revenue": 400_000_000,
        "intergov_revenue": 300_000_000,
        "municipal_count": 12,
        "special_district_count": 25,
    }
