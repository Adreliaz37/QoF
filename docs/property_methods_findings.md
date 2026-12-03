# Property, Assessment and Tax: Methods and Findings

**Module:** Housing market, assessed values, housing stock, exemptions and foreclosure for the Lower West Side / Pilsen (Chicago Community Area 31), compared with five peer community areas and the City of Chicago, 2010–2025, with 2026 partial.
**Script:** `scripts/80_assessor_property.py` · **Data accessed:** 1 Dec 2026 · **Raw cache:** `data/raw/assessor/` (filtered pulls, gzip CSV, 44 MB total)

---

## 1. Research questions

1. **Housing market.** How have arm's-length residential sale volumes and median prices (nominal and 2024 $) changed in Pilsen since the plan's 2016 baseline? Results are broken down by property class (single-family, 2–6 flat buildings, condominiums) and compared with the peer areas and Chicago. Price per square foot is reported where building size is recorded. A repeat-sales index controls for changes in which properties sold.
2. **Assessment.** How have assessed and implied market values changed, and how accurate and uniform are Pilsen's assessments under IAAO ratio-study standards?
3. **Stock change.** Has Pilsen's stock of 2–6 flat buildings changed? The plan's Housing Strategy 3 targets owners of 2–7 unit buildings. How many condominium buildings were created, either by conversion or by new construction? How much has been built since 2017?
4. **Exemptions.** Can public data score Housing Action 4.5 (p. 23: "Initiate 100 property tax freezes (yr 1), 240 exemptions & freezes (yr 3), 500 (yr 5)")?
5. **Foreclosure.** Can public data score Housing Action 4.2 (p. 23: "Reduce foreclosure rate to 1 per 200 parcels", Year 5)?
6. **Triangulation.** How do owner-reported ACS home values, including the plan's p. 17 figure of $198,006, compare with transacted sale prices?

## 2. Data provenance

All data were accessed on **2026-12-01** from the Cook County Open Data portal (Socrata SODA API). Only filtered or aggregated queries were used. No county-wide raw table was downloaded.

| Publisher | Dataset title | Socrata ID | Years used | Filter applied | URL |
|---|---|---|---|---|---|
| Cook County Assessor's Office (CCAO) | Assessor – Parcel Universe (Historical) | `nj4t-kc8j` | 2018–2026 (community-area field) | PIN10 → CA for tax years 2018, 2022, 2026; server-side counts by year × CA × class; tax codes by CA (2019) | https://datacatalog.cookcountyil.gov/d/nj4t-kc8j |
| CCAO | Assessor – Parcel Sales | `wvhk-k5uv` | sale dates 2010-01-01 to 2026-11 | townships 70–77 (City of Chicago), classes 2xx | https://datacatalog.cookcountyil.gov/d/wvhk-k5uv |
| CCAO | Assessor – Assessed Values | `uzyt-m557` | 2010–2026 | 22 assessor neighbourhoods covering the six study CAs, classes 2xx; server-side Chicago counts by class | https://datacatalog.cookcountyil.gov/d/uzyt-m557 |
| CCAO | Assessor – Residential Single and Multi-Family Improvement Characteristics | `x54s-btds` | 2025 | townships 70–77 | https://datacatalog.cookcountyil.gov/d/x54s-btds |
| CCAO | Assessor – Residential Condominium Unit Characteristics | `3r7i-mrz4` | 2025 (all years for parking/common-area flags) | townships 70–77 | https://datacatalog.cookcountyil.gov/d/3r7i-mrz4 |
| CCAO | Assessor [Archived 05-11-2022] – Residential Exemption Amounts | `a536-gjbq` | 2010–2019 | tax codes containing Pilsen PINs | https://datacatalog.cookcountyil.gov/d/a536-gjbq |
| Cook County Recorder of Deeds | Foreclosures – 2011 Complete! | `epxa-9ihc` | 2011 | PIN areas present in Chicago | https://datacatalog.cookcountyil.gov/d/epxa-9ihc |
| Cook County Recorder of Deeds | Foreclosures – 2012 January 1 to November 29 | `9br9-dhca` | 2012 (Jan 1 – Nov 29) | same | https://datacatalog.cookcountyil.gov/d/9br9-dhca |
| Cook County Recorder | Foreclosures – 2013 through March 27, 2015 | `nk2q-7kjv` | 2013–2014 (2015 Q1 discarded) | same | https://datacatalog.cookcountyil.gov/d/nk2q-7kjv |
| Cook County Treasurer | Treasurer – Annual Tax Sale | `55ju-2fs9` | tax sales 2011–2014 | same | https://datacatalog.cookcountyil.gov/d/55ju-2fs9 |
| U.S. Census Bureau (via census module) | ACS 5-year, B25077 median value; owner occupancy | — | 2011–15, 2013–17, 2015–19, 2020–24 | `outputs/tables/census_indicators_ca.csv` | https://api.census.gov |
| U.S. Bureau of Labor Statistics | CPI-U, U.S. city average, annual average (CUUR0000SA0) | — | 2010–2024 | — | https://www.bls.gov/cpi/ |

