"""
Tests for the dashboard builder module.

Verifies that the generated HTML dashboard:
- Exists as a file
- Contains Plotly JS reference
- Includes all 12 expenditure category names
- Has both "Original" and "Updated" comparison labels
- Is valid self-contained HTML with <html>, <head>, <body> tags
"""

import json
import sys
from pathlib import Path

import pytest

# Ensure project root is importable
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from config import EXPENDITURE_CATEGORIES, FINAL_DIR, OUTPUT_DIR
from scripts.build_dashboard import generate_dashboard_html


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def regression_results() -> dict:
    """Load the real regression_results.json."""
    path = FINAL_DIR / "regression_results.json"
    with open(path) as f:
        return json.load(f)


@pytest.fixture(scope="module")
def dashboard_html(regression_results: dict, tmp_path_factory) -> str:
    """Generate the dashboard HTML once for all tests in this module."""
    html = generate_dashboard_html(regression_results)
    # Also write to a temp file so test_html_output_created can check file I/O
    out = tmp_path_factory.mktemp("dashboard") / "dashboard.html"
    out.write_text(html, encoding="utf-8")
    return html


@pytest.fixture(scope="module")
def dashboard_file(regression_results: dict, tmp_path_factory) -> Path:
    """Write dashboard to a temp file and return its path."""
    html = generate_dashboard_html(regression_results)
    out = tmp_path_factory.mktemp("dashboard_file") / "dashboard.html"
    out.write_text(html, encoding="utf-8")
    return out


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


def test_html_output_created(dashboard_file: Path):
    """Verify output/dashboard.html is generated (as a file)."""
    assert dashboard_file.exists(), "dashboard.html was not created"
    assert dashboard_file.stat().st_size > 1000, (
        "dashboard.html is suspiciously small"
    )


def test_html_contains_plotly(dashboard_html: str):
    """Verify Plotly JS reference is in the HTML."""
    assert "plotly" in dashboard_html.lower(), (
        "Plotly JS reference not found in dashboard HTML"
    )


def test_all_12_models_in_dashboard(dashboard_html: str):
    """Verify all 12 expenditure category names appear in the HTML."""
    # Map snake_case category names to their human-readable equivalents
    # The dashboard should contain each category in some form
    for cat in EXPENDITURE_CATEGORIES:
        # Check either snake_case or a human-readable version
        readable = cat.replace("_", " ")
        assert cat in dashboard_html or readable in dashboard_html.lower(), (
            f"Expenditure category '{cat}' not found in dashboard HTML"
        )


def test_comparison_table_present(dashboard_html: str):
    """Verify both 'Original' and 'Updated' labels appear in the HTML."""
    assert "Original" in dashboard_html, (
        "'Original' label not found in dashboard"
    )
    assert "Updated" in dashboard_html, (
        "'Updated' label not found in dashboard"
    )


def test_html_is_self_contained(dashboard_html: str):
    """Verify it's valid HTML with <html>, <head>, <body> tags."""
    html_lower = dashboard_html.lower()
    assert "<html" in html_lower, "Missing <html> tag"
    assert "<head>" in html_lower or "<head " in html_lower, (
        "Missing <head> tag"
    )
    assert "<body" in html_lower, "Missing <body> tag"
    assert "</html>" in html_lower, "Missing closing </html> tag"
    assert "</body>" in html_lower, "Missing closing </body> tag"
