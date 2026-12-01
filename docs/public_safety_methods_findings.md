# Public Safety: Methods and Findings

**Module:** Crime trends 2007–2025 (plus 2026 year-to-date) for the Lower West Side / Pilsen (Community Area 31), compared with Chicago and five peer community areas.
**Script:** `scripts/20_public_safety.py` · **Data current through:** 23 Nov 2026 (latest incident date in the portal on 1 Dec 2026)

## 1. Data

| Source | Use |
|---|---|
| City of Chicago Data Portal, *Crimes – 2001 to Present* (Socrata `ijzp-q8t2`) | Incident counts. The script requests only **server-side SoQL aggregates** (for example `$select=year,community_area,primary_type,count(*)&$group=year,community_area,primary_type`). It never downloads raw incident rows. |
| U.S. Census Bureau API: 2010 Decennial SF1 `P001001`, 2020 Decennial PL 94-171 `P1_001N`, tracts of Cook County (17/031) | Population denominators |
| `data/processed/xwalk_tract10_ca.csv`, `xwalk_tract20_ca.csv` | Allocate tract population to the 77 community areas (tract count × `w`) |

The script reads the Census API key at run time, from the `CENSUS_API_KEY` environment variable first and then from `~/.config/qof/census_api_key`. The key is never printed or saved.

**Peer areas:** 30 South Lawndale (Little Village), 28 Near West Side, 60 Bridgeport, 59 McKinley Park, 58 Brighton Park.

## 2. Definitions

| Category | CPD `primary_type` (and description rule) |
|---|---|
| **Violent** | HOMICIDE; CRIMINAL SEXUAL ASSAULT and CRIM SEXUAL ASSAULT (the label used before 2019); ROBBERY; plus BATTERY and ASSAULT records whose `description` contains "AGGRAVATED" (aggravated battery or assault, including domestic, police-officer and protected-employee variants). Simple battery and simple assault are **excluded**. |
| **Property** | BURGLARY, THEFT, MOTOR VEHICLE THEFT, ARSON |
| **Quality-of-life (QoL)** | Seven types: NARCOTICS, CRIMINAL DAMAGE, PUBLIC PEACE VIOLATION, LIQUOR LAW VIOLATION, PROSTITUTION, GAMBLING, CRIMINAL TRESPASS. INTERFERENCE WITH PUBLIC OFFICER, WEAPONS VIOLATION and other types are deliberately left out. |
| all_offenses | Every record. Used for context only. |

- Each record is one incident, classified by CPD under its most serious offense. Counts are by `year` of occurrence.
- **Rate per 1,000** = count ÷ population × 1,000.
- **Population:**
  - 2011–2019: linear interpolation between the 2010 and 2020 census counts.
  - 2021–2026: held at the 2020 value.
  - 2007–2009: held at the 2010 value.
  - Resulting figures: LWS had 35,769 residents in 2010 and 33,751 in 2020. The sum of all CAs (Chicago) was 2,694,330 in 2010 and 2,745,830 in 2020; these are within 0.05% of the official city totals.
  - LWS lost population during 2000–2010 (about 44,000 in 2000), so holding the 2010 value overstates its 2007–2009 *rates* by about 5–8%. Counts are not affected.
- **Chicago** is the sum of CAs 1–77 for both counts and population.
- **Ranks:** 1 is the highest rate among the 77 CAs. CAs with few residents, such as the Loop, Fuller Park and O'Hare, rank high because their rates are calculated per resident.
- **Records without a community area:** records whose `community_area` is null or `0` are excluded from all CA figures. For 2007–2026 there are **4,024** such records, between 0.02% and 0.18% of each year's records. In the early years the field is mostly empty: 479,583 records in 2001 (98.7%) and 132,619 in 2002 (27.2%), which is why the series starts in 2007. See `crime_unassigned_ca_by_year.csv`.
- **2026** runs from 1 Jan to 23 Nov only. Its rows in `crime_by_ca_year.csv` are marked `partial_year=True` and hold year-to-date counts and rates, which cannot be compared with full years. For comparisons, `crime_ytd_same_window.csv` gives counts for 1 Jan–23 Nov of every year from 2007 to 2026.

## 3. Checking the 2017 plan's figures (plan p. 75)

The plan does not say how it defined each category. To find out which definitions it most likely used, the script recomputed every figure under several alternative definitions (`crime_definition_variants_2016.csv`). 2016 rates use our 2016 population estimate for LWS of 34,558.

