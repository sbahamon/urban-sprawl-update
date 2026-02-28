# Urban Sprawl Update (Modern Replication) — Methodological Critiques & Next Fixes

This memo captures **all critiques** of the latest “modern update” package, including what improved and what still needs work. It’s written as instructions you can hand back to an LLM (or a human analyst) to strengthen the study.

---

## 1) What’s clearly improved (keep these)

- **County fixed effects + year fixed effects** in multiple specs. This directly addresses major time-invariant omitted-variable bias present in the original paper.
- **Clustered standard errors at the county level** for FE specs (appropriate default).
- **Explicit zero handling** (e.g., `log1p` spec) instead of silently dropping observations.
- Addition of **needs controls** (e.g., poverty, age structure) in richer specs.
- **Revenue exclusion sensitivity spec** (showing how results change when revenue is omitted) — good stress test.
- The “**spec ladder**” approach (incremental models) is a major improvement over single-spec OLS.

---

## 2) Highest-priority remaining critiques (fix these first)

### 2.1 Urban land (“urban_land_acres”) is not time-comparable across years

**Problem:** The pipeline uses relationship files tied to different urban area (UA) vintages:

- 2012 → mapped using **2010 UA relationship**
- 2017 → mapped using **2010 UA relationship**
- 2022 → mapped using **2020 UA relationship**

This creates two major issues:

1) **Definitional break bias:** part of the 2017→2022 change can be driven by **UA boundary redefinition** rather than real land-development change.
2) **Thin FE identification:** with only 3 waves, FE models rely heavily on within-county variation; a definitional break can dominate the signal.

**What to do (choose one path):**

- **Path A (recommended if simplicity is key):** Use a **single UA vintage for all years** (e.g., apply 2020 delineations to 2012/2017/2022) and treat the land denominator as *static*. Interpret density change as coming from people/jobs change only.
- **Path B:** Use a land measure with consistent definitions across time (e.g., **NLCD developed land / impervious surface**, or another stable built-up-area series). This is the strongest “modern” replacement.
- **Path C (if you insist on mixed UA vintages):** Treat 2020-UA vs 2010-UA as a structural break. Do separate analyses (2012–2017 within 2010 UA; 2017–2022 with break caveat), and explicitly warn that land-change results are not strictly comparable.

### 2.2 Extreme density outliers likely indicate tiny “urban land” overlaps

**Red flag:** `urban_land_acres` minimum is extremely low (e.g., ~14 acres) and density max exceeds plausible county-level “people+jobs per acre” in a way that likely reflects counties that barely intersect an urban area.

**Why it matters:**

- Outliers can **dominate coefficients** in FE models (especially with only 3 periods).
- They create fragile results that can flip sign with minor sample tweaks.

**What to do (do at least 2 of these):**

- Add a **minimum urban-land threshold** for inclusion (e.g., exclude counties with <X acres urban land, or <Y% of county land urban).
- **Winsorize** density/spread variables at 1–2% tails as a robustness check.
- Run **influence diagnostics** (Cook’s distance / leverage) and report sensitivity with/without influential points.
- Consider an alternative density construction that reduces “denominator tiny” blow-ups.

### 2.3 Static metro definitions (2023 CBSA) applied to all years

**Problem:** The study defines metro counties and central/outlying status using **2023 delineations** for all years.

**Why it matters:** Counties move into/out of CBSAs over time and “central vs outlying” can shift. Static definitions can introduce selection/composition artifacts.

**Fix options:**

- Use **year-appropriate CBSA delineations** (or closest available: ~2013 for 2012, ~2018 for 2017, 2023 for 2022).
- If you keep static sample definitions, **label them explicitly**: “Counties classified as metro in 2023, tracked backward.” Treat results as conditional on that static sample.

---

## 3) Major conceptual / measurement critiques

### 3.1 Property value proxy is not a tax base proxy

**Current proxy:** ACS **aggregate value of owner-occupied housing** per acre of urban land.

**Issue:** This is “housing wealth intensity,” not total taxable base. It omits:

- commercial/industrial value
- rental housing value
- much of the actual assessed value base

This can systematically mis-measure fiscal capacity, especially in suburban job centers.

**Better alternatives:**

- Use assessed value / tax base data if a consistent source exists.
- Use a broader capacity proxy (e.g., **BEA personal income, earnings**, or other fiscal base proxies).
- If you keep the ACS metric, rename it to avoid confusion (“owner-occupied housing value per urban acre”) and treat it as a *housing wealth* correlate.

