"""
Tests for the dashboard builder module.

Verifies that the generated HTML dashboard:
- Exists as a file
- Contains Plotly JS reference
- Includes all 12 expenditure category names
- Has both "Original" and "Updated" comparison labels
- Is valid self-contained HTML with <html>, <head>, <body> tags
- Contains the spec ladder table with all 6 specs
- Contains the zero counts section
- Contains the standardized effects section
- Uses associational language (no "causes")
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
# Original Tests (fixed for new structure)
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
    for cat in EXPENDITURE_CATEGORIES:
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


# ---------------------------------------------------------------------------
# New Tests: Spec Ladder
# ---------------------------------------------------------------------------


def test_spec_ladder_table_present(dashboard_html: str):
    """Verify the spec ladder comparison table is present in the HTML."""
    assert "spec-ladder-table" in dashboard_html, (
        "Spec ladder table (id='spec-ladder-table') not found in dashboard"
    )
    assert "Specification Ladder" in dashboard_html, (
        "'Specification Ladder' heading not found in dashboard"
    )


def test_all_6_spec_names_in_html(dashboard_html: str):
    """Verify all 6 specification names appear in the HTML data."""
    for spec_id in ["spec_1", "spec_2", "spec_3", "spec_4", "spec_5", "spec_6"]:
        assert spec_id in dashboard_html, (
            f"Spec '{spec_id}' not found in dashboard HTML"
        )


# ---------------------------------------------------------------------------
# New Tests: Zero Counts
# ---------------------------------------------------------------------------


def test_zero_counts_section_present(dashboard_html: str):
    """Verify the zero counts section is present in the HTML."""
    assert "zero-counts-section" in dashboard_html, (
        "Zero counts section (id='zero-counts-section') not found in dashboard"
    )
    assert "Zero-Value" in dashboard_html or "zero" in dashboard_html.lower(), (
        "Zero counts content not found in dashboard"
    )


# ---------------------------------------------------------------------------
# New Tests: Standardized Effects
# ---------------------------------------------------------------------------


def test_standardized_effects_section_present(dashboard_html: str):
    """Verify the standardized effects section is present in the HTML."""
    assert "standardized-effects-section" in dashboard_html, (
        "Standardized effects section (id='standardized-effects-section') "
        "not found in dashboard"
    )
    assert "associated with" in dashboard_html.lower(), (
        "'associated with' text not found in standardized effects section"
    )


# ---------------------------------------------------------------------------
# New Tests: Language Discipline
# ---------------------------------------------------------------------------


def test_associational_language_used(dashboard_html: str):
    """Verify associational language is used, not causal language."""
    # Should contain associational language
    html_lower = dashboard_html.lower()
    assert "associated with" in html_lower, (
        "Dashboard should use 'associated with' language"
    )

    # Should NOT contain causal language
    # Check for common causal phrases that should be avoided
    causal_phrases = [
        "density causes",
        "density reduces",
        "sprawl causes",
        "sprawl reduces",
    ]
    for phrase in causal_phrases:
        assert phrase not in html_lower, (
            f"Dashboard contains causal language: '{phrase}'. "
            "Use associational language instead."
        )


# ---------------------------------------------------------------------------
# New Test: Methodology Link
# ---------------------------------------------------------------------------


def test_methodology_link_in_dashboard(dashboard_html: str):
    """Verify the dashboard HTML contains a link to methodology.html."""
    assert "methodology.html" in dashboard_html, (
        "Dashboard does not contain a link to methodology.html"
    )


def test_robustness_section_present(dashboard_html: str):
    """Verify the robustness checks section is present in the HTML."""
    assert "robustness-section" in dashboard_html, (
        "Robustness section (id='robustness-section') not found in dashboard"
    )
