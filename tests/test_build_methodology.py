"""
Tests for the methodology page builder module.

Verifies that the generated methodology HTML:
- Is created as a file
- Contains all 8 section anchors
- Documents all 6 specifications
- Contains the regression equation
- Links back to the dashboard
- Is self-contained (no external CSS/JS dependencies except fonts)
"""

import sys
from pathlib import Path

import pytest

# Ensure project root is importable
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from scripts.build_methodology import generate_methodology_html, build_methodology


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def methodology_html() -> str:
    """Generate the methodology HTML once for all tests in this module."""
    return generate_methodology_html()


@pytest.fixture(scope="module")
def methodology_file(tmp_path_factory) -> Path:
    """Write methodology HTML to a temp file and return its path."""
    out = tmp_path_factory.mktemp("methodology") / "methodology.html"
    build_methodology(output_path=out)
    return out


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


def test_methodology_html_created(methodology_file: Path):
    """Verify output/methodology.html is generated as a file."""
    assert methodology_file.exists(), "methodology.html was not created"
    assert methodology_file.stat().st_size > 5000, (
        "methodology.html is suspiciously small"
    )


def test_methodology_contains_all_sections(methodology_html: str):
    """Verify all 9 section IDs are present in the HTML."""
    required_sections = [
        "original-study",
        "replication",
        "model",
        "spec-ladder",
        "cpi-deflation",
        "land-area",
        "data-sources",
        "limitations",
        "robustness-checks",
    ]
    for section_id in required_sections:
        assert f'id="{section_id}"' in methodology_html, (
            f"Section anchor id='{section_id}' not found in methodology HTML"
        )


def test_methodology_contains_all_specs(methodology_html: str):
    """Verify spec_1 through spec_6 descriptions appear in the HTML."""
    for spec_num in range(1, 7):
        spec_id = f"spec_{spec_num}"
        assert spec_id in methodology_html, (
            f"Specification '{spec_id}' not found in methodology HTML"
        )


def test_methodology_contains_equation(methodology_html: str):
    """Verify the model equation is present in the HTML."""
    # The equation block should contain key elements
    assert "equation-block" in methodology_html, (
        "Equation block not found in methodology HTML"
    )
    # Check for the equation terms
    assert "ln(e" in methodology_html, (
        "Dependent variable ln(e) not found in equation"
    )
    assert "epsilon" in methodology_html.lower() or "ε" in methodology_html, (
        "Error term (epsilon) not found in equation"
    )


def test_methodology_links_to_dashboard(methodology_html: str):
    """Verify a link back to the dashboard exists."""
    assert "dashboard.html" in methodology_html, (
        "Link to dashboard.html not found in methodology HTML"
    )
    assert "Back to Dashboard" in methodology_html, (
        "'Back to Dashboard' text not found in methodology HTML"
    )


def test_methodology_is_self_contained(methodology_html: str):
    """Verify no external CSS/JS dependencies (except fonts).

    The page should be fully self-contained: all styles inline,
    no external script tags, no external stylesheet links.
    """
    html_lower = methodology_html.lower()

    # Should have inline <style>
    assert "<style>" in html_lower, "Missing inline <style> tag"

    # Should NOT have external CSS links (except font imports)
    # Check for <link rel="stylesheet"> that is NOT a font
    import re
    external_css = re.findall(r'<link[^>]+rel=["\']stylesheet["\'][^>]*>', html_lower)
    for link in external_css:
        assert "font" in link, (
            f"External CSS dependency found (not a font): {link}"
        )

    # Should NOT have external <script src="..."> tags
    external_scripts = re.findall(r'<script[^>]+src=["\'][^"\']+["\'][^>]*>', html_lower)
    assert len(external_scripts) == 0, (
        f"External script dependencies found: {external_scripts}"
    )

    # Should be valid HTML
    assert "<html" in html_lower, "Missing <html> tag"
    assert "<head>" in html_lower or "<head " in html_lower, "Missing <head> tag"
    assert "<body" in html_lower, "Missing <body> tag"
    assert "</html>" in html_lower, "Missing closing </html>"
    assert "</body>" in html_lower, "Missing closing </body>"