### 3.2 “Spending” is not “cost,” and outputs/service quality are not modeled

Even with better controls, spending reflects:

- policy/service level choices
- wage levels, labor contracts
- need/demand conditions (crime, age, poverty)

Without output measures, interpret coefficients as **associations with spending**, not “true cost functions.”

**Improvements:**

- Add service-output/need proxies where feasible (e.g., crime rate for policing spend; road lane-miles for road spend; households served for sewer/water).
- Consider separating operating vs capital categories more consistently.

### 3.3 Sprawl proxies remain incomplete / conflated

Density and “urban land acres” don’t capture:

- street network connectivity
- contiguity/leapfrog development
- land-use mix
- accessibility to jobs/services

This can conflate “compact but auto-oriented” vs “lower density but contiguous.”

**Modern fix:** add multi-dimensional sprawl metrics (street network measures, accessibility indices, NLCD-based developed land structure, etc.).

---

## 4) Econometric critiques that still apply

### 4.1 Revenue endogeneity remains unresolved

Including revenue variables on the RHS can create simultaneity (spending ↔ revenue). A “no-revenue” spec is helpful, but not a full solution.

**Strengthen the design:**

- Clearly label results as **non-causal associations** unless you add a credible identification strategy.
- Provide side-by-side results: **with revenue vs without revenue**, and discuss sensitivity.
- If feasible, consider:
  - lagged revenue (if data structure allows)
  - state-aid formula shifters or other plausible instruments (hard, but strongest)

### 4.2 Only 3 time points makes FE identification thin

With just 2012/2017/2022, FE relies on limited within-county variation, making estimates sensitive to:

- measurement error
- boundary definitional changes (see UA issue)
- outliers

**Ways to improve:**

- Extend to more Census of Gov years if possible (e.g., include 2007; verify harmonization).
- Add robustness checks that don’t rely solely on within-county changes.

### 4.3 Unbalanced panel (2022 has fewer counties)

If 2022 missingness is non-random, coefficients can reflect changing sample composition.

**Fix:**

- Add a “**balanced panel only**” spec (counties present in all 3 years).
- Report differences from the unbalanced results.

### 4.4 Functional form / zeros: log drops vs log1p vs PPML

Mixing specs that drop `y<=0` with specs using `log1p` can complicate comparability.

**Recommendation:**

- Keep the `log1p` spec.
- Consider **PPML** (Poisson pseudo-ML) for nonnegative spending outcomes as an additional robustness check.

---

## 5) Data integrity / QA critiques

### 5.1 Verify “urban land acres” join logic and partial-county overlaps

Because “tiny denominators” appear, verify:

- how UA-to-county relationships are aggregated
- whether fractional allocation is correct
- whether counties with negligible UA overlap should be excluded by design

### 5.2 Verify jobs measure consistency (CBP nuances)

County Business Patterns has known caveats (suppression, coverage differences). Confirm the jobs variable is defined consistently across years, and document how suppressed values are handled.

### 5.3 Price level / real dollars consistency

If spending is compared across years, ensure consistent deflation to real dollars (and document the deflator used). If already done, explicitly state it in the methods.

---

## 6) Documentation / framing improvements (avoid easy reviewer “gotchas”)

- Be consistent about the finance years: the panel is **2012, 2017, 2022**; don’t describe it as “2017–2022” unless clarifying.
- Avoid claiming a strict “replication” unless you emphasize that proxies differ (and explain why).
- Use careful language: “**Under these modern proxies and a county-FE design, we do not find the same density relationship**…”

---

## 7) If you only implement 3 more upgrades

1) **Fix urban land comparability** (single UA vintage across years OR replace with a consistent built-up-area series like NLCD).
2) Add **outlier/influence robustness + minimum urban land threshold**, and report balanced-panel results.
3) Clarify/upgrade **metro delineations** (year-appropriate or explicitly static “2023-defined metros tracked backward”).

---

## 8) Suggested “next iteration” deliverables

To make this genuinely reviewer-resistant, the next iteration should include:

- A short appendix: **Urban land definition and comparability** (with a diagram of UA vintage usage)
- A robustness table with:
  - baseline FE
  - balanced panel
  - outlier-threshold sample
  - winsorized sprawl variables
  - with/without revenue
  - log1p + PPML
- A data QA section describing:
  - joins, missingness, suppression handling
  - deflators
  - sample definition (static vs year-specific CBSAs)