**Searched but not available (blocked or absent).**
- **PIN-level homeowner, senior and senior-freeze exemptions.** No such dataset exists on the portal. CCAO's PIN-level exemption data and the PTAXSIM database are hosted outside the allowed domains.
- **Recorder foreclosure filings after 27 March 2015.** None are published on the portal.
- **Treasurer tax-sale files after 2014.** None are published.
- **Clerk tax-rate files after 2010.** None are published.

## 3. Unit of analysis and geography

- **Unit.** The PIN, Cook County's 14-digit Property Index Number. Each condominium unit has its own PIN (class 299). Its first 10 digits (the **PIN10**) are the building lot. Sales and assessments are therefore counted per unit for condos and per parcel for houses and flats. "Condo buildings" are counted as distinct PIN10s that carry at least one class-299 PIN.
- **Assignment to community areas.**
  - The Assessor publishes `chicago_community_area_num` only for tax years 2018 and later.
  - A PIN10 → CA lookup was built from the 2018, 2022 and 2026 Parcel Universe: 610,570 PIN10s. Eight PIN10s had more than one CA, and the modal CA was used.
  - Every sale, assessment, foreclosure or tax-sale PIN was assigned through its PIN10.
  - PINs whose PIN10 no longer exists after 2017 (retired by a division or condo declaration) fell back to the modal CA of their **7-digit tax block**. A tax block is about one city block.
  - Coverage: 100% of 775,712 residential deeds were assigned. 1.4% used the block fallback, almost all of them before 2018 (Pilsen: at most 16 sales in any year).
- **Chicago** is the sum of CAs 1–77 within the city's eight townships (70–77). City parcels in suburban townships (mainly O'Hare) are excluded; they have negligible residential sales. Chicago stock counts before 2018 come from server-side counts for townships 70–77.
- **Assessed values** were pulled for the 22 assessor neighbourhoods that contain the six study CAs. Pilsen is almost entirely neighbourhood 77141, which held about 8,800 PINs every year from 2010 to 2026.

## 4. Definitions

- **Property classes** (CCAO residential classification):
  - **Single-family:** 202–210, 234, 278.
  - **2–6 flat:** 211 (apartment building, 2–6 units) and 212 (mixed-use commercial/residential, 6 units or fewer).
  - **Condominium:** 299. Parking-space and common-area PINs, identified by the `is_parking_space` and `is_common_area` flags, were removed.
- **Arm's-length filter.** A sale is kept only if all of the following hold:
  - `sale_filter_less_than_10k` = False.
  - `sale_filter_deed_type` = False. This drops quit-claim, executor, "other" and similar deeds under CCAO's own rule.
  - `sale_filter_same_sale_within_365` = False.
  - `is_multisale` = False and `num_parcels_sale` ≤ 1. A portfolio deed's price cannot be attributed to a single PIN.
  - The PIN is not a condo parking or common-area PIN.

  Effect: in Pilsen in 2016, 402 deeds in residential classes reduce to 194 arm's-length sales; in Chicago in 2025, 35,273 reduce to 25,359 (`property_sales_filter_counts.csv`).
  **Sensitivity check:** additionally drop "distressed" sales whose seller is a lender, GSE, HUD/VA, sheriff or judicial-sale entity (regular expression in the script). The Pilsen 2025 median is unchanged ($497,500 vs $495,000).
- **Corporate buyer.** A buyer name containing LLC, Inc., Corp., L.P., Ltd., Holdings, Properties, Invest*, Capital, Realty, Development, Group, Ventures, Partners, Enterprises, Fund, Management or Homes. Land trusts are counted as individuals.
  - In 2015 and 2016, 22% and 11% of buyer names city-wide are blank or "UNKNOWN". Entity names appear to have been withheld in those years, so both years are suppressed.
