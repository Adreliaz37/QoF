# Pilsen: jobs and commuting, 2002–2024
### Methods and findings — Jobs & Commuting module of the updated Pilsen Quality-of-Life Plan

**Study area:** Lower West Side / Pilsen, Chicago Community Area (CA) 31, the geography of the 2017 plan.
**Peers:** South Lawndale (30), Near West Side (28), Bridgeport (60), McKinley Park (59), Brighton Park (58); benchmark: City of Chicago (sum of the 77 CAs).
**Data:** U.S. Census Bureau, LEHD Origin-Destination Employment Statistics, version 8 (LODES 8, 2020 census blocks), Illinois files, 2002–2024. 2024 is the latest year published as of December 2026.
**Code:** `scripts/30_lodes_jobs.py` · **Tables:** `outputs/tables/lodes_*.csv` · **Figures:** `outputs/figures/J1–J4_*.svg/png`

---

## 1. Key findings

1. **The 2017 plan's commuting numbers are reproduced exactly; its sector chart has the wrong labels.** LODES 8 gives exactly the plan's 2014 inflow/outflow figures: 794 people live and work in Pilsen, 15,710 commute in, and 11,850 commute out. The sector values on p.27 are also correct (3,169 / 2,519 / 2,063 / 1,856 / 1,853), but the labels are attached to the wrong bars. The plan lists the labels in NAICS-code order and the values in descending order. **The correct 2014 ranking is:** Health care & social assistance 3,169; Wholesale trade 2,519; Manufacturing 2,063; Administrative & support 1,856; Educational services 1,853. Manufacturing was third, not first. Together these five sectors held 69.4% of jobs ("nearly 70%" is confirmed).

2. **Pilsen gained jobs much faster than Chicago, mostly after 2021.** Jobs located in Pilsen grew from **16,504 (2014) to 21,611 (2024), +31%**. Chicago grew +11.5% over the same period (1.316 M → 1.467 M). Almost all of Pilsen's gain came between 2021 (16,571) and 2023 (21,552).

3. **The job base shifted from making things to distribution, services and food.** Between 2014 and 2024:
   - **Gains:** Administrative & support (+1,291), Wholesale (+1,112), Accommodation & food services (+1,048, more than doubling), Transportation & warehousing (+1,028, doubling) and Health care (+808).
   - **Losses:** Manufacturing (−274, −13%), Educational services (−711) and Retail (−130).
   - **2024 top 5:** Health care 3,977; Wholesale 3,631; Admin & support 3,147; Transportation & warehousing 2,013; Accommodation & food 1,933.
   - **Wholesale stays Pilsen's specialization:** it is 16.8% of local jobs vs 2.9% citywide (location quotient 5.8).

4. **Few local jobs go to local residents, and their share is shrinking.** Only **798 of 21,611 jobs (3.7%)** in Pilsen were held by Pilsen residents in 2024, down from 4.8% in 2014 and 7.8% in 2002. All of the job growth went to in-commuters (15,710 → 20,813). Pilsen is a net importer of workers: 20,813 commute in and 13,035 commute out (2024). Only 5.8% of employed residents work inside the neighborhood.

5. **Resident workers are better paid and somewhat less Latino.** Jobs held by Pilsen residents rose from 12,644 to 13,833 (+9.4%).
   - **Earnings:** the share earning more than $3,333/month went from **28.3% to 61.1%**. These bands are nominal, so part of the rise is wage inflation. Even so, Pilsen's gap with Chicago narrowed from 13.6 points (28.3% vs 41.9%) to 2.2 points (61.1% vs 63.3%).
   - **Ethnicity:** the Hispanic/Latino share of resident workers fell from 55.2% to 51.2%.
   - **Education:** the share of resident workers aged 30+ with a bachelor's degree or more rose from 23.2% to 25.8%. LEHD imputes this variable.
   - **Industry:** Manufacturing's share of resident jobs dropped from 10.3% to 7.2%. Professional/scientific/technical services rose from 6.8% to 8.7%.

6. **Knowledge-economy jobs: high among residents, low in the neighborhood.** These are Information + Finance + Professional/scientific/technical jobs.
   - **Residents:** the share of Pilsen residents working in these sectors rose from **12.2% (2010) and 13.1% (2014) to 16.1% (2024)**, or 2,222 jobs. That is close to Chicago (18.8%) and above every southwest peer: Bridgeport 15.8, McKinley Park 13.8, Brighton Park 10.4, South Lawndale 9.7.
   - **Jobs located in Pilsen:** these sectors are only **5.9% (1,284 jobs) in 2024**, vs 25.6% citywide and 30.4% in the neighboring Near West Side. The count roughly doubled from 2014 (566), but it is still about where it was in 2010 (1,222, 7.8%).
   - Pilsen is drawing knowledge-economy workers as residents, not knowledge-economy employers.

