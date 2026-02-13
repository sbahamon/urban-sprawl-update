"""
Dashboard builder for the Urban Sprawl Replication project.

Generates a single self-contained HTML file with:
- Summary statistics grid
- Spec ladder comparison table (core deliverable)
- Density coefficient bar chart (Plotly)
- Standardized effects section
- Zero counts table
- Original vs Updated comparison table
- Key findings narrative (associational language only)

Usage (as module):
    from scripts.build_dashboard import generate_dashboard_html, build_dashboard
    html = generate_dashboard_html(regression_results_dict)
    build_dashboard()  # loads data from disk, writes output/dashboard.html
"""

import json
import math
from pathlib import Path

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

EXPENDITURE_CATEGORIES = [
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

CATEGORY_LABELS = {
    "total_direct": "Total Direct",
    "capital_facilities": "Capital Facilities",
    "roadways": "Roadways",
    "other_transportation": "Other Transportation",
    "sewerage": "Sewerage",
    "trash_collection": "Trash Collection",
    "housing_community_dev": "Housing & Community Dev.",
    "police_protection": "Police Protection",
    "fire_protection": "Fire Protection",
    "parks_recreation": "Parks & Recreation",
    "education": "Education",
    "libraries": "Libraries",
}

KEY_VARIABLES = [
    "density",
    "urban_land_acres",
    "property_value_per_acre",
    "per_capita_municipal_govts",
    "per_capita_special_districts",
    "central_city",
    "per_capita_local_tax_revenue",
    "per_capita_intergov_revenue",
]

VARIABLE_LABELS = {
    "density": "Density (pop+emp/acre)",
    "urban_land_acres": "Urbanized Land (acres)",
    "property_value_per_acre": "Owner-Occupied Housing Value / Urban Acre",
    "per_capita_municipal_govts": "Municipal Govts (per 1K pop)",
    "per_capita_special_districts": "Special Districts (per 1K pop)",
    "central_city": "Central City (dummy)",
    "per_capita_local_tax_revenue": "Local Tax Revenue (per cap)",
    "per_capita_intergov_revenue": "Intergov Revenue (per cap)",
}

# Original paper coefficients for all 8 key variables from Table 4
# Source: Carruthers & Ulfarsson (2003)
# Format: {category: {variable: (coefficient, t_stat)}}
ORIGINAL_COEFFICIENTS = {
    "total_direct": {
        "density": (-0.03, -2.52),
        "urban_land_acres": (0.005, 4.10),
        "property_value_per_acre": (0.000, 0.28),
        "per_capita_municipal_govts": (-0.33, -1.85),
        "per_capita_special_districts": (0.12, 1.63),
        "central_city": (0.07, 2.19),
        "per_capita_local_tax_revenue": (0.0003, 5.41),
        "per_capita_intergov_revenue": (0.0004, 6.23),
    },
    "capital_facilities": {
        "density": (-0.03, -1.86),
        "urban_land_acres": (0.01, 4.18),
        "property_value_per_acre": (0.0001, 0.34),
        "per_capita_municipal_govts": (-0.26, -0.97),
        "per_capita_special_districts": (0.20, 1.32),
        "central_city": (0.08, 1.60),
        "per_capita_local_tax_revenue": (0.0004, 4.47),
        "per_capita_intergov_revenue": (0.0004, 3.92),
    },
    "roadways": {
        "density": (-0.06, -7.09),
        "urban_land_acres": (0.003, 2.35),
        "property_value_per_acre": (-0.0002, -1.27),
        "per_capita_municipal_govts": (0.32, 1.72),
        "per_capita_special_districts": (0.31, 4.26),
        "central_city": (-0.08, -2.80),
        "per_capita_local_tax_revenue": (0.0001, 1.54),
        "per_capita_intergov_revenue": (0.0004, 4.38),
    },
    "other_transportation": {
        "density": (0.10, 3.41),
        "urban_land_acres": (0.01, 1.82),
        "property_value_per_acre": (-0.001, -1.07),
        "per_capita_municipal_govts": (-1.64, -1.88),
        "per_capita_special_districts": (-0.82, -2.37),
        "central_city": (0.33, 2.23),
        "per_capita_local_tax_revenue": (0.001, 3.43),
        "per_capita_intergov_revenue": (0.001, 2.82),
    },
    "sewerage": {
        "density": (0.03, 1.12),
        "urban_land_acres": (0.003, 1.32),
        "property_value_per_acre": (0.0003, 0.60),
        "per_capita_municipal_govts": (-1.42, -3.25),
        "per_capita_special_districts": (0.27, 1.79),
        "central_city": (0.32, 4.75),
        "per_capita_local_tax_revenue": (0.0005, 3.57),
        "per_capita_intergov_revenue": (0.0003, 1.79),
    },
    "trash_collection": {
        "density": (-0.02, -0.71),
        "urban_land_acres": (-0.003, -1.06),
        "property_value_per_acre": (-0.0001, -0.27),
        "per_capita_municipal_govts": (-0.22, -0.48),
        "per_capita_special_districts": (-0.22, -1.22),
        "central_city": (0.17, 2.73),
        "per_capita_local_tax_revenue": (0.0005, 3.59),
        "per_capita_intergov_revenue": (0.0005, 3.07),
    },
    "housing_community_dev": {
        "density": (0.01, 0.31),
        "urban_land_acres": (0.01, 2.19),
        "property_value_per_acre": (-0.001, -1.63),
        "per_capita_municipal_govts": (0.53, 0.85),
        "per_capita_special_districts": (-0.93, -3.45),
        "central_city": (0.19, 2.01),
        "per_capita_local_tax_revenue": (0.001, 4.27),
        "per_capita_intergov_revenue": (0.001, 4.15),
    },
    "police_protection": {
        "density": (-0.02, -1.87),
        "urban_land_acres": (0.004, 3.56),
        "property_value_per_acre": (0.0001, 0.68),
        "per_capita_municipal_govts": (-0.81, -3.79),
        "per_capita_special_districts": (-0.20, -2.67),
        "central_city": (0.09, 3.39),
        "per_capita_local_tax_revenue": (0.0004, 6.70),
        "per_capita_intergov_revenue": (0.0002, 2.97),
    },
    "fire_protection": {
        "density": (-0.02, -0.78),
        "urban_land_acres": (0.004, 2.50),
        "property_value_per_acre": (0.0001, 0.36),
        "per_capita_municipal_govts": (-2.55, -5.42),
        "per_capita_special_districts": (-0.32, -1.75),
        "central_city": (0.23, 3.97),
        "per_capita_local_tax_revenue": (0.0004, 4.83),
        "per_capita_intergov_revenue": (0.0001, 0.52),
    },
    "parks_recreation": {
        "density": (-0.005, -0.28),
        "urban_land_acres": (0.005, 3.14),
        "property_value_per_acre": (0.0001, 0.42),
        "per_capita_municipal_govts": (-2.66, -5.59),
        "per_capita_special_districts": (-0.37, -2.11),
        "central_city": (0.20, 3.54),
        "per_capita_local_tax_revenue": (0.001, 7.16),
        "per_capita_intergov_revenue": (0.0001, 0.49),
    },
    "education": {
        "density": (-0.04, -4.48),
        "urban_land_acres": (0.003, 3.36),
        "property_value_per_acre": (0.0001, 0.71),
        "per_capita_municipal_govts": (0.23, 1.35),
        "per_capita_special_districts": (0.03, 0.51),
        "central_city": (-0.07, -3.39),
        "per_capita_local_tax_revenue": (0.00006, 1.47),
        "per_capita_intergov_revenue": (0.0001, 3.26),
    },
    "libraries": {
        "density": (-0.01, -0.49),
        "urban_land_acres": (0.005, 3.64),
        "property_value_per_acre": (0.0001, 0.70),
        "per_capita_municipal_govts": (-1.68, -4.41),
        "per_capita_special_districts": (-0.16, -1.08),
        "central_city": (0.26, 5.11),
        "per_capita_local_tax_revenue": (0.001, 7.22),
        "per_capita_intergov_revenue": (0.00006, 0.42),
    },
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _significance_stars(p_value: float) -> str:
    """Return significance stars based on p-value."""
    if p_value < 0.01:
        return "***"
    elif p_value < 0.05:
        return "**"
    elif p_value < 0.10:
        return "*"
    return ""


def _original_significance(t_stat: float) -> str:
    """Approximate significance from t-stat (no df needed for rough stars)."""
    at = abs(t_stat)
    if at >= 2.576:
        return "***"
    elif at >= 1.960:
        return "**"
    elif at >= 1.645:
        return "*"
    return ""


def _color_class(orig_coef: float, updated_coef: float, updated_p: float) -> str:
    """
    Return a CSS class for color-coding:
    - 'match-sig' (green): same sign and updated is significant (p < 0.10)
    - 'match-insig' (yellow): same sign but updated not significant
    - 'flipped' (red): sign flipped
    """
    same_sign = (orig_coef >= 0 and updated_coef >= 0) or (
        orig_coef < 0 and updated_coef < 0
    )
    if not same_sign:
        return "flipped"
    if updated_p < 0.10:
        return "match-sig"
    return "match-insig"


def _fmt_coef(value: float) -> str:
    """Format a coefficient for display."""
    if abs(value) < 0.0001 and value != 0:
        return f"{value:.2e}"
    return f"{value:.4f}"


# ---------------------------------------------------------------------------
# Data building functions
# ---------------------------------------------------------------------------


def _build_density_chart_data(results: dict, original_coefficients: dict) -> dict:
    """Build data for the density coefficient comparison bar chart (Spec 1)."""
    categories = []
    orig_coefs = []
    updated_coefs = []
    updated_errors = []  # 95% CI half-width = SE * 1.96

    density_orig = original_coefficients["density_coefficients"]

    for cat in EXPENDITURE_CATEGORIES:
        label = CATEGORY_LABELS[cat]
        categories.append(label)

        # Original
        orig_c = density_orig[cat]["coefficient"]
        orig_coefs.append(orig_c)

        # Updated — use spec_1 (baseline matching original paper)
        reg = results[cat]["spec_1"]
        upd_c = reg["coefficients"].get("density", 0)
        upd_se = reg["std_errors"].get("density", 0)
        updated_coefs.append(upd_c)
        updated_errors.append(upd_se * 1.96)

    return {
        "categories": categories,
        "original": orig_coefs,
        "updated": updated_coefs,
        "errors": updated_errors,
    }


def _build_comparison_table_data(results: dict) -> dict:
    """Build coefficient comparison table data (Spec 1 vs Original) for each category."""
    tables = {}
    for cat in EXPENDITURE_CATEGORIES:
        reg = results[cat]["spec_1"]
        rows = []
        for var in KEY_VARIABLES:
            upd_coef = reg["coefficients"].get(var, 0)
            upd_se = reg["std_errors"].get(var, 0)
            upd_t = reg["t_stats"].get(var, 0)
            upd_p = reg["p_values"].get(var, 1)

            orig_data = ORIGINAL_COEFFICIENTS.get(cat, {}).get(var, (0, 0))
            orig_coef = orig_data[0]
            orig_t = orig_data[1]

            rows.append({
                "variable": VARIABLE_LABELS.get(var, var),
                "var_key": var,
                "orig_coef": orig_coef,
                "orig_t": orig_t,
                "orig_stars": _original_significance(orig_t),
                "upd_coef": upd_coef,
                "upd_t": upd_t,
                "upd_p": upd_p,
                "upd_stars": _significance_stars(upd_p),
                "color_class": _color_class(orig_coef, upd_coef, upd_p),
            })

        tables[cat] = {
            "label": CATEGORY_LABELS[cat],
            "r_squared": reg["r_squared"],
            "n_obs": reg["n_obs"],
            "rows": rows,
        }
    return tables


def _build_spec_ladder_data(specs: dict, results: dict) -> dict:
    """Build spec ladder comparison data for each category."""
    spec_ids = ["spec_1", "spec_2", "spec_3", "spec_4", "spec_5", "spec_6"]
    ladder = {}
    for cat in EXPENDITURE_CATEGORIES:
        cat_specs = []
        for sid in spec_ids:
            spec_meta = specs[sid]
            reg = results[cat].get(sid, {})
            density_coef = reg.get("coefficients", {}).get("density", None)
            density_se = reg.get("std_errors", {}).get("density", None)
            density_p = reg.get("p_values", {}).get("density", None)
            cat_specs.append({
                "spec_id": sid,
                "spec_label": sid.replace("_", " ").title(),
                "description": spec_meta.get("description", ""),
                "fe_type": spec_meta.get("fe_type", ""),
                "se_type": spec_meta.get("se_type", ""),
                "dv_transform": spec_meta.get("dv_transform", ""),
                "revenue_included": spec_meta.get("revenue_included", True),
                "extra_controls": spec_meta.get("extra_controls", False),
                "density_coef": density_coef,
                "density_se": density_se,
                "density_p": density_p,
                "n_obs": reg.get("n_obs", 0),
                "r_squared": reg.get("r_squared", 0),
            })
        ladder[cat] = {
            "label": CATEGORY_LABELS[cat],
            "specs": cat_specs,
        }
    return ladder


def _build_standardized_effects_data(results: dict) -> dict:
    """Build standardized effects data for each category across specs."""
    spec_ids = ["spec_1", "spec_2", "spec_3", "spec_4", "spec_5", "spec_6"]
    effects = {}
    for cat in EXPENDITURE_CATEGORIES:
        cat_effects = {}
        for sid in spec_ids:
            reg = results[cat].get(sid, {})
            std_eff = reg.get("standardized_effects", {})
            if std_eff:
                cat_effects[sid] = std_eff
        effects[cat] = {
            "label": CATEGORY_LABELS[cat],
            "effects": cat_effects,
        }
    return effects


def _build_zero_counts_data(zero_counts: dict) -> list:
    """Build zero counts table data."""
    rows = []
    for cat in EXPENDITURE_CATEGORIES:
        zc = zero_counts.get(cat, {})
        rows.append({
            "category": CATEGORY_LABELS[cat],
            "cat_key": cat,
            "n_zero": zc.get("n_zero", 0),
            "pct_zero": zc.get("pct_zero", 0.0),
            "n_total": zc.get("n_total", 0),
        })
    return rows


# ---------------------------------------------------------------------------
# HTML generation
# ---------------------------------------------------------------------------


def generate_dashboard_html(results: dict) -> str:
    """
    Generate a complete self-contained HTML dashboard string.

    Parameters
    ----------
    results : dict
        The full regression_results.json structure with keys
        'specs', 'results', 'original_coefficients', 'zero_counts',
        and 'metadata'.

    Returns
    -------
    str
        Complete HTML document as a string.
    """
    specs = results["specs"]
    reg_results = results["results"]
    original_coefficients = results["original_coefficients"]
    zero_counts = results["zero_counts"]
    metadata = results["metadata"]
    robustness_data = results.get("robustness", {})

    # Build data for each section
    density_chart_data = _build_density_chart_data(reg_results, original_coefficients)
    comparison_table_data = _build_comparison_table_data(reg_results)
    spec_ladder_data = _build_spec_ladder_data(specs, reg_results)
    standardized_effects_data = _build_standardized_effects_data(reg_results)
    zero_counts_data = _build_zero_counts_data(zero_counts)

    html = _assemble_html(
        density_chart_data=density_chart_data,
        comparison_table_data=comparison_table_data,
        spec_ladder_data=spec_ladder_data,
        standardized_effects_data=standardized_effects_data,
        zero_counts_data=zero_counts_data,
        specs=specs,
        metadata=metadata,
        robustness_data=robustness_data,
    )
    return html


def _assemble_html(
    density_chart_data: dict,
    comparison_table_data: dict,
    spec_ladder_data: dict,
    standardized_effects_data: dict,
    zero_counts_data: list,
    specs: dict,
    metadata: dict,
    robustness_data: dict | None = None,
) -> str:
    """Assemble the complete HTML document."""

    # Build the category options for dropdowns
    cat_options_html = ""
    for i, cat in enumerate(EXPENDITURE_CATEGORIES):
        selected = ' selected' if i == 0 else ''
        cat_options_html += f'                    <option value="{cat}"{selected}>{CATEGORY_LABELS[cat]}</option>\n'

    # Serialize data for JavaScript
    comparison_table_json = json.dumps(comparison_table_data, indent=2)
    chart_json = json.dumps(density_chart_data, indent=2)
    spec_ladder_json = json.dumps(spec_ladder_data, indent=2)
    std_effects_json = json.dumps(standardized_effects_data, indent=2)
    zero_counts_json = json.dumps(zero_counts_data, indent=2)
    specs_json = json.dumps(specs, indent=2)
    robustness_json = json.dumps(robustness_data if robustness_data else {}, indent=2)

    # Summary stats
    n_counties = metadata.get("n_counties", "N/A")
    n_states = metadata.get("n_states", "N/A")
    years = metadata.get("years", [2012, 2017, 2022])
    total_obs = metadata.get("total_observations", "N/A")
    n_regressions = metadata.get("n_regressions", 72)

    # Format total_obs with comma if it's a number
    if isinstance(total_obs, int):
        total_obs_fmt = f"{total_obs:,}"
    else:
        total_obs_fmt = str(total_obs)

    years_str = ", ".join(str(y) for y in years)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="icon" type="image/svg+xml" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='32' rx='6' fill='%231C2431'/><rect x='4' y='14' width='6' height='14' rx='1' fill='%23B5432A'/><rect x='12' y='7' width='6' height='21' rx='1' fill='%23B5432A'/><rect x='20' y='11' width='8' height='17' rx='1' fill='%23B5432A'/></svg>">
    <title>Urban Sprawl &amp; Public Service Costs: Spec Ladder Results</title>
    <script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;700&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;0,6..72,700;1,6..72,400&family=Outfit:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {{
            --bg: #F6F4EF;
            --bg-warm: #EDEAE2;
            --card: #FFFFFF;
            --ink: #1C2431;
            --ink-light: #3D4A5C;
            --ink-muted: #7A8494;
            --ink-faint: #A8B1BD;
            --accent: #B5432A;
            --accent-soft: #F0E0DB;
            --accent-dark: #8E3520;
            --success: #2B7A4B;
            --success-bg: rgba(43, 122, 75, 0.07);
            --warning: #A67B1A;
            --warning-bg: rgba(166, 123, 26, 0.07);
            --danger: #B5432A;
            --danger-bg: rgba(181, 67, 42, 0.06);
            --border: #DDD6C9;
            --border-light: #E8E3D9;
            --shadow-card: 0 1px 4px rgba(28, 36, 49, 0.04), 0 4px 16px rgba(28, 36, 49, 0.04);
            --shadow-elevated: 0 2px 8px rgba(28, 36, 49, 0.06), 0 8px 32px rgba(28, 36, 49, 0.06);
        }}

        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        body {{
            font-family: 'Outfit', sans-serif;
            background: var(--bg);
            color: var(--ink);
            line-height: 1.6;
            font-weight: 400;
        }}

        /* ===== Fade-in animation ===== */
        @keyframes fadeInUp {{
            from {{
                opacity: 0;
                transform: translateY(12px);
            }}
            to {{
                opacity: 1;
                transform: translateY(0);
            }}
        }}

        .card {{
            animation: fadeInUp 0.5s ease both;
        }}

        .card:nth-child(1) {{ animation-delay: 0.05s; }}
        .card:nth-child(2) {{ animation-delay: 0.10s; }}
        .card:nth-child(3) {{ animation-delay: 0.15s; }}
        .card:nth-child(4) {{ animation-delay: 0.20s; }}
        .card:nth-child(5) {{ animation-delay: 0.25s; }}
        .card:nth-child(6) {{ animation-delay: 0.30s; }}
        .card:nth-child(7) {{ animation-delay: 0.35s; }}
        .card:nth-child(8) {{ animation-delay: 0.40s; }}

        /* ===== HEADER ===== */
        .header {{
            background-color: var(--ink);
            background-image:
                linear-gradient(rgba(255,255,255,0.025) 1px, transparent 1px),
                linear-gradient(90deg, rgba(255,255,255,0.025) 1px, transparent 1px);
            background-size: 20px 20px;
            color: #fff;
            padding: 3rem 2rem 2.5rem;
            text-align: center;
        }}

        .header h1 {{
            font-family: 'Newsreader', Georgia, serif;
            font-size: 2.6rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            margin-bottom: 0.6rem;
            font-optical-sizing: auto;
        }}

        .header .subtitle {{
            font-family: 'Outfit', sans-serif;
            font-weight: 300;
            font-size: 1rem;
            opacity: 0.7;
            max-width: 700px;
            margin: 0 auto;
            line-height: 1.6;
        }}

        .header .methodology-link {{
            display: inline-block;
            margin-top: 1rem;
            padding: 0.45rem 1.2rem;
            border: 1px solid rgba(255,255,255,0.3);
            border-radius: 999px;
            color: rgba(255,255,255,0.92);
            text-decoration: none;
            font-family: 'Outfit', sans-serif;
            font-weight: 500;
            font-size: 0.9rem;
            transition: all 0.2s ease;
        }}

        .header .methodology-link:hover {{
            background: rgba(255,255,255,0.1);
            border-color: rgba(255,255,255,0.5);
        }}

        /* ===== CONTAINER ===== */
        .container {{
            max-width: 1300px;
            margin: 0 auto;
            padding: 2rem 1.5rem;
        }}

        /* ===== CARD ===== */
        .card {{
            background: var(--card);
            border: 1px solid var(--border-light);
            border-radius: 10px;
            box-shadow: var(--shadow-card);
            margin-bottom: 2rem;
            overflow: hidden;
        }}

        .card-body {{
            padding: 1.75rem;
        }}

        /* ===== SECTION TITLE ===== */
        .section-title {{
            font-family: 'Newsreader', Georgia, serif;
            font-size: 1.3rem;
            font-weight: 600;
            color: var(--ink);
            margin-bottom: 0.5rem;
            padding-bottom: 0.5rem;
            position: relative;
            display: inline-block;
            font-optical-sizing: auto;
        }}

        .section-title::after {{
            content: '';
            position: absolute;
            bottom: 0;
            left: 0;
            width: 60px;
            height: 2px;
            background: var(--accent);
        }}

        /* ===== SECTION DESCRIPTION ===== */
        .section-desc {{
            font-size: 0.9rem;
            color: var(--ink-muted);
            margin-top: 0.75rem;
            margin-bottom: 1.25rem;
            line-height: 1.6;
        }}

        /* ===== STATS GRID ===== */
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
            gap: 0;
        }}

        .stat-box {{
            text-align: center;
            padding: 1.3rem 1rem;
            border-right: 1px solid var(--border-light);
            border-bottom: 1px solid var(--border-light);
            background: var(--bg);
        }}

        .stat-box:last-child {{
            border-right: none;
        }}

        .stat-box .value {{
            font-family: 'Newsreader', Georgia, serif;
            font-size: 1.7rem;
            font-weight: 700;
            color: var(--ink);
            font-optical-sizing: auto;
        }}

        .stat-box .label {{
            font-family: 'Outfit', sans-serif;
            font-size: 0.72rem;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: var(--ink-muted);
            margin-top: 0.3rem;
            font-weight: 500;
        }}

        /* ===== DROPDOWN SELECTORS ===== */
        .selector-row {{
            display: flex;
            align-items: center;
            gap: 1.5rem;
            margin-bottom: 1.25rem;
            flex-wrap: wrap;
        }}

        .selector-row label {{
            font-family: 'Outfit', sans-serif;
            font-weight: 600;
            font-size: 0.9rem;
            color: var(--ink-light);
        }}

        .selector-row select {{
            padding: 0.55rem 1rem;
            border: 1px solid var(--border);
            border-radius: 6px;
            font-family: 'Outfit', sans-serif;
            font-size: 0.9rem;
            background: #fff;
            color: var(--ink);
            cursor: pointer;
            min-width: 260px;
            transition: border-color 0.2s ease;
        }}

        .selector-row select:focus {{
            border-color: var(--accent);
            outline: none;
            box-shadow: 0 0 0 3px var(--accent-soft);
        }}

        /* ===== TABLES ===== */
        .data-table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 0.88rem;
        }}

        .data-table thead th {{
            background: var(--bg);
            color: var(--ink-muted);
            padding: 0.65rem 0.8rem;
            text-align: left;
            font-family: 'Outfit', sans-serif;
            font-weight: 600;
            font-size: 0.72rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            white-space: nowrap;
            border-bottom: 2px solid var(--border);
        }}

        .data-table thead th.num {{
            text-align: right;
        }}

        .data-table tbody td {{
            padding: 0.6rem 0.8rem;
            border-bottom: 1px solid var(--border-light);
            font-family: 'Outfit', sans-serif;
        }}

        .data-table tbody tr {{
            transition: background 0.15s ease;
        }}

        .data-table tbody tr:hover {{
            background: rgba(181, 67, 42, 0.03);
        }}

        .data-table .var-name {{
            font-weight: 600;
            min-width: 180px;
            color: var(--ink);
        }}

        .data-table .num {{
            text-align: right;
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.82rem;
        }}

        .data-table .bold-sig {{
            font-weight: 700;
        }}

        /* ===== COLOR CODING (comparison table) ===== */
        .match-sig {{
            background-color: var(--success-bg) !important;
            border-left: 3px solid var(--success);
        }}

        .match-insig {{
            background-color: var(--warning-bg) !important;
            border-left: 3px solid var(--warning);
        }}

        .flipped {{
            background-color: var(--danger-bg) !important;
            border-left: 3px solid var(--danger);
        }}

        /* Spec ladder sign highlighting */
        .sign-pos {{ color: var(--success); }}
        .sign-neg {{ color: var(--danger); }}

        /* ===== LEGEND ===== */
        .legend {{
            display: flex;
            gap: 1.5rem;
            margin-bottom: 1.25rem;
            font-size: 0.82rem;
            flex-wrap: wrap;
            color: var(--ink-light);
        }}

        .legend-item {{
            display: flex;
            align-items: center;
            gap: 0.45rem;
        }}

        .legend-swatch {{
            width: 10px;
            height: 10px;
            border-radius: 2px;
        }}

        .legend-swatch.green {{ background: var(--success); }}
        .legend-swatch.yellow {{ background: var(--warning); }}
        .legend-swatch.red {{ background: var(--danger); }}

        /* ===== MODEL INFO ===== */
        .model-info {{
            display: flex;
            gap: 2rem;
            margin-top: 0.75rem;
            font-size: 0.82rem;
            color: var(--ink-muted);
            font-family: 'Outfit', sans-serif;
        }}

        .model-info span {{
            font-family: 'JetBrains Mono', monospace;
            font-weight: 600;
            color: var(--ink);
        }}

        /* ===== FINDINGS ===== */
        .findings-list {{
            list-style: none;
            padding: 0;
            counter-reset: findings;
        }}

        .findings-list li {{
            padding: 1rem 1.25rem 1rem 3rem;
            margin-bottom: 0.6rem;
            border-radius: 8px;
            background: #F9F7F3;
            line-height: 1.6;
            position: relative;
            font-size: 0.9rem;
            color: var(--ink-light);
        }}

        .findings-list li::before {{
            content: attr(data-num);
            position: absolute;
            left: 0.85rem;
            top: 1rem;
            width: 1.5rem;
            height: 1.5rem;
            background: var(--accent);
            color: #fff;
            border-radius: 50%;
            font-size: 0.72rem;
            font-weight: 700;
            font-family: 'JetBrains Mono', monospace;
            display: flex;
            align-items: center;
            justify-content: center;
        }}

        .findings-list li strong {{
            color: var(--ink);
        }}

        /* ===== ZERO COUNTS TABLE ===== */
        .zero-table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 0.88rem;
        }}

        .zero-table thead th {{
            background: var(--bg);
            color: var(--ink-muted);
            padding: 0.65rem 0.8rem;
            text-align: left;
            font-family: 'Outfit', sans-serif;
            font-weight: 600;
            font-size: 0.72rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            border-bottom: 2px solid var(--border);
        }}

        .zero-table thead th.num {{
            text-align: right;
        }}

        .zero-table tbody td {{
            padding: 0.55rem 0.8rem;
            border-bottom: 1px solid var(--border-light);
            font-family: 'Outfit', sans-serif;
        }}

        .zero-table tbody td.num {{
            text-align: right;
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.82rem;
        }}

        .zero-table tbody tr {{
            transition: background 0.15s ease;
        }}

        .zero-table tbody tr:hover {{
            background: rgba(181, 67, 42, 0.03);
        }}

        .zero-highlight {{
            background-color: var(--danger-bg) !important;
            font-weight: 600;
        }}

        /* ===== STANDARDIZED EFFECTS ===== */
        .std-effects-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 1rem;
        }}

        .std-effect-card {{
            background: #F9F7F3;
            border-radius: 8px;
            padding: 1rem 1.25rem;
            border-left: 3px solid var(--accent);
        }}

        .std-effect-card .cat-name {{
            font-family: 'Newsreader', Georgia, serif;
            font-weight: 600;
            font-size: 0.95rem;
            margin-bottom: 0.3rem;
            color: var(--ink);
        }}

        .std-effect-card .effect-text {{
            font-size: 0.85rem;
            color: var(--ink-light);
            font-family: 'Outfit', sans-serif;
        }}

        .std-effect-card .effect-value {{
            font-weight: 700;
            font-family: 'JetBrains Mono', monospace;
            color: var(--ink);
        }}

        /* ===== CHART ===== */
        #density-chart {{
            width: 100%;
            min-height: 450px;
        }}

        /* ===== FOOTER ===== */
        .footer {{
            text-align: center;
            padding: 1.5rem;
            color: var(--ink-muted);
            font-family: 'Outfit', sans-serif;
            font-size: 0.8rem;
            border-top: 1px solid var(--border-light);
            margin-top: 2rem;
        }}

        /* ===== NOTE ===== */
        .note-text {{
            font-size: 0.8rem;
            color: var(--ink-muted);
            margin-top: 0.75rem;
            line-height: 1.5;
        }}

        /* ===== RESPONSIVE ===== */
        @media (max-width: 768px) {{
            .header h1 {{ font-size: 1.6rem; }}
            .header {{ padding: 2rem 1rem 1.5rem; }}
            .stats-grid {{ grid-template-columns: repeat(2, 1fr); }}
            .stat-box {{ border-right: none; }}
            .stat-box:nth-child(odd) {{ border-right: 1px solid var(--border-light); }}
            .data-table {{ font-size: 0.78rem; }}
            .data-table thead th, .data-table tbody td {{ padding: 0.4rem 0.5rem; }}
            .zero-table {{ font-size: 0.78rem; }}
            .zero-table thead th, .zero-table tbody td {{ padding: 0.4rem 0.5rem; }}
            .selector-row {{ flex-direction: column; gap: 0.5rem; }}
            .selector-row select {{ min-width: 100%; width: 100%; }}
            .container {{ padding: 1rem; }}
            .card-body {{ padding: 1.25rem; }}
            .std-effects-grid {{ grid-template-columns: 1fr; }}
        }}
    </style>
