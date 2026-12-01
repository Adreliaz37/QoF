# Education and Youth: Methods and Findings

**Module:** Enrollment, student composition and high-school outcomes at Chicago Public Schools (CPS) located in the Lower West Side / Pilsen (Community Area 31), compared with five peer community areas and with CPS as a whole.
**Script:** `scripts/60_cps_education.py` · **Raw cache:** `data/raw/cps/` · **Access date of all portal data:** 1 December 2026

---

## 1. Research questions

1. **Enrollment.** How many students attend CPS schools located in Pilsen, by school level (elementary, high school) and by governance sector (district neighborhood, district choice, charter/contract, options)? How has this changed since SY2016-17 compared with peer areas and CPS overall? How does the change compare with the change in Pilsen's resident child population (ACS, under 18)?
2. **Composition.** How have the shares of low-income students, English learners (EL) and Hispanic students changed?
3. **Outcomes.** What are the trends at Benito Juarez Community Academy, Pilsen's neighborhood high school, in graduation (4-year and 5-year cohort), freshman on-track, college enrollment and attendance, compared with CPS?
4. **Verification.** Can the education figures on p. 52 of the 2017 Pilsen Quality-of-Life Plan be reproduced from public data, and was the Strategy 1 target (Action 1.2: "Schools experience incremental growth of 20% minimally", p. 56) met?

## 2. Data provenance

All CPS data were downloaded in full through the Socrata SODA API (`/resource/{id}.csv?$limit=50000`). The dataset metadata (`/api/views/{id}.json`) was cached next to each CSV, and column names were normalized to the metadata's human-readable names because the SODA field names are truncated differently from year to year.

| Publisher | Dataset title (City of Chicago Data Portal) | Socrata ID | School year(s) covered | Access date | URL |
|---|---|---|---|---|---|
| Chicago Public Schools | School Profile Information SY1617 | 8i6r-et8s | 2016-17 (title) | 2026-12-01 | https://data.cityofchicago.org/d/8i6r-et8s |
| Chicago Public Schools | School Profile Information SY1718 | w4qj-h7bg | 2017-18 | 2026-12-01 | https://data.cityofchicago.org/d/w4qj-h7bg |
| Chicago Public Schools | School Profile Information SY1819 | kh4r-387c | 2018-19 (records labeled 2019-20) | 2026-12-01 | https://data.cityofchicago.org/d/kh4r-387c |
| Chicago Public Schools | School Profile Information SY2021 | 83yd-jxxw | 2020-21 (records labeled 2021-22) | 2026-12-01 | https://data.cityofchicago.org/d/83yd-jxxw |
| Chicago Public Schools | School Profile Information SY2122 | 2dem-8rq7 | 2021-22 | 2026-12-01 | https://data.cityofchicago.org/d/2dem-8rq7 |
| Chicago Public Schools | School Profile Information SY2223 | 9a5f-2r4p | 2022-23 | 2026-12-01 | https://data.cityofchicago.org/d/9a5f-2r4p |
| Chicago Public Schools | School Profile Information SY2324 | cu4u-b4d9 | 2023-24 (records labeled 2022-23) | 2026-12-01 | https://data.cityofchicago.org/d/cu4u-b4d9 |
| Chicago Public Schools | School Profile Information SY2425 | 3dhs-m3w4 | 2024-25 | 2026-12-01 | https://data.cityofchicago.org/d/3dhs-m3w4 |
| Chicago Public Schools | School Progress Reports SY1516 | fvrx-esxp | metrics for 2014, 2015 | 2026-12-01 | https://data.cityofchicago.org/d/fvrx-esxp |
| Chicago Public Schools | School Progress Reports SY1617 | cp7s-7gxg | 2015, 2016 | 2026-12-01 | https://data.cityofchicago.org/d/cp7s-7gxg |
| Chicago Public Schools | School Progress Reports SY1718 | wkiz-8iya | 2016, 2017 | 2026-12-01 | https://data.cityofchicago.org/d/wkiz-8iya |
| Chicago Public Schools | School Progress Reports SY1819 | dw27-rash | 2017, 2018 | 2026-12-01 | https://data.cityofchicago.org/d/dw27-rash |
| Chicago Public Schools | School Progress Reports SY2122 | ngix-dc87 | 2020, 2021 | 2026-12-01 | https://data.cityofchicago.org/d/ngix-dc87 |
| Chicago Public Schools | School Progress Reports SY2223 | d7as-muwj | 2021, 2022 | 2026-12-01 | https://data.cityofchicago.org/d/d7as-muwj |
| Chicago Public Schools | School Progress Reports SY2324 | 2dn2-x66j | duplicate of SY2223 (not used for values) | 2026-12-01 | https://data.cityofchicago.org/d/2dn2-x66j |
| Chicago Public Schools | School Progress Reports SY2425 | twrw-chuq | 2022, 2023 | 2026-12-01 | https://data.cityofchicago.org/d/twrw-chuq |
| Chicago Public Schools | Progress Report Cards (2011-2012) | 9xs2-f89t | 2011 | 2026-12-01 | https://data.cityofchicago.org/d/9xs2-f89t |
| Chicago Public Schools | High School Progress Report Card (2012-2013) | qemx-3d9f | 2011, 2012 | 2026-12-01 | https://data.cityofchicago.org/d/qemx-3d9f |
| Chicago Public Schools | High School Progress Report (2013-2014) | 2m8w-izji | 2012, 2013 | 2026-12-01 | https://data.cityofchicago.org/d/2m8w-izji |
| City of Chicago | Community Areas boundaries (local copy `data/raw/geo/ca_all.geojson`) | — | current | (repo) | — |
| U.S. Census Bureau | ACS 5-year: total population and under-18 share by CA (already compiled in `outputs/tables/census_indicators_ca.csv` by `12_census_indicators.py`) | — | 2013-17, 2020-24 (also 2006-10, 2011-15, 2015-19) | (repo) | https://api.census.gov |