- **Real dollars.** Values are converted to 2024 $ with the CPI-U annual average: 2010 218.056, 2011 224.939, 2012 229.594, 2013 232.957, 2014 236.736, 2015 237.017, 2016 240.007, 2017 245.120, 2018 251.107, 2019 255.657, 2020 258.811, 2021 270.970, 2022 292.655, 2023 304.702, 2024 313.689.
  - **2025 and 2026 use the 2024 index**, so their "real" values are nominal. They are flagged in the tables.
  - The 2011–2014, 2017 and 2018 values are BLS published annual averages added to the supplied list.
- **Implied market value** = assessed value × 10. Chicago residential property is assessed at 10% of market value. The final value is the Board of Review value, else the Assessor certified value, else the mailed value. 2026 is "certified" only.

## 5. Methods

- **Medians and CIs.** Medians use nonparametric percentile **bootstrap 95% CIs**: B = 2,000 resamples for sale prices and price per square foot, B = 500 for assessed values, seed fixed.
- **Small-n suppression.** Any cell with **fewer than 20 sales** is suppressed: the estimate is set to NaN and n is kept. Price per square foot is suppressed for Pilsen condos because only about 50% of unit records have a size.
- **Repeat-sales index** (Bailey, Muth & Nourse, 1963; Case & Shiller, 1989), nominal, 2016 = 100.
  - Pairs are consecutive arm's-length, non-distressed sales of the same PIN in different years and the same class group.
  - Pairs whose absolute annualised log change exceeds 0.4 are dropped as likely rehab or teardowns.
  - The index is OLS on year dummies. 95% CIs come from a pair bootstrap (B = 300).
  - Areas with fewer than 200 pairs are omitted. Pilsen has 461 pairs; Chicago has 99,802.
  - The index addresses the main weakness of medians: changes in the mix of properties sold, such as Pilsen's new-construction condos.
  - A hedonic model was not fitted. CCAO characteristics are a 2025 snapshot and would mis-measure older sales of rehabbed buildings.
- **Ratio study** (IAAO, 2013).
  - Ratio = (certified AV of the sale year × 10) ÷ sale price, for arm's-length, non-distressed single-family and 2–6 flat sales.
  - Ratios outside 3 × IQR of the log ratio are trimmed.
  - Reported: median ratio (level), coefficient of dispersion (COD, uniformity) and price-related differential (PRD, vertical equity; above 1.03 means regressive). Each has a bootstrap CI (B = 1,000).
  - IAAO targets: level 0.90–1.10; COD 5–15 for older, heterogeneous housing; PRD 0.98–1.03.
- **Stock and conversions.**
  - Stock = PIN counts by class and tax year from the assessed-value panel, cross-checked against the Parcel Universe CA attribute for 2018 onwards. The two agree exactly for Pilsen 2–6 flats in 2018–2024.
  - Condo conversions usually receive new PIN10s, so a building cannot be followed through its PIN. A **new condo building** is a PIN10 carrying class-299 PINs for the first time.
    - It is classed as a **conversion** if the median year built of its units is earlier than the first year minus 3.
    - It is classed as **new construction** otherwise.
  - "Retired" condo PIN10s, meaning deconversion or demolition, are counted but cannot be told apart.
- **Foreclosure rate.**
  - Numerator: unique PINs with a recorded lis pendens foreclosure in a year. 2012 is annualised from its 333 days of coverage.
  - Denominator: all PINs in the CA in the 2018 universe. This is the earliest year with a CA attribute, so it is slightly later than the 2011–2014 numerators.
  - Expressed per 200 parcels to match the plan.

## 6. Results

**F1 – Prices: Pilsen's values rose much faster than Chicago's after 2016.**
- The median arm's-length sale (single-family, 2–6 flat and condo combined) rose from **$337,900 in 2016 (95% CI 297,000–367,300; n = 184)** to **$471,000 in 2024** (2024 dollars), +39%; Chicago rose 8% ($300,600 → $325,000). The 2025 median ($495,000) is nominal: no full-year 2025 CPI average was available.
- Chicago over the same period: see above (2025 values are nominal and not comparable with the deflated 2016 value).
- **2–6 flats:** Pilsen $392,100 (335,900–424,800) → $512,500 (460,000–640,000). Chicago $304,500 → $450,000.
- **Single-family:** Pilsen $222,200 (202,600–325,400; n = 27) → $500,000 (300,000–550,000; n = 29). The CI is wide.
- **Condos:** Pilsen $308,800 (283,300–339,800) → $400,000 (360,000–495,000). Chicago condos were flat in real terms ($339,800 → $338,000).
- **Price per square foot, 2–6 flats (2024 $):** Pilsen $143 (133–156) in 2016 → $198 (165–231) in 2025. Chicago $105 → $163.
- (`property_sales_medians.csv`, `property_price_per_sqft.csv`; Figure R1)