| Indicator (plan p. 75) | Plan | Recomputed (our definitions) | Best-matching alternative definition |
|---|---|---|---|
| Violent rate, LWS, 2016 | 23.1 | **7.8** | 23.5 with *all* battery and assault included (V2) |
| Violent rate, Chicago, 2016 | 30.1 | **10.2** | 30.6 (V2) |
| Violent rank, LWS, 2016 | 36th | 37th | 36th (V2) |
| Property rate, LWS, 2016 | 24.7 | **24.7** | Same (identical to the FBI-index definition) |
| Property rate, Chicago, 2016 | 32.2 | **32.2** | Same |
| Property rank, LWS, 2016 | 44th | 46th | 46th under every variant |
| QoL rate, LWS, 2016 | 14.0 | **15.7** | 13.9 with criminal damage + narcotics only (Q5/Q6) |
| QoL rate, Chicago, 2016 | 16.5 | **19.6** | 16.3 (Q5) / 16.6 (Q6) |
| QoL rank, LWS, 2016 | 34th | 35th | 34th (Q5/Q6) |
| Violent count, Pilsen, 2007 / 2011 / 2015 (Tribune) | 317 / 232 / 228 | **321 / 236 / 230** | Close match with our definition |
| Property count, 2007 / 2011 / 2015 | 1,287 / 1,133 / 729 | **1,360 / 1,206 / 802** | +73 each year |
| QoL count, 2007 / 2011 / 2015 | 1,049 / 787 / 508 | **1,271 / 1,005 / 644** | 1,052 / 802 / 528 with criminal damage + narcotics + prostitution (Q6) |
| Change 2007–2015: violent / property / QoL | −28% / −43% / −52% | **−28% / −41% / −49%** | Q6 gives −50% |

**What explains the differences:**

1. **Violent crime, 2016 rates.** The plan's rates are about three times ours, and they are reproduced almost exactly (rates within 0.5, rank exact) by counting **every BATTERY and ASSAULT**, including simple battery and assault, as violent. Simple battery and assault are mostly domestic or minor incidents, and our definition leaves them out. The Tribune counts on the same page do match our narrower definition, which roughly equals the FBI violent index. **Page 75 therefore uses two different violent-crime definitions.** The 2016 rates cannot be compared with the 2007–2015 counts.
2. **Property crime** matches exactly: 24.7 and 32.2. The plan's figure implies about 854 incidents and we count 852. The two-place difference in rank (44th vs. 46th) probably comes from the population figures used for other CAs. GCI probably used ACS estimates, which our census interpolation does not reproduce.
3. **Quality-of-life crime.** The plan's 2016 rates and rank are reproduced by **criminal damage + narcotics** (plus prostitution, which barely changes the result). The Tribune counts are closest to the same definition. The plan's QoL category therefore probably did *not* include criminal trespass, public peace violation, liquor-law violations or gambling, all of which our seven-type definition includes. This explains why our QoL figures are 12–25% higher.
4. **Small remaining gaps** (+4 violent and +73 property incidents each year compared with the Tribune) probably come from three sources:
   - the Tribune's "Pilsen" neighborhood boundary, which is not exactly CA 31;
   - CPD reclassifications and late reports added since the Tribune pulled the data;
   - possibly the Tribune leaving out one subtype (the constant +73 suggests a fixed exclusion or a boundary effect, but it cannot be identified).
5. **The direction of the plan's conclusions holds:** crime fell steeply from 2007 to 2015, and LWS was below Chicago in every category in 2016.

## 4. Key findings

1. **Long-run decline, smaller than the city's.** From 2007 to 2025, LWS rates fell by:
   - violent: 23%, from 9.0 to 6.9 per 1,000
   - property: 25%, from 38.0 to 28.5
   - quality-of-life: 65%, from 35.5 to 12.4

   Chicago fell faster in every category (−38%, −37% and −70%), so **Pilsen's advantage over the city has narrowed.** In 2007, LWS was 30% below Chicago on violent crime and 21% below on property crime. In 2025 the gaps were 13% and 5%. (2007 rates use the 2010 population; see section 2.)