School-location datasets for SY1415–SY2526 were also cached for reference. They contain no enrollment and were not needed, because every profile record has coordinates.

**Not available on the portal.** There is no School Profile dataset for SY2019-20 or SY2025-26. There are no Progress Reports for SY2014-15 (class of 2014), SY2019-20 or SY2020-21, and the 2011–2014 report cards contain no district averages. There is no school-level enrollment before SY2016-17. CPS's historical 20th-day enrollment files and its Space Utilization reports are published only on cps.edu, which is **blocked** in this environment. The Illinois Report Card (ISBE) is also unreachable.

## 3. Unit of analysis and geography

- **Unit:** a CPS school-year record from the profile dataset (one row per school). "Pilsen schools" means **CPS schools whose profile coordinates fall inside CA 31**, assigned by point-in-polygon with shapely. All 5,245 school-year records were located, with no failures. Peer areas and CPS totals are built the same way. "CPS (all schools)" is the sum of every profile record.
- **Location is not residence.** A school located in Pilsen enrolls students from elsewhere, and Pilsen children attend schools elsewhere. The plan itself (p. 51) cites about 1,500 Pilsen school-age children attending schools outside the neighborhood. Charter, options and choice schools (Instituto Health Sciences, Acero de las Casas, YCCS Addams) draw citywide. Even Juarez, a neighborhood high school, has an attendance boundary that extends beyond CA 31. Enrollment at schools located in Pilsen therefore measures **demand for Pilsen's school buildings**, not the schooling of Pilsen's children.
- **Attendance boundaries** are published for every year from SY1415 to SY2627 (see the catalog), but student-level residence data are not public. Boundaries alone cannot apportion enrollment to areas of residence, so this module does not use them.
- **Ecological caveat:** school-level shares such as % low-income or % EL describe the students in Pilsen's buildings, not Pilsen's resident children (Robinson, 1950). The ratio of "students enrolled in area schools per 100 resident children" is an aggregate index, not an enrollment rate. The two counts come from different populations: the numerator includes non-residents, and the denominator includes children aged 0–4 and children in private or Catholic schools.

## 4. Variable definitions