**F2 – Same-property appreciation confirms the price rise, but Pilsen was not the fastest-rising area.**
- The repeat-sales index for Pilsen reached **182.9 in 2025 (95% CI 166.2–201.7; 2016 = 100, nominal)**, against **158.6 for Chicago (157.2–159.8)**. Deflated, that is about +40% real for Pilsen and +21% for Chicago.
- Three peer areas with mostly Latino populations appreciated faster from a lower base: Little Village **295.5 (244.4–356.9)**, McKinley Park 281.3 (216.1–380.0) and Brighton Park 237.9 (202.5–283.7). The Near West Side rose least (131.3).
- Pilsen's rise is therefore part of a south-west-side wave, not unique to it.
- Before the plan, Pilsen's index rose from 59.4 in 2010 to 100 in 2016, already ahead of Chicago (75.2 → 100).
- (`property_repeat_sales_index.csv`; Figure R2)

**F3 – Volume fell: there are fewer sales now than at the 2016 baseline.**
- Pilsen arm's-length sales were 184 in 2016 and 221 at the 2017 peak, then fell to 132 in 2024 and 155 in 2025. That is a turnover of about 2% of residential PINs a year.
- Chicago follows the same pattern: 30,466 in 2016 → 24,530 in 2025.
- Pilsen medians therefore rest on fewer than 200 sales a year. Single-family and condo cells often have n < 40.

**F4 – The 2–6 flat stock held steady; condominiums are the growth segment.**
- Class 211/212 PINs in Pilsen: **3,495 in 2010, 3,491 in 2016, 3,513 in 2025 (+0.6% vs 2016)**. Chicago lost 2.6% over the same period (134,302 → 130,852).
- Reclassification ran both ways in Pilsen: 76 flat → single-family changes and 88 single-family → flat changes over 2011–2026.
- Condominium PINs rose from **467 (2016) to 713 (2025), +53%**. Condo buildings (PIN10s) went from 62 to 118.
- Of 67 new condo PIN10s in 2011–2026, **53 are new construction and 9 are conversions** of older buildings (5 are of unknown age). Together they added 299 units. Five condo PIN10s were retired.
- In the 2025 characteristics file, 30% of Pilsen's condo units (177 units in 48 buildings), 59 two-to-six flats and 14 single-family houses were built in 2017 or later.
- The 2–6 flat stock was not visibly eroded. New supply came as small condo buildings.
- (`property_stock_by_class.csv`, `property_condo_conversions.csv`, `property_new_construction.csv`; Figure R3a)

**F5 – Investors are more active in Pilsen than city-wide.**
- Companies bought **34.8% (28.9–41.3%) of Pilsen's arm's-length purchases in 2017**, against 14.6% in Chicago. For 2–6 flats the figures were **46% vs 26%**.
- In 2025 the gap narrowed: 23.2% (17.3–30.5%) vs 16.3% overall, and 34.8% (25.7–45.2%) vs 31.1% for 2–6 flats.
- This bears directly on Housing Strategy 3: owners of 2–7 unit buildings being pressured to sell.
- (`property_corporate_buyers.csv`; Figure R3b)

**F6 – Assessments rose but remain non-uniform and regressive.**
- **Implied market values** (Board final) for Pilsen roughly doubled between the 2016 and 2025 tax years:
  - 2–6 flats: $267,300 → $477,640.
  - Single-family: $175,075 → $300,010.
  - Condos: $171,000 → $325,320.
  - The largest steps were the city reassessments of 2018 and 2021.
- **Ratio study, Pilsen:**
  - Median ratio 0.93 (0.83–0.98) in 2016 → **0.82 (0.78–0.89) in 2025**. Assessments lag the rising market and sit below the IAAO 0.90–1.10 band.
  - **COD 44.9 (36.3–57.1) → 34.2 (26.6–41.6)**: better, but more than twice the IAAO maximum of 15.
  - **PRD 1.28 (1.18–1.39) → 1.14 (1.08–1.20)**: still regressive. Lower-priced properties are assessed at higher ratios than high-priced ones.
