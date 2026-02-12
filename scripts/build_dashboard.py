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
    "property_value_per_acre": "Property Value / Acre",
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
    <title>Urban Sprawl &amp; Public Service Costs: Spec Ladder Results</title>
    <script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
    <style>
        :root {{
            --primary: #1a2332;
            --secondary: #2c3e50;
            --accent: #3498db;
            --bg: #f5f7fa;
            --card-bg: #ffffff;
            --text: #2c3e50;
            --text-light: #7f8c8d;
            --green: #27ae60;
            --yellow: #f39c12;
            --red: #e74c3c;
            --border: #e1e8ed;
            --blue-light: #ebf5fb;
        }}

        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto,
                         'Helvetica Neue', Arial, sans-serif;
            background: var(--bg);
            color: var(--text);
            line-height: 1.6;
        }}

        .header {{
            background: linear-gradient(135deg, var(--primary) 0%, var(--secondary) 100%);
            color: #fff;
            padding: 2.5rem 2rem;
            text-align: center;
        }}

        .header h1 {{
            font-size: 2rem;
            font-weight: 700;
            margin-bottom: 0.5rem;
        }}

        .header .subtitle {{
            font-size: 1.05rem;
            opacity: 0.85;
            max-width: 750px;
            margin: 0 auto;
        }}

        .container {{
            max-width: 1300px;
            margin: 0 auto;
            padding: 2rem 1.5rem;
        }}

        .card {{
            background: var(--card-bg);
            border-radius: 10px;
            box-shadow: 0 2px 12px rgba(0,0,0,0.06);
            margin-bottom: 2rem;
            overflow: hidden;
        }}

        .card-header {{
            background: var(--secondary);
            color: #fff;
            padding: 1rem 1.5rem;
            font-size: 1.15rem;
            font-weight: 600;
        }}

        .card-body {{
            padding: 1.5rem;
        }}

        /* Summary stats grid */
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
            gap: 1.25rem;
        }}

        .stat-box {{
            text-align: center;
            padding: 1.25rem;
            border-radius: 8px;
            background: var(--bg);
        }}

        .stat-box .value {{
            font-size: 1.8rem;
            font-weight: 700;
            color: var(--accent);
        }}

        .stat-box .label {{
            font-size: 0.82rem;
            color: var(--text-light);
            margin-top: 0.25rem;
        }}

        /* Dropdown selectors */
        .selector-row {{
            display: flex;
            align-items: center;
            gap: 1.5rem;
            margin-bottom: 1rem;
            flex-wrap: wrap;
        }}

        .selector-row label {{
            font-weight: 600;
            font-size: 0.95rem;
        }}

        .selector-row select {{
            padding: 0.5rem 1rem;
            border: 2px solid var(--border);
            border-radius: 6px;
            font-size: 0.95rem;
            background: #fff;
            cursor: pointer;
            min-width: 260px;
        }}

        .selector-row select:focus {{
            border-color: var(--accent);
            outline: none;
        }}

        /* Tables */
        .data-table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 0.88rem;
        }}

        .data-table thead th {{
            background: var(--primary);
            color: #fff;
            padding: 0.7rem 0.8rem;
            text-align: left;
            font-weight: 600;
            font-size: 0.82rem;
            text-transform: uppercase;
            letter-spacing: 0.03em;
            white-space: nowrap;
        }}

        .data-table thead th.num {{
            text-align: right;
        }}

        .data-table tbody td {{
            padding: 0.6rem 0.8rem;
            border-bottom: 1px solid var(--border);
        }}

        .data-table tbody tr:hover {{
            background: rgba(52, 152, 219, 0.04);
        }}

        .data-table .var-name {{
            font-weight: 600;
            min-width: 180px;
        }}

        .data-table .num {{
            text-align: right;
            font-family: 'SF Mono', 'Fira Code', 'Consolas', monospace;
            font-size: 0.83rem;
        }}

        .data-table .bold-sig {{
            font-weight: 700;
        }}

        /* Color coding for comparison table */
        .match-sig {{
            background-color: rgba(39, 174, 96, 0.10) !important;
            border-left: 4px solid var(--green);
        }}

        .match-insig {{
            background-color: rgba(243, 156, 18, 0.10) !important;
            border-left: 4px solid var(--yellow);
        }}

        .flipped {{
            background-color: rgba(231, 76, 60, 0.10) !important;
            border-left: 4px solid var(--red);
        }}

        /* Spec ladder sign highlighting */
        .sign-pos {{ color: var(--green); }}
        .sign-neg {{ color: var(--red); }}

        /* Legend */
        .legend {{
            display: flex;
            gap: 1.5rem;
            margin-bottom: 1rem;
            font-size: 0.85rem;
            flex-wrap: wrap;
        }}

        .legend-item {{
            display: flex;
            align-items: center;
            gap: 0.4rem;
        }}

        .legend-swatch {{
            width: 16px;
            height: 16px;
            border-radius: 3px;
        }}

        .legend-swatch.green {{ background: var(--green); }}
        .legend-swatch.yellow {{ background: var(--yellow); }}
        .legend-swatch.red {{ background: var(--red); }}

        /* Model info */
        .model-info {{
            display: flex;
            gap: 2rem;
            margin-top: 0.75rem;
            font-size: 0.85rem;
            color: var(--text-light);
        }}

        .model-info span {{
            font-weight: 600;
            color: var(--text);
        }}

        /* Findings */
        .findings-list {{
            list-style: none;
            padding: 0;
        }}

        .findings-list li {{
            padding: 0.75rem 1rem;
            margin-bottom: 0.5rem;
            border-radius: 6px;
            background: var(--bg);
            line-height: 1.5;
            position: relative;
            padding-left: 2.5rem;
        }}

        .findings-list li::before {{
            content: attr(data-num);
            position: absolute;
            left: 0.75rem;
            top: 0.75rem;
            width: 1.4rem;
            height: 1.4rem;
            background: var(--accent);
            color: #fff;
            border-radius: 50%;
            font-size: 0.75rem;
            font-weight: 700;
            display: flex;
            align-items: center;
            justify-content: center;
        }}

        .findings-list li strong {{
            color: var(--secondary);
        }}

        /* Zero counts table */
        .zero-table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 0.88rem;
        }}

        .zero-table thead th {{
            background: var(--primary);
            color: #fff;
            padding: 0.65rem 0.8rem;
            text-align: left;
            font-weight: 600;
            font-size: 0.82rem;
        }}

        .zero-table thead th.num {{
            text-align: right;
        }}

        .zero-table tbody td {{
            padding: 0.55rem 0.8rem;
            border-bottom: 1px solid var(--border);
        }}

        .zero-table tbody td.num {{
            text-align: right;
            font-family: 'SF Mono', 'Fira Code', 'Consolas', monospace;
        }}

        .zero-table tbody tr:hover {{
            background: rgba(52, 152, 219, 0.04);
        }}

        .zero-highlight {{
            background-color: rgba(231, 76, 60, 0.08) !important;
            font-weight: 600;
        }}

        /* Standardized effects */
        .std-effects-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 1rem;
        }}

        .std-effect-card {{
            background: var(--bg);
            border-radius: 8px;
            padding: 1rem 1.25rem;
            border-left: 4px solid var(--accent);
        }}

        .std-effect-card .cat-name {{
            font-weight: 700;
            font-size: 0.92rem;
            margin-bottom: 0.35rem;
            color: var(--secondary);
        }}

        .std-effect-card .effect-text {{
            font-size: 0.85rem;
            color: var(--text);
        }}

        .std-effect-card .effect-value {{
            font-weight: 700;
            font-family: 'SF Mono', 'Fira Code', 'Consolas', monospace;
        }}

        /* Chart */
        #density-chart {{
            width: 100%;
            min-height: 450px;
        }}

        /* Footer */
        .footer {{
            text-align: center;
            padding: 1.5rem;
            color: var(--text-light);
            font-size: 0.8rem;
            border-top: 1px solid var(--border);
            margin-top: 2rem;
        }}

        /* Section description */
        .section-desc {{
            font-size: 0.9rem;
            color: var(--text-light);
            margin-bottom: 1rem;
            line-height: 1.5;
        }}

        /* Responsive */
        @media (max-width: 768px) {{
            .header h1 {{ font-size: 1.4rem; }}
            .stats-grid {{ grid-template-columns: repeat(2, 1fr); }}
            .data-table {{ font-size: 0.78rem; }}
            .data-table thead th, .data-table tbody td {{ padding: 0.4rem; }}
            .selector-row {{ flex-direction: column; gap: 0.5rem; }}
            .selector-row select {{ min-width: 100%; }}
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
    <p style="margin-top:0.75rem;">
        <a href="methodology.html"
           style="color:rgba(255,255,255,0.95);text-decoration:none;
                  background:rgba(255,255,255,0.12);padding:0.4rem 1rem;
                  border-radius:5px;font-weight:600;font-size:0.95rem;">
            Methodology &rarr;
        </a>
    </p>
</div>

<div class="container">

    <!-- ===== SUMMARY STATISTICS ===== -->
    <div class="card">
        <div class="card-header">Summary Statistics</div>
        <div class="card-body">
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
    </div>

    <!-- ===== SPEC LADDER COMPARISON TABLE ===== -->
    <div class="card" id="spec-ladder-section">
        <div class="card-header">Specification Ladder: Density Coefficient Across 6 Specs</div>
        <div class="card-body">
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
        <div class="card-header">Density Coefficient Comparison: Original (1992) vs Updated Spec 1 (2022)</div>
        <div class="card-body">
            <p class="section-desc">
                Comparing original paper density coefficients with our Spec 1 baseline
                replication. Error bars show 95% confidence intervals. Original paper
                used 1982&ndash;92 data; updated results use 2012&ndash;2022 panel in real 2022 dollars.
            </p>
            <div id="density-chart"></div>
        </div>
    </div>

    <!-- ===== STANDARDIZED EFFECTS ===== -->
    <div class="card" id="standardized-effects-section">
        <div class="card-header">Standardized Effects: +1 SD Density Change</div>
        <div class="card-body">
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
        <div class="card-header">Zero-Value Expenditure Counts</div>
        <div class="card-body">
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
        <div class="card-header">Coefficient Comparison: Original (1992) vs Updated Spec 1 (2022)</div>
        <div class="card-body">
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

    <!-- ===== KEY FINDINGS ===== -->
    <div class="card">
        <div class="card-header">Key Findings</div>
        <div class="card-body">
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

<div class="footer">
    Urban Sprawl Replication Project &mdash; Replication of Carruthers &amp; Ulfarsson (2003)
    &mdash; Data: 2012, 2017, &amp; 2022 Census of Governments &mdash; Real 2022 Dollars
</div>

<script>
// ===== DATA =====
var comparisonTableData = {comparison_table_json};
var chartData = {chart_json};
var specLadderData = {spec_ladder_json};
var stdEffectsData = {std_effects_json};
var zeroCounts = {zero_counts_json};
var specsInfo = {specs_json};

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
        if (signChanged) tr.style.backgroundColor = 'rgba(231, 76, 60, 0.06)';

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
        if (!spec.revenue_included) td5.style.color = 'var(--red)';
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
        marker: {{ color: 'rgba(52, 73, 94, 0.75)' }}
    }};

    var trace2 = {{
        x: chartData.categories,
        y: chartData.updated,
        name: 'Updated (2012-22)',
        type: 'bar',
        marker: {{ color: 'rgba(52, 152, 219, 0.80)' }},
        error_y: {{
            type: 'data',
            array: chartData.errors,
            visible: true,
            color: 'rgba(44, 62, 80, 0.5)',
            thickness: 1.5,
            width: 4
        }}
    }};

    var layout = {{
        barmode: 'group',
        yaxis: {{
            title: 'Density Coefficient',
            zeroline: true,
            zerolinewidth: 2,
            zerolinecolor: '#e74c3c',
            gridcolor: 'rgba(0,0,0,0.06)'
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
        font: {{ family: '-apple-system, BlinkMacSystemFont, Segoe UI, Roboto, sans-serif' }},
        shapes: [{{
            type: 'line',
            x0: -0.5,
            x1: chartData.categories.length - 0.5,
            y0: 0,
            y1: 0,
            line: {{ color: '#e74c3c', width: 1.5, dash: 'dot' }}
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
