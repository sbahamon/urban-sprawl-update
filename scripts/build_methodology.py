"""
Methodology page builder for the Urban Sprawl Replication project.

Generates a single self-contained HTML file documenting the full
methodology: the original study, our replication design, model
specification, 6-spec ladder rationale, CPI deflation, time-varying
land area, data sources, and known limitations.

Usage (as module):
    from scripts.build_methodology import generate_methodology_html, build_methodology
    html = generate_methodology_html()
    build_methodology()  # writes output/methodology.html
"""

from pathlib import Path


# ---------------------------------------------------------------------------
# HTML generation
# ---------------------------------------------------------------------------


def generate_methodology_html() -> str:
    """
    Generate a complete self-contained methodology HTML page.

    Returns
    -------
    str
        Complete HTML document as a string.
    """
    return _METHODOLOGY_HTML


def build_methodology(
    output_path: Path | None = None,
) -> Path:
    """
    Generate the methodology HTML file and write it to disk.

    Parameters
    ----------
    output_path : Path, optional
        Path for the output HTML file.
        Defaults to output/methodology.html.

    Returns
    -------
    Path
        Path to the generated HTML file.
    """
    project_root = Path(__file__).resolve().parent.parent

    if output_path is None:
        output_path = project_root / "output" / "methodology.html"

    html = generate_methodology_html()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")

    return output_path


# ---------------------------------------------------------------------------
# The complete methodology HTML document
# ---------------------------------------------------------------------------