</head>
<body>

<!-- ===== HEADER ===== -->
<div class="header">
    <h1>Urban Sprawl &amp; Public Service Costs</h1>
    <p class="subtitle">
        Replication and update of Carruthers &amp; Ulfarsson (2003).
        3-year panel (2012&ndash;2022) in real 2022 dollars (CPI-adjusted).
        Semilog OLS with a 6-specification robustness ladder across
        {n_counties} metropolitan counties in {n_states} fast-growing US states.
    </p>
    <div style="display:flex;justify-content:center;gap:0.75rem;margin-top:1rem;flex-wrap:wrap;">
        <a href="methodology.html" class="methodology-link">
            Methodology &rarr;
        </a>
        <a href="reproducibility.html" class="methodology-link">
            Reproducibility Guide &rarr;
        </a>
    </div>
</div>

<div class="container">

    <!-- ===== SUMMARY STATISTICS ===== -->
    <div class="card">
        <div class="card-body">
            <h2 class="section-title">Summary Statistics</h2>
            <div style="margin-top: 1rem;">
                <div class="stats-grid">
                    <div class="stat-box">
                        <div class="value">~{n_counties}</div>
                        <div class="label">Counties (varies by year)</div>
                    </div>
                    <div class="stat-box">
                        <div class="value">{len(years)}</div>
                        <div class="label">Years ({years_str})</div>
                    </div>
                    <div class="stat-box">
                        <div class="value">{total_obs_fmt}</div>
                        <div class="label">Total Observations</div>
                    </div>
                    <div class="stat-box">
                        <div class="value">{n_regressions}</div>
                        <div class="label">Models (12 cat. x 6 specs)</div>
                    </div>
                    <div class="stat-box">
                        <div class="value">HC1 + Clustered</div>
                        <div class="label">Standard Errors</div>
                    </div>
                    <div class="stat-box">
                        <div class="value">Real 2022</div>
                        <div class="label">Dollars (CPI-adjusted)</div>
                    </div>
                </div>
            </div>
            <p class="note-text">
                Note: Counties classified as metropolitan under 2023 CBSA delineations,
                applied uniformly to all panel years. Time-varying urban land area uses
                2010 UA vintage for 2012/2017 and 2020 UA vintage for 2022.
            </p>
        </div>
    </div>

    <!-- ===== SPEC LADDER COMPARISON TABLE ===== -->
    <div class="card" id="spec-ladder-section">
        <div class="card-body">
            <h2 class="section-title">Specification Ladder</h2>
            <p class="section-desc">
                The spec ladder shows how the density coefficient changes across
                6 progressively different model specifications. Spec 1 matches the
                original paper; subsequent specs add county fixed effects, clustered
                standard errors, additional controls, or alternative dependent variable
                transforms. Bold values indicate statistical significance at p &lt; 0.05.
            </p>
            <div class="selector-row">
                <label for="ladder-cat-select">Expenditure Category:</label>
                <select id="ladder-cat-select">
{cat_options_html}
                </select>
            </div>
            <table class="data-table" id="spec-ladder-table">
                <thead>
                    <tr>
                        <th>Spec</th>
                        <th>FE Type</th>
                        <th>SE Type</th>
                        <th>DV Transform</th>
                        <th>Revenue</th>
                        <th>Extra Controls</th>
                        <th class="num">Density Coeff</th>
                        <th class="num">Density SE</th>
                        <th class="num">p-value</th>
                        <th class="num">N</th>
                        <th class="num">R-squared</th>
                    </tr>
                </thead>
                <tbody id="ladder-tbody">
                </tbody>
            </table>
        </div>
    </div>

    <!-- ===== DENSITY COEFFICIENT BAR CHART ===== -->
    <div class="card">
        <div class="card-body">
            <h2 class="section-title">Density Coefficient Comparison</h2>
            <p class="section-desc">
                Comparing Original (1992) vs Updated Spec 1 (2022) density coefficients.
                Error bars show 95% confidence intervals. Original paper
                used 1982&ndash;92 data; updated results use 2012&ndash;2022 panel in real 2022 dollars.
            </p>
            <div id="density-chart"></div>
        </div>
    </div>

    <!-- ===== STANDARDIZED EFFECTS ===== -->
    <div class="card" id="standardized-effects-section">
        <div class="card-body">
            <h2 class="section-title">Standardized Effects: +1 SD Density Change</h2>
            <p class="section-desc">
                For each expenditure category, the standardized effect shows the
                percentage change in per capita spending associated with a one
                standard-deviation increase in density.
                Values from Spec 1 (baseline). In the semilog model, the standardized
                coefficient approximates the percentage change.
            </p>
            <div class="selector-row">
                <label for="std-spec-select">Specification:</label>
                <select id="std-spec-select">
                    <option value="spec_1" selected>Spec 1 (Baseline)</option>
                    <option value="spec_2">Spec 2 (County FE)</option>
                    <option value="spec_3">Spec 3 (+ Controls)</option>
                    <option value="spec_4">Spec 4 (log1p)</option>
                    <option value="spec_5">Spec 5 (No Revenue)</option>
                    <option value="spec_6">Spec 6 (State FE + Controls)</option>
                </select>
            </div>
            <div class="std-effects-grid" id="std-effects-grid">
            </div>
        </div>
    </div>

    <!-- ===== ZERO COUNTS TABLE ===== -->
    <div class="card" id="zero-counts-section">
        <div class="card-body">
            <h2 class="section-title">Zero-Value Expenditure Counts</h2>
            <p class="section-desc">
                Number and percentage of county-year observations with zero
                expenditure in each category. This justifies the ln(1+y)
                specification in Spec 4: categories with substantial zeros
                (e.g., Other Transportation at 17.9%) lose observations under
                ln(y), potentially biasing results.
            </p>
            <table class="zero-table" id="zero-counts-table">
                <thead>
                    <tr>
                        <th>Expenditure Category</th>
                        <th class="num">Zero Obs</th>
                        <th class="num">% Zero</th>
                        <th class="num">Total Obs</th>
                    </tr>
                </thead>
                <tbody id="zero-tbody">
                </tbody>
            </table>
        </div>
    </div>

    <!-- ===== ORIGINAL VS UPDATED COMPARISON TABLE ===== -->
    <div class="card">
        <div class="card-body">
            <h2 class="section-title">Coefficient Comparison: Original vs Updated</h2>
            <p class="section-desc">
                Original (1992) vs Updated Spec 1 (2022) coefficient comparison
                for all 8 key variables.
            </p>
            <div class="selector-row">
                <label for="model-select">Expenditure Model:</label>
                <select id="model-select">
{cat_options_html}
                </select>
            </div>
            <div class="legend">
                <div class="legend-item">
                    <div class="legend-swatch green"></div>
                    Same sign &amp; significant
                </div>
                <div class="legend-item">
                    <div class="legend-swatch yellow"></div>
                    Same sign, not significant
                </div>
                <div class="legend-item">
                    <div class="legend-swatch red"></div>
                    Sign flipped
                </div>
            </div>
            <table class="data-table">
                <thead>
                    <tr>
                        <th>Variable</th>
                        <th class="num">Original Coef.</th>
                        <th class="num">Orig. t-stat</th>
                        <th class="num">Updated Coef.</th>
                        <th class="num">Upd. t-stat</th>
                        <th class="num">Upd. p-value</th>
                        <th class="num">Status</th>
                    </tr>
                </thead>
                <tbody id="coef-tbody">
                </tbody>
            </table>
            <div class="model-info" id="model-info">
            </div>
        </div>
    </div>

    <!-- ===== ROBUSTNESS CHECKS ===== -->
    <div class="card" id="robustness-section">
        <div class="card-body">
            <h2 class="section-title">Robustness Checks</h2>
            <p class="section-desc">
                Four robustness checks re-estimate Specs 1 and 3 on four key expenditure
                categories (Total Direct, Roadways, Sewerage, Police Protection) under
                alternative sample restrictions or variable definitions. Use the dropdown
                to view results from each check.
            </p>
            <div class="selector-row">
                <label for="robustness-select">Robustness Check:</label>
                <select id="robustness-select" onchange="updateRobustness(this.value)">
                    <option value="balanced_panel">Balanced Panel (counties in all 3 years)</option>
                    <option value="min_land_threshold">Min Urban Land Threshold (640 acres)</option>
                    <option value="winsorized_density">Winsorized Density (1st/99th pctile)</option>
                    <option value="static_ua_vintage">Static UA Vintage (2020 UA for all years)</option>
                </select>
            </div>
            <p id="robustness-desc" class="section-desc" style="margin-top:0;"></p>
            <table class="data-table">
                <thead>
                    <tr>
                        <th>Category</th>
                        <th>Spec</th>
                        <th class="num">Density Coeff</th>
                        <th class="num">Density SE</th>
                        <th class="num">p-value</th>
                        <th class="num">N</th>
                    </tr>
                </thead>
                <tbody id="robustness-tbody">
                </tbody>
            </table>
        </div>
    </div>

    <!-- ===== KEY FINDINGS ===== -->
    <div class="card">
        <div class="card-body">
            <h2 class="section-title">Key Findings</h2>
            <div style="margin-top: 1rem;">
                <ol class="findings-list">
                    <li data-num="1">
                        <strong>Density is not consistently associated with lower per capita costs.</strong>
                        The original paper found that higher density was associated with significantly
                        lower per capita costs for most expenditure categories (negative density
                        coefficients in 9 of 12 models). In the updated 2012&ndash;2022 panel,
                        density coefficients are near zero or positive in most categories under the
                        baseline specification. The conditional correlation between density and spending
                        is sensitive to specification choice.
                    </li>
                    <li data-num="2">
                        <strong>The density effect depends on specification.</strong>
                        The spec ladder reveals that the density coefficient is sensitive to
                        the choice of fixed effects (state vs. county), standard error clustering,
                        and inclusion of revenue controls. This highlights the importance of
                        robustness testing rather than relying on a single specification.
                    </li>
                    <li data-num="3">
                        <strong>Revenue variables remain robustly associated with spending</strong> &mdash;
                        the most consistent finding across both time periods and all specifications.
                        Per capita local tax revenue and intergovernmental revenue are highly
                        significant and positive in nearly every model.
                        Note: revenue controls are endogenous &mdash; Spec 5 shows results
                        without them.
                    </li>
                    <li data-num="4">
                        <strong>Other Transportation: the one category where the original
                        finding replicates.</strong> The density coefficient remains positive
                        and is associated with higher spending, consistent with the original
                        paper. This includes transit, airports, and ports &mdash; services
                        where economies of density favor more spending, not less.
                    </li>
                    <li data-num="5">
                        <strong>Dollars are now inflation-adjusted.</strong>
                        All expenditure and revenue variables are deflated to real 2022
                        dollars using CPI-U annual averages. The 2012 panel year was added
                        for improved identification (T=3 vs. the original T=2).
                    </li>
                    <li data-num="6">
                        <strong>The spatial extent effect persists.</strong> Urbanized land
                        area remains positively associated with per capita costs in most
                        models under State FE specifications, consistent with the original
                        finding that counties covering more geographic area face higher
                        per-capita costs for service delivery.
                    </li>
                </ol>
            </div>
        </div>
    </div>

