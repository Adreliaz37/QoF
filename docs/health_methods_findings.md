# Pilsen: health, environment and green space, 2010–2024
### Methods and findings — Health module of the updated Pilsen Quality-of-Life Plan

**Study area:** Lower West Side / Pilsen, Chicago Community Area (CA) 31, the geography of the 2017 plan.
**Peers:** South Lawndale / Little Village (30), Near West Side (28), Bridgeport (60), McKinley Park (59), Brighton Park (58). **Benchmark:** City of Chicago.
**Code:** `scripts/70_health_atlas.py` (raw API responses cached in `data/raw/health/`)
**Tables:** `outputs/tables/health_*.csv`
**Figures:** `outputs/figures/H1–H4_*.svg/png`
**Access date for all sources:** 2026-12-01

---

## 1. Research questions

1. **Change since the plan.** How has Pilsen's health profile changed between the plan's evidence base (c. 2011–2016) and the latest published data (2020–2024)? Is the change different from the city's and the peers'?
2. **Position.** On which outcomes is Pilsen better or worse than Chicago and its five neighbouring community areas today, once sampling error is taken into account?
3. **Environment.** How exposed is Pilsen to air pollution and industrial hazards, and how much tree canopy and park land does it have?
4. **Access.** How has access to care changed? Insurance is measured from the ACS in the census module (`outputs/tables/census_indicators_ca.csv`). It is only referenced here, not recomputed.
5. **Verification.** Which health figures in the 2017 plan (pp. 40–42, 104) can be reproduced from public data? Can the two quantitative health targets be scored?
   - +10% insurance enrollment ages 18–64 (p.45)
   - +10% green-space ratio (p.48)

---

## 2. Data provenance

The full indicator-level list (code, units, periods available) is in `outputs/tables/health_provenance.csv`.

| Publisher | Dataset / indicator (code) | Period used | Geography | URL |
|---|---|---|---|---|
| Chicago Dept. of Public Health (CDPH) / Metopio | Chicago Health Atlas API v1 – topic catalogue | current | — | https://chicagohealthatlas.org/api/v1/topics/ |
| Illinois Dept. of Public Health (IDPH), via Atlas | Life expectancy (VRLE) | 2010–2024, annual | CA; city | https://chicagohealthatlas.org/api/v1/data/?layer=neighborhood&geography=1714000-31 |
| IDPH death files, via Atlas | All-cause and cause-specific age-adjusted mortality (VRDTHR, VRHDR, VRCAR, VRSTR, VRDIBR, VRINR, VRDOR, VRHOR, CDCOVDR); YPLL; death counts (VRDTH, VRHD, VRCA, …) | 2010–14 … 2020–24, 5-yr pooled | CA; city (annual) | same |
| IDPH birth files, via Atlas | Births (VRBI), low birthweight (VRBW/VRBWP), infant deaths (VRIM/VRIMR), preterm (VRPTP), teen births (VRTEENR) | 2000–04 … 2020–24 | CA; city | same |
| CDPH, Healthy Chicago Survey (HCS), via Atlas | Obesity (HCSOBP), diabetes (HCSDIAP), hypertension (HCSHYTP), smoking (HCSSMKP), general health (HCSOHSP → fair/poor), physical inactivity (HCSPAP), psychological distress (HCSAPDP), food worry (CHAQUJH), cut meals (CHAWKYM), fruit/vegetable access (HCSFVAP), received needed care (HCSNCP), primary-care provider (HCSPCPP), routine check-up (HCSRCP), health-care satisfaction (HCSHCP) | 2014–16 or 2015–17 → 2023–24 | CA (pooled years); city (annual) | same |
| CDC PLACES, via Atlas | Uninsured adults 18–64 (NHI), fair/poor health (SRH), adult asthma (AST) | 2015–2023 | tract → CA | same |
| U.S. EPA (EJScreen / NATA / AirToxScreen), via Atlas | PM2.5 (PMC), diesel PM (DPM), ozone (OOO), traffic proximity (TRF), hazardous-waste proximity (TSD), RMP-site proximity (CHM), inhalation cancer risk (ICR) | 1999–2024 (varies) | block group/tract → CA | same |
| CDPH Lead Poisoning Prevention, via Atlas | Children 1–5 with blood lead ≥5 µg/dL (LDPP) | 2017–2025 | CA; city | same |
| Trees at Work, via Atlas | Urban tree canopy (UTC) | 2017, 2023 | CA; city | same |
| Metopio from ACS; diversitydatakids.org, via Atlas | Hardship Index (HDX); Child Opportunity Index 3.0 (CHACFZN) | 2011–15 → 2020–24; 2012–2023 | CA | same |
| CDPH (City of Chicago Data Portal) | Public Health Statistics – Life expectancy by CA, historical (qjr3-bm53) | 1990, 2000, 2010, with 95% CI | CA; city | https://data.cityofchicago.org/d/qjr3-bm53 |
| CDPH (Data Portal) | Selected public health indicators by CA, historical (iqnk-2tcu) | c. 2005–2011 (varies by indicator) | CA | https://data.cityofchicago.org/d/iqnk-2tcu |
| CDPH (Data Portal) | Selected underlying causes of death, 2004–2008 (j6cj-r444) | 2004–2008 | CA | https://data.cityofchicago.org/d/j6cj-r444 |
| CDPH (Data Portal) | Low birth weight by year 1999–2009 (fbxr-9u99); Infant mortality 2004–2008 (bfhr-4ckq) | 1999–2009 | CA | https://data.cityofchicago.org/d/fbxr-9u99 |
| Chicago Park District | Parks – Park Boundaries (ejsh-fztr; "as of Nov 4, 2016", rows last updated May 2022) | 2016–2022 | park polygon | https://data.cityofchicago.org/d/ejsh-fztr |
| Chicago Park District | Parks – Locations (wwy2-k7b3; deprecated Nov 2016) | ≤2016 | park point | https://data.cityofchicago.org/d/wwy2-k7b3 |
| U.S. Census Bureau | Total population: Census 2010 SF1, 2020 DHC, ACS 5-yr 2011–15 and 2020–24 | — | CA (tract crosswalk) | `outputs/tables/census_indicators_ca.csv` |

