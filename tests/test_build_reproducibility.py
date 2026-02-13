"""
Tests for the reproducibility page builder module.

Verifies that the generated reproducibility HTML:
- Is created as a file
- Contains all 8 section anchors
- Links to the dashboard and methodology pages
- Is self-contained (no external CSS/JS dependencies except fonts)
- Contains key content elements
"""

import sys
from pathlib import Path

import pytest

# Ensure project root is importable
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from scripts.build_reproducibility import generate_reproducibility_html, build_reproducibility


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def reproducibility_html() -> str:
    """Generate the reproducibility HTML once for all tests in this module."""
    return generate_reproducibility_html()


@pytest.fixture(scope="module")
def reproducibility_file(tmp_path_factory) -> Path:
    """Write reproducibility HTML to a temp file and return its path."""
    out = tmp_path_factory.mktemp("reproducibility") / "reproducibility.html"
    build_reproducibility(output_path=out)
    return out


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


def test_reproducibility_html_created(reproducibility_file: Path):
    """Verify output/reproducibility.html is generated as a file."""
    assert reproducibility_file.exists(), "reproducibility.html was not created"
    assert reproducibility_file.stat().st_size > 5000, (
        "reproducibility.html is suspiciously small"
    )


def test_reproducibility_contains_all_sections(reproducibility_html: str):
    """Verify all 8 section IDs are present in the HTML."""
    required_sections = [
        "overview",
        "setup",
        "pipeline",
        "data-dictionary",
        "specifications",
        "robustness",
        "verification",
        "extending",
    ]
    for section_id in required_sections:
        assert f'id="{section_id}"' in reproducibility_html, (
            f"Section anchor id='{section_id}' not found in reproducibility HTML"
        )


def test_reproducibility_links_to_dashboard(reproducibility_html: str):
    """Verify a link to the dashboard exists."""
    assert "dashboard.html" in reproducibility_html, (
        "Link to dashboard.html not found in reproducibility HTML"
    )


def test_reproducibility_links_to_methodology(reproducibility_html: str):
    """Verify a link to the methodology page exists."""
    assert "methodology.html" in reproducibility_html, (
        "Link to methodology.html not found in reproducibility HTML"
    )


def test_reproducibility_references_agent_guide(reproducibility_html: str):
    """Verify the callout to reproducibility.md for AI agents exists."""
    assert "reproducibility.md" in reproducibility_html, (
        "Reference to reproducibility.md not found in reproducibility HTML"
    )


def test_reproducibility_is_self_contained(reproducibility_html: str):
    """Verify no external CSS/JS dependencies (except fonts).

    The page should be fully self-contained: all styles inline,
    no external script tags, no external stylesheet links.
    """
    html_lower = reproducibility_html.lower()

    # Should have inline <style>
    assert "<style>" in html_lower, "Missing inline <style> tag"

    # Should NOT have external CSS links (except font imports)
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


def test_reproducibility_contains_census_api_key_instructions(reproducibility_html: str):
    """Verify the page instructs users to set their own Census API key."""
    assert "CENSUS_API_KEY" in reproducibility_html, (
        "CENSUS_API_KEY environment variable reference not found"
    )
    assert "api.census.gov" in reproducibility_html, (
        "Census API key signup link not found"
    )


def test_reproducibility_contains_pipeline_commands(reproducibility_html: str):
    """Verify the page includes the key pipeline commands."""
    assert "uv run" in reproducibility_html, (
        "uv run command not found in reproducibility HTML"
    )
    assert "uv sync" in reproducibility_html, (
        "uv sync command not found in reproducibility HTML"
    )


def test_reproducibility_contains_expenditure_categories(reproducibility_html: str):
    """Verify at least some expenditure category names appear."""
    categories_to_check = [
        "total_direct",
        "roadways",
        "police_protection",
        "education",
    ]
    for cat in categories_to_check:
        assert cat in reproducibility_html, (
            f"Expenditure category '{cat}' not found in reproducibility HTML"
        )


def test_reproducibility_no_secrets(reproducibility_html: str):
    """Verify no actual API keys or secrets are present."""
    import re
    # Census API keys are typically 40-char hex strings
    potential_keys = re.findall(r'[0-9a-f]{40}', reproducibility_html.lower())
    assert len(potential_keys) == 0, (
        f"Potential API key found in HTML: {potential_keys}"
    )