7. **Residents increasingly commute to the downtown core.**
   - **Loop:** the second-largest destination after suburban/other Illinois (29.2%). Its share rose from **17.0% to 18.0%** (2,151 → 2,494).
   - **Core:** the Loop, Near West Side and Near North Side together took **33.4% → 37.7%** of resident jobs.
   - **Other destinations:** Pilsen itself 5.8%, West Town 3.8%, other states 2.4%.

---

## 2. Verification of the 2017 plan (pp. 27–28)

Full table: `outputs/tables/lodes_verification_2017.csv`. All figures are JT00 (all jobs), Q2 2014.

| Indicator (2014) | Plan | Page | Recomputed (LODES 8) | Note |
|---|---:|---|---:|---|
| Work and live in Pilsen | 794 | p.28 | **794** | exact |
| Work in Pilsen, live outside | 15,710 | p.28 | **15,710** | exact; includes 798 residents of other states (OD aux file) |
| Live in Pilsen, work outside — jobs in Illinois only | 11,850 | p.28 | 11,583 | −2.3%: the IL OD file omits jobs in other states |
| Live in Pilsen, work outside — all states | 11,850 | p.28 | **11,850** | exact; adds 267 jobs in other states, as OnTheMap does |
| Total jobs in Pilsen (implied) | 16,504 | p.28 | **16,504** | exact |
| Employed residents (implied) | 12,644 | p.28 | **12,644** | exact (IL RAC file) |
| "Manufacturing" | 3,169 | p.27 | 2,063 | 3,169 = Health care & social assistance |
| "Wholesale trade" | 2,519 | p.27 | **2,519** | exact |
| "Administration & support, waste" | 2,063 | p.27 | 1,856 | 2,063 = Manufacturing |
| "Educational services" | 1,856 | p.27 | 1,853 | 1,856 = Admin & support |
| "Health care & social assistance" | 1,853 | p.27 | 3,169 | 1,853 = Educational services |
| Top 5 share of jobs | "nearly 70%" | p.27 | **69.4%** | confirmed |

**Why the numbers match despite LODES 7 vs. LODES 8.** The plan used OnTheMap (LODES 7, 2010 blocks). LODES 8 re-tabulates the same job records to 2020 blocks. CA 31 is bounded by major features: the river, the rail lines, Halsted, Cermak and 16th Street. Census blocks follow those features in both vintages, so re-tabulating to 2020 blocks does not move jobs across the CA boundary. The same 2014 records therefore aggregate to identical CA-level totals. Version differences can still show up for areas with irregular edges and at block level.

**Why the out-commuter figure needs the "all states" adjustment.** The Illinois OD *main* file only covers home–work pairs inside Illinois. The Illinois RAC file counts Illinois residents' jobs in every state. RAC total minus in-state OD gives 267 jobs in other states. I confirmed this figure independently from the 50 other states' and DC's OD *aux* files. With it, the result equals the plan's 11,850.

**The sector labels.** The five values match LODES 8 exactly. The labels in the plan run Manufacturing, Wholesale, Admin, Education, Health, which is NAICS code order (31–33, 42, 56, 61, 62), while the values run in descending order. The labels were most likely sorted separately from the values when the chart was built. The plan's text ("top 5 = nearly 70%") is unaffected. Any narrative built on "Manufacturing is Pilsen's #1 sector" should be corrected.

---

## 3. Methods

**Files.** From `https://lehd.ces.census.gov/data/lodes/LODES8/il/`, for each year 2002–2024:
- `wac/il_wac_S000_JT00|JT01_YYYY` (workplace)
- `rac/il_rac_S000_JT00|JT01_YYYY` (residence)
- `od/il_od_main_JT00_YYYY` + `od/il_od_aux_JT00_YYYY` (origin–destination)
- JT01 OD for 2002, 2010, 2014 and 2024
- For 2014 and 2024, the other 50 states' and DC's `od_aux_JT00` files, as a cross-check on out-of-state workplaces

**File handling.** WAC/RAC files are kept in `data/raw/lodes/`. The OD files are aggregated to community area and then deleted, because each is more than 80 MB uncompressed. Summaries are in `data/processed/`:
- `lodes_wac_ca.csv`
- `lodes_rac_ca.csv`
- `lodes_od_ca.csv` (home CA × work CA; 0 = rest of Illinois, −1 = out-of-state home)
- `lodes_od_outofstate_chicago_residents.csv`