</div>

<div class="footer">
    Urban Sprawl Replication Project &mdash; Replication of Carruthers &amp; Ulfarsson (2003)
    &mdash; Data: 2012, 2017, &amp; 2022 Census of Governments &mdash; Real 2022 Dollars
    <br>
    Built with <a href="https://claude.ai/claude-code" style="color:var(--ink-muted);text-decoration:underline;">Claude Code</a> and curiosity
</div>

<script>
// ===== DATA =====
var comparisonTableData = {comparison_table_json};
var chartData = {chart_json};
var specLadderData = {spec_ladder_json};
var stdEffectsData = {std_effects_json};
var zeroCounts = {zero_counts_json};
var specsInfo = {specs_json};
var robustnessData = {robustness_json};

// ===== HELPERS =====
function formatCoef(val) {{
    if (val === null || val === undefined) return 'N/A';
    if (Math.abs(val) < 0.0001 && val !== 0) {{
        return val.toExponential(2);
    }}
    return val.toFixed(4);
}}

function formatPct(val) {{
    if (val === null || val === undefined) return 'N/A';
    return val.toFixed(1) + '%';
}}

// ===== SPEC LADDER TABLE =====
function updateSpecLadder(category) {{
    var data = specLadderData[category];
    if (!data) return;
    var tbody = document.getElementById('ladder-tbody');
    while (tbody.firstChild) tbody.removeChild(tbody.firstChild);

    // Track the first spec's sign to detect sign changes
    var firstSign = null;

    data.specs.forEach(function(spec, idx) {{
        var tr = document.createElement('tr');

        // Detect sign relative to spec_1
        var coefSign = spec.density_coef !== null ? (spec.density_coef >= 0 ? 1 : -1) : 0;
        if (idx === 0) firstSign = coefSign;
        var signChanged = (firstSign !== null && coefSign !== 0 && coefSign !== firstSign);
        if (signChanged) tr.style.backgroundColor = 'rgba(181, 67, 42, 0.06)';

        var isSig = spec.density_p !== null && spec.density_p < 0.05;

        // Spec name
        var td1 = document.createElement('td');
        td1.className = 'var-name';
        td1.textContent = spec.spec_label;
        tr.appendChild(td1);

        // FE Type
        var td2 = document.createElement('td');
        td2.textContent = spec.fe_type === 'state' ? 'State + Year' : 'County + Year';
        tr.appendChild(td2);

        // SE Type
        var td3 = document.createElement('td');
        td3.textContent = spec.se_type;
        tr.appendChild(td3);

        // DV Transform
        var td4 = document.createElement('td');
        td4.textContent = spec.dv_transform === 'log1p' ? 'ln(1+y)' : 'ln(y)';
        tr.appendChild(td4);

        // Revenue
        var td5 = document.createElement('td');
        td5.textContent = spec.revenue_included ? 'Yes' : 'No';
        if (!spec.revenue_included) td5.style.color = 'var(--danger)';
        tr.appendChild(td5);

        // Extra Controls
        var td6 = document.createElement('td');
        td6.textContent = spec.extra_controls ? 'Yes' : 'No';
        tr.appendChild(td6);

        // Density Coeff
        var td7 = document.createElement('td');
        td7.className = 'num';
        if (isSig) td7.classList.add('bold-sig');
        td7.textContent = formatCoef(spec.density_coef);
        tr.appendChild(td7);

        // Density SE
        var td8 = document.createElement('td');
        td8.className = 'num';
        td8.textContent = formatCoef(spec.density_se);
        tr.appendChild(td8);

        // p-value
        var td9 = document.createElement('td');
        td9.className = 'num';
        if (isSig) td9.classList.add('bold-sig');
        td9.textContent = spec.density_p !== null ? spec.density_p.toFixed(4) : 'N/A';
        tr.appendChild(td9);

        // N
        var td10 = document.createElement('td');
        td10.className = 'num';
        td10.textContent = spec.n_obs;
        tr.appendChild(td10);

        // R-squared
        var td11 = document.createElement('td');
        td11.className = 'num';
        td11.textContent = spec.r_squared.toFixed(4);
        tr.appendChild(td11);

        tbody.appendChild(tr);
    }});
}}