_METHODOLOGY_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="icon" type="image/svg+xml" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='32' rx='6' fill='%231C2431'/><rect x='4' y='14' width='6' height='14' rx='1' fill='%23B5432A'/><rect x='12' y='7' width='6' height='21' rx='1' fill='%23B5432A'/><rect x='20' y='11' width='8' height='17' rx='1' fill='%23B5432A'/></svg>">
    <title>Methodology &mdash; Urban Sprawl &amp; Public Service Costs</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;700&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;0,6..72,700;1,6..72,400&family=Outfit:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        /* ===== CSS VARIABLES ===== */
        :root {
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
            --warning: #A67B1A;
            --danger: #B5432A;
            --border: #DDD6C9;
            --border-light: #E8E3D9;
            --blue-light: #EDF4F8;
            --shadow-card: 0 1px 4px rgba(28, 36, 49, 0.04), 0 4px 16px rgba(28, 36, 49, 0.04);
            --shadow-elevated: 0 2px 8px rgba(28, 36, 49, 0.06), 0 8px 32px rgba(28, 36, 49, 0.06);
        }

        /* ===== RESET ===== */
        *, *::before, *::after {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        html {
            scroll-behavior: smooth;
        }

        body {
            font-family: 'Outfit', -apple-system, BlinkMacSystemFont, sans-serif;
            background: var(--bg);
            color: var(--ink);
            line-height: 1.7;
            -webkit-font-smoothing: antialiased;
        }

        /* ===== ANIMATIONS ===== */
        @keyframes fadeInUp {
            from {
                opacity: 0;
                transform: translateY(16px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }

        .card {
            animation: fadeInUp 0.5s ease both;
        }
        .card:nth-child(1) { animation-delay: 0.05s; }
        .card:nth-child(2) { animation-delay: 0.10s; }
        .card:nth-child(3) { animation-delay: 0.15s; }
        .card:nth-child(4) { animation-delay: 0.20s; }
        .card:nth-child(5) { animation-delay: 0.25s; }
        .card:nth-child(6) { animation-delay: 0.30s; }
        .card:nth-child(7) { animation-delay: 0.35s; }
        .card:nth-child(8) { animation-delay: 0.40s; }
        .card:nth-child(9) { animation-delay: 0.45s; }

        /* ===== HEADER ===== */
        .header {
            background-color: var(--ink);
            background-image:
                linear-gradient(rgba(255,255,255,0.025) 1px, transparent 1px),
                linear-gradient(90deg, rgba(255,255,255,0.025) 1px, transparent 1px);
            background-size: 20px 20px;
            color: #fff;
            padding: 3rem 2rem 2.5rem;
            text-align: center;
        }

        .header h1 {
            font-family: 'Newsreader', Georgia, serif;
            font-size: 2.4rem;
            font-weight: 700;
            margin-bottom: 0.5rem;
            letter-spacing: -0.01em;
        }

        .header .subtitle {
            font-family: 'Outfit', sans-serif;
            font-weight: 300;
            font-size: 1rem;
            opacity: 0.7;
            max-width: 650px;
            margin: 0 auto 1.5rem;
            line-height: 1.6;
        }

        .header-nav {
            display: flex;
            justify-content: center;
            gap: 1rem;
            flex-wrap: wrap;
        }

        .header-nav a {
            color: rgba(255,255,255,0.9);
            text-decoration: none;
            font-family: 'Outfit', sans-serif;
            font-size: 0.88rem;
            font-weight: 500;
            padding: 0.45rem 1.2rem;
            border-radius: 100px;
            transition: all 0.2s ease;
        }

        .header-nav a.back-link {
            border: 1.5px solid rgba(255,255,255,0.3);
            background: transparent;
        }

        .header-nav a.back-link:hover {
            border-color: rgba(255,255,255,0.6);
            background: rgba(255,255,255,0.08);
        }

        /* ===== LAYOUT ===== */
        .page-layout {
            display: flex;
            max-width: 1120px;
            margin: 0 auto;
            padding: 2.5rem 1.5rem;
            gap: 2.5rem;
        }

        /* ===== SIDEBAR NAV ===== */
        .sidebar {
            position: sticky;
            top: 1.5rem;
            align-self: flex-start;
            width: 230px;
            min-width: 210px;
            flex-shrink: 0;
        }

        .sidebar-inner {
            background: var(--card);
            border-radius: 10px;
            border: 1px solid var(--border-light);
            box-shadow: var(--shadow-card);
            padding: 1.25rem 1rem;
        }

        .sidebar h3 {
            font-family: 'Outfit', sans-serif;
            font-size: 0.72rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.1em;
            color: var(--ink-muted);
            margin-bottom: 0.75rem;
            padding: 0 0.5rem;
        }

        .sidebar ul {
            list-style: none;
        }

        .sidebar ul li {
            margin-bottom: 1px;
        }

        .sidebar ul li a {
            display: block;
            padding: 0.45rem 0.65rem;
            font-family: 'Outfit', sans-serif;
            font-size: 0.85rem;
            font-weight: 400;
            color: var(--ink-light);
            text-decoration: none;
            border-radius: 6px;
            transition: all 0.15s ease;
        }

        .sidebar ul li a:hover {
            background: var(--accent-soft);
            color: var(--accent-dark);
        }

        .sidebar ul li a.active {
            background: var(--accent-soft);
            color: var(--accent);
            font-weight: 500;
        }

        /* ===== MAIN CONTENT ===== */
        .content {
            flex: 1;
            min-width: 0;
            max-width: 820px;
        }

        .card {
            background: var(--card);
            border-radius: 10px;
            border: 1px solid var(--border);
            box-shadow: var(--shadow-card);
            margin-bottom: 2rem;
            overflow: hidden;
        }

        .card-header {
            padding: 1.5rem 1.75rem 1rem;
            position: relative;
        }

        .card-header .section-title {
            font-family: 'Newsreader', Georgia, serif;
            font-size: 1.3rem;
            font-weight: 600;
            color: var(--ink);
            display: inline-block;
            padding-bottom: 0.5rem;
        }

        .card-header .section-title::after {
            content: '';
            display: block;
            width: 60px;
            height: 2px;
            background: var(--accent);
            margin-top: 0.4rem;
            border-radius: 2px;
        }

        .card-body {
            padding: 0.5rem 1.75rem 1.75rem;
        }

        .card-body p {
            font-family: 'Outfit', sans-serif;
            font-size: 0.95rem;
            color: var(--ink-light);
            margin-bottom: 1rem;
            line-height: 1.75;
        }

        .card-body p:last-child {
            margin-bottom: 0;
        }

        .card-body h3 {
            font-family: 'Newsreader', Georgia, serif;
            font-size: 1.08rem;
            font-weight: 600;
            color: var(--ink);
            margin-top: 1.75rem;
            margin-bottom: 0.6rem;
        }

        .card-body h3:first-child {
            margin-top: 0;
        }

        .card-body ul, .card-body ol {
            margin-left: 1.5rem;
            margin-bottom: 1rem;
        }

        .card-body li {
            font-family: 'Outfit', sans-serif;
            font-size: 0.95rem;
            color: var(--ink-light);
            margin-bottom: 0.4rem;
            line-height: 1.7;
        }

        .card-body a {
            color: var(--accent);
            text-decoration: none;
            border-bottom: 1px solid var(--accent-soft);
            transition: border-color 0.15s;
        }

        .card-body a:hover {
            border-bottom-color: var(--accent);
        }

        .card-body strong {
            color: var(--ink);
            font-weight: 600;
        }

        .card-body em {
            font-style: italic;
        }

        /* ===== TABLES ===== */
        .data-table {
            width: 100%;
            border-collapse: collapse;
            font-size: 0.88rem;
            margin-bottom: 1rem;
            font-family: 'Outfit', sans-serif;
        }

        .data-table thead th {
            background: var(--bg);
            color: var(--ink-muted);
            padding: 0.7rem 0.85rem;
            text-align: left;
            font-family: 'Outfit', sans-serif;
            font-weight: 600;
            font-size: 0.72rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            white-space: nowrap;
            border-bottom: 1px solid var(--border);
        }

        .data-table tbody td {
            padding: 0.65rem 0.85rem;
            border-bottom: 1px solid var(--border-light);
            vertical-align: top;
            color: var(--ink-light);
            font-size: 0.88rem;
        }

        .data-table tbody tr:last-child td {
            border-bottom: none;
        }

        .data-table tbody tr:hover {
            background: rgba(237, 234, 226, 0.4);
        }

        .data-table code {
            background: var(--bg-warm);
            padding: 0.15rem 0.4rem;
            border-radius: 4px;
            font-size: 0.8rem;
            font-family: 'JetBrains Mono', monospace;
            color: var(--ink);
        }

        /* ===== SPEC CARDS ===== */
        .spec-card {
            background: var(--bg);
            border-radius: 8px;
            padding: 1.2rem 1.35rem;
            margin-bottom: 1rem;
            border-left: 3px solid var(--accent);
        }

        .spec-card.highlight {
            border-left-color: var(--success);
            background: rgba(43, 122, 75, 0.04);
        }

        .spec-card h4 {
            font-family: 'Outfit', sans-serif;
            font-size: 0.95rem;
            font-weight: 600;
            color: var(--ink);
            margin-bottom: 0.5rem;
        }

        .spec-card p {
            font-family: 'Outfit', sans-serif;
            font-size: 0.9rem;
            color: var(--ink-light);
            margin-bottom: 0.4rem;
            line-height: 1.65;
        }

        .spec-card .detail-label {
            font-weight: 600;
            color: var(--ink);
        }

        .spec-card .motivation {
            color: var(--ink-muted);
            font-style: italic;
            font-size: 0.86rem;
            margin-top: 0.3rem;
        }

        .spec-card code {
            background: var(--bg-warm);
            padding: 0.1rem 0.35rem;
            border-radius: 3px;
            font-size: 0.8rem;
            font-family: 'JetBrains Mono', monospace;
            color: var(--ink);
        }

        /* ===== EQUATION ===== */
        .equation-block {
            background: var(--ink);
            color: #fff;
            padding: 1.5rem 2rem;
            border-radius: 10px;
            text-align: center;
            margin: 1.5rem 0;
            font-size: 1.2rem;
            font-family: 'Newsreader', Georgia, 'Times New Roman', serif;
            letter-spacing: 0.02em;
            overflow-x: auto;
            line-height: 1.8;
        }

        /* ===== CALLOUT ===== */
        .callout {
            background: var(--accent-soft);
            border-left: 3px solid var(--accent);
            padding: 1.1rem 1.35rem;
            border-radius: 0 8px 8px 0;
            margin: 1.25rem 0;
            font-size: 0.9rem;
            font-family: 'Outfit', sans-serif;
            color: var(--ink-light);
            line-height: 1.7;
        }

        .callout strong {
            color: var(--ink);
        }

        /* ===== FOOTER ===== */
        .footer {
            text-align: center;
            padding: 2rem 1.5rem;
            color: var(--ink-muted);
            font-family: 'Outfit', sans-serif;
            font-size: 0.78rem;
            font-weight: 400;
            border-top: 1px solid var(--border-light);
            margin-top: 1rem;
            letter-spacing: 0.01em;
        }

        /* ===== RESPONSIVE ===== */
        @media (max-width: 900px) {
            .page-layout {
                flex-direction: column;
                padding: 1.5rem 1rem;
            }
            .sidebar {
                position: static;
                width: 100%;
            }
            .sidebar-inner {
                display: flex;
                flex-wrap: wrap;
                gap: 0.25rem;
                padding: 1rem;
            }
            .sidebar h3 {
                width: 100%;
            }
            .sidebar ul {
                display: flex;
                flex-wrap: wrap;
                gap: 0.25rem;
            }
            .sidebar ul li a {
                font-size: 0.8rem;
                padding: 0.35rem 0.55rem;
            }
            .header {
                padding: 2rem 1.25rem 1.75rem;
            }
            .header h1 {
                font-size: 1.6rem;
            }
            .header .subtitle {
                font-size: 0.9rem;
            }
            .card-header {
                padding: 1.25rem 1.25rem 0.75rem;
            }
            .card-body {
                padding: 0.5rem 1.25rem 1.25rem;
            }
            .data-table {
                font-size: 0.78rem;
            }
            .data-table thead th,
            .data-table tbody td {
                padding: 0.45rem 0.5rem;
            }
            .equation-block {
                font-size: 1rem;
                padding: 1.1rem 1rem;
            }
        }
    </style>
</head>
<body>

<!-- ===== HEADER ===== -->
<div class="header">
    <h1>Methodology</h1>
    <p class="subtitle">
        Urban Sprawl &amp; the Cost of Public Services &mdash;
        Replication of Carruthers &amp; Ulfarsson (2003) with 2012&ndash;2022 data.
    </p>
    <div class="header-nav">
        <a href="dashboard.html" class="back-link">&larr; Back to Dashboard</a>
        <a href="reproducibility.html" class="back-link">Reproducibility Guide &rarr;</a>
    </div>
</div>

<!-- ===== PAGE LAYOUT ===== -->
<div class="page-layout">

    <!-- ===== SIDEBAR ===== -->
    <nav class="sidebar">
        <div class="sidebar-inner">
            <h3>Contents</h3>
            <ul>
                <li><a href="#original-study">1. The Original Study</a></li>
                <li><a href="#replication">2. Our Replication</a></li>
                <li><a href="#model">3. The Model</a></li>
                <li><a href="#spec-ladder">4. Specification Ladder</a></li>
                <li><a href="#cpi-deflation">5. CPI Deflation</a></li>
                <li><a href="#land-area">6. Time-Varying Land Area</a></li>
                <li><a href="#data-sources">7. Data Sources</a></li>
                <li><a href="#limitations">8. Known Limitations</a></li>
                <li><a href="#robustness-checks">9. Robustness Checks</a></li>
            </ul>
        </div>
    </nav>

    <!-- ===== MAIN CONTENT ===== -->
    <main class="content">

        <!-- ========================================================= -->
        <!-- SECTION 1: THE ORIGINAL STUDY                             -->
        <!-- ========================================================= -->
        <div class="card" id="original-study">
            <div class="card-header">
                <span class="section-title">1. The Original Study</span>
            </div>
            <div class="card-body">
                <p>
                    Carruthers &amp; Ulfarsson (2003), <em>&ldquo;Urban Sprawl and the
                    Cost of Public Services,&rdquo;</em> published in the <em>Journal of
                    Planning Education and Research</em>, analyzed how urban development
                    patterns are associated with per capita public service costs across
                    283 metropolitan counties in 14 fast-growing US states.
                </p>
                <p>
                    The study used 1982&ndash;1992 data drawn primarily from the USDA
                    National Resources Inventory (NRI) for land-use variables and the
                    Census of Governments for fiscal data. The key independent variable
                    was &ldquo;density,&rdquo; defined as the sum of population and
                    employment divided by urbanized land area.
                </p>
                <p>
                    The authors estimated a semilog OLS model with state fixed effects
                    (13 dummies for the 14 states, Texas omitted) and White&rsquo;s HC1
                    heteroscedasticity-consistent standard errors. The dependent variable
                    was the natural log of per capita expenditure in each of 12 service
                    categories, and observations with zero expenditure were dropped prior
                    to the log transformation.
                </p>
                <p>
                    <strong>Key finding:</strong> Higher density was associated with lower
                    per capita costs for most public services. The density coefficient was
                    negative and statistically significant in categories such as total
                    direct expenditure, roadways, police protection, and education.
                </p>
            </div>
        </div>

        <!-- ========================================================= -->
        <!-- SECTION 2: OUR REPLICATION                                -->
        <!-- ========================================================= -->
        <div class="card" id="replication">
            <div class="card-header">
                <span class="section-title">2. Our Replication</span>
            </div>
            <div class="card-body">
                <p>
                    This project replicates the original analysis using updated data from
                    the same 14 fast-growing states: Arizona, California, Colorado, Florida,
                    Georgia, Idaho, Nevada, New Mexico, North Carolina, Oregon, Tennessee,
                    Texas, Utah, and Washington.
                </p>
                <div class="callout">
                    <strong>A note on authorship:</strong> This replication was built by a
                    non-academic researcher using
                    <a href="https://claude.ai/claude-code">Claude Code</a> (Anthropic&rsquo;s
                    AI coding assistant). The entire pipeline &mdash; data collection,
                    panel construction, regression analysis, and interactive output &mdash;
                    was developed through human&ndash;AI collaboration. Every methodological
                    choice, specification design, and interpretation was made with careful
                    attention to the original paper&rsquo;s approach and the conventions of
                    applied economics. The code, data, and results are fully reproducible
                    and open for scrutiny.
                </div>
                <h3>Key differences from the original</h3>
                <ul>
                    <li>
                        <strong>Time period:</strong> 2012, 2017, and 2022 (three Census of
                        Governments waves), compared to the original&rsquo;s 1982&ndash;1992
                        data.
                    </li>
                    <li>
                        <strong>Data sources:</strong> Census Bureau data throughout &mdash;
                        American Community Survey (ACS), County Business Patterns (CBP),
                        Census of Governments finance and organization files, and CBSA
                        delineation files &mdash; rather than the USDA NRI used in the original.
                    </li>
                    <li>
                        <strong>Sample:</strong> 394 metropolitan counties
                        (defined using 2023 CBSA delineations; 393 in 2012/2017, 362 in 2022),
                        yielding 1,148 county-year observations across the 3-year panel.
                    </li>
                    <li>
                        <strong>Inflation adjustment:</strong> All dollar amounts are deflated
                        to real 2022 dollars using CPI-U annual averages, allowing valid
                        comparison across the three panel years.
                    </li>
                    <li>
                        <strong>Methodology upgrade:</strong> A 6-specification robustness
                        ladder replaces the single original specification, adding county fixed
                        effects, clustered standard errors, demographic controls, and
                        endogeneity tests.
                    </li>
                </ul>
            </div>
        </div>

        <!-- ========================================================= -->
        <!-- SECTION 3: THE MODEL                                      -->
        <!-- ========================================================= -->
        <div class="card" id="model">
            <div class="card-header">
                <span class="section-title">3. The Model</span>
            </div>
            <div class="card-body">
                <h3>Regression equation</h3>
                <div class="equation-block">
                    ln(e<sub>it</sub>) = &alpha; + &lambda;<sub>j</sub> + &tau;<sub>t</sub> + &beta; &middot; X<sub>it</sub> + &epsilon;<sub>it</sub>
                </div>
                <p>Where:</p>
                <ul>
                    <li>
                        <strong>ln(e<sub>it</sub>)</strong> &mdash; natural log of per capita
                        expenditure in category for county <em>i</em> in year <em>t</em>
                    </li>
                    <li>
                        <strong>&alpha;</strong> &mdash; intercept
                    </li>
                    <li>
                        <strong>&lambda;<sub>j</sub></strong> &mdash; fixed effects (state or
                        county, depending on specification)
                    </li>
                    <li>
                        <strong>&tau;<sub>t</sub></strong> &mdash; year fixed effects
                        (2012 omitted as reference)
                    </li>
                    <li>
                        <strong>X<sub>it</sub></strong> &mdash; vector of independent variables
                    </li>
                    <li>
                        <strong>&epsilon;<sub>it</sub></strong> &mdash; error term
                    </li>
                </ul>

                <h3>Independent variables</h3>
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Variable</th>
                            <th>Definition</th>
                            <th>Specs</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td><code>density</code></td>
                            <td>(population + employment) / urban_land_acres</td>
                            <td>All (1&ndash;6)</td>
                        </tr>
                        <tr>
                            <td><code>urban_land_acres</code></td>
                            <td>Urbanized land area in acres (time-varying: 2010 or 2020 UA vintage)</td>
                            <td>All (1&ndash;6)</td>
                        </tr>
                        <tr>
                            <td><code>property_value_per_acre</code></td>
                            <td>Owner-occupied housing value / urban_land_acres (real 2022$). Omits commercial, industrial, and rental property values.</td>
                            <td>All (1&ndash;6)</td>
                        </tr>
                        <tr>
                            <td><code>per_capita_municipal_govts</code></td>
                            <td>Municipal governments per 1,000 residents</td>
                            <td>All (1&ndash;6)</td>
                        </tr>
                        <tr>
                            <td><code>per_capita_special_districts</code></td>
                            <td>Special districts per 1,000 residents</td>
                            <td>All (1&ndash;6)</td>
                        </tr>
                        <tr>
                            <td><code>central_city</code></td>
                            <td>1 if county contains a CBSA principal city, 0 otherwise</td>
                            <td>All (1&ndash;6)</td>
                        </tr>
                        <tr>
                            <td><code>per_capita_local_tax_revenue</code></td>
                            <td>Local tax revenue per capita (real 2022$)</td>
                            <td>1&ndash;4, 6</td>
                        </tr>
                        <tr>
                            <td><code>per_capita_intergov_revenue</code></td>
                            <td>Intergovernmental revenue per capita (real 2022$)</td>
                            <td>1&ndash;4, 6</td>
                        </tr>
                        <tr>
                            <td><code>poverty_rate</code></td>
                            <td>Share of population below the poverty line</td>
                            <td>3&ndash;6</td>
                        </tr>
                        <tr>
                            <td><code>pct_under_18</code></td>
                            <td>Share of population under 18 years of age</td>
                            <td>3&ndash;6</td>
                        </tr>
                        <tr>
                            <td><code>pct_65_plus</code></td>
                            <td>Share of population aged 65 and over</td>
                            <td>3&ndash;6</td>
                        </tr>
                    </tbody>
                </table>

                <h3>Interpreting the coefficients</h3>
                <div class="callout">
                    <strong>Semi-elasticity interpretation:</strong> Because the dependent
                    variable is in natural logs and the independent variables are in levels,
                    each coefficient is a semi-elasticity. A coefficient of 0.005 on a
                    variable means that a one-unit increase in that variable is associated
                    with an approximately 0.5% increase in per capita spending, holding all
                    other variables constant. For larger effects, the exact percentage change
                    is 100 &times; (e<sup>&beta;</sup> &minus; 1).
                </div>
            </div>
        </div>

        <!-- ========================================================= -->
        <!-- SECTION 4: THE SPECIFICATION LADDER                       -->
        <!-- ========================================================= -->
        <div class="card" id="spec-ladder">
            <div class="card-header">
                <span class="section-title">4. The Specification Ladder</span>
            </div>
            <div class="card-body">
                <p>
                    Rather than reporting a single regression, we estimate six progressively
                    different specifications for each of the 12 expenditure categories
                    (72 regressions total). This &ldquo;spec ladder&rdquo; approach reveals
                    how sensitive the density&ndash;spending relationship is to modeling
                    choices and helps distinguish robust findings from specification-dependent
                    artifacts.
                </p>

                <!-- Spec 1 -->
                <div class="spec-card highlight" id="spec_1">
                    <h4>Spec 1 &mdash; Baseline (Original Paper Match)</h4>
                    <p>
                        <span class="detail-label">Fixed effects:</span>
                        State FE (13 dummies, TX omitted) + Year FE
                    </p>
                    <p>
                        <span class="detail-label">Standard errors:</span>
                        White&rsquo;s HC1 heteroscedasticity-consistent
                    </p>
                    <p>
                        <span class="detail-label">Dependent variable:</span>
                        ln(per capita expenditure), dropping zeros
                    </p>
                    <p>
                        <span class="detail-label">Controls:</span>
                        6 base variables + 2 revenue variables
                    </p>
                    <p class="motivation">
                        Purpose: Direct comparison with the original 2003 findings.
                        This is the specification closest to what Carruthers &amp;
                        Ulfarsson estimated, applied to our updated data.
                    </p>
                </div>

                <!-- Spec 2 -->
                <div class="spec-card" id="spec_2">
                    <h4>Spec 2 &mdash; County Fixed Effects</h4>
                    <p>
                        <span class="detail-label">What changed:</span>
                        Replace state FE with county FE (up to 394 dummies); switch from HC1
                        to clustered standard errors (by county).
                    </p>
                    <p>
                        <span class="detail-label">Fixed effects:</span>
                        County FE + Year FE
                    </p>
                    <p>
                        <span class="detail-label">Standard errors:</span>
                        Clustered by county
                    </p>
                    <p>
                        <span class="detail-label">Why it matters:</span>
                        County FE absorb all time-invariant county characteristics
                        (geography, institutional history, political culture). Identification
                        comes solely from within-county variation over time. If the density
                        effect disappears under county FE, the original cross-sectional
                        finding was likely driven by omitted county-level confounders rather
                        than density itself.
                    </p>
                    <p class="motivation">
                        How to interpret differences from Spec 1: A large change signals
                        that persistent county traits were confounding the state-FE
                        estimate. Clustered SEs also account for serial correlation within
                        counties.
                    </p>
                </div>

                <!-- Spec 3 -->
                <div class="spec-card" id="spec_3">
                    <h4>Spec 3 &mdash; Need/Demand Controls</h4>
                    <p>
                        <span class="detail-label">What changed:</span>
                        Add <code>poverty_rate</code>, <code>pct_under_18</code>, and
                        <code>pct_65_plus</code> as additional controls.
                    </p>
                    <p>
                        <span class="detail-label">Fixed effects:</span>
                        County FE + Year FE
                    </p>
                    <p>
                        <span class="detail-label">Standard errors:</span>
                        Clustered by county
                    </p>
                    <p>
                        <span class="detail-label">Why it matters:</span>
                        Separates cost pressure from service demand. Counties with higher
                        poverty rates or larger elderly/youth populations may spend more
                        regardless of their density. Without these controls, the density
                        coefficient may absorb demographic demand effects.
                    </p>
                    <p class="motivation">
                        How to interpret differences from Spec 2: If the density coefficient
                        changes substantially, it suggests that demographic composition
                        was partially confounding the density&ndash;spending relationship.
                    </p>
                </div>

                <!-- Spec 4 -->
                <div class="spec-card" id="spec_4">
                    <h4>Spec 4 &mdash; Zero-Inclusive (log1p)</h4>
                    <p>
                        <span class="detail-label">What changed:</span>
                        Use ln(1 + y) instead of ln(y) as the dependent variable.
                        All observations are retained, including those with zero expenditure.
                    </p>
                    <p>
                        <span class="detail-label">Fixed effects:</span>
                        County FE + Year FE
                    </p>
                    <p>
                        <span class="detail-label">Standard errors:</span>
                        Clustered by county
                    </p>
                    <p>
                        <span class="detail-label">Why it matters:</span>
                        Avoids sample selection bias from dropping zero-expenditure
                        observations. This is particularly important for categories like
                        libraries, trash collection, and other transportation, where many
                        counties report zero spending. Dropping these counties changes the
                        composition of the estimation sample and may bias results.
                    </p>
                    <p class="motivation">
                        How to interpret differences from Spec 3: Large differences indicate
                        that the zero-expenditure counties are systematically different, and
                        the ln(y) results may reflect sample selection rather than a true
                        density&ndash;spending relationship.
                    </p>
                </div>

                <!-- Spec 5 -->
                <div class="spec-card" id="spec_5">
                    <h4>Spec 5 &mdash; Revenue Exclusion</h4>
                    <p>
                        <span class="detail-label">What changed:</span>
                        Drop <code>per_capita_local_tax_revenue</code> and
                        <code>per_capita_intergov_revenue</code> from the model.
                    </p>
                    <p>
                        <span class="detail-label">Fixed effects:</span>
                        County FE + Year FE
                    </p>
                    <p>
                        <span class="detail-label">Standard errors:</span>
                        Clustered by county
                    </p>
                    <p>
                        <span class="detail-label">Why it matters:</span>
                        Revenue and expenditure are jointly determined through the budget
                        identity: a local government that collects more revenue will almost
                        mechanically spend more. Including revenue as a right-hand-side
                        control creates endogeneity bias and may absorb the very variation
                        in spending we are trying to explain. This specification tests how
                        much the density estimate depends on conditioning on revenue.
                    </p>
                    <p class="motivation">
                        How to interpret differences from Spec 3: If the density coefficient
                        changes substantially when revenue is excluded, it suggests the
                        Spec 3 estimate is partly driven by the budget identity channel
                        rather than a direct density&ndash;cost relationship.
                    </p>
                </div>

                <!-- Spec 6 -->
                <div class="spec-card" id="spec_6">
                    <h4>Spec 6 &mdash; State FE with Modern Controls</h4>
                    <p>
                        <span class="detail-label">What changed:</span>
                        Revert to state FE (like Spec 1) but include the demographic
                        controls (<code>poverty_rate</code>, <code>pct_under_18</code>,
                        <code>pct_65_plus</code>) added in Spec 3. HC1 standard errors.
                    </p>
                    <p>
                        <span class="detail-label">Fixed effects:</span>
                        State FE + Year FE
                    </p>
                    <p>
                        <span class="detail-label">Standard errors:</span>
                        HC1
                    </p>
                    <p>
                        <span class="detail-label">Why it matters:</span>
                        Shows what the original paper&rsquo;s specification would look like
                        with additional demographic controls. By comparing Spec 6 to Spec 1
                        and to Spec 3, we can distinguish whether differences between the
                        baseline and the county-FE model come from the change in fixed
                        effects or from the addition of demographic controls.
                    </p>
                    <p class="motivation">
                        How to interpret: If Spec 6 &asymp; Spec 1, the demographic controls
                        do not matter much under state FE. If Spec 6 &asymp; Spec 3, the FE
                        level does not matter much once demographics are included. If
                        Spec 6 differs from both, both channels matter.
                    </p>
                </div>

                <h3>Summary comparison</h3>
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Spec</th>
                            <th>FE</th>
                            <th>SE</th>
                            <th>DV</th>
                            <th>Revenue</th>
                            <th>Demographics</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td><strong>1</strong></td>
                            <td>State</td>
                            <td>HC1</td>
                            <td>ln(y)</td>
                            <td>Yes</td>
                            <td>No</td>
                        </tr>
                        <tr>
                            <td><strong>2</strong></td>
                            <td>County</td>
                            <td>Cluster</td>
                            <td>ln(y)</td>
                            <td>Yes</td>
                            <td>No</td>
                        </tr>
                        <tr>
                            <td><strong>3</strong></td>
                            <td>County</td>
                            <td>Cluster</td>
                            <td>ln(y)</td>
                            <td>Yes</td>
                            <td>Yes</td>
                        </tr>
                        <tr>
                            <td><strong>4</strong></td>
                            <td>County</td>
                            <td>Cluster</td>
                            <td>ln(1+y)</td>
                            <td>Yes</td>
                            <td>Yes</td>
                        </tr>
                        <tr>
                            <td><strong>5</strong></td>
                            <td>County</td>
                            <td>Cluster</td>
                            <td>ln(y)</td>
                            <td>No</td>
                            <td>Yes</td>
                        </tr>
                        <tr>
                            <td><strong>6</strong></td>
                            <td>State</td>
                            <td>HC1</td>
                            <td>ln(y)</td>
                            <td>Yes</td>
                            <td>Yes</td>
                        </tr>
                    </tbody>
                </table>
            </div>
        </div>

        <!-- ========================================================= -->
        <!-- SECTION 5: CPI DEFLATION                                  -->
        <!-- ========================================================= -->
        <div class="card" id="cpi-deflation">
            <div class="card-header">
                <span class="section-title">5. CPI Deflation</span>
            </div>
            <div class="card-body">
                <h3>Why deflation is necessary</h3>
                <p>
                    Our panel spans three Census of Governments waves: 2012, 2017, and
                    2022. Over this period, the general price level rose substantially
                    &mdash; CPI-U increased by approximately 29% from 2012 to 2022 and by
                    21% from 2017 to 2022 alone. Comparing nominal dollar amounts across
                    these years would confound real changes in service costs with general
                    inflation, biasing year fixed effects and any variable correlated with
                    the price level.
                </p>

                <h3>Method</h3>
                <p>
                    We use CPI-U annual averages from the Bureau of Labor Statistics
                    (series CUUR0000SA0) to deflate all dollar-denominated variables to
                    real 2022 dollars. The deflator for each year is:
                </p>
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Year</th>
                            <th>CPI-U Annual Average</th>
                            <th>Deflator (2022 base)</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td>2012</td>
                            <td>229.594</td>
                            <td>296.171 / 229.594 = 1.2900</td>
                        </tr>
                        <tr>
                            <td>2017</td>
                            <td>245.120</td>
                            <td>296.171 / 245.120 = 1.2083</td>
                        </tr>
                        <tr>
                            <td>2022</td>
                            <td>296.171</td>
                            <td>1.0000 (base year)</td>
                        </tr>
                    </tbody>
                </table>

                <h3>Variables deflated</h3>
                <p>
                    All expenditure amounts (12 categories), local tax revenue,
                    intergovernmental revenue, and aggregate property values are
                    multiplied by the deflator before per-capita computation. This
                    ensures that per-capita figures are in constant 2022 dollars and
                    comparable across years.
                </p>
            </div>
        </div>

        <!-- ========================================================= -->
        <!-- SECTION 6: TIME-VARYING LAND AREA                         -->
        <!-- ========================================================= -->
        <div class="card" id="land-area">
            <div class="card-header">
                <span class="section-title">6. Time-Varying Land Area</span>
            </div>
            <div class="card-body">
                <h3>The problem</h3>
                <p>
                    An earlier implementation of this replication used 2020 Urban Area
                    data for all panel years, making urban land area time-invariant. Under
                    county fixed effects (Specs 2&ndash;5), a time-invariant variable is
                    perfectly absorbed by the county dummy and contributes nothing to
                    identification. This also meant that the density variable
                    (population + employment divided by urban land area) varied over time
                    only through changes in population and employment, not through changes
                    in the built environment.
                </p>
                <p>
                    The original paper used USDA NRI data, which did vary over time
                    (1982 vs. 1992 observations of developed land).
                </p>

                <h3>The solution</h3>
                <p>
                    We assign each panel year to the nearest Census Urban Area vintage:
                </p>
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Panel Year</th>
                            <th>UA Vintage Used</th>
                            <th>Source File</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td>2012</td>
                            <td>2010</td>
                            <td>UA-County Relationship File (2010 Census)</td>
                        </tr>
                        <tr>
                            <td>2017</td>
                            <td>2010</td>
                            <td>UA-County Relationship File (2010 Census)</td>
                        </tr>
                        <tr>
                            <td>2022</td>
                            <td>2020</td>
                            <td>UA-County Relationship File (2020 Census)</td>
                        </tr>
                    </tbody>
                </table>
                <p>
                    This gives meaningful within-county variation in urban land area for
                    counties observed in both 2010 and 2020 UA vintages. In turn, the
                    density variable varies over time through both numerator changes
                    (population and employment) and denominator changes (urban land area),
                    as in the original study.
                </p>
            </div>
        </div>

        <!-- ========================================================= -->
        <!-- SECTION 7: DATA SOURCES                                   -->
        <!-- ========================================================= -->
        <div class="card" id="data-sources">
            <div class="card-header">
                <span class="section-title">7. Data Sources</span>
            </div>
            <div class="card-body">
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Variable</th>
                            <th>Source</th>
                            <th>API / File Details</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td>Population</td>
                            <td>ACS 5-Year Estimates</td>
                            <td>API variable <code>B01003_001E</code></td>
                        </tr>
                        <tr>
                            <td>Aggregate property value</td>
                            <td>ACS 5-Year Estimates</td>
                            <td>API variable <code>B25082_001E</code></td>
                        </tr>
                        <tr>
                            <td>Poverty rate</td>
                            <td>ACS 5-Year Estimates</td>
                            <td>API variables <code>B17001_001E</code>, <code>B17001_002E</code></td>
                        </tr>
                        <tr>
                            <td>Age composition (under 18)</td>
                            <td>ACS 5-Year Estimates</td>
                            <td>API variable <code>B09001_001E</code></td>
                        </tr>
                        <tr>
                            <td>Age composition (65+)</td>
                            <td>ACS 5-Year Estimates</td>
                            <td>API variables <code>B01001_020E</code>&ndash;<code>B01001_025E</code>, <code>B01001_044E</code>&ndash;<code>B01001_049E</code></td>
                        </tr>
                        <tr>
                            <td>Employment</td>
                            <td>County Business Patterns</td>
                            <td>API variable <code>EMP</code></td>
                        </tr>
                        <tr>
                            <td>Expenditures (12 categories)</td>
                            <td>Census of Governments Finance</td>
                            <td>Bulk fixed-width Individual Unit files (2012, 2017, 2022)</td>
                        </tr>
                        <tr>
                            <td>Revenue (tax + intergovernmental)</td>
                            <td>Census of Governments Finance</td>
                            <td>Same Individual Unit files</td>
                        </tr>
                        <tr>
                            <td>Government counts (municipal, special districts)</td>
                            <td>Census of Governments Organization</td>
                            <td>Excel files (Govt_Units_YYYY_Final.xlsx)</td>
                        </tr>
                        <tr>
                            <td>Urban land area</td>
                            <td>Census Urban Area&ndash;County Relationship</td>
                            <td>2010 + 2020 UA-County files</td>
                        </tr>
                        <tr>
                            <td>Total land area</td>
                            <td>Census Gazetteer</td>
                            <td>2010 + 2020 national county files</td>
                        </tr>
                        <tr>
                            <td>Metropolitan classification</td>
                            <td>CBSA Delineation</td>
                            <td>OMB CBSA delineation Excel file</td>
                        </tr>
                    </tbody>
                </table>
                <p>
                    All Census API calls use the Census Bureau&rsquo;s public REST API for
                    ACS 5-Year and CBP data. Census of Governments files are downloaded as
                    bulk fixed-width or Excel archives directly from the Census Bureau
                    website.
                </p>
            </div>
        </div>

        <!-- ========================================================= -->
        <!-- SECTION 8: KNOWN LIMITATIONS                              -->
        <!-- ========================================================= -->
        <div class="card" id="limitations">
            <div class="card-header">
                <span class="section-title">8. Known Limitations</span>
            </div>
            <div class="card-body">
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Issue</th>
                            <th>Details</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td><strong>Property values</strong></td>
                            <td>
                                ACS reports self-reported market value of owner-occupied housing,
                                whereas the original paper used assessed property values. These
                                measures may differ systematically, especially in states with
                                assessment caps or freezes.
                            </td>
                        </tr>
                        <tr>
                            <td><strong>Employment measure</strong></td>
                            <td>
                                County Business Patterns reports employment for a single
                                reference week in March, whereas the original study likely used
                                annual average employment. Seasonal variation may introduce
                                noise.
                            </td>
                        </tr>
                        <tr>
                            <td><strong>Urban land definition</strong></td>
                            <td>
                                Census Urban Area boundaries are based on population density
                                thresholds, while the original used USDA NRI satellite-based
                                developed land classification. The two methods may classify
                                land differently, especially at the urban fringe.
                            </td>
                        </tr>
                        <tr>
                            <td><strong>Short panel</strong></td>
                            <td>
                                T=3 is still a short panel. County fixed effects identification
                                relies on limited within-county variation across just three
                                time periods (2012, 2017, 2022). This constrains statistical
                                power, especially for slow-moving variables like density.
                            </td>
                        </tr>
                        <tr>
                            <td><strong>Revenue endogeneity</strong></td>
                            <td>
                                Per capita local tax revenue and intergovernmental revenue are
                                jointly determined with expenditure through the local government
                                budget identity. Spec 5 addresses this by excluding revenue
                                controls, but this is not a full solution (e.g., instrumental
                                variables are not employed).
                            </td>
                        </tr>
                        <tr>
                            <td><strong>No causal identification</strong></td>
                            <td>
                                All results are conditional correlations, not causal estimates.
                                There is no instrumental variable, regression discontinuity, or
                                difference-in-differences design that would warrant causal
                                interpretation. Language throughout uses &ldquo;associated
                                with&rdquo; rather than &ldquo;causes&rdquo; or
                                &ldquo;reduces.&rdquo;
                            </td>
                        </tr>
                        <tr>
                            <td><strong>Static metro definitions</strong></td>
                            <td>
                                Counties classified as metropolitan using 2023 CBSA delineations,
                                applied uniformly to all panel years. Counties that gained or lost
                                metropolitan status between 2012 and 2022 are not reclassified.
                                Results are conditional on this static sample definition.
                            </td>
                        </tr>
                        <tr>
                            <td><strong>Sample differences</strong></td>
                            <td>
                                The county sample uses 2023 CBSA delineations
                                and yields approximately 394 metropolitan counties, compared to
                                the original study&rsquo;s 283 counties under 1990s metropolitan
                                area definitions. Direct coefficient comparisons should be
                                interpreted with this sample difference in mind.
                            </td>
                        </tr>
                    </tbody>
                </table>
            </div>
        </div>

        <!-- ========================================================= -->
        <!-- SECTION 9: ROBUSTNESS CHECKS                              -->
        <!-- ========================================================= -->
        <div class="card" id="robustness-checks">
            <div class="card-header">
                <span class="section-title">9. Robustness Checks</span>
            </div>
            <div class="card-body">
                <p>
                    To assess the sensitivity of our main findings, we re-estimate two
                    key specifications (Spec 1: state FE + HC1, and Spec 3: county FE +
                    clustered SEs + demographic controls) on four expenditure categories
                    that are central to the sprawl&ndash;cost debate: Total Direct
                    expenditure, Roadways, Sewerage, and Police Protection. Each check
                    modifies the sample or a key variable to test whether the density
                    coefficient is robust to the change.
                </p>

                <h3>The four checks</h3>
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Check</th>
                            <th>Description</th>
                            <th>Purpose</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td><strong>Balanced panel</strong></td>
                            <td>Restrict the sample to counties present in all three panel years (2012, 2017, 2022).</td>
                            <td>Ensures that composition changes in the unbalanced panel do not drive results.</td>
                        </tr>
                        <tr>
                            <td><strong>Minimum urban land threshold</strong></td>
                            <td>Exclude counties with fewer than 640 urban acres (1 square mile).</td>
                            <td>Removes counties whose density measure may be noisy due to very small urban footprints.</td>
                        </tr>
                        <tr>
                            <td><strong>Winsorized density</strong></td>
                            <td>Winsorize the density variable at the 1st and 99th percentiles.</td>
                            <td>Tests whether extreme density outliers are driving the estimated relationship.</td>
                        </tr>
                        <tr>
                            <td><strong>Static UA vintage</strong></td>
                            <td>Use 2020 Urban Area boundaries for all panel years, making urban land area time-invariant.</td>
                            <td>Tests whether results depend on the time-varying land area assignment described in Section 6.</td>
                        </tr>
                    </tbody>
                </table>

                <h3>Interpretation</h3>
                <p>
                    Each check produces 8 regressions (4 categories &times; 2 specs).
                    If the density coefficient retains a similar sign, magnitude, and
                    significance level across checks, the finding is considered robust.
                    If a check substantially alters the coefficient, it signals sensitivity
                    to that particular modeling choice and warrants further investigation.
                </p>
                <p>
                    Full robustness results are available in the
                    <a href="dashboard.html#robustness-section">dashboard robustness section</a>,
                    which provides an interactive table with coefficient estimates,
                    standard errors, and p-values for each check.
                </p>
            </div>
        </div>

    </main>
</div>

<!-- ===== FOOTER ===== -->
<div class="footer">
    Urban Sprawl Replication Project &mdash; Methodology Reference &mdash;
    Replication of Carruthers &amp; Ulfarsson (2003)
    &mdash; Data: 2012, 2017, &amp; 2022 Census of Governments
    <br>
    Built with <a href="https://claude.ai/claude-code" style="color:var(--ink-muted);text-decoration:underline;">Claude Code</a> and curiosity
</div>

<!-- ===== INLINE SCRIPT: Smooth scroll + Active sidebar ===== -->
<script>
(function() {
    var links = document.querySelectorAll('.sidebar ul li a');
    var sections = [];

    // Collect section elements
    links.forEach(function(link) {
        var id = link.getAttribute('href').replace('#', '');
        var el = document.getElementById(id);
        if (el) sections.push({ id: id, el: el, link: link });
    });

    // Smooth scroll on click
    links.forEach(function(link) {
        link.addEventListener('click', function(e) {
            var id = this.getAttribute('href').replace('#', '');
            var target = document.getElementById(id);
            if (target) {
                e.preventDefault();
                target.scrollIntoView({ behavior: 'smooth', block: 'start' });
                history.pushState(null, '', '#' + id);
            }
        });
    });

    // Highlight active sidebar link on scroll
    function updateActive() {
        var scrollPos = window.scrollY + 120;
        var current = null;
        for (var i = 0; i < sections.length; i++) {
            if (sections[i].el.offsetTop <= scrollPos) {
                current = sections[i];
            }
        }
        links.forEach(function(l) { l.classList.remove('active'); });
        if (current) current.link.classList.add('active');
    }

    window.addEventListener('scroll', updateActive, { passive: true });
    updateActive();
})();
</script>

</body>
</html>"""