**Blocked or unavailable sources**

- **Blocked by the network proxy:** CMAP (source of the plan's open-space map), chicago.gov (CDPH PDF reports, including the 2013 CPS obesity report) and chicagoparkdistrict.com.
- **Not published for community areas:** asthma ED visit rates (HDEDR) and preventable-hospitalization rates. The Atlas returns them for the city only.

---

## 3. Measures and definitions

- **Age adjustment.** Mortality rates are direct age-adjusted rates per 100,000 (IDPH/CDPH convention, 2000 U.S. standard population). They are the right basis for comparing Pilsen with older or younger areas.
  - Crude counts (`health_causes_of_death_pilsen.csv`) are used only to rank causes within Pilsen.
  - Years of potential life lost (YPLL) is per 100,000, before age 75.
  - Life expectancy is period life expectancy at birth from abridged life tables.
    - The Atlas publishes annual CA values without CIs.
    - CDPH's 1990/2000/2010 historical series includes 95% CIs. For Pilsen in 2010 the CI is 79.9–82.9, about ±1.5 years. We use this as a yardstick for how noisy a single-year CA estimate is.
- **Crude vs adjusted.** Infant mortality (per 1,000 live births) and low birthweight (% of births) are crude by definition. Their denominators are births, not population.
- **Survey-based small-area estimates.**
  - **HCS.** HCS indicators are weighted survey prevalences for adults 18+. At CA level they pool two or three survey years (2014–16, 2015–17, 2016–18, then 2020–21 … 2023–24) to obtain usable sample sizes. The city is estimated each year.
    - The Atlas publishes a standard error (SE) for each estimate. We report 95% CI = estimate ± 1.96·SE.
    - CA-level SEs are large: typically 4–9 points for Pilsen versus <1 point for Chicago.
  - **CDC PLACES.** PLACES values (NHI, SRH, AST) are model-based estimates: multilevel regression and post-stratification of BRFSS. They are aggregated to CA by the Atlas. Their SEs reflect model uncertainty only, so they understate true error, and their year-to-year changes partly reflect model inputs (e.g. ACS).
- **Suppression and reliability.**
  - The Atlas omits values that fail publisher reliability rules. Example: no McKinley Park diabetes estimate for 2014–16.
  - CDPH's 2004–08 cause-of-death table flags rates based on very few deaths as "unreliable"; we carry that flag over.
  - We follow the NCHS convention that rates based on fewer than 20 events are unstable. Pilsen's infant mortality (4–9 deaths per 5-year window) is in that range.
- **Derived measures.**
  - Fair/poor health = 100 − HCS "good/very good/excellent", with the same SE.
  - Pilsen's green-space ratio = CPD park acres ÷ residents × 1,000.

---

## 4. Methods

1. **Periods.**
   - **Baseline:** the period closest to the plan's evidence base. That is 2012–16 for vital statistics, 2014–16 (or 2015–17 where 2014–16 is not published) for HCS, and 2014–2017 for environmental indicators.
   - **Latest:** the most recent publication (2020–24 vital statistics, 2023–24 HCS).
   - **Pre-COVID window:** 2015–19 is reported for mortality because 2020–24 contains the pandemic shock.
   - The baseline and latest vital-statistics windows do not overlap, so the two estimates are independent.
2. **Chicago comparator for pooled windows.** Where the CA estimate is pooled (e.g. HCS 2014–16) but the city is published by year, the city value is the mean of the annual estimates, with SE = √(Σ SEᵢ²)/n.
3. **Significance.**
   - **General rule:** a difference (over time, or Pilsen minus Chicago) is called significant only when a two-sided z-test on the published SEs, z = (v₂ − v₁)/√(SE₁² + SE₂²), gives p < 0.05.
     - Covariance between Pilsen and the city is ignored. Pilsen is about 1.2% of the city's population.
     - Overlapping 95% CIs are not by themselves read as "no difference". We report the z-test.
   - **Infant mortality:** counts are tiny, so exact tests replace the z-test.
     - Change over time: a conditional binomial test (deaths split by births).
     - Gap with Chicago: an exact Poisson test of the Pilsen count against the Chicago rate.
   - **Infant mortality and low-birthweight CIs** in windows without a published SE are computed from the published counts (exact Poisson; Wilson score).
4. **Indicators without error estimates** are described but never labelled significant. These are life expectancy, YPLL, EPA modeled exposures, tree canopy and composite indices.
   - For EPA series with methodological breaks, we compare Pilsen's ratio to the city in the same vintage, not absolute values across years.
   - Life expectancy is compared on 3-year means (2014–16 vs 2022–24) to dampen single-year noise.
5. **Parks.**
   - Each CPD park polygon is assigned to the CA that contains most of its area. Listed CPD acreage is summed.
   - As a sensitivity check, polygon areas clipped to the CA boundary give 40.7 vs 39.9 acres for Pilsen.
   - The deprecated pre-2016 location table is used to check for changes in inventory.
   - Acres per 1,000 uses Census 2010 and 2020 counts (ACS 5-year as a check).

---

## 5. Results

Full numbers, including all six peers and the p-values, are in:

- `outputs/tables/health_change_baseline_latest.csv`
- `outputs/tables/health_life_expectancy*.csv`
- `outputs/tables/health_causes_of_death_pilsen*.csv`
- `outputs/tables/health_environment.csv`
- `outputs/tables/health_parks_acreage_ca.csv`

Throughout, "ns" = not significant at p<0.05.

**F1. Pilsen still lives longer than the city, but it has not gained ground since the plan (Fig. H1, H3).**

- **Life expectancy, 3-year means:**

  | | 2014–16 | 2022–24 | Change |
  |---|---:|---:|---:|
  | Pilsen | 82.6 | 82.5 | −0.1 |
  | Chicago | 78.2 | 78.5 | +0.2 |

  - The roughly 4-year advantage has persisted since at least 1990 (CDPH 1990: 74.0 [72.7–75.3] vs 70.5 [70.3–70.7]).
  - The single-year 2024 value (84.4) is within the noise band of a CA estimate and should not be quoted as a record.
- **Age-adjusted all-cause mortality, 2020–24:** Pilsen **561 per 100k (95% CI 485–638)** vs Chicago **771 (761–780)**. That is 27% lower, a significant gap (p<0.001).
  - Pilsen's change from 2012–16 (546) is +16 (ns). Chicago's is +25 (p<0.001).
  - Little Village's rate rose significantly (500 → 617, p<0.01). Pilsen's did not.
- **COVID-19:**
  - Pilsen's life expectancy fell 2.9 years from 2019 to 2021 (82.4 → 79.6); Chicago's fell 3.6 years from 2019 to 2020 (78.8 → 75.2).
  - Age-adjusted COVID-19 mortality, 2020–24: 62.7 (38.4–87.0) vs Chicago 55.8 (ns). Little Village: 88.8, significantly above the city.

**F2. The cause mix has shifted from heart disease toward injuries, overdoses and diabetes-related deaths.**

- **Death counts in Pilsen, 2012–16 → 2020–24:**

  | Cause | 2012–16 | 2020–24 |
  |---|---:|---:|
  | Coronary heart disease | 84 | 55 |
  | Injury | 79 | 109 |
  | – of which unintentional | 41 | 74 |
  | Drug overdose | 27 | 41 |
  | Diabetes-related | 77 | 103 |
  | COVID-19 | — | 88 |

- **Age-adjusted rates** moved the same way, but none of Pilsen's changes is significant because the counts are small:

  | Rate (per 100k) | 2012–16 | 2020–24 | p | Chicago 2020–24 |
  |---|---:|---:|---:|---:|
  | Injury | 40.4 | 62.4 | 0.22 | 94.6 |
  | Overdose | 14.0 | 23.4 | 0.36 | 42.6 |
  | Heart disease | 142.6 | 117.4 | 0.28 | — |

  Injury and overdose remain significantly below Chicago.
- **Premature mortality (YPLL per 100k)** rose 22% (4,889 → 5,950) vs 12% citywide. No SE is published.

**F3. Chronic-disease prevalence: no measurable change in Pilsen, and Pilsen now resembles the city more than its southwest-side Latino neighbours (Fig. H2).**

- **HCS, 2023–24 vs baseline:**

  | Measure | Pilsen baseline | Pilsen 2023–24 | Change p | Chicago 2023–24 | Gap p |
  |---|---:|---:|---:|---:|---:|
  | Obesity | 27.9% | 28.7% (20.0–37.4) | 0.93 | 34.3% (33.1–35.6) | 0.21 |
  | Diabetes | 16.1% | 11.4% (5.2–17.7) | 0.50 | 13.4% | 0.54 |
  | Hypertension | 31.0% | 28.2% (19.5–37.0) | 0.77 | 31.9% | — |
  | Smoking (baseline 2015–17) | 13.7% | 8.9% (2.3–15.4) | 0.48 | 10.3% | — |
  | Fair/poor health | 24.9% | 20.2% (11.5–28.8) | 0.55 | 13.9% | 0.16 |

  - No Pilsen change is significant; every 2023–24 CI spans the city value.
  - Over the same period, Chicago's obesity (+5.0 points), diabetes (+3.7) and hypertension (+3.9) rose significantly.
- **Peers:** Little Village (obesity 43.5%) and Brighton Park (44.2%) are significantly above the city.
- **Fruit and vegetable access:** "Easy access" fell significantly in Pilsen (58.6% → 39.9%) and in Chicago (71.1% → 53.5%). Because the decline is parallel and citywide, it most likely reflects the 2020 HCS redesign rather than a local change.

**F4. Mental distress and food insecurity are the weakest points, but not significantly worse than the city.**

- **Moderate or serious psychological distress (2023–24):** 56.7% (47.0–66.4) vs Chicago 47.9% (46.6–49.2); p = 0.08, the largest Pilsen–city gap among HCS outcomes.
- **Food insecurity:**
  - Worried about running out of food: 45.8% (35.4–56.2) vs 41.0% (ns).
  - Skipped or cut meals because of cost: 33.9% (24.2–43.6) vs 28.0% (ns).
  - Little Village (58.7%) and Brighton Park (63.2%) are significantly above the city.
- **Context:** the plan's own survey (p.104) found 50% reporting little or no mental-health service availability. This is consistent with these signals, though not comparable.

**F5. Access to care: insurance improved sharply, but reported ease of getting care did not.**

- **ACS uninsured, ages 18/19–64** (census module, B27001): 40.9% ±2.4 (2011–15) → 15.6% ±2.2 (2020–24). The gap with Chicago (13.2%) has nearly closed.
- **CDC PLACES modeled uninsured, 18–64:** 31.6% → 21.0% (2015 → 2023; p<0.001). Still significantly above the city (13.6%). The model-based SEs understate error.
- **HCS "received needed care":** 68.2% (58.2–78.1) vs Chicago 75.0% (ns). This measure fell everywhere after 2020; the city's decline (84.0 → 75.0) is significant.
- **Primary-care provider:** 74.5% vs 80.3% (ns).

**F6. Birth outcomes are stable and at or below city levels, but on rapidly shrinking numbers (Fig. H3).**

- **Low birthweight:** 8.25% (7.2–9.4) in 2012–16 → 8.37% (7.0–9.9) in 2020–24, ns. Chicago 9.66%; gap p = 0.08.
- **Infant mortality:** 3.8 → 2.9 per 1,000 (4 deaths; exact CI 0.8–7.3). Chicago 6.0; exact p = 0.15.
- **Births:** fell 40% (2,340 → 1,398 per 5 years), which is itself a marker of demographic change.
- **Teen birth rate:** 34.8 → 10.5 per 1,000.
- **Single-year volatility:** CDPH single-year Pilsen low-birthweight rates in 1999–2009 ranged from 4.5% to 8.1%. The 4.5% in the CDPH "selected indicators" table is one of these single years (2009), not a trend.

**F7. Environmental burden: diesel exhaust and industrial hazards are well above city levels; canopy and parks are among the lowest (Fig. H4).**

- **PM2.5:** indistinguishable from the city (9.13 vs 9.08 µg/m³ in 2022). The modeled surface is too coarse to separate CAs.
- **Diesel particulate matter:** 1.4–1.8× the city average in every EPA vintage (2014: 2.09 vs 1.14 µg/m³; 2021: 0.55 vs 0.39). Pilsen ranks 3rd–4th of the six study CAs; Near West Side and Bridgeport are higher.
- **Industrial proximity:**
  - Risk-Management-Plan chemical facilities: about 2.2× the city (2016–2023 vintages).
  - Hazardous-waste facilities: 1.4–2.9× the city, depending on vintage.
- **Children with blood lead ≥5 µg/dL:** 1.3% (2025) vs 1.7% (ns).
- **Tree canopy:** 5.8% (2017) → 8.4% (2023), the lowest of all seven geographies and less than half the city (18.0%). The two canopy vintages use different imagery, so the increase is indicative only.
- **Parks:** 1.18 CPD acres per 1,000 residents (2020) vs 3.2 citywide and a 2-acre guideline. Little Village (0.70), Brighton Park (0.57) and Near West Side (0.97) are lower; Bridgeport (1.5) and McKinley Park (4.8) are higher.
- **Composition change (context):**
  - Hardship Index: 87.7 → 66.1 (2011–15 → 2020–24), a larger drop than the city's (64.7 → 54.8).
  - Child Opportunity Index: 7 → 33 (2015 → 2023).
  - These shifts are largely compositional (gentrification and population turnover). Part of any "improvement" in Pilsen's health averages may reflect who lives there now rather than better health among long-term residents.

---

## 6. Verification of the 2017 plan

Full table: `outputs/tables/health_verification_2017.csv`.

| Indicator | Plan value | Page | Recomputed | Status | Note |
|---|---|---|---|---|---|
| Open space per 1,000 residents | "roughly 1 acre" vs 2-acre guideline | p.41 | **1.11** (39.9 CPD acres / 35,769 in 2010); 0.98 using the pre-2016 location table; 1.18 in 2020 | **Confirmed** | 10 CPD parks; excludes school campus parks and community gardens |
| Harrison Park | 17.4 acres | p.41 | **17.39** (CPD locations table); 18.58 (polygon file) | **Confirmed** | Plan used CPD listed acreage |
| Dvorak Park | 5.6 acres | p.41 | **5.63**; 6.34 (polygon file) | **Confirmed** | — |
| Youth obesity, K/6th/9th grade, 2010–11 | 47%–53% obese | p.42 | — | **Not verifiable** | CDPH/CPS 2013 PDF report not reachable; no CA-level student BMI open data. Values near 50% are more typical of combined overweight + obese than of obesity alone, so the label should be checked against the source |
| Top 3 causes of death | coronary heart disease, stroke, diabetes | p.40 | CDPH 2004–08: cancer 153, CHD 119, unintentional injury 54, stroke 38, diabetes-related 26. IDPH 2012–16: heart disease 169 (CHD 84), cancer 155, injury 79, stroke 37, diabetes 27 | **Not reproduced** | CHD is the leading single cause, but cancer and injuries outrank stroke and diabetes in both sources. Diabetes ranks high only as "any-mention" diabetes-related |
| Survey: health care available/very available | 34% | p.40, 42 (table p.104) | 6.0 + 28.4 = 34.4% (n=116) | **Not verifiable** | Arithmetic consistent with Appendix C; microdata not public |
| Survey: care quality good/very good; poor/very poor | 25%; 32% | p.42 (p.104) | 25.0%; 32.1% (n=112) | **Not verifiable** | Arithmetic consistent |
| Survey: mental-health services little/none | 50% | p.40, 42 (p.104) | 50.4% (n=107) | **Not verifiable** | Arithmetic consistent |
| Survey: healthy food available | 36% | p.42 (p.104) | 36.4% (n=118) | **Not verifiable** | Arithmetic consistent |
| Insurance by age, Pilsen vs Chicago | 57–60% insured, ages 18–64 | p.41 | see census module (59% ±2) | Confirmed (census module) | Not duplicated here |
| **Target:** +10% green-space ratio | +10% | p.48 | **+6.0%** (2010 → 2020), from population decline only | **Not met** | No new CPD acreage in CA 31 in the public boundary file (last refreshed 2022). With ACS 2011–15 → 2020–24 the change is +2.9% |
| **Target:** +10% insurance enrollment 18–64 | +10% | p.45 | scored in census module | see census module | Corroborated in direction by CDC PLACES (31.6% → 21.0% uninsured) |

---

## 7. Threats to validity and limitations

- **Small numbers.**
  - Pilsen has about 33,000 residents, about 280 births a year and about 160 deaths a year.
  - Cause-specific rates, infant mortality and single-year life expectancy are therefore imprecise. Most Pilsen changes over time are not significant, and that is the correct reading, not a failure to look.
  - Five-year pooling trades timeliness for precision, and the 2020–24 window mixes the pandemic with the recovery.
- **Survey design and modelling.**
  - **HCS mode change.** HCS moved from telephone to an address-based, mixed-mode design in 2020. Level shifts that appear citywide (fruit/vegetable access, received needed care, satisfaction) are probably partly mode or questionnaire effects. We therefore prefer within-period Pilsen–city contrasts to before/after contrasts for these items.
  - **HCS CA estimates** pool years and rely on weighting to small populations. Their SEs do not capture non-response bias. HCS is fielded in English and Spanish, but undocumented and recently arrived residents may still be under-covered.
  - **PLACES** estimates are model-based. They borrow strength from demographics, so they partly restate ACS composition and understate error.
- **Changes in definitions.**
  - EPA's EJScreen and NATA/AirToxScreen series change models between vintages. Examples: traffic proximity collapses in 2020; hazardous-waste proximity jumps in 2018; inhalation cancer risk is set to an identical 30 per million for all six CAs in 2019–20.
  - For this reason only same-vintage ratios to the city are interpreted.
  - Tree canopy vintages (2017, 2023) use different imagery.
  - "Diabetes-related" (any mention) and "diabetes" (underlying cause) differ about 4-fold and must not be mixed.
- **COVID-19 disruption.** 2020–21 mortality, survey fieldwork and health-care use were abnormal. Births and hospital use also shifted. The pre-COVID 2015–19 window is reported for this reason.
- **Population change and selection.**
  - Pilsen's population is turning over: income has risen, the Latino share is falling and births are down 40%.
  - Area-level improvements (hardship, COI, insurance) can arise from in-migration of healthier or wealthier residents rather than better outcomes for incumbent residents (an ecological fallacy).
  - The Latino mortality advantage (the "Hispanic paradox"), including possible return migration of ill residents, also inflates life expectancy relative to socioeconomic position.
- **Parks.**
  - The CPD boundary file is labelled "as of November 4, 2016" and was last refreshed in 2022. Parkland added later would be missed.
  - Non-CPD green space is excluded: school campus parks, El Paseo Community Garden, river edges.
  - CMAP's 2016 open-space method (used by the plan) could not be retrieved, so "roughly 1 acre" is confirmed in magnitude only.
- **Geographic mismatch.** CA estimates aggregated from tracts or ZIPs (PLACES, EPA, some Atlas series) inherit allocation error at Pilsen's industrial edges.

---

## 8. References

Centers for Disease Control and Prevention. (2024). *PLACES: Local data for better health — methodology*. U.S. Department of Health and Human Services. https://www.cdc.gov/places/methodology/

Chicago Department of Public Health. (2026). *Chicago Health Atlas* [Data set and API v1]. Retrieved December 1, 2026, from https://chicagohealthatlas.org/api/v1/

Chicago Department of Public Health. (2026). *Healthy Chicago Survey* [Community-area estimates via Chicago Health Atlas]. Retrieved December 1, 2026, from https://chicagohealthatlas.org

Chicago Department of Public Health. (2014–2026). *Public health statistics — Life expectancy by community area; Selected public health indicators by Chicago community area; Selected underlying causes of death, 2004–2008; Low birth weight, 1999–2009; Infant mortality, 2004–2008 (Historical)* [Data sets qjr3-bm53, iqnk-2tcu, j6cj-r444, fbxr-9u99, bfhr-4ckq]. City of Chicago Data Portal. Retrieved December 1, 2026, from https://data.cityofchicago.org

Chicago Department of Public Health & Chicago Public Schools. (2013). *Overweight and obesity among Chicago Public Schools students, 2010–2011*. City of Chicago. (Cited by the 2017 plan; not accessible for verification.)

Chicago Park District. (2016/2022). *Parks — Chicago Park District park boundaries (current)* [Data set ejsh-fztr] and *Parks — Locations (deprecated November 2016)* [Data set wwy2-k7b3]. City of Chicago Data Portal. Retrieved December 1, 2026, from https://data.cityofchicago.org

Great Cities Institute. (2017). *Pilsen quality-of-life plan*. University of Illinois at Chicago.

Klein, R. J., & Schoenborn, C. A. (2001). *Age adjustment using the 2000 projected U.S. population* (Healthy People 2010 Statistical Notes No. 20). National Center for Health Statistics.

Chiang, C. L. (1984). *The life table and its applications*. Robert E. Krieger.

Ruiz, J. M., Steffen, P., & Smith, T. B. (2013). Hispanic mortality paradox: A systematic review and meta-analysis of the longitudinal literature. *American Journal of Public Health, 103*(3), e52–e60. https://doi.org/10.2105/AJPH.2012.301103

Schenker, N., & Gentleman, J. F. (2001). On judging the significance of differences by examining the overlap between confidence intervals. *The American Statistician, 55*(3), 182–186. https://doi.org/10.1198/000313001317097960

U.S. Census Bureau. (2011–2025). *Decennial Census (2010 SF1, 2020 DHC) and American Community Survey 5-year estimates*. Retrieved via api.census.gov.

U.S. Environmental Protection Agency. (2024). *EJScreen technical documentation* and *AirToxScreen*. https://www.epa.gov/ejscreen

Zhang, X., Holt, J. B., Lu, H., Wheaton, A. G., Ford, E. S., Greenlund, K. J., & Croft, J. B. (2014). Multilevel regression and poststratification for small-area estimation of population health outcomes. *American Journal of Epidemiology, 179*(8), 1025–1033. https://doi.org/10.1093/aje/kwu018