// ===== DENSITY BAR CHART =====
(function() {{
    var trace1 = {{
        x: chartData.categories,
        y: chartData.original,
        name: 'Original (1982-92)',
        type: 'bar',
        marker: {{ color: 'rgba(122, 132, 148, 0.6)' }}
    }};

    var trace2 = {{
        x: chartData.categories,
        y: chartData.updated,
        name: 'Updated (2012-22)',
        type: 'bar',
        marker: {{ color: 'rgba(181, 67, 42, 0.85)' }},
        error_y: {{
            type: 'data',
            array: chartData.errors,
            visible: true,
            color: 'rgba(28, 36, 49, 0.4)',
            thickness: 1.5,
            width: 4
        }}
    }};

    var layout = {{
        barmode: 'group',
        yaxis: {{
            title: 'Density Coefficient',
            zeroline: true,
            zerolinewidth: 1,
            zerolinecolor: 'rgba(28, 36, 49, 0.15)',
            gridcolor: 'rgba(0,0,0,0.04)'
        }},
        xaxis: {{
            tickangle: -35,
            tickfont: {{ size: 11 }}
        }},
        legend: {{
            x: 0,
            y: 1.15,
            orientation: 'h',
            font: {{ size: 12 }}
        }},
        margin: {{ t: 40, b: 120, l: 70, r: 30 }},
        plot_bgcolor: 'rgba(0,0,0,0)',
        paper_bgcolor: 'rgba(0,0,0,0)',
        font: {{ family: "'Outfit', sans-serif" }},
        shapes: [{{
            type: 'line',
            x0: -0.5,
            x1: chartData.categories.length - 0.5,
            y0: 0,
            y1: 0,
            line: {{ color: 'rgba(28, 36, 49, 0.15)', width: 1, dash: 'dot' }}
        }}]
    }};

    Plotly.newPlot('density-chart', [trace1, trace2], layout, {{responsive: true}});
}})();