2. **Property crime rose after 2016.** Property crime is the only category in which LWS is higher in 2025 than in 2016: 961 incidents vs. 852, or 28.5 vs. 24.6 per 1,000 (+16%). Chicago fell 7% over the same period. Property crime peaked at 1,128 incidents in 2024 (33.4 per 1,000, slightly above Chicago's 33.2). LWS's property-crime rank moved from 46th in 2016 to 35th in 2022 and was 43rd in 2025.
3. **A violent-crime spike in 2023 has ended.** LWS violent crime peaked at 474 incidents in 2023 (14.0 per 1,000), the only year it was clearly above Chicago (10.5). Robbery drove the spike: 262 robberies vs. about 115 in 2022 and 2024. By 2025 violent crime had fallen to 234 incidents (6.9 per 1,000), the lowest since 2019. There were 3 homicides in 2025.
4. **2025 position among peers.** LWS has the second-highest rates in all three categories among the six comparison areas, behind only the Near West Side (violent 11.6, property 65.1). The Near West Side's rates are inflated by the United Center, the Medical District and UIC, which attract many non-residents. LWS remains below Chicago:

   | 2025 rate per 1,000 | LWS | Chicago |
   |---|---|---|
   | Violent | 6.9 | 7.9 |
   | Property | 28.5 | 30.1 |
   | Quality-of-life | 12.4 | 14.7 |

   Little Village is about equal on violent crime (6.6) but much lower on property crime (12.5). Bridgeport, McKinley Park and Brighton Park are lower in every category.
5. **Rank among the 77 CAs is stable in the middle third.** From 2016 to 2025, LWS ranked between 27th and 37th for violent crime, 35th to 47th for property crime, and 31st to 38th for QoL. In 2025 it ranked 35th, 43rd and 38th.
6. **Quality-of-life offenses fell the most.** QoL offenses fell from 1,271 to 420 incidents between 2007 and 2025. Narcotics went from 350 incidents in 2007 to 83 in 2016. This decline mostly reflects changes in enforcement (police-initiated narcotics stops, the 2016 cannabis decriminalization, and the 2020 legalization) rather than changes in actual behavior.
7. **2026 year-to-date (1 Jan–23 Nov, preliminary).** Compared with the same period in 2025:

   | Category | LWS 2025 → 2026 | LWS change | Chicago change |
   |---|---|---|---|
   | Violent | 213 → 215 | +1% | −8% |
   | Property | 857 → 943 | +10% | −1% |
   | Quality-of-life | 381 → 374 | −2% | −4% |

   Little Village's violent crime fell 23%.

## 5. Limitations

- **Recorded crime, not actual crime.** The data contain only incidents reported to CPD. Willingness to report varies across communities and over time, including among immigrant residents during periods of heightened enforcement concern, which this plan itself highlights. Changes in police deployment and police-initiated activity (narcotics, trespass, prostitution) affect QoL counts in particular.
- **CPD classification changes.** The label CRIM SEXUAL ASSAULT was replaced by CRIMINAL SEXUAL ASSAULT around 2019; both are counted. Offense descriptions were reworded in 2019–2020: "AGGRAVATED: HANDGUN" became "AGGRAVATED - HANDGUN". The rule "description contains AGGRAVATED" works for both wordings. Records are also reclassified after the fact (for example, a battery becomes a homicide), so historical counts change slightly between downloads.
- **Geography.** Community areas come from CPD's geocoding. A small share of records have no community area (section 2). Incidents near CA boundaries, and on block-level locations moved for privacy, can be assigned to the neighboring CA.
- **Denominators.** Rates are per resident. Areas with many visitors, such as the Near West Side and the Loop, look high on this basis. Between 2010 and 2020 the population is interpolated, and after 2020 it is held at the 2020 value. Recent rates will change once post-2020 population estimates are used.
- **2026 is a partial year.** It covers incidents through 23 Nov 2026. The portal lags about 7 days and the most recent weeks are revised upward as reports arrive, so the 2026 change figures above are lower bounds. Use only same-window comparisons for 2026.
- **The plan's definitions are unknown.** The matches in section 3 are inferred from the numbers, not documented by the plan.

## 6. Output files

| File | Contents |
|---|---|
| `outputs/tables/crime_by_ca_year.csv` | year, ca_num (0 = Chicago), ca_name, category, count, population, rate_per_1000, partial_year, data_through. Covers 2007–2026. |
| `outputs/tables/crime_ranks_2016_2025.csv` | Rank of each CA among the 77, by category and year |
| `outputs/tables/crime_verification_2017.csv` | Plan value, plan page, recomputed value and a note with the alternative-definition results |
| `outputs/tables/crime_definition_variants_2016.csv` | LWS 2016 count, rate and rank, and Chicago rate, under each alternative definition |
| `outputs/tables/crime_ytd_same_window.csv` | Counts for 1 Jan–23 Nov of each year, 2007–2026, for LWS, the peer areas and Chicago |
| `outputs/tables/crime_unassigned_ca_by_year.csv` | Records without a community area, 2001–2026 |
| `outputs/figures/C1_rates_lws_vs_chicago_2007_2025.{svg,png}` | Rates by category, LWS vs. Chicago (small multiples) |
| `outputs/figures/C2_rates_2025_lws_peers_chicago.{svg,png}` | 2025 rates for LWS, the peer areas and Chicago |
| `outputs/figures/C3_ytd_2026_vs_2025.{svg,png}` | Percent change, 2026 year-to-date vs. the same period of 2025 |
