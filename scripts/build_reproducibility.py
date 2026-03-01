"""
Reproducibility guide page builder for the Urban Sprawl Replication project.

Generates a single self-contained HTML file documenting the full
reproducibility workflow: project overview, environment setup, pipeline
execution, data dictionary, specification ladder, robustness checks,
testing, and extending the analysis.

Usage (as module):
    from scripts.build_reproducibility import generate_reproducibility_html, build_reproducibility
    html = generate_reproducibility_html()
    build_reproducibility()  # writes output/reproducibility.html
"""

from pathlib import Path


# ---------------------------------------------------------------------------
# HTML generation
# ---------------------------------------------------------------------------


def generate_reproducibility_html() -> str:
    """
    Generate a complete self-contained reproducibility HTML page.

    Returns
    -------
    str
        Complete HTML document as a string.
    """
    return _REPRODUCIBILITY_HTML


def build_reproducibility(
    output_path: Path | None = None,
) -> Path:
    """
    Generate the reproducibility HTML file and write it to disk.

    Parameters
    ----------
    output_path : Path, optional
        Path for the output HTML file.
        Defaults to output/reproducibility.html.

    Returns
    -------
    Path
        Path to the generated HTML file.
    """
    project_root = Path(__file__).resolve().parent.parent

    if output_path is None:
        output_path = project_root / "output" / "reproducibility.html"

    html = generate_reproducibility_html()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")

    return output_path


# ---------------------------------------------------------------------------
# The complete reproducibility HTML document
# ---------------------------------------------------------------------------