// ===== STANDARDIZED EFFECTS =====
function updateStdEffects(specId) {{
    var grid = document.getElementById('std-effects-grid');
    while (grid.firstChild) grid.removeChild(grid.firstChild);

    var categories = {json.dumps(EXPENDITURE_CATEGORIES)};
    var catLabels = {json.dumps(CATEGORY_LABELS)};

    categories.forEach(function(cat) {{
        var catData = stdEffectsData[cat];
        if (!catData) return;
        var effects = catData.effects[specId];
        if (!effects || effects.density === undefined) return;

        var densityEffect = effects.density;
        var pctChange = (densityEffect * 100).toFixed(2);
        var direction = densityEffect >= 0 ? 'increase' : 'decrease';
        var absPct = Math.abs(densityEffect * 100).toFixed(2);

        var card = document.createElement('div');
        card.className = 'std-effect-card';

        var title = document.createElement('div');
        title.className = 'cat-name';
        title.textContent = catLabels[cat];
        card.appendChild(title);

        var text = document.createElement('div');
        text.className = 'effect-text';
        text.innerHTML = '+1 SD density is associated with a <span class="effect-value">'
            + absPct + '%</span> ' + direction + ' in per capita spending';
        card.appendChild(text);

        grid.appendChild(card);
    }});
}}