- The peer areas show the same pattern. Before 2014, ratios well above 1 reflect values set at the 2009 peak and not lowered after the crash.
- (`property_ratio_study.csv`, `property_assessed_values.csv`; Figure R4)

**F7 – Owner-reported ACS values and transacted prices tell a consistent story that has diverged since 2016.**
- In 2011–15, the pooled Pilsen median arm's-length sale was **$173,750 (165,000–180,000; n = 606)**. The ACS median owner-reported value was $198,277 (the plan's p. 17 figure is $198,006); the sale/ACS ratio is 0.88. The single-family median sale was only $132,633.
- By 2020–24 the ratio reversed: median sale **$445,000 (425,000–460,000)** vs ACS **$362,150** (ratio 1.23).
- Sold units, especially new condos and rehabbed flats, now price above what long-time owner-occupants report. This is consistent with a widening gap between incumbent and entrant housing costs.
- For Chicago the ratio stayed between 0.93 and 1.02 throughout (`property_acs_triangulation.csv`).

## 7. Verification and target scoring

Full text is in `outputs/tables/property_verification_2017.csv`.

| Indicator | Plan value | Plan p. | Recomputed | Status | Note | Primary source |
|---|---|---|---|---|---|---|
| Median home value, Pilsen (ACS 2011–15) | $198,006 | 17 | ACS $198,277 (verified in the census module). Assessor median arm's-length sale 2011–15 = $173,750 (CI 165,000–180,000; n = 606) | Triangulated (different concepts) | Sale/ACS = 0.88. The concepts differ: self-reported value of all owner-occupied units vs prices of units that sold | ACS B25077; CCAO `wvhk-k5uv` |
| Housing 4.5: tax freezes/exemptions initiated (100 / 240 / 500) | 100 / 240 / 500 | 23 | Not computable | **Not verifiable with public data** | No PIN-level exemption data are public. The archived tax-code table suppresses 88% of the Pilsen-relevant rows, and Pilsen holds only 11% of the PINs in its main tax code (77001). Even complete counts would show stocks, not exemptions initiated by the program | CCAO `a536-gjbq`, `nj4t-kc8j` |
| Housing 4.2: foreclosure rate ≤ 1 per 200 parcels (Year 5, about 2022) | 1 / 200 | 23 | Baseline only. Pilsen lis pendens filings per 200 parcels: 4.05 (2011), 3.58 (2012), 2.70 (2013), 2.04 (2014). Chicago: 5.17, 5.01, 2.87, 1.90 | **Not verifiable for the target year** | Recorder data on the portal end in March 2015. Pilsen's 2014 baseline was about twice the target | Recorder `epxa-9ihc`, `9br9-dhca`, `nk2q-7kjv` |
| Housing 3.1 context: 2–6 flat stock (class 211/212) | Preserve 75 properties (yr 5) | 22 | 3,491 (2016) → 3,513 (2025), +0.6% | Context (outcome, not program output) | Net stock was stable; preservation cannot be attributed to the program | CCAO `uzyt-m557` |

**Exemption caveat.** Homeowner exemptions renew automatically, while the senior freeze requires annual re-application. A public count, even if it existed, would mix long-standing exemptions with new ones. It could not identify the exemptions "initiated" by the Alderman's Office, SCH, TRP or ESDC. Scoring Housing 4.5 requires program records from those organisations or a PIN-level extract from CCAO. Owner occupancy therefore falls back on ACS tenure (census module): 26.6% (±2.4) of Pilsen households owned their home in 2011–15 and 32.0% (±3.0) in 2020–24. The difference of +5.5 points exceeds the combined 90% MOE (±3.8), so the rise is significant.

**Tax delinquency (context for Strategy 3.4).** PINs offered at the Treasurer's annual tax sale, per 200 parcels in Pilsen: 3.2 (2011), 2.5, 2.9 and 2.4 (2014). Chicago: 5.2–6.4 (`property_foreclosure_taxsale_2011_2014.csv`). No later public data exist.

## 8. Threats to validity and limitations

1. **Assessment cycles.** The City triad is reassessed every three years (2009, 2012, 2015, 2018, 2021, 2024). Assessed values move in steps, and ratio studies in non-reassessment years compare stale values with current prices. The 2018 and 2021 reassessments were made under different administrations and methods (CCAO, 2021).
2. **Sales coverage and filtering.** Deeds come from the Recorder and MyDec. Flag quality varies over time, and 2015–16 have missing buyer and seller names, which weakens the distressed-sale and corporate-buyer flags for those years.
   - Each year only about 2% of PINs sell, and sold properties are not a random sample of the stock.
   - Pilsen's single-family and condo cells are small (n ≈ 15–60); the CIs reflect this.
