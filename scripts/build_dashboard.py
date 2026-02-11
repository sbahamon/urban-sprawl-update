"""
Dashboard builder for the Urban Sprawl Replication project.

Generates a single self-contained HTML file with:
- Coefficient comparison tables (original vs. updated)
- Density coefficient bar chart (Plotly)
- Summary statistics panel
- Key findings narrative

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
# Only density is stored in regression_results.json; we add the rest here.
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
# HTML generation
# ---------------------------------------------------------------------------


def generate_dashboard_html(results: dict) -> str:
    """
    Generate a complete self-contained HTML dashboard string.

    Parameters
    ----------
    results : dict
        The full regression_results.json structure with keys
        'regressions', 'original_paper', and 'metadata'.

    Returns
    -------
    str
        Complete HTML document as a string.
    """
    regressions = results["regressions"]
    original = results["original_paper"]
    metadata = results["metadata"]

    # Build the density bar chart data
    density_chart_data = _build_density_chart_data(regressions, original)

    # Build coefficient table data for each model
    table_data = _build_table_data(regressions)

    # Build summary stats
    summary_stats = _build_summary_stats(regressions, metadata)

    html = _assemble_html(
        density_chart_data=density_chart_data,
        table_data=table_data,
        summary_stats=summary_stats,
        metadata=metadata,
    )
    return html


def _build_density_chart_data(regressions: dict, original: dict) -> dict:
    """Build data for the density coefficient comparison bar chart."""
    categories = []
    orig_coefs = []
    updated_coefs = []
    updated_errors = []  # 95% CI half-width = coef / t_stat * 1.96

    density_orig = original["density_coefficients"]

    for cat in EXPENDITURE_CATEGORIES:
        label = CATEGORY_LABELS[cat]
        categories.append(label)

        # Original
        orig_c = density_orig[cat]["coefficient"]
        orig_coefs.append(orig_c)

        # Updated
        reg = regressions[cat]
        upd_c = reg["coefficients"]["density"]
        upd_t = reg["t_stats"]["density"]
        updated_coefs.append(upd_c)

        # 95% CI error bar: SE * 1.96; SE = coef / t_stat (if t != 0)
        if abs(upd_t) > 0.001:
            se = abs(upd_c / upd_t)
            updated_errors.append(se * 1.96)
        else:
            updated_errors.append(0)

    return {
        "categories": categories,
        "original": orig_coefs,
        "updated": updated_coefs,
        "errors": updated_errors,
    }


def _build_table_data(regressions: dict) -> dict:
    """Build coefficient comparison table data for each model."""
    tables = {}
    for cat in EXPENDITURE_CATEGORIES:
        reg = regressions[cat]
        rows = []
        for var in KEY_VARIABLES:
            upd_coef = reg["coefficients"].get(var, 0)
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


def _build_summary_stats(regressions: dict, metadata: dict) -> dict:
    """Build summary statistics for display."""
    total = regressions.get("total_direct", {})
    return {
        "n_counties": metadata.get("n_counties", "N/A"),
        "n_states": metadata.get("n_states", "N/A"),
        "years": metadata.get("years", []),
        "total_obs": metadata.get("total_observations", "N/A"),
        "r_squared_total": total.get("r_squared", 0),
        "cov_type": metadata.get("cov_type", "HC1"),
    }


def _assemble_html(
    density_chart_data: dict,
    table_data: dict,
    summary_stats: dict,
    metadata: dict,
) -> str:
    """Assemble the complete HTML document."""

    # Build the model options for the dropdown
    options_html = ""
    for i, cat in enumerate(EXPENDITURE_CATEGORIES):
        selected = ' selected' if i == 0 else ''
        options_html += f'            <option value="{cat}"{selected}>{CATEGORY_LABELS[cat]}</option>\n'

    # Build table data as JSON for JavaScript
    table_json = json.dumps(table_data, indent=2)
    chart_json = json.dumps(density_chart_data, indent=2)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Urban Sprawl &amp; Public Service Costs: 1992 vs 2022</title>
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
            max-width: 700px;
            margin: 0 auto;
        }}

        .container {{
            max-width: 1200px;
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
            grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
            gap: 1.25rem;
        }}

        .stat-box {{
            text-align: center;
            padding: 1.25rem;
            border-radius: 8px;
            background: var(--bg);
        }}

        .stat-box .value {{
            font-size: 2rem;
            font-weight: 700;
            color: var(--accent);
        }}

        .stat-box .label {{
            font-size: 0.85rem;
            color: var(--text-light);
            margin-top: 0.25rem;
        }}

        /* Dropdown */
        .model-selector {{
            display: flex;
            align-items: center;
            gap: 1rem;
            margin-bottom: 1rem;
        }}

        .model-selector label {{
            font-weight: 600;
            font-size: 0.95rem;
        }}

        .model-selector select {{
            padding: 0.5rem 1rem;
            border: 2px solid var(--border);
            border-radius: 6px;
            font-size: 0.95rem;
            background: #fff;
            cursor: pointer;
            min-width: 260px;
        }}

        .model-selector select:focus {{
            border-color: var(--accent);
            outline: none;
        }}

        /* Table */
        .coef-table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 0.9rem;
        }}

        .coef-table thead th {{
            background: var(--primary);
            color: #fff;
            padding: 0.75rem 1rem;
            text-align: left;
            font-weight: 600;
            font-size: 0.85rem;
            text-transform: uppercase;
            letter-spacing: 0.03em;
        }}

        .coef-table tbody td {{
            padding: 0.65rem 1rem;
            border-bottom: 1px solid var(--border);
        }}

        .coef-table tbody tr:hover {{
            background: rgba(52, 152, 219, 0.04);
        }}

        .coef-table .var-name {{
            font-weight: 600;
            min-width: 200px;
        }}

        .coef-table .num {{
            text-align: right;
            font-family: 'SF Mono', 'Fira Code', monospace;
            font-size: 0.85rem;
        }}

        /* Color coding */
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

        .legend-swatch.green {{
            background: var(--green);
        }}

        .legend-swatch.yellow {{
            background: var(--yellow);
        }}

        .legend-swatch.red {{
            background: var(--red);
        }}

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

        /* Responsive */
        @media (max-width: 768px) {{
            .header h1 {{ font-size: 1.4rem; }}
            .stats-grid {{ grid-template-columns: repeat(2, 1fr); }}
            .coef-table {{ font-size: 0.8rem; }}
            .coef-table thead th, .coef-table tbody td {{ padding: 0.5rem; }}
        }}
    </style>
</head>
<body>

<!-- ===== HEADER ===== -->
<div class="header">
    <h1>Urban Sprawl &amp; Public Service Costs: 1992 vs 2022</h1>
    <p class="subtitle">
        Replication and update of Carruthers &amp; Ulfarsson (2003).
        Comparing semilog OLS results from the original 1982&ndash;92 data
        with updated 2017&ndash;2022 Census of Governments data across
        {summary_stats['n_counties']} metropolitan counties in
        {summary_stats['n_states']} fast-growing US states.
    </p>
</div>

<div class="container">

    <!-- ===== SUMMARY STATISTICS ===== -->
    <div class="card">
        <div class="card-header">Summary Statistics</div>
        <div class="card-body">
            <div class="stats-grid">
                <div class="stat-box">
                    <div class="value">{summary_stats['n_counties']}</div>
                    <div class="label">Metropolitan Counties</div>
                </div>
                <div class="stat-box">
                    <div class="value">{summary_stats['n_states']}</div>
                    <div class="label">States</div>
                </div>
                <div class="stat-box">
                    <div class="value">{', '.join(str(y) for y in summary_stats['years'])}</div>
                    <div class="label">Census Years</div>
                </div>
                <div class="stat-box">
                    <div class="value">{summary_stats['total_obs']:,}</div>
                    <div class="label">Total Observations</div>
                </div>
                <div class="stat-box">
                    <div class="value">{summary_stats['r_squared_total']:.3f}</div>
                    <div class="label">R-squared (Total Direct)</div>
                </div>
                <div class="stat-box">
                    <div class="value">HC1 (Robust)</div>
                    <div class="label">Standard Errors</div>
                </div>
            </div>
        </div>
    </div>

    <!-- ===== DENSITY COEFFICIENT BAR CHART ===== -->
    <div class="card">
        <div class="card-header">Density Coefficient Comparison: Original (1992) vs Updated (2022)</div>
        <div class="card-body">
            <div id="density-chart"></div>
        </div>
    </div>

    <!-- ===== COEFFICIENT COMPARISON TABLE ===== -->
    <div class="card">
        <div class="card-header">Coefficient Comparison: Original vs Updated</div>
        <div class="card-body">
            <div class="model-selector">
                <label for="model-select">Expenditure Model:</label>
                <select id="model-select">
{options_html}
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
            <table class="coef-table">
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
                    <strong>Density-cost relationship has largely reversed or weakened.</strong>
                    The original paper found that higher density significantly reduced
                    per capita costs for most expenditure categories (negative coefficients
                    on density for 9 of 12 models). In the updated data, density
                    coefficients are positive in 10 of 12 models, though mostly
                    insignificant. The "sprawl costs more" narrative is not supported
                    by the 2017&ndash;2022 data.
                </li>
                <li data-num="2">
                    <strong>Revenue variables remain robustly positive</strong> &mdash;
                    the most consistent finding across both time periods. Per capita
                    local tax revenue and intergovernmental revenue are highly
                    significant and positive in nearly every model, confirming that
                    jurisdictions with more revenue spend more, regardless of
                    development patterns.
                </li>
                <li data-num="3">
                    <strong>Other Transportation is the one category where the original
                    finding replicates.</strong> The density coefficient remains positive
                    and highly significant (0.105, t=4.29), matching the original
                    paper's finding (0.10, t=3.41). This includes transit, airports,
                    and ports &mdash; services where economies of density favor more
                    spending, not less.
                </li>
                <li data-num="4">
                    <strong>The spatial extent effect persists.</strong> Urbanized land
                    acres remains positive and significant in most models, consistent
                    with the original finding that counties covering more geographic
                    area face higher per-capita costs for service delivery.
                </li>
            </ol>
        </div>
    </div>

</div>

<div class="footer">
    Urban Sprawl Replication Project &mdash; Replication of Carruthers &amp; Ulfarsson (2003)
    &mdash; Data: 2017 &amp; 2022 Census of Governments
</div>

<script>
// ===== DATA =====
var tableData = {table_json};
var chartData = {chart_json};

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
        name: 'Updated (2017-22)',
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

// ===== COEFFICIENT TABLE =====
function formatCoef(val) {{
    if (Math.abs(val) < 0.0001 && val !== 0) {{
        return val.toExponential(2);
    }}
    return val.toFixed(4);
}}

function updateTable(category) {{
    var data = tableData[category];
    var tbody = document.getElementById('coef-tbody');

    var statusLabels = {{
        'match-sig': 'Confirmed',
        'match-insig': 'Same sign',
        'flipped': 'Reversed'
    }};

    // Clear existing rows
    while (tbody.firstChild) {{
        tbody.removeChild(tbody.firstChild);
    }}

    // Build new rows using DOM methods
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

    // Update model info using DOM methods
    var info = document.getElementById('model-info');
    while (info.firstChild) {{
        info.removeChild(info.firstChild);
    }}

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

// Initialize with first model
document.getElementById('model-select').addEventListener('change', function() {{
    updateTable(this.value);
}});
updateTable('{EXPENDITURE_CATEGORIES[0]}');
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