// ===== COMPARISON TABLE =====
function updateComparisonTable(category) {{
    var data = comparisonTableData[category];
    var tbody = document.getElementById('coef-tbody');

    var statusLabels = {{
        'match-sig': 'Confirmed',
        'match-insig': 'Same sign',
        'flipped': 'Reversed'
    }};

    while (tbody.firstChild) tbody.removeChild(tbody.firstChild);

    data.rows.forEach(function(row) {{
        var tr = document.createElement('tr');
        tr.className = row.color_class;

        var tdVar = document.createElement('td');
        tdVar.className = 'var-name';
        tdVar.textContent = row.variable;
        tr.appendChild(tdVar);

        var tdOrigCoef = document.createElement('td');
        tdOrigCoef.className = 'num';
        tdOrigCoef.textContent = formatCoef(row.orig_coef) + ' ' + row.orig_stars;
        tr.appendChild(tdOrigCoef);

        var tdOrigT = document.createElement('td');
        tdOrigT.className = 'num';
        tdOrigT.textContent = row.orig_t.toFixed(2);
        tr.appendChild(tdOrigT);

        var tdUpdCoef = document.createElement('td');
        tdUpdCoef.className = 'num';
        tdUpdCoef.textContent = formatCoef(row.upd_coef) + ' ' + row.upd_stars;
        tr.appendChild(tdUpdCoef);

        var tdUpdT = document.createElement('td');
        tdUpdT.className = 'num';
        tdUpdT.textContent = row.upd_t.toFixed(2);
        tr.appendChild(tdUpdT);

        var tdUpdP = document.createElement('td');
        tdUpdP.className = 'num';
        tdUpdP.textContent = row.upd_p.toFixed(4);
        tr.appendChild(tdUpdP);

        var tdStatus = document.createElement('td');
        tdStatus.className = 'num';
        tdStatus.textContent = statusLabels[row.color_class] || '';
        tr.appendChild(tdStatus);

        tbody.appendChild(tr);
    }});

    // Update model info
    var info = document.getElementById('model-info');
    while (info.firstChild) info.removeChild(info.firstChild);

    var divR2 = document.createElement('div');
    divR2.textContent = 'R-squared: ';
    var spanR2 = document.createElement('span');
    spanR2.textContent = data.r_squared.toFixed(4);
    divR2.appendChild(spanR2);
    info.appendChild(divR2);

    var divN = document.createElement('div');
    divN.textContent = 'N: ';
    var spanN = document.createElement('span');
    spanN.textContent = data.n_obs;
    divN.appendChild(spanN);
    info.appendChild(divN);
}}