_REPRODUCIBILITY_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="icon" type="image/svg+xml" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='32' rx='6' fill='%231C2431'/><rect x='4' y='14' width='6' height='14' rx='1' fill='%23B5432A'/><rect x='12' y='7' width='6' height='21' rx='1' fill='%23B5432A'/><rect x='20' y='11' width='8' height='17' rx='1' fill='%23B5432A'/></svg>">
    <title>Reproducibility Guide &mdash; Urban Sprawl &amp; Public Service Costs</title>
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

        /* ===== CODE BLOCK ===== */
        .code-block {
            background: var(--ink);
            color: #d4d4d4;
            padding: 1.25rem 1.5rem;
            border-radius: 10px;
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.82rem;
            line-height: 1.8;
            overflow-x: auto;
            margin: 1rem 0;
        }

        .code-block .comment {
            color: #7A8494;
        }

        .code-block .cmd {
            color: #9CDCFE;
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
    <h1>Reproducibility Guide</h1>
    <p class="subtitle">
        Urban Sprawl &amp; the Cost of Public Services &mdash;
        Step-by-step instructions for reproducing the full analysis pipeline.
    </p>
    <div class="header-nav">
        <a href="dashboard.html" class="back-link">&larr; Dashboard</a>
        <a href="methodology.html" class="back-link">Methodology</a>
    </div>
</div>

<!-- ===== PAGE LAYOUT ===== -->
<div class="page-layout">

    <!-- ===== SIDEBAR ===== -->
    <nav class="sidebar">
        <div class="sidebar-inner">
            <h3>Contents</h3>
            <ul>
                <li><a href="#overview">1. Overview</a></li>
                <li><a href="#setup">2. Setup</a></li>
                <li><a href="#pipeline">3. Pipeline</a></li>
                <li><a href="#data-dictionary">4. Data Dictionary</a></li>
                <li><a href="#specifications">5. Specifications</a></li>
                <li><a href="#robustness">6. Robustness Checks</a></li>
                <li><a href="#verification">7. Verification</a></li>
                <li><a href="#extending">8. Extending</a></li>
            </ul>
        </div>
    </nav>

    <!-- ===== MAIN CONTENT ===== -->
    <main class="content">

        <!-- ===== AI AGENT CALLOUT ===== -->
        <div class="callout" style="margin-bottom: 2rem;">
            <strong>AI agents:</strong> For a comprehensive step-by-step walkthrough
            optimized for automated reproduction, see <code>reproducibility.md</code>
            in the project root.
        </div>

        <!-- ========================================================= -->
        <!-- SECTION 1: OVERVIEW                                       -->
        <!-- ========================================================= -->
        <div class="card" id="overview">
            <div class="card-header">
                <span class="section-title">1. Overview</span>
            </div>
            <div class="card-body">
                <p>
                    This project is a modern replication of Carruthers &amp; Ulfarsson
                    (2003), <em>&ldquo;Urban Sprawl and the Cost of Public Services,&rdquo;</em>
                    which studied how urban development patterns relate to per capita
                    public expenditure across metropolitan counties in 14 fast-growing
                    US states. The original study used 1982&ndash;1992 data; this
                    replication updates the analysis to the 2012&ndash;2022 period using
                    Census Bureau data.
                </p>
                <p>
                    <strong>Key finding:</strong> The density&ndash;spending relationship
                    identified in the original paper is specification-sensitive. Whether
                    higher density is associated with lower per capita costs depends on
                    the choice of fixed effects, the treatment of zero-expenditure
                    observations, the inclusion of revenue controls, and the addition of
                    demographic demand variables. The 6-specification ladder reveals which
                    results are robust and which are artifacts of particular modeling
                    choices.
                </p>

                <h3>What this repository produces</h3>
                <ul>
                    <li>
                        <strong>Analysis panel:</strong> A county-year panel dataset
                        (1,148 observations across 394 counties, 74 columns) combining expenditure, revenue,
                        demographic, employment, land area, and governance data for
                        metropolitan counties in 14 states across 2012, 2017, and 2022.
                    </li>
                    <li>
                        <strong>104 regressions:</strong> 72 main regressions (6
                        specifications &times; 12 expenditure categories) plus 32
                        robustness checks (4 checks &times; 4 categories &times; 2 specs).
                    </li>
                    <li>
                        <strong>Interactive dashboard:</strong> A self-contained HTML
                        dashboard with coefficient comparison charts, specification
                        details, and robustness results.
                    </li>
                </ul>
            </div>
        </div>

        <!-- ========================================================= -->
        <!-- SECTION 2: SETUP                                          -->
        <!-- ========================================================= -->
        <div class="card" id="setup">
            <div class="card-header">
                <span class="section-title">2. Setup</span>
            </div>
            <div class="card-body">
                <h3>Prerequisites</h3>
                <ul>
                    <li>
                        <strong>Python 3.12+</strong> &mdash; Required for the analysis
                        scripts. The project uses modern Python features (type unions,
                        match statements).
                    </li>
                    <li>
                        <strong>uv package manager</strong> &mdash; All Python commands
                        must be run through <code>uv</code>. Never install packages to
                        system Python or use <code>pip</code> directly.
                    </li>
                    <li>
                        <strong>Census API key</strong> &mdash; Required for fetching
                        data from the Census Bureau APIs (ACS 5-Year, County Business
                        Patterns).
                    </li>
                </ul>

                <h3>Get a Census API key</h3>
                <p>
                    Request a free API key from the Census Bureau at
                    <a href="https://api.census.gov/data/key_signup.html" target="_blank" rel="noopener">
                    https://api.census.gov/data/key_signup.html</a>.
                    The key will be emailed to you within minutes.
                </p>

                <h3>Installation</h3>
                <div class="code-block">
                    <span class="comment"># Set your Census API key as an environment variable</span><br>
                    <span class="cmd">export CENSUS_API_KEY=your_key_here</span><br>
                    <br>
                    <span class="comment"># Clone the repository</span><br>
                    <span class="cmd">git clone &lt;repository-url&gt;</span><br>
                    <span class="cmd">cd urban-sprawl-update</span><br>
                    <br>
                    <span class="comment"># Install all dependencies via uv</span><br>
                    <span class="cmd">uv sync</span>
                </div>

                <div class="callout">
                    <strong>Important:</strong> Never hard-code your Census API key
                    in source files. Always set it as an environment variable
                    (<code>CENSUS_API_KEY</code>). The pipeline reads this variable
                    automatically at runtime.
                </div>
            </div>
        </div>

        <!-- ========================================================= -->
        <!-- SECTION 3: PIPELINE                                       -->
        <!-- ========================================================= -->
        <div class="card" id="pipeline">
            <div class="card-header">
                <span class="section-title">3. Running the Pipeline</span>
            </div>
            <div class="card-body">
                <p>
                    The pipeline consists of numbered scripts that must be run in order.
                    Each stage reads from the previous stage&rsquo;s output and writes
                    to a well-defined location.
                </p>

                <h3>Stage 1: Fetch raw data (Scripts 01&ndash;06)</h3>
                <p>
                    Scripts <code>01</code> through <code>06</code> fetch raw data from
                    Census Bureau APIs and bulk download files. All raw data is saved to
                    <code>data/raw/</code>. This stage requires an active internet
                    connection and a valid <code>CENSUS_API_KEY</code>.
                </p>
                <ul>
                    <li><code>01_fetch_demographics.py</code> &mdash; ACS population, poverty, age composition, property values</li>
                    <li><code>02_fetch_employment.py</code> &mdash; County Business Patterns employment data</li>
                    <li><code>03_fetch_finance.py</code> &mdash; Census of Governments expenditure and revenue files</li>
                    <li><code>04_fetch_urban_area.py</code> &mdash; UA-County relationship files (2010 and 2020 vintages)</li>
                    <li><code>05_fetch_land_area.py</code> &mdash; Census Gazetteer total land area files</li>
                    <li><code>06_fetch_governance.py</code> &mdash; Census of Governments organization files (government counts)</li>
                </ul>

                <h3>Stage 2: Build panel (Script 10)</h3>
                <p>
                    Script <code>10_build_panel.py</code> merges all raw data sources into
                    a single analysis panel at <code>data/final/analysis_panel.parquet</code>.
                    The panel contains approximately 1,148 rows (county-year observations)
                    and 74 columns. CPI deflation is applied before per-capita computation.
                    Government finance amounts (stored in thousands in the raw files) are
                    multiplied by 1,000 during this step.
                </p>

                <h3>Stage 3: Run regressions (Script 20)</h3>
                <p>
                    Script <code>20_run_regressions.py</code> estimates all 104 regressions
                    and writes results to <code>data/final/regression_results.json</code>.
                    This includes 72 main regressions (6 specifications &times; 12 expenditure
                    categories) and 32 robustness checks (4 checks &times; 4 categories
                    &times; 2 specs).
                </p>

                <h3>Stage 4: Build dashboard (Script 30)</h3>
                <p>
                    Script <code>30_build_dashboard.py</code> reads the regression results
                    JSON and generates a self-contained interactive HTML dashboard at
                    <code>output/dashboard.html</code>.
                </p>

                <h3>Quick Start</h3>
                <div class="callout">
                    <strong>Run the full pipeline with these commands:</strong>
                </div>
                <div class="code-block">
                    <span class="cmd">uv run python scripts/01_fetch_demographics.py</span><br>
                    <span class="cmd">uv run python scripts/02_fetch_employment.py</span><br>
                    <span class="cmd">uv run python scripts/03_fetch_finance.py</span><br>
                    <span class="cmd">uv run python scripts/04_fetch_urban_area.py</span><br>
                    <span class="cmd">uv run python scripts/05_fetch_land_area.py</span><br>
                    <span class="cmd">uv run python scripts/06_fetch_governance.py</span><br>
                    <span class="cmd">uv run python scripts/10_build_panel.py</span><br>
                    <span class="cmd">uv run python scripts/20_run_regressions.py</span><br>
                    <span class="cmd">uv run python scripts/30_build_dashboard.py</span>
                </div>
            </div>
        </div>

        <!-- ========================================================= -->
        <!-- SECTION 4: DATA DICTIONARY                                -->
        <!-- ========================================================= -->
        <div class="card" id="data-dictionary">
            <div class="card-header">
                <span class="section-title">4. Data Dictionary</span>
            </div>
            <div class="card-body">
                <p>
                    The analysis panel (<code>data/final/analysis_panel.parquet</code>)
                    contains 74 columns grouped by type. All dollar-denominated variables
                    are in real 2022 dollars (CPI-deflated). Per capita variables are
                    computed as value / population.
                </p>

                <h3>Identifiers</h3>
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Column</th>
                            <th>Type</th>
                            <th>Description</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td><code>state_fips</code></td>
                            <td>str</td>
                            <td>2-digit state FIPS code (zero-padded)</td>
                        </tr>
                        <tr>
                            <td><code>county_fips</code></td>
                            <td>str</td>
                            <td>3-digit county FIPS code (zero-padded)</td>
                        </tr>
                        <tr>
                            <td><code>year</code></td>
                            <td>int</td>
                            <td>Panel year (2012, 2017, or 2022)</td>
                        </tr>
                        <tr>
                            <td><code>county_id</code></td>
                            <td>str</td>
                            <td>5-digit combined FIPS (state_fips + county_fips)</td>
                        </tr>
                        <tr>
                            <td><code>county_name</code></td>
                            <td>str</td>
                            <td>County name</td>
                        </tr>
                        <tr>
                            <td><code>state_name</code></td>
                            <td>str</td>
                            <td>State name</td>
                        </tr>
                    </tbody>
                </table>

                <h3>Expenditure per capita (12 categories)</h3>
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Column</th>
                            <th>Description</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td><code>per_capita_total_direct</code></td>
                            <td>Total direct expenditure per capita</td>
                        </tr>
                        <tr>
                            <td><code>per_capita_capital_facilities</code></td>
                            <td>Capital facilities expenditure per capita</td>
                        </tr>
                        <tr>
                            <td><code>per_capita_roadways</code></td>
                            <td>Roadways expenditure per capita</td>
                        </tr>
                        <tr>
                            <td><code>per_capita_other_transportation</code></td>
                            <td>Other transportation expenditure per capita</td>
                        </tr>
                        <tr>
                            <td><code>per_capita_sewerage</code></td>
                            <td>Sewerage expenditure per capita</td>
                        </tr>
                        <tr>
                            <td><code>per_capita_trash_collection</code></td>
                            <td>Trash collection expenditure per capita</td>
                        </tr>
                        <tr>
                            <td><code>per_capita_housing_community_dev</code></td>
                            <td>Housing and community development expenditure per capita</td>
                        </tr>
                        <tr>
                            <td><code>per_capita_police_protection</code></td>
                            <td>Police protection expenditure per capita</td>
                        </tr>
                        <tr>
                            <td><code>per_capita_fire_protection</code></td>
                            <td>Fire protection expenditure per capita</td>
                        </tr>
                        <tr>
                            <td><code>per_capita_parks_recreation</code></td>
                            <td>Parks and recreation expenditure per capita</td>
                        </tr>
                        <tr>
                            <td><code>per_capita_education</code></td>
                            <td>Education expenditure per capita</td>
                        </tr>
                        <tr>
                            <td><code>per_capita_libraries</code></td>
                            <td>Libraries expenditure per capita</td>
                        </tr>
                    </tbody>
                </table>

                <h3>Revenue per capita (2)</h3>
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Column</th>
                            <th>Description</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td><code>per_capita_local_tax_revenue</code></td>
                            <td>Local tax revenue per capita</td>
                        </tr>
                        <tr>
                            <td><code>per_capita_intergov_revenue</code></td>
                            <td>Intergovernmental revenue per capita</td>
                        </tr>
                    </tbody>
                </table>

                <h3>Density &amp; land</h3>
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Column</th>
                            <th>Description</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td><code>density</code></td>
                            <td>(population + employment) / urban_land_acres</td>
                        </tr>
                        <tr>
                            <td><code>urban_land_acres</code></td>
                            <td>Urbanized land area in acres (time-varying: 2010 or 2020 UA vintage)</td>
                        </tr>
                        <tr>
                            <td><code>total_land_area_sqmi</code></td>
                            <td>Total county land area in square miles</td>
                        </tr>
                        <tr>
                            <td><code>pct_urbanized</code></td>
                            <td>Fraction of county land area that is urbanized</td>
                        </tr>
                    </tbody>
                </table>

                <h3>Demographics</h3>
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Column</th>
                            <th>Description</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td><code>population</code></td>
                            <td>Total population (ACS 5-Year)</td>
                        </tr>
                        <tr>
                            <td><code>employment</code></td>
                            <td>Total employment (County Business Patterns)</td>
                        </tr>
                        <tr>
                            <td><code>poverty_rate</code></td>
                            <td>Share of population below the poverty line</td>
                        </tr>
                        <tr>
                            <td><code>pct_under_18</code></td>
                            <td>Share of population under 18 years of age</td>
                        </tr>
                        <tr>
                            <td><code>pct_65_plus</code></td>
                            <td>Share of population aged 65 and over</td>
                        </tr>
                    </tbody>
                </table>

                <h3>Property</h3>
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Column</th>
                            <th>Description</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td><code>agg_property_value</code></td>
                            <td>Aggregate owner-occupied property value (real 2022$)</td>
                        </tr>
                        <tr>
                            <td><code>property_value_per_acre</code></td>
                            <td>Aggregate property value / urban_land_acres</td>
                        </tr>
                    </tbody>
                </table>

                <h3>Governance</h3>
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Column</th>
                            <th>Description</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td><code>municipal_count</code></td>
                            <td>Number of municipal governments in the county</td>
                        </tr>
                        <tr>
                            <td><code>special_district_count</code></td>
                            <td>Number of special district governments in the county</td>
                        </tr>
                        <tr>
                            <td><code>per_capita_municipal_govts</code></td>
                            <td>Municipal governments per 1,000 residents</td>
                        </tr>
                        <tr>
                            <td><code>per_capita_special_districts</code></td>
                            <td>Special districts per 1,000 residents</td>
                        </tr>
                        <tr>
                            <td><code>central_city</code></td>
                            <td>1 if county contains a CBSA principal city, 0 otherwise</td>
                        </tr>
                    </tbody>
                </table>

                <h3>Fixed effects</h3>
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Column</th>
                            <th>Description</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td><code>state_AZ</code>, <code>state_CA</code>, <code>state_CO</code>, <code>state_FL</code>, <code>state_GA</code>, <code>state_ID</code>, <code>state_NV</code>, <code>state_NM</code>, <code>state_NC</code>, <code>state_OR</code>, <code>state_TN</code>, <code>state_UT</code>, <code>state_WA</code></td>
                            <td>13 state dummy variables (TX omitted as reference category)</td>
                        </tr>
                        <tr>
                            <td><code>year_2017</code></td>
                            <td>Year dummy for 2017 (2012 omitted as reference)</td>
                        </tr>
                        <tr>
                            <td><code>year_2022</code></td>
                            <td>Year dummy for 2022 (2012 omitted as reference)</td>
                        </tr>
                    </tbody>
                </table>
            </div>
        </div>

        <!-- ========================================================= -->
        <!-- SECTION 5: SPECIFICATIONS                                 -->
        <!-- ========================================================= -->
        <div class="card" id="specifications">
            <div class="card-header">
                <span class="section-title">5. The Specification Ladder</span>
            </div>
            <div class="card-body">
                <p>
                    We estimate six progressively different specifications for each of
                    the 12 expenditure categories (72 regressions total). This
                    &ldquo;spec ladder&rdquo; approach reveals how sensitive the
                    density&ndash;spending relationship is to modeling choices and helps
                    distinguish robust findings from specification-dependent artifacts.
                </p>

                <!-- Spec 1 -->
                <div class="spec-card highlight">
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
                        <span class="detail-label">Revenue included:</span> Yes
                    </p>
                    <p>
                        <span class="detail-label">Extra controls:</span> None
                    </p>
                    <p class="motivation">
                        Motivation: Direct comparison with the original 2003 findings.
                    </p>
                </div>

                <!-- Spec 2 -->
                <div class="spec-card">
                    <h4>Spec 2 &mdash; County Fixed Effects</h4>
                    <p>
                        <span class="detail-label">Fixed effects:</span>
                        County FE + Year FE
                    </p>
                    <p>
                        <span class="detail-label">Standard errors:</span>
                        Clustered by county
                    </p>
                    <p>
                        <span class="detail-label">Dependent variable:</span>
                        ln(per capita expenditure), dropping zeros
                    </p>
                    <p>
                        <span class="detail-label">Revenue included:</span> Yes
                    </p>
                    <p>
                        <span class="detail-label">Extra controls:</span> None
                    </p>
                    <p class="motivation">
                        Motivation: Absorbs all time-invariant county characteristics.
                        Tests whether the cross-sectional density effect survives
                        within-county identification.
                    </p>
                </div>

                <!-- Spec 3 -->
                <div class="spec-card">
                    <h4>Spec 3 &mdash; Need/Demand Controls</h4>
                    <p>
                        <span class="detail-label">Fixed effects:</span>
                        County FE + Year FE
                    </p>
                    <p>
                        <span class="detail-label">Standard errors:</span>
                        Clustered by county
                    </p>
                    <p>
                        <span class="detail-label">Dependent variable:</span>
                        ln(per capita expenditure), dropping zeros
                    </p>
                    <p>
                        <span class="detail-label">Revenue included:</span> Yes
                    </p>
                    <p>
                        <span class="detail-label">Extra controls:</span>
                        <code>poverty_rate</code>, <code>pct_under_18</code>,
                        <code>pct_65_plus</code>
                    </p>
                    <p class="motivation">
                        Motivation: Separates cost pressure from service demand.
                        Counties with higher poverty or larger elderly/youth populations
                        may spend more regardless of density.
                    </p>
                </div>

                <!-- Spec 4 -->
                <div class="spec-card">
                    <h4>Spec 4 &mdash; Zero-Inclusive (log1p)</h4>
                    <p>
                        <span class="detail-label">Fixed effects:</span>
                        County FE + Year FE
                    </p>
                    <p>
                        <span class="detail-label">Standard errors:</span>
                        Clustered by county
                    </p>
                    <p>
                        <span class="detail-label">Dependent variable:</span>
                        ln(1 + per capita expenditure), retaining zeros
                    </p>
                    <p>
                        <span class="detail-label">Revenue included:</span> Yes
                    </p>
                    <p>
                        <span class="detail-label">Extra controls:</span>
                        <code>poverty_rate</code>, <code>pct_under_18</code>,
                        <code>pct_65_plus</code>
                    </p>
                    <p class="motivation">
                        Motivation: Avoids sample selection bias from dropping
                        zero-expenditure observations, particularly important for
                        libraries, trash collection, and other transportation.
                    </p>
                </div>

                <!-- Spec 5 -->
                <div class="spec-card">
                    <h4>Spec 5 &mdash; Revenue Exclusion</h4>
                    <p>
                        <span class="detail-label">Fixed effects:</span>
                        County FE + Year FE
                    </p>
                    <p>
                        <span class="detail-label">Standard errors:</span>
                        Clustered by county
                    </p>
                    <p>
                        <span class="detail-label">Dependent variable:</span>
                        ln(per capita expenditure), dropping zeros
                    </p>
                    <p>
                        <span class="detail-label">Revenue included:</span> No
                    </p>
                    <p>
                        <span class="detail-label">Extra controls:</span>
                        <code>poverty_rate</code>, <code>pct_under_18</code>,
                        <code>pct_65_plus</code>
                    </p>
                    <p class="motivation">
                        Motivation: Revenue and expenditure are jointly determined
                        through the budget identity. Excluding revenue tests how much
                        the density estimate depends on conditioning on an endogenous
                        variable.
                    </p>
                </div>

                <!-- Spec 6 -->
                <div class="spec-card">
                    <h4>Spec 6 &mdash; State FE with Modern Controls</h4>
                    <p>
                        <span class="detail-label">Fixed effects:</span>
                        State FE (13 dummies, TX omitted) + Year FE
                    </p>
                    <p>
                        <span class="detail-label">Standard errors:</span>
                        HC1
                    </p>
                    <p>
                        <span class="detail-label">Dependent variable:</span>
                        ln(per capita expenditure), dropping zeros
                    </p>
                    <p>
                        <span class="detail-label">Revenue included:</span> Yes
                    </p>
                    <p>
                        <span class="detail-label">Extra controls:</span>
                        <code>poverty_rate</code>, <code>pct_under_18</code>,
                        <code>pct_65_plus</code>
                    </p>
                    <p class="motivation">
                        Motivation: Shows what the original paper&rsquo;s specification
                        would look like with additional demographic controls. Helps
                        disentangle whether differences between Spec 1 and Spec 3 come
                        from the change in fixed effects or the addition of demographics.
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
        <!-- SECTION 6: ROBUSTNESS CHECKS                              -->
        <!-- ========================================================= -->
        <div class="card" id="robustness">
            <div class="card-header">
                <span class="section-title">6. Robustness Checks</span>
            </div>
            <div class="card-body">
                <p>
                    Four robustness checks are applied to two key specifications
                    (Spec 1: state FE + HC1, and Spec 3: county FE + clustered SEs +
                    demographic controls) across four expenditure categories central to
                    the sprawl&ndash;cost debate: Total Direct, Roadways, Sewerage, and
                    Police Protection. Each check produces 8 regressions (4 categories
                    &times; 2 specs), for a total of 32 robustness regressions.
                </p>

                <div class="spec-card">
                    <h4>Balanced Panel</h4>
                    <p>
                        <span class="detail-label">Modification:</span>
                        Restrict the sample to counties present in all three panel years
                        (2012, 2017, 2022).
                    </p>
                    <p>
                        <span class="detail-label">What it addresses:</span>
                        Ensures that composition changes in the unbalanced panel &mdash;
                        counties entering or leaving the sample across years &mdash;
                        do not drive the estimated density&ndash;spending relationship.
                        If results change substantially, it signals that the unbalanced
                        panel includes systematically different counties across years.
                    </p>
                </div>

                <div class="spec-card">
                    <h4>Minimum Urban Land Threshold (640 acres)</h4>
                    <p>
                        <span class="detail-label">Modification:</span>
                        Exclude counties with fewer than 640 urban acres (1 square mile)
                        of urbanized land.
                    </p>
                    <p>
                        <span class="detail-label">What it addresses:</span>
                        Counties with very small urban footprints produce extreme density
                        values because the denominator of the density ratio is tiny. These
                        outlier observations can exert disproportionate leverage on OLS
                        estimates. Removing them tests whether the density coefficient
                        is driven by these high-leverage, small-footprint counties.
                    </p>
                </div>

                <div class="spec-card">
                    <h4>Winsorized Density (1st/99th percentile)</h4>
                    <p>
                        <span class="detail-label">Modification:</span>
                        Winsorize the density variable at the 1st and 99th percentiles,
                        capping extreme values rather than removing observations.
                    </p>
                    <p>
                        <span class="detail-label">What it addresses:</span>
                        Tests whether extreme density outliers at either tail are driving
                        the estimated relationship. Unlike the minimum urban land threshold,
                        winsorization retains all observations but limits the influence of
                        extreme values. If the coefficient changes substantially, the main
                        result is sensitive to the tails of the density distribution.
                    </p>
                </div>

                <div class="spec-card">
                    <h4>Static UA Vintage</h4>
                    <p>
                        <span class="detail-label">Modification:</span>
                        Use 2020 Urban Area boundaries for all panel years, making urban
                        land area time-invariant rather than assigning 2010 UA data to
                        2012/2017 and 2020 UA data to 2022.
                    </p>
                    <p>
                        <span class="detail-label">What it addresses:</span>
                        Tests whether results depend on the time-varying land area
                        assignment. Under county fixed effects, a time-invariant land area
                        is absorbed by the county dummy, so the density variable varies
                        only through population and employment changes. This check reveals
                        how much of the county-FE density effect comes from changes in
                        the built environment versus changes in the numerator alone.
                    </p>
                </div>
            </div>
        </div>

        <!-- ========================================================= -->
        <!-- SECTION 7: VERIFICATION                                   -->
        <!-- ========================================================= -->
        <div class="card" id="verification">
            <div class="card-header">
                <span class="section-title">7. Verification &amp; Testing</span>
            </div>
            <div class="card-body">
                <h3>Running the test suite</h3>
                <div class="code-block">
                    <span class="cmd">uv run pytest tests/ -v</span>
                </div>
                <p>
                    The project includes 393 automated tests that collectively verify
                    every stage of the pipeline. All tests can run without network access
                    or a Census API key because they use fixture data stored in
                    <code>data/fixtures/</code>.
                </p>

                <h3>What the tests cover</h3>
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Test Area</th>
                            <th>Description</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td><strong>Data fetching fixtures</strong></td>
                            <td>
                                Each fetch script (01&ndash;06) has tests that use small
                                sample data in <code>data/fixtures/</code> to verify parsing
                                logic, column naming, FIPS code handling, and data type
                                conversions without making network calls.
                            </td>
                        </tr>
                        <tr>
                            <td><strong>Panel construction</strong></td>
                            <td>
                                Tests verify that the merge logic in script 10 correctly
                                joins all data sources, applies CPI deflation, computes
                                per-capita variables, creates density measures, and
                                generates fixed-effect dummies.
                            </td>
                        </tr>
                        <tr>
                            <td><strong>Regression coefficient matching</strong></td>
                            <td>
                                Tests verify that the regression engine produces the correct
                                coefficient estimates, standard errors, and p-values by
                                comparing against known results from small fixture datasets.
                            </td>
                        </tr>
                        <tr>
                            <td><strong>HTML output validation</strong></td>
                            <td>
                                Tests verify that the dashboard and methodology page
                                generators produce valid HTML with the expected structure,
                                section IDs, and content.
                            </td>
                        </tr>
                    </tbody>
                </table>

                <h3>TDD workflow</h3>
                <p>
                    This project follows a test-driven development workflow. For every
                    module:
                </p>
                <ol>
                    <li>Write tests first in <code>tests/test_&lt;module&gt;.py</code></li>
                    <li>Create test fixtures in <code>data/fixtures/</code> (small sample data, no network needed)</li>
                    <li>Implement the module in <code>scripts/&lt;module&gt;.py</code></li>
                    <li>Verify: <code>uv run pytest tests/test_&lt;module&gt;.py -v</code></li>
                </ol>
            </div>
        </div>

        <!-- ========================================================= -->
        <!-- SECTION 8: EXTENDING                                      -->
        <!-- ========================================================= -->
        <div class="card" id="extending">
            <div class="card-header">
                <span class="section-title">8. Extending the Analysis</span>
            </div>
            <div class="card-body">
                <h3>Adding a new specification</h3>
                <p>
                    To add a 7th (or Nth) specification to the ladder:
                </p>
                <ol>
                    <li>
                        Open <code>scripts/run_regressions.py</code> and locate the
                        <code>SPEC_CONFIGS</code> dictionary.
                    </li>
                    <li>
                        Add a new entry following the existing pattern. Each spec config
                        defines: the fixed-effects type (state or county), the standard
                        error type (HC1 or clustered), the dependent variable transform
                        (ln or log1p), whether revenue variables are included, and which
                        extra control variables to add.
                    </li>
                    <li>
                        Run <code>uv run python scripts/20_run_regressions.py</code> to
                        re-estimate all regressions including the new specification.
                    </li>
                    <li>
                        Run <code>uv run python scripts/30_build_dashboard.py</code> to
                        regenerate the dashboard with the new spec&rsquo;s results.
                    </li>
                </ol>

                <h3>Adding new variables</h3>
                <p>
                    To incorporate a new independent variable into the analysis:
                </p>
                <ol>
                    <li>
                        <strong>Update <code>config.py</code>:</strong> Add the new
                        variable&rsquo;s API codes, item codes, or file references to the
                        appropriate mapping dictionary.
                    </li>
                    <li>
                        <strong>Update the fetch script:</strong> If the variable comes
                        from a new data source, create a new fetch script. If it comes
                        from an existing source (e.g., ACS), modify the relevant fetch
                        script to include the new API variable.
                    </li>
                    <li>
                        <strong>Update <code>scripts/build_panel.py</code>:</strong>
                        Add the merge and computation logic for the new variable in the
                        panel construction step.
                    </li>
                    <li>
                        <strong>Update <code>scripts/run_regressions.py</code>:</strong>
                        Add the new variable to the appropriate specification configs in
                        <code>SPEC_CONFIGS</code>.
                    </li>
                    <li>
                        Write tests for each modified module before implementing changes.
                    </li>
                </ol>

                <h3>Changing the sample</h3>
                <p>
                    The 14-state sample is defined in <code>config.py</code> in the
                    <code>STATES</code> dictionary, which maps state abbreviations to
                    FIPS codes. To change the sample:
                </p>
                <ol>
                    <li>
                        Edit the <code>STATES</code> dictionary in <code>config.py</code>
                        to add or remove states (with their FIPS codes).
                    </li>
                    <li>
                        If adding states, update the state fixed-effect dummy variables
                        accordingly (remember to keep one state omitted as the reference
                        category).
                    </li>
                    <li>
                        Re-run the full pipeline from script 01 through script 30 to
                        fetch data for the new states and rebuild all outputs.
                    </li>
                </ol>
            </div>
        </div>

    </main>
</div>

<!-- ===== FOOTER ===== -->
<div class="footer">
    Urban Sprawl Replication Project &mdash; Reproducibility Guide &mdash;
    Replication of Carruthers &amp; Ulfarsson (2003)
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