| Variable | Definition |
|---|---|
| Enrollment | `student_count_total` in the School Profile dataset (all grades CPS reports for the school; whether pre-K is included is not documented) |
| Level | Elementary = `primary_category` ES or MS; High school = HS |
| Sector | School type from the Progress Report of the same or nearest year, joined by `school_id`. **District neighborhood** = Neighborhood. **Charter/contract** = Charter, Contract. **Options/alternative** = Citywide-Option, or any school ever listed in profile `network` "Options". **District choice/specialty** = Magnet, Selective enrollment, Regional gifted center, Classical, Military, Career academy, Small, Special Education, Virtual. A school's sector is held constant across years. |
| % low-income, % EL, % Hispanic | `student_count_low_income`, `student_count_english_learners`, `student_count_hispanic` ÷ `student_count_total`, summed over schools before dividing (enrollment-weighted) |
| 5-year / 4-year cohort graduation rate | CPS cohort graduation rate for the graduating class of year *t* (`Graduation_5_Year_School_Pct_Year_k`; CPS district value from `..._CPS_Pct_...`). For 2011–2013 the values come from the report-card columns. |
| Freshman on-track | % of first-time 9th graders with ≥5 full-year credits and ≤1 semester F in a core course (CPS definition; Allensworth & Easton, 2005) |
| College enrollment | % of graduates enrolling in college (CPS/National Student Clearinghouse) in the fall after graduation, as reported |
| Attendance | Student attendance rate for report year *k*. The CPS comparator is the **unweighted mean of non-Options CPS high schools** in the same report, computed by us. The report's own `Student_Attendance_Avg_Pct` is a single all-grades district value, so it is not a high-school benchmark. |
| Resident children | ACS 5-year total population × under-18 share. MOE ≈ √((s·MOE_P)² + (P·MOE_s)²) (U.S. Census Bureau, 2020). A change is "significant" if |Δ| > √(MOE₁² + MOE₂²). |

## 5. Methods

1. **Download and cache** (`fetch()`): download the full CSV and the metadata JSON. On re-runs the script reads the cache.
2. **Geocoding:** point-in-polygon of `school_latitude`/`school_longitude` against the 77 CA polygons (STRtree index).
3. **Year alignment.** The profile datasets are refreshed throughout the year and were last refreshed in the autumn *after* their title year. Several record-level `school_year` labels run one year ahead of the title: SY1819 is labeled "2019-2020", SY2021 is labeled "2021-2022" and SY2324 is labeled "2022-2023" (see `cps_snapshot_years.csv`). The district totals also fall more steeply between snapshots than a title-year reading implies. For example, Paul Robeson HS operated during SY2017-18 but is already absent from the "SY1718" file, which was refreshed in October 2018. The counts may therefore describe the following autumn. **The primary series is indexed by the publisher's title year**, which is transparent and reproducible. Every target and change computation is repeated under the alternative "+1 year" reading (`cps_target_check.csv`). Because the analysis compares change over 8 years, a one-year shift alters annualized rates slightly but never the sign or the conclusions.
4. **Openings, closures and renamings** are handled by `school_id`, which stays stable through renamings: Instituto Justice Lozano Mastery became Instituto – Justice and Leadership (400164), and Jungman became Jungman STEM Magnet in SY2024-25. No CPS school in CA 31 opened or closed between SY2016-17 and SY2024-25. YCCS-Jane Addams (400134) is still listed but reports 0 students from SY2021-22 on. Its enrollment is counted as 0, not as missing. Peer and citywide totals include whatever schools exist in each snapshot, so closures and openings count as real changes in seats.
5. **Missing years:** SY2019-20 (profile) and the 2014 and 2019 graduating classes (reports) are left as gaps and are not interpolated. In the charts the line breaks or the gap is marked.
6. **Changing definitions:**
   - Low-income status moved toward direct certification under universal free meals (Community Eligibility), so the level of % low-income is not comparable over time. The SY1718 snapshot's low-income counts are about 12 points lower district-wide than both neighboring snapshots for the same schools: 65.6% vs 77.9% and 78.7%. That snapshot is flagged and omitted from the low-income chart.
   - Progress Reports carry values for "year 1" and "year 2". Where two reports give the same metric and year, the later report is kept as the latest revision. Across all CPS high schools, overlapping values were identical in 4,828 of 4,839 school-metric-years. The 11 exceptions are all attendance, and they differ by at most 1.0 pp.
   - The SY2324 Progress Report dataset (`2dn2-x66j`) reproduces SY2223 row for row (`progress_report_year` 2022), so it is ignored.