// ===== ZERO COUNTS TABLE =====
(function() {{
    var tbody = document.getElementById('zero-tbody');
    zeroCounts.forEach(function(row) {{
        var tr = document.createElement('tr');
        if (row.pct_zero > 5.0) tr.className = 'zero-highlight';

        var td1 = document.createElement('td');
        td1.textContent = row.category;
        tr.appendChild(td1);

        var td2 = document.createElement('td');
        td2.className = 'num';
        td2.textContent = row.n_zero;
        tr.appendChild(td2);

        var td3 = document.createElement('td');
        td3.className = 'num';
        td3.textContent = formatPct(row.pct_zero);
        tr.appendChild(td3);

        var td4 = document.createElement('td');
        td4.className = 'num';
        td4.textContent = row.n_total;
        tr.appendChild(td4);

        tbody.appendChild(tr);
    }});
}})();

// ===== ROBUSTNESS CHECKS =====
function updateRobustness(checkName) {{
    var check = robustnessData[checkName];
    var tbody = document.getElementById('robustness-tbody');
    var descEl = document.getElementById('robustness-desc');
    while (tbody.firstChild) tbody.removeChild(tbody.firstChild);

    if (!check) {{
        descEl.textContent = 'No data available for this check.';
        return;
    }}

    descEl.textContent = check.description || '';

    var categories = ['total_direct', 'roadways', 'sewerage', 'police_protection'];
    var catLabels = {{
        'total_direct': 'Total Direct',
        'roadways': 'Roadways',
        'sewerage': 'Sewerage',
        'police_protection': 'Police Protection'
    }};
    var specs = ['spec_1', 'spec_3'];
    var specLabels = {{'spec_1': 'Spec 1', 'spec_3': 'Spec 3'}};

    categories.forEach(function(cat) {{
        specs.forEach(function(sid) {{
            var reg = (check.results && check.results[cat] && check.results[cat][sid]) || null;
            var tr = document.createElement('tr');

            var tdCat = document.createElement('td');
            tdCat.textContent = catLabels[cat] || cat;
            tr.appendChild(tdCat);

            var tdSpec = document.createElement('td');
            tdSpec.textContent = specLabels[sid] || sid;
            tr.appendChild(tdSpec);

            var tdCoef = document.createElement('td');
            tdCoef.className = 'num';
            tdCoef.textContent = reg ? formatCoef(reg.coefficients.density) : 'N/A';
            tr.appendChild(tdCoef);

            var tdSE = document.createElement('td');
            tdSE.className = 'num';
            tdSE.textContent = reg ? formatCoef(reg.std_errors.density) : 'N/A';
            tr.appendChild(tdSE);

            var tdP = document.createElement('td');
            tdP.className = 'num';
            if (reg && reg.p_values && reg.p_values.density !== undefined) {{
                tdP.textContent = reg.p_values.density.toFixed(4);
                if (reg.p_values.density < 0.05) tdP.classList.add('bold-sig');
            }} else {{
                tdP.textContent = 'N/A';
            }}
            tr.appendChild(tdP);

            var tdN = document.createElement('td');
            tdN.className = 'num';
            tdN.textContent = reg ? reg.n_obs : 'N/A';
            tr.appendChild(tdN);

            tbody.appendChild(tr);
        }});
    }});
}}