3. **Composition.** Medians mix renovated, new and unrenovated units. The repeat-sales index reduces but does not remove this, because rehabbed resales stay in unless their change exceeds the 0.4 annual log threshold.
4. **Condo PIN handling.** One sale of a condo unit counts as one PIN, so a new 20-unit building can dominate a year's condo median. Unit square footage is missing for about half of Pilsen condo records. Parking and common-area PINs were removed using flags that CCAO maintains imperfectly.
5. **Geography.** The CA attribute exists only from 2018. Earlier PINs were mapped through their PIN10 or tax block, which would misassign split blocks on CA boundaries (1.4% of all deeds used the block fallback). Assessed values were pulled by neighbourhood codes current in 2018–2026, so the panel could miss pre-2018 PINs in neighbourhoods that were later recoded. Pilsen's PIN count is stable (about 8,800), which argues against this.
6. **Exemptions.** Exemptions renew automatically and cannot be observed publicly at PIN level (see §7). Plan target 4.5 is not scorable.
7. **Foreclosure.** The data are lis pendens filings, not completed foreclosures, and they end in 2015. The denominator mixes years (2018 parcel counts against 2011–14 filings).
8. **Class definition.** Class 212 (mixed use) is included in "2–6 flats", which follows CCAO's grouping. The plan's "2–7 units" also includes 7-unit buildings (class 313/318 and similar), which are excluded here.
9. **Real dollars.** 2025 and 2026 are not deflated; the 2024 CPI was used. 2026 is a partial year and is excluded from figures.

## 9. Outputs

- **Tables** (`outputs/tables/`):
  - `property_sales_medians.csv`, `property_sales_filter_counts.csv`, `property_price_per_sqft.csv`
  - `property_repeat_sales_index.csv`, `property_corporate_buyers.csv`
  - `property_assessed_values.csv`, `property_ratio_study.csv`
  - `property_stock_by_class.csv`, `property_condo_conversions.csv`, `property_new_construction.csv`
  - `property_foreclosure_taxsale_2011_2014.csv`, `property_exemptions_taxcode_suppression.csv`
  - `property_acs_triangulation.csv`, `property_verification_2017.csv`
- **Figures** (`outputs/figures/`, .png and .svg):
  - `R1_median_sale_prices_by_class`
  - `R2_repeat_sales_index`
  - `R3_flat_stock_and_corporate_buyers`
  - `R4_assessment_ratio_study`

## 10. References

Bailey, M. J., Muth, R. F., & Nourse, H. O. (1963). A regression method for real estate price index construction. *Journal of the American Statistical Association, 58*(304), 933–942.

Berry, C. (2018). *An evaluation of property tax assessments in Cook County*. University of Chicago, Harris School of Public Policy.

Case, K. E., & Shiller, R. J. (1989). The efficiency of the market for single-family homes. *American Economic Review, 79*(1), 125–137.

Cook County Assessor's Office. (2026). *Assessor – Parcel Sales; Assessed Values; Parcel Universe (Historical); Residential Single and Multi-Family Improvement Characteristics; Residential Condominium Unit Characteristics* [Data sets and documentation]. Cook County Open Data. https://datacatalog.cookcountyil.gov (accessed December 1, 2026).

Cook County Assessor's Office. (2021). *Residential assessment methodology: City of Chicago triad*. Data Department, CCAO. https://github.com/ccao-data

Cook County Recorder of Deeds. (2015). *Foreclosures, 2011–March 2015* [Data sets]. Cook County Open Data.

Cook County Treasurer. (2016). *Annual tax sale* [Data set]. Cook County Open Data.

Efron, B., & Tibshirani, R. J. (1993). *An introduction to the bootstrap*. Chapman & Hall.

International Association of Assessing Officers. (2013). *Standard on ratio studies*. IAAO.

Ross, R. (2017). *The impact of property tax appeals on vertical equity in Cook County, IL*. University of Chicago, Harris School of Public Policy (working paper).

U.S. Bureau of Labor Statistics. (2025). *Consumer Price Index for All Urban Consumers (CPI-U), U.S. city average, all items (CUUR0000SA0)*.

U.S. Census Bureau. (2016–2025). *American Community Survey 5-year estimates, Table B25077 and B25003*.

Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. *Journal of the American Statistical Association, 22*(158), 209–212.