7. **Child population:** ACS 2013-17 (centered on 2015, the plan's baseline) is compared with ACS 2020-24 (the latest). Enrollment change is measured SY2016-17 → SY2024-25.
8. **Target check:** baseline SY2016-17; "Year 5" is SY2022-23, since the plan was adopted in October 2017 and Year 1 is 2018. The check is repeated for four universes of schools and under both year readings.

## 6. Results

1. **Enrollment at schools located in Pilsen fell by about a fifth, roughly twice the district-wide rate.** Enrollment went from **6,989** (SY2016-17) to **5,403** (SY2024-25), **−22.7%**. Over the same period CPS fell −11.9% (369,504 → 325,370). The low point was 5,200 in SY2023-24, followed by a small rebound (+3.9%) in SY2024-25. The decline matches Pilsen's Latino peer areas: Little Village −28.6%, Brighton Park −25.4%, McKinley Park −32.9%. It is steeper than Bridgeport (−12.5%) and the Near West Side (−13.7%). (Figure E1, `cps_enrollment_by_area.csv`)
2. **The decline was heavier in elementary grades.**
   - Elementary enrollment fell from 4,266 to 3,232 (**−24.2%**; CPS −14.2%). The 10 district elementary schools fell from 3,989 to 3,023 (−24.2%), and most of that loss happened before SY2021-22.
   - Several schools lost around 40% of their students: Orozco 541→280, Ruiz 699→464, Finkl 364→243, Pickard 444→311.
   - Pilsen's high-school enrollment fell from 2,723 to 2,171 (−20.3%; CPS −6.7%). Juarez went from 1,739 to 1,508 (−13.3%).
   - By sector, district neighborhood schools fell from 5,728 to 4,531 (−20.9%), charter/contract from 1,019 to 768 (−24.6%), and options from 242 to 104. There are no district choice or specialty schools in CA 31. (Figure E2)
3. **Enrollment fell in proportion to the resident child population.** Pilsen's under-18 population fell from about 7,275 (ACS 2013-17) to 5,596 (ACS 2020-24), **−23.1%**, a statistically significant change at 90% confidence. Enrollment at schools located in Pilsen fell −22.7%. The ratio of students enrolled in Pilsen schools per 100 resident children was essentially unchanged: 96.1 → 96.6. Citywide the pattern is similar: children −10.3%, CPS enrollment −11.9%, ratio 63.0 → 61.9. Over this period the loss of enrollment in Pilsen is therefore a demographic story (fewer children), not evidence of Pilsen schools losing market share. (`cps_enrollment_vs_children.csv`)
4. **The share of English learners rose sharply and Pilsen's schools remain overwhelmingly Hispanic.**
   - EL share: 31.5% → **51.4%** (CPS 17.4% → 27.3%). The jump between SY2023-24 and SY2024-25 (44.4% → 51.4%) coincides with the 2023–24 arrival of newcomer families in Chicago. This is an interpretation, not tested here.
   - Hispanic share: 92.7% → 90.3% (CPS ~47%).
   - Low-income share (as measured): 90.7% → 79.1% (CPS 77.8% → 67.7%). The decline mostly reflects how low-income status is measured (see §5.6), and the gap with CPS (about 11–13 points) is stable. (Figure E4)
5. **Juarez graduation: the 2011–2016 gain is confirmed, and Juarez has since converged with CPS.**
   - The 5-year cohort rate rose from 56.2% (class of 2011) to 80.9% (2016), **+24.7 pp**. CPS rose from 69.9% (2015) to 73.5% (2016).
   - After 2016 Juarez stayed at 78–83% while CPS kept rising. Juarez fell below CPS in 2020–2022 (e.g., 78.0 vs 82.5 in 2020) and was at par in 2023: 86.6% vs 85.6%.
   - On the 4-year rate, Juarez reached 83.8% in 2022 and 2023 (CPS 82.9% and 84.0%). (Figure E3, `cps_juarez_graduation.csv`)
6. **Other Juarez outcomes are mixed.**
   - **Freshman on-track** rose from 71.1% (2011) to a peak of 92.2% (2014), then held at 84–88% (86.0% in 2023 vs CPS 88.7%).
   - **College enrollment** stayed 10–15 points below CPS through 2022 (46.5% vs 61.8%). The reported 79.5% for 2023 (CPS 65.2%) is a 33-point one-year jump and should be confirmed with CPS before it is cited.
   - **Attendance** fell from about 89–90% (2014–2016) to 76–79% (2021–2023), in line with the post-pandemic fall at CPS high schools (unweighted HS mean 77–80%).
   - Pilsen's charter high school (Instituto Health Sciences) graduates 84–88% of students, but its college enrollment fell from 68.2% (2018) to 29.0% (2023). (`cps_hs_outcomes.csv`)
7. **The plan's enrollment target was not met.** Against the "+20% by Year 5" target, enrollment at all CPS schools in CA 31 changed **−23.7%** between SY2016-17 and SY2022-23. District neighborhood schools changed −23.4% and district elementary schools −29.9%. The result is the same under the +1-year reading (−23.6%). It is still −22.7% through SY2024-25. Given finding 3, a +20% target would have required a large reversal of Pilsen's child-population decline or a large shift of Pilsen children back from schools outside the neighborhood. The data cannot tell whether the specialization and marketing actions (Actions 1.1–1.4) slowed the decline.

## 7. Verification of the 2017 plan

| Indicator | Plan value | Plan page | Recomputed | Status | Note |
|---|---|---|---|---|---|
| Total yearly enrollment, Pilsen public schools, 2005 | 6,534 | 52 | — | Not verifiable | No 2005 school-level enrollment on the City portal; CPS historical files are on cps.edu (blocked). |
| Total yearly enrollment, Pilsen public schools, 2016 | 4,618 | 52 | 5,728 (11 district schools incl. Juarez); 3,989 (10 district elementary); 4,266 (all elementary incl. charter) | Not reproduced | 6,534 → 4,618 is exactly −29.3%, the plan's "elementary declined 29%", so the chart is probably **elementary-only** although its title says "total". Our closest universe (10 district elementary) is 13.6% lower. Possible reasons: pre-K inclusion, a different count date, or a different school list. |
| Elementary enrollment change 2005–2016 | −29% | 52 | — | Not verifiable | No 2005 baseline on the portal. Internally consistent with 6,534 → 4,618. |
| Juarez 5-yr graduation rate, 2011 / 2012 / 2013 | 55.6 / 68.0 / 67.7% | 52 | 56.2 / 68.8 / 69.3% | Not reproduced | Differences of +0.6, +0.8 and +1.6 pp. The portal holds the rates as first published in 2012-13 and 2013-14. CPS re-issued cohort rates after its 2015 dropout-coding audit, and the plan's lower values match that revised vintage, which is not on the portal. |
| Juarez 5-yr graduation rate, 2014 | 74.0% | 52 | — | Not verifiable | The SY2014-15 Progress Report is not on the portal. |
| Juarez 5-yr graduation rate, 2015 / 2016 | 80.8 / 80.9% | 52 | 80.8 / 80.9% | **Confirmed** | SY1617 / SY1718 Progress Reports |
| CPS 5-yr graduation rate, 2011–2014 | 56.9 / 59.3 / 62.5 / 66.3% | 52 | — | Not verifiable | District averages are not in the 2011–2014 report-card datasets. |
| CPS 5-yr graduation rate, 2015 / 2016 | 69.9 / 73.5% | 52 | 69.9 / 73.5% | **Confirmed** | SY1617 Progress Report, CPS columns |
| Juarez graduation rate increased 25 pp, 2011–2016 | +25 pp | 52 | +24.7 pp | **Confirmed** | The plan chart implies +25.3 pp. Both round to 25. |
| Target: "+20% enrollment" at Pilsen schools by Year 5 (Strategy 1, Action 1.2) | +20% | 56 | −23.7% (all CA-31 schools), −23.4% (district neighborhood), SY2016-17 → SY2022-23 | **Not met** | −22.7% through SY2024-25. Robust to the year-alignment reading. |

Machine-readable version: `outputs/tables/cps_verification_2017.csv` (columns `indicator, plan_value, plan_page, recomputed, status, note, primary_source`). That file lists each graduation year on its own row.

Not verified (no public data): "eight of the ten public elementary schools were listed as 'underutilized' in the 2015 CPS Space Utilization report" (p. 51), because that report is on cps.edu, and "≈1,500 Pilsen children attend schools outside the neighborhood" (p. 51), because student residence data are not public.

## 8. Threats to validity and limitations

- **Snapshot timing.** The count date of each profile snapshot is undocumented, and record labels disagree with titles (§5.3). Levels may be shifted by up to one school year. Changes over the full period are robust to this, but year-to-year movements, such as the SY2024-25 rebound, should be read cautiously.
- **Pre-K and grade coverage.** Whether `student_count_total` includes pre-K is undocumented and may vary between years. This probably contributes to the gap with the plan's 4,618.
- **Location vs residence** (§3). The analysis cannot say where Pilsen's children go to school, and it cannot score Action 1.3 (re-enrolling families who use schools outside Pilsen).
- **Vintage effects in graduation rates.** CPS revised cohort graduation rates after 2015. Pre-2014 values from the portal belong to an earlier vintage than the plan's and than later reports. Rates for small schools (Instituto Justice, YCCS) are volatile.
- **Measurement changes:** low-income definitions (§5.6); EL identification and reclassification policies; pandemic-era attendance and on-track rules (SY2019-20 and SY2020-21 had no reports and altered grading).
- **Missing years:** SY2019-20 profile; 2014 and 2019 graduating classes; CPS benchmarks before 2014.
- **ACS sampling error.** Under-18 counts have 90% MOEs of about ±650–690 in CA 31 (≈±10%). The 2013-17 → 2020-24 decline is significant, but the ratio in finding 3 carries that uncertainty. ACS 5-year periods are also not aligned with school years.
- **Data errors:** the SY2324 progress-report duplicate; YCCS Addams listed with 0 students; the 2023 Juarez college-enrollment jump. Each is documented and none is corrected silently.
- **No causal claims.** The module describes trends and does not identify the effects of plan actions.

## 9. Outputs

- Tables (`outputs/tables/`):
  - `cps_snapshot_years.csv` — dataset, title year, record label, refresh dates, CPS totals
  - `cps_school_panel.csv` — school × year, with CA, sector, level and counts
  - `cps_enrollment_by_area.csv`
  - `cps_composition_by_area.csv`
  - `cps_acs_children.csv`
  - `cps_enrollment_vs_children.csv`
  - `cps_hs_outcomes.csv` — all high schools in CA 31, with CPS comparators
  - `cps_juarez_graduation.csv`
  - `cps_target_check.csv`
  - `cps_verification_2017.csv`
- Figures (`outputs/figures/`, .png and .svg):
  - `E1_enrollment_index`
  - `E2_pilsen_enrollment_by_sector`
  - `E3_juarez_graduation`
  - `E4_composition`

## 10. References

Allensworth, E. M., & Easton, J. Q. (2005). *The on-track indicator as a predictor of high school graduation*. Consortium on Chicago School Research, University of Chicago.

Chicago Public Schools. (2017–2024). *Chicago Public Schools – School profile information* [SY1617, SY1718, SY1819, SY2021, SY2122, SY2223, SY2324, SY2425; Data sets 8i6r-et8s, w4qj-h7bg, kh4r-387c, 83yd-jxxw, 2dem-8rq7, 9a5f-2r4p, cu4u-b4d9, 3dhs-m3w4]. City of Chicago Data Portal. Retrieved December 1, 2026, from https://data.cityofchicago.org

Chicago Public Schools. (2016–2026). *Chicago Public Schools – School progress reports* [SY1516, SY1617, SY1718, SY1819, SY2122, SY2223, SY2324, SY2425; Data sets fvrx-esxp, cp7s-7gxg, wkiz-8iya, dw27-rash, ngix-dc87, d7as-muwj, 2dn2-x66j, twrw-chuq]. City of Chicago Data Portal. Retrieved December 1, 2026, from https://data.cityofchicago.org

Chicago Public Schools. (2012–2014). *Chicago Public Schools – Progress report cards (2011-2012)*; *High school progress report card (2012-2013)*; *High school progress report (2013-2014)* [Data sets 9xs2-f89t, qemx-3d9f, 2m8w-izji]. City of Chicago Data Portal. Retrieved December 1, 2026, from https://data.cityofchicago.org

City of Chicago. (n.d.). *Boundaries – Community areas* [Data set]. City of Chicago Data Portal. https://data.cityofchicago.org

Robinson, W. S. (1950). Ecological correlations and the behavior of individuals. *American Sociological Review, 15*(3), 351–357.

UIC Great Cities Institute. (2017). *Pilsen quality-of-life plan: Mi barrio, my neighborhood* (Produced for the Pilsen Planning Committee). University of Illinois at Chicago.

U.S. Census Bureau. (2020). *Understanding and using American Community Survey data: What all data users need to know*. U.S. Government Publishing Office.

U.S. Census Bureau. (2018–2025). *American Community Survey 5-year estimates, 2013–2017 and 2020–2024* [Data sets]. Retrieved via https://api.census.gov
