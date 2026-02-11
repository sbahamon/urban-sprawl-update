# Urban Sprawl Update - Methodology Upgrade Instructions (for LLM)

You are updating a replication of Carruthers & Ulfarsson (2003) with modern data. The current repo mostly replays the original specification (state FE + year dummy, semilog OLS, HC1 SE) using 2017 and 2022, but it keeps the same identification problems and adds new measurement issues (notably time-invariant urban land).

Goal: make the update methodologically stronger, reproducible, and honest about what it can/cannot claim.

---

## 0) Current state (so you know what you're changing)
- Unit: county (metro counties only) within 14 states
- Years: 2017, 2022
- DV: 12 per-capita spending categories (Census of Governments Individual Unit Finance)
- Key covariates: density, urban_land_acres, property_value_per_acre, govt fragmentation proxies, central_city, plus per-capita local tax revenue and intergov revenue
- Estimator: OLS + HC1, state dummies + year dummy; drops y<=0 before log

---

## 1) Identification and inference fixes (highest priority)

### 1.1 Use county fixed effects + year fixed effects (two-way FE)
Why: state FE are too coarse. Persistent county traits confound sprawl and spending.
Action:
- Create county_id = state_fips + county_fips (string).
- Replace state dummies with county FE: C(county_id).
- Keep year FE: C(year) (or a 2022 dummy).

Implementation suggestion (statsmodels formula):
- smf.ols('y ~ X + C(county_id) + C(year)', data=df)

### 1.2 Cluster standard errors by county_id (minimum)
Why: HC1 ignores within-county correlation in panel data.
Action:
- results = model.fit(cov_type='cluster', cov_kwds={'groups': df['county_id']})

(If you later add more years, consider two-way clustering.)

### 1.3 Revenue controls are endogenous (budget simultaneity)
Problem: per_capita_local_tax_revenue and per_capita_intergov_revenue are jointly determined with spending.
Action (do BOTH specs):
- Spec A (preferred): EXCLUDE revenue controls; include need/price controls instead.
- Spec B (comparison): INCLUDE revenue controls, clearly labeled as potentially endogenous.

If you want causal claims that involve revenue, you need IVs or policy shocks; otherwise keep language as association.

---

## 2) Fix sprawl measurement (urban land is currently wrong for panel)

### 2.1 Current issue
urban_land_acres is built from 2020 urban area relationships and treated as time-invariant for 2017 and 2022. That creates measurement error in BOTH density and land-consumption proxies.

### 2.2 Replace with time-varying developed land by county
Preferred:
- NLCD developed land acres by county (classes 21-24) for multiple years.
- Map 2017 -> nearest NLCD year (2016 or 2019). Map 2022 -> 2021 (or latest).
Output: developed_acres_it.

Fallback:
- Use 2010 UA relationship for earlier year and 2020 UA relationship for later year.

Then redefine:
- density_it = (population_it + employment_it) / developed_acres_it
- spread_it = developed_acres_it (or log(developed_acres_it))

### 2.3 Add at least one network/connectivity proxy (modernization)
Include one of:
- intersection density (OSMnx)
- lane-miles per capita (TIGER roads)
- block length / cul-de-sac share
Use it as robustness at minimum.

---

## 3) Make fiscal variables comparable over time

### 3.1 Deflate to real dollars
Problem: 2017 vs 2022 nominal dollars confound time effects.
Action:
- Convert all spending and revenue to real 2022 dollars using CPI-U (or a gov deflator).
- Then compute per-capita.

### 3.2 Handle zeros properly (do NOT just drop)
Dropping y<=0 before log creates selection bias and changes the estimand.
Action:
- Primary: use ln(1 + y) (log1p) so zeros remain.
- Robustness: PPML on level y (handles zeros, robust to heteroskedasticity).
- Optional: two-part model (Pr[y>0] + ln(y)|y>0).

Report: number and share of zeros per category.

---

## 4) Add controls that separate 'cost pressure' from 'service bundle choice'
Minimum control set (time-varying):
- poverty rate (ACS)
- age shares (under 18, 65+)
- unemployment (ACS or BLS)
- median income (already present)
- an input price proxy (BEA Regional Price Parities or wage index)

Keep the control set compact but defensible.

---

## 5) Functional form and effect size reporting
- Consider logging highly skewed RHS vars (developed_acres, property_value_per_acre).
- Standardize key sprawl vars (z-scores) and report effect of +1 SD.
- Clearly interpret semi-elasticities.

---

## 6) Expand the panel if feasible (strongly recommended)
Two years is thin. Add at least one more wave (e.g., 2012 or 2007) if compatible data exist.
If you cannot add years, be explicit that identification relies on short-difference variation.

---

## 7) Required robustness output: 'spec ladder'
For each category (or at least: total_direct, roadways, sewerage, police_protection):
1) Original-style: state FE + year, HC1, log(y) dropping zeros (for comparison only)
2) County FE + year FE, clustered SE, log(y) (if y>0)
3) County FE + year FE + need/price controls, clustered SE
4) Spec 3 with log1p(y)
5) Spec 3 with PPML (optional but ideal)
6) Spec 3 excluding revenue controls (or including them as separate row)

Also run sensitivity to land measure:
- developed_acres (NLCD) vs UA acres

---

## 8) Concrete code changes to implement

### 8.1 build_panel.py
- Add county_id
- Add CPI deflation
- Add new controls
- Replace urban_land_acres with developed_acres_it (time-varying)
- Do NOT drop zeros in DVs here

### 8.2 New script: fetch_developed_land.py
- Build developed acres per county per year (NLCD)
- Cache downloads
- Output: developed_land.csv with (state_fips, county_fips, year, developed_acres)

### 8.3 run_regressions.py
- Switch to formula API
- Implement county FE + year FE
- Use clustered SE
- Implement spec ladder and save all results (CSV + JSON)

---

## 9) Automated data-quality checks (add tests)
- developed_acres should vary by year for at least some counties
- CPI deflation spot-check
- log1p spec retains zeros
- county FE model runs and returns expected parameter counts
- no double-counting in finance aggregation

---

## 10) Language discipline (what you may and may not claim)
Unless you add a credible identification strategy (IV, DiD policy shock, etc.), avoid causal claims. Use:
- 'associated with'
- 'conditional correlation'
- 'consistent with'

If you implement a quasi-experimental design, document assumptions and diagnostics.