**Geography.** The 15-digit block GEOID gives the tract (first 11 digits). Tracts map to a CA through `data/processed/xwalk_tract20_ca.csv` (2020 tracts, internal-point assignment, w = 1). CA 31 = 11 tracts. "Chicago" = the 792 tracts in the 77 CAs.

**Definitions.**
- **In-commuters:** jobs located in CA 31 held by people living outside CA 31, in Illinois or elsewhere.
- **Live & work:** home and workplace both in CA 31.
- **Out-commuters:** jobs held by CA 31 residents located outside CA 31, including other states. Computed as RAC C000 − live & work.
- **Knowledge-economy jobs:** CNS09 Information + CNS10 Finance & insurance + CNS12 Professional, scientific & technical services. Reported both by workplace (WAC) and by residence (RAC).
- **Job types:** JT00 = all jobs (headline figures); JT01 = primary jobs, one per worker. JT01 versions are included in all tables.

**Outputs.**

| File | Content |
|---|---|
| `lodes_inflow_outflow_series.csv` | annual 2002–2024 (JT00) plus JT01 for 2002/2010/2014/2024: live & work, in/out-commuters, out-of-state components, shares, net inflow |
| `lodes_sectors_wac_2014_latest.csv` | 20 NAICS sectors for jobs in Pilsen: 2014 vs 2024, shares, Chicago shares, location quotient, ranks |
| `lodes_rac_profile.csv` | residents' jobs (RAC) and jobs in Pilsen (WAC) by age, earnings, race, ethnicity, education, sex and sector; 2014 vs 2024 with Chicago shares; JT00 and JT01 |
| `lodes_knowledge_jobs_series.csv` | 2002–2024 knowledge-economy jobs and share, WAC and RAC, Pilsen + peers + Chicago |
| `lodes_destinations.csv` | work location of Pilsen residents by CA (plus rest of IL and other states), 2014 vs 2024 |
| `lodes_verification_2017.csv` | indicator, plan_value, plan_page, recomputed, difference_pct, note |

**Figures.**
- **J1** Inflow/outflow 2002–2024, with the plan's 2014 values as hollow dots
- **J2** Jobs located in Pilsen by sector, 2014 vs 2024
- **J3** Knowledge-economy share, by workplace and by residence, Pilsen vs peers vs Chicago, 2010–2024
- **J4** Top 10 work destinations of Pilsen residents, 2014 vs 2024

---

## 4. Limitations

- **Jobs, not people.** JT00 counts a person with two jobs twice. Use JT01 (primary jobs) for "workers"; for example, jobs in Pilsen in 2024 are 21,611 under JT00 and 19,424 under JT01.
- **Coverage.** LODES covers jobs under unemployment insurance plus federal civilian jobs. It excludes the self-employed, informal work, the military and some agricultural and domestic workers. These groups are important in Pilsen, so the in-neighborhood employment of residents (e.g., street vendors, small family businesses) is undercounted. Federal jobs enter JT00 only from 2010, so 2002–2009 is not strictly comparable.
- **Snapshot.** Counts refer to jobs held at the beginning of Q2 (about April 1). 2020–2021 reflect the pandemic.
- **Workplace geocoding.** Multi-establishment employers can be assigned to a single address, and corrections to that assignment cause jumps. Pilsen's Health care (3,169 → 1,212) and Education (1,853 → 506) dropped abruptly between 2014 and 2015 and recovered in 2022–2023. That pattern points to an employer's jobs being re-assigned, not to real hiring or layoffs. **The 2014 baseline is unusually high for these two sectors.** For trend statements, compare against 2015–2019 averages (Health care 1,238; Education 567; total jobs 15,373). Even against that baseline, total jobs rose about 40% by 2024.
- **Confidentiality.** The residence side of the OD data is synthetic (differential-privacy protected) and WAC has noise infusion. Block-level cells are unreliable, but aggregates at tract or CA level are reliable. Small counts (e.g., Information jobs, n = 165) should be read as approximate.
- **Imputed characteristics.** Race, ethnicity and especially education are partly imputed by LEHD. Education is reported only for workers aged 30+. Characteristics are available from 2009 on.
- **Nominal earnings bands.** The thresholds ($1,250 / $3,333 per month) are fixed in nominal dollars. Movement into the top band partly reflects inflation, so compare with Chicago rather than reading the level change literally.
- **Geography.** CA 31 is built from 2020 tracts, so CA totals may differ slightly from figures clipped by the city's official CA polygons. Out-of-state workplaces for 2024 lack Michigan and Alaska, which had not published 2024 files. The RAC-based figure (13,035 out-commuters) does not depend on those files.