// ===== INITIALIZE =====
var firstCat = '{EXPENDITURE_CATEGORIES[0]}';

// Spec ladder
document.getElementById('ladder-cat-select').addEventListener('change', function() {{
    updateSpecLadder(this.value);
}});
updateSpecLadder(firstCat);

// Standardized effects
document.getElementById('std-spec-select').addEventListener('change', function() {{
    updateStdEffects(this.value);
}});
updateStdEffects('spec_1');

// Comparison table
document.getElementById('model-select').addEventListener('change', function() {{
    updateComparisonTable(this.value);
}});
updateComparisonTable(firstCat);

// Robustness checks
updateRobustness('balanced_panel');
</script>

</body>
</html>"""

    return html


# ---------------------------------------------------------------------------
# Main build function (loads from disk)
# ---------------------------------------------------------------------------


def build_dashboard(
    results_path: Path | None = None,
    output_path: Path | None = None,
) -> Path:
    """
    Load regression results and generate the dashboard HTML file.

    Parameters
    ----------
    results_path : Path, optional
        Path to regression_results.json.
        Defaults to data/final/regression_results.json.
    output_path : Path, optional
        Path for the output HTML file.
        Defaults to output/dashboard.html.

    Returns
    -------
    Path
        Path to the generated HTML file.
    """
    project_root = Path(__file__).resolve().parent.parent

    if results_path is None:
        results_path = project_root / "data" / "final" / "regression_results.json"

    if output_path is None:
        output_path = project_root / "output" / "dashboard.html"

    # Load results
    with open(results_path) as f:
        results = json.load(f)

    # Generate HTML
    html = generate_dashboard_html(results)

    # Write output
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")

    return output_path
