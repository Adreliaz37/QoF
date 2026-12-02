"""Academic methodological appendix for the report (imported by 40_build_report.py)."""
import html
import pandas as pd

E = html.escape
ACCESS = "2026-12-01"


def provenance():
    rows = [
        ["Decennial Census 2000 (SF1, SF3)", "U.S. Census Bureau", "SF1 P001, P004, PCT011, H004; SF3 P037, P052, P087, H062, H084", "2000", "Tract (2000)", "api.census.gov/data/2000/dec/sf1 · /sf3"],
        ["Decennial Census 2010 (SF1)", "U.S. Census Bureau", "P001, P005, PCT011, H004, P018", "2010", "Tract (2010)", "api.census.gov/data/2010/dec/sf1"],
        ["Decennial Census 2020 (DHC)", "U.S. Census Bureau", "P1, P9, H4, P16", "2020", "Tract (2020)", "api.census.gov/data/2020/dec/dhc"],
        ["American Community Survey, 5-year", "U.S. Census Bureau", "31 detailed tables (B01001 … B28002, C16002, C24010, C24030)", "2006–10, 2011–15, 2013–17, 2015–19, 2020–24", "Tract (2010/2020)", "api.census.gov/data/{year}/acs/acs5"],
        ["Tract relationship files", "U.S. Census Bureau", "il17trf.txt (2000–10); tab20_tract20_tract10_st17.txt", "2000→2010→2020", "Tract parts", "www2.census.gov/geo/docs/maps-data/data/rel, rel2020"],
        ["Gazetteer & TIGERweb tracts", "U.S. Census Bureau", "2020_gaz_tracts_17; tigerWMS_Census2020 layer 6", "2020", "Tract", "www2.census.gov · tigerweb.geo.census.gov"],
        ["LEHD Origin-Destination Employment Statistics (LODES 8)", "U.S. Census Bureau", "OD main/aux, WAC, RAC (JT00, JT01, S000)", "2002–2024", "Block (2020)", "lehd.ces.census.gov/data/lodes/LODES8/il"],
        ["Business Trends and Outlook Survey (BTOS)", "U.S. Census Bureau", "National, State, Top 25 MSA, Sector, Employment Size Class; Q7, Q8, Q9, Q10, Q28", "Cycles 202525–202623", "U.S., IL, Chicago MSA", "www.census.gov/hfp/btos/downloads"],
        ["Business Licenses", "City of Chicago", "r5kz-chrr (history); uupf-x98q (current active)", "2002–Nov 2026", "Address / CA", "data.cityofchicago.org"],
        ["Crimes – 2001 to Present", "City of Chicago / CPD", "ijzp-q8t2", "2007–Nov 2026", "Community area", "data.cityofchicago.org"],
        ["Affordable Rental Housing Developments", "City of Chicago / DOH", "s6ha-ppgi", "Current", "Property", "data.cityofchicago.org"],
        ["Community Area boundaries", "City of Chicago", "igwz-8jzy", "Current", "77 CAs", "data.cityofchicago.org"],
        ["Building Footprints", "City of Chicago", "syp8-uezg (active buildings, year built)", "Current", "Building", "data.cityofchicago.org"],
        ["School Profile Information; School Progress Reports", "Chicago Public Schools", "17 yearly datasets (IDs in docs/education_methods_findings.md)", "SY2011-12 – SY2024-25", "School", "data.cityofchicago.org"],
        ["Chicago Health Atlas (IDPH vital records, Healthy Chicago Survey, EPA, CDC PLACES)", "Chicago Dept. of Public Health", "API v1 indicator keys (docs/health_methods_findings.md)", "2010–2024", "Community area", "chicagohealthatlas.org/api/v1"],
        ["Public health statistics (historical); Park boundaries and locations", "CDPH; Chicago Park District", "qjr3-bm53, iqnk-2tcu, j6cj-r444; ejsh-fztr, wwy2-k7b3", "1990–2016", "Community area; park", "data.cityofchicago.org"],
        ["Parcel Sales; Assessed Values; Parcel Universe; characteristics", "Cook County Assessor's Office", "wvhk-k5uv, uzyt-m557, nj4t-kc8j, x54s-btds, 3r7i-mrz4", "2010–Nov 2026", "Parcel (PIN)", "datacatalog.cookcountyil.gov"],
        ["Foreclosure filings; Annual tax sale", "Cook County Recorder; Treasurer", "epxa-9ihc, 9br9-dhca, nk2q-7kjv; 55ju-2fs9", "2011–Mar 2015", "Parcel (PIN)", "datacatalog.cookcountyil.gov"],
        ["Consumer Price Index (CPI-U, U.S. city average)", "U.S. Bureau of Labor Statistics", "CUUR0000SA0, annual averages", "1999–2024", "National", "bls.gov (values documented in code)"],
        ["Pilsen Quality-of-Life Plan", "UIC Great Cities Institute", "Report v2.3 (printed pages cited)", "2017", "Pilsen", "Provided by the project team"],
    ]
    df = pd.DataFrame(rows, columns=["Dataset", "Publisher", "Tables / identifiers", "Coverage", "Unit", "Access point"])
    return df


REFS = [
    "Abowd, J. M. (2018). The U.S. Census Bureau adopts differential privacy. In <i>Proceedings of the 24th ACM SIGKDD International Conference on Knowledge Discovery & Data Mining</i> (p. 2867). ACM.",
    "Benjamini, Y., & Hochberg, Y. (1995). Controlling the false discovery rate: A practical and powerful approach to multiple testing. <i>Journal of the Royal Statistical Society: Series B, 57</i>(1), 289–300.",
    "Betancur, J. J. (2011). Gentrification and community fabric in Chicago. <i>Urban Studies, 48</i>(2), 383–406.",
    "Bonney, K., Breaux, C., Buffington, C., Dinlersoz, E., Foster, L., Goldschlag, N., Haltiwanger, J., Kroff, Z., & Savage, K. (2024). <i>Tracking firm use of AI in real time: A snapshot from the Business Trends and Outlook Survey</i> (NBER Working Paper No. 32319). National Bureau of Economic Research.",
    "Ding, L., Hwang, J., & Divringi, E. (2016). Gentrification and residential mobility in Philadelphia. <i>Regional Science and Urban Economics, 61</i>, 38–51.",
    "Efron, B., & Tibshirani, R. J. (1993). <i>An introduction to the bootstrap</i>. Chapman & Hall.",
    "Eloundou, T., Manning, S., Mishkin, P., & Rock, D. (2024). GPTs are GPTs: Labor market impact potential of LLMs. <i>Science, 384</i>(6702), 1306–1308.",
    "Felten, E., Raj, M., & Seamans, R. (2021). Occupational, industry, and geographic exposure to artificial intelligence: A novel dataset and its potential uses. <i>Strategic Management Journal, 42</i>(12), 2195–2217.",
    "Freeman, L. (2005). Displacement or succession? Residential mobility in gentrifying neighborhoods. <i>Urban Affairs Review, 40</i>(4), 463–491.",
    "Hennig, C. (2007). Cluster-wise assessment of cluster stability. <i>Computational Statistics & Data Analysis, 52</i>(1), 258–271.",
    "Hubert, L., & Arabie, P. (1985). Comparing partitions. <i>Journal of Classification, 2</i>(1), 193–218.",
    "Hwang, J., & Sampson, R. J. (2014). Divergent pathways of gentrification: Racial inequality and the social order of renewal in Chicago neighborhoods. <i>American Sociological Review, 79</i>(4), 726–751.",
    "Kenny, C. T., Kuriwaki, S., McCartan, C., Rosenman, E. T. R., Simko, T., & Imai, K. (2021). The use of differential privacy for census data and its impact on redistricting: The case of the 2020 U.S. Census. <i>Science Advances, 7</i>(41), eabk3283.",
    "Logan, J. R., Xu, Z., & Stults, B. J. (2014). Interpolating U.S. decennial census tract data from as early as 1970 to 2010: A longitudinal tract database. <i>The Professional Geographer, 66</i>(3), 412–420.",
    "MacQueen, J. (1967). Some methods for classification and analysis of multivariate observations. In <i>Proceedings of the Fifth Berkeley Symposium on Mathematical Statistics and Probability</i> (Vol. 1, pp. 281–297). University of California Press.",
    "Openshaw, S. (1984). <i>The modifiable areal unit problem</i> (CATMOG 38). Geo Books.",
    "Robinson, W. S. (1950). Ecological correlations and the behavior of individuals. <i>American Sociological Review, 15</i>(3), 351–357.",
    "Rousseeuw, P. J. (1987). Silhouettes: A graphical aid to the interpretation and validation of cluster analysis. <i>Journal of Computational and Applied Mathematics, 20</i>, 53–65.",
    "Shadish, W. R., Cook, T. D., & Campbell, D. T. (2002). <i>Experimental and quasi-experimental designs for generalized causal inference</i>. Houghton Mifflin.",
    "Spielman, S. E., Folch, D., & Nagle, N. (2014). Patterns and causes of uncertainty in the American Community Survey. <i>Applied Geography, 46</i>, 147–157.",
    "UIC Great Cities Institute. (2017). <i>Pilsen quality-of-life plan</i> (v2.3). University of Illinois at Chicago, for the Pilsen Planning Committee.",
    "U.S. Census Bureau. (2020). <i>Understanding and using American Community Survey data: What all data users need to know</i>. U.S. Government Publishing Office.",
    "U.S. Census Bureau. (n.d.). <i>LEHD Origin-Destination Employment Statistics (LODES) dataset structure, version 8</i>. Center for Economic Studies.",
    "U.S. Census Bureau. (n.d.). <i>Business Trends and Outlook Survey: Methodology</i>. Retrieved December 1, 2026, from www.census.gov/hfp/btos.",
    "Urban Displacement Project. (n.d.). <i>Gentrification and displacement typology: Methodology</i>. University of California, Berkeley.",
    "Wilson, D., Wouters, J., & Grammenos, D. (2004). Successful protect-community discourse: Spatiality and politics in Chicago's Pilsen neighborhood. <i>Environment and Planning A, 36</i>(7), 1173–1190.",
    "City of Chicago. (2026). <i>Business Licenses</i> [r5kz-chrr]; <i>Crimes – 2001 to Present</i> [ijzp-q8t2]; <i>Affordable Rental Housing Developments</i> [s6ha-ppgi]; <i>Boundaries – Community Areas</i> [igwz-8jzy]. Chicago Data Portal. Retrieved December 1, 2026.",
]


def appendix_pages(page, opener, table, TAB, SECTION, extra_refs=()):
    out = []
    # A1 research design
    out.append(page(opener("A", "Methodological appendix", "Research design, data provenance, estimation, robustness, validity and references.", "Appendix") + """
<div class="grid2 methods-ac">
<div>
<h3>A.1 Research design</h3>
<p>This study is a <b>longitudinal, multi-source, comparative case study</b> of one Chicago community area. It combines (i) repeated
cross-sections of census and survey data aggregated to a fixed geography, (ii) administrative panels (business licenses, crime
reports, employer–employee job records) and (iii) a document audit of the 2017 plan. Comparison with five neighboring
community areas and the city provides a reference for secular trends; the design is <b>descriptive and diagnostic, not causal</b>:
no estimate should be read as the effect of the 2017 plan or of any policy (Shadish, Cook & Campbell, 2002).</p>
<h3>A.2 Research questions</h3>
<ol class="recs">
<li><b>RQ1 Verification.</b> Are the quantitative statements in the 2017 plan reproducible from their primary sources?</li>
<li><b>RQ2 Change.</b> How did Pilsen's population, income, housing, employment, safety and digital access change from the
plan's baseline (2011–15) to the latest data (2020–24 / 2024 / 2026)?</li>
<li><b>RQ3 Relative position.</b> Do these changes differ from neighboring areas and from Chicago?</li>
<li><b>RQ4 Spatial pattern.</b> Which tracts within Pilsen show signals of gentrification and Latino displacement?</li>
<li><b>RQ5 Commercial succession.</b> How much of the 2016 business stock survived, moved or was replaced?</li>
<li><b>RQ6 Technology.</b> What is Pilsen's baseline for digital access, technology employment and AI adoption?</li>
</ol>
</div>
<div>
<h3>A.3 Units, geography and time</h3>
<p><b>Area of interest:</b> Chicago Community Area 31 (Lower West Side), identical to the 2017 plan. <b>Comparators:</b> CAs 30, 28, 60, 59, 58
and the City of Chicago (all 77 CAs). <b>Periods:</b> 2000 and 2010 (decennial), ACS 2006–10 to 2020–24; administrative series annually
(licenses 2006–2026, crimes 2007–2026, LODES 2002–2024). ACS 5-year estimates are period estimates; overlapping periods (e.g. 2013–17 and
2015–19) are not independent and are shown for trend context only; formal change tests use the non-overlapping 2011–15 and 2020–24.</p>
<h3>A.4 Operational definitions</h3>
<p>All indicators are defined in the script that produces them (<i>scripts/12</i>, <i>14</i>, <i>01–02</i>, <i>20</i>, <i>30</i>, <i>50</i>) with the
Census table and line numbers used. Shares are reported with their own universes (e.g., persons for whom poverty status is
determined; renter households paying cash rent with computed burden). Income, rent and value are converted to 2024 dollars with
CPI-U annual averages (1999 = 166.6; 2000 = 172.2; 2010 = 218.056; 2015 = 237.017; 2024 = 313.689).</p>
<h3>A.5 Ethics and data protection</h3>
<p>All data are public and published in aggregated or business-level form. No individual-level data on residents were used.
Business names appear only as published in City license records. Results for small areas are reported with their uncertainty.</p>
</div></div>"""))
    SECTION[0] = "Methodological appendix"
    # A2 provenance
    out.append(page(f"""
<div class="eyebrow">Appendix · A.6 Data provenance</div>
<h2 class="serif big">Every dataset, where it came from and when</h2>
<p class="lede-sm">All sources were accessed programmatically on {ACCESS}. Raw downloads are cached in <i>data/raw/</i> (Census and LODES files are re-downloadable
with scripts 11 and 30); every table in <i>outputs/tables/</i> is regenerated from code.</p>
{table(provenance(), "data-table compact prov")}
<p class="small"><b>Software.</b> Python 3.13 (pandas 3.0, shapely 2.2, scikit-learn 1.9, matplotlib 3.11); Playwright 1.63/Chromium for typesetting. Random seeds fixed (7)
for clustering and bootstrap. Census API key held outside the repository.</p>
"""))
    # A3 estimation
    out.append(page("""
<div class="eyebrow">Appendix · A.7 Estimation</div>
<h2 class="serif big">Statistical methods</h2>
<div class="grid2 methods-ac">
<div>
<h3>Geographic harmonization</h3>
<p>For tract <i>t</i> and community area <i>c</i>, counts are allocated as <span class="eq">X<sub>c</sub> = Σ<sub>t</sub> w<sub>tc</sub> x<sub>t</sub></span>. For 2020 tracts
w<sub>tc</sub> ∈ {0,1} (internal point in polygon). For 2010 tracts w<sub>tc</sub> is the share of the tract's land area in 2020 tracts belonging to <i>c</i>;
for 2000 tracts, the share of the 2010 population in each 2000/2010 part (cf. Logan, Xu & Stults, 2014). Weights below 0.005 are dropped.
Areal weighting assumes uniform density within tract parts; because Chicago tracts nest almost perfectly in community areas
(CA 31: Σw = 11.0 of 11 tracts), allocation error is negligible for CA totals but not for tract-to-tract harmonization (A.8).</p>
<h3>Uncertainty of ACS aggregates</h3>
<p>MOE of a sum: <span class="eq">MOE<sub>c</sub> = √ Σ<sub>t</sub> (w<sub>tc</sub> MOE<sub>t</sub>)²</span>. Proportion <i>p = X/Y</i>:
<span class="eq">MOE<sub>p</sub> = √(MOE<sub>X</sub>² − p² MOE<sub>Y</sub>²) / Y</span>, using the ratio form (+) when the radicand is negative (U.S. Census Bureau, 2020, ch. 8).
These approximations ignore covariance between estimates and can over- or under-state the true margin of error (U.S. Census Bureau, 2020, ch. 8); tract-level ACS estimates carry large uncertainty (Spielman, Folch & Nagle, 2014).</p>
<h3>Medians</h3>
<p>Community-area medians are computed from aggregated frequency distributions by linear interpolation in the median bracket:
<span class="eq">m = L + (N/2 − F) / f × h</span>, with lower bound <i>L</i>, cumulative count below the bracket <i>F</i>, bracket count <i>f</i> and width <i>h</i>.
Averaging tract medians is invalid and is the likely source of inconsistent income figures in the 2017 plan. <b>Validation:</b> applied to single
tracts, the routine reproduces the medians published by the Census Bureau for 2020–24 — gross rent (B25064) within %%VAL_RENT%%% and household income
(B19013) within %%VAL_INC%%% (median absolute error; <i>robust_median_validation.csv</i>). Aggregated medians carry no MOE here; their uncertainty is discussed qualitatively.</p>
</div>
<div>
<h3>Testing change</h3>
<p>For ACS estimates in non-overlapping periods: <span class="eq">z = (x̂<sub>2</sub> − x̂<sub>1</sub>) / √(SE<sub>1</sub>² + SE<sub>2</sub>²)</span>, SE = MOE / 1.645.
With 43 indicators tested for Pilsen, the false discovery rate is controlled with the Benjamini–Hochberg (1995) procedure at q = 0.10:
32 of 43 changes are significant at 90% and all 32 remain significant after adjustment (<i>robust_change_fdr_pilsen.csv</i>).
Decennial counts are treated as fixed, although 2020 counts include disclosure-avoidance noise (Abowd, 2018; Kenny et al., 2021).</p>
<h3>Typology</h3>
<p>Adapted from Freeman (2005), Ding, Hwang & Divringi (2016) and the Urban Displacement Project. A tract is <i>eligible</i> if its 2011–15 median
household income is ≤ the 40th percentile of Chicago tracts. Signals: Δ BA+ share and real growth of median gross rent above the citywide
tract median. Latino population-loss signal: Latino count −10% or more and share −5 points or more. 2011–15 counts are areal-weighted onto 2020 tracts.</p>
<h3>Segmentation</h3>
<p>k-means (MacQueen, 1967) on nine z-standardized 2020–24 indicators for the 74 study-area tracts; 50 random starts. Model selection
uses the silhouette coefficient (Rousseeuw, 1987) and bootstrap stability measured by the adjusted Rand index (Hubert & Arabie, 1985; Hennig, 2007).</p>
<h3>Administrative panels</h3>
<p>Businesses: account + site panel with interval merging (gaps ≤ 365 days) and 90-day renewal grace; validated against the City's
current-active file (96% overlap). Relocations: same-account close/open at a distinct normalized address within −120/+365 days (lower bound).
Crimes: FBI-style category definitions; rates per 1,000 using interpolated census population. LODES: Q2 primary and all jobs; out-of-state
jobs from RAC minus in-state OD. BTOS: survey-weighted firm shares (Bonney et al., 2024); sector-weighted index = Σ<sub>s</sub> j<sub>s</sub> r<sub>s</sub> / Σ<sub>s</sub> j<sub>s</sub>.</p>
</div></div>"""))
    # A4 robustness
    P = pd.read_csv(TAB / "robust_typology_pilsen.csv")
    P["Gent. + intensifying"] = P["Gentrifying"] + P["Above low-income line, both signals"]
    _gi = P["Gent. + intensifying"]
    _low = int((P.get("Low-income, not gentrifying", pd.Series([0] * len(P))) > 0).sum())
    _ds = pd.read_csv(TAB / "robust_displacement.csv").pilsen_tracts
    _val = pd.read_csv(TAB / "robust_median_validation.csv").set_index("table").median_abs_rel_error_pct
    TOK = {"%%RB_MIN%%": str(int(_gi.min())), "%%RB_MAX%%": str(int(_gi.max())), "%%RB_MED%%": f"{_gi.median():g}", "%%RB_LOW%%": str(_low),
           "%%DS_MIN%%": str(int(_ds.min())), "%%DS_MAX%%": str(int(_ds.max())),
           "%%VAL_RENT%%": f"{_val['B25064']:g}", "%%VAL_INC%%": f"{_val['B19013']:g}"}
    P["spec"] = (P.spec.str.replace("inc≤", "", regex=False).str.replace(" | signal=", " · ", regex=False)
                 .str.replace(" | edu=share_pp", " · Δpp", regex=False).str.replace(" | edu=share_ratio", " · ratio", regex=False))
    P = P[["spec", "Gentrifying", "Above low-income line, both signals", "Early signs of change", "Above low-income line, fewer signals", "Gent. + intensifying"]]
    P.columns = ["Specification", "Gentrifying", "Above line, both signals", "Early signs", "Above line, fewer signals", "Gent. + intens."]
    K = pd.read_csv(TAB / "robust_kmeans.csv")
    K.columns = ["k", "Silhouette", "Bootstrap ARI (mean)", "ARI 5th pct.", "Inertia"]
    Dd = pd.read_csv(TAB / "robust_displacement.csv")
    Dd.columns = ["Latino loss", "Share drop", "Pilsen tracts", "Little Village", "Chicago tracts"]
    out.append(page(f"""
<div class="eyebrow">Appendix · A.8 Robustness</div>
<h2 class="serif big">Do the conclusions survive other specifications?</h2>
<p class="small">Specification = income-eligibility percentile · change threshold (median, mean or 60th percentile) · education signal (change in BA+ share in points, or ratio).</p>
<div class="grid2">
<div><h3>Typology sensitivity — Pilsen's 11 tracts under 18 specifications</h3>
{table(P, "data-table compact tiny")}
<p class="small">Across the 18 specifications, %%RB_MIN%% to %%RB_MAX%% of Pilsen's 11 tracts (median %%RB_MED%%) are classified as gentrifying or higher-income
intensifying; a tract is classified as low-income and not gentrifying in %%RB_LOW%% of the 18. The qualitative conclusion (no Pilsen tract is low-income and unchanged) holds across specifications, but individual tract classes are also sensitive to ACS sampling error, which these specifications do not capture; the split between
"gentrifying" and "intensifying" depends on the income threshold, and stricter change thresholds move tracts to "early signs" or "stable".</p></div>
<div><h3>Displacement-signal thresholds</h3>
{table(Dd, "data-table compact tiny")}
<p class="small">The number of Pilsen tracts flagged ranges from %%DS_MIN%% to %%DS_MAX%% of 11.</p>
<h3>Cluster diagnostics</h3>
{table(K, "data-table compact tiny")}
<p class="small"><b>Interpretation.</b> Cluster structure is weak to moderate (silhouette ≈ 0.2–0.27) and the k = 4 solution is moderately stable
(mean ARI 0.59). Segments are therefore reported as an <i>exploratory, descriptive</i> device for service planning, not as natural types.
k = 4 was retained for interpretability. Results depend on k: with k = 2 or 3, 7 of Pilsen&#8217;s 11 tracts group with Little Village&#8217;s core, whereas with k = 4 only one does.</p></div>
</div>"""))
    # A5 validity
    out.append(page("""
<div class="eyebrow">Appendix · A.9 Validity and limitations</div>
<h2 class="serif big">Threats to validity</h2>
<div class="cols2 methods-ac">
<p><b>Construct validity.</b> Several constructs are proxies: Spanish-language business names for Latino-identified commerce; license
non-renewal for closure; LODES jobs for employment (excludes self-employment and informal work); BTOS firm shares for AI adoption
(not worker exposure). Each proxy is labeled as such where used.</p>
<p><b>Internal validity.</b> Compositional change (in- and out-migration) and change among stable residents cannot be separated with
cross-sectional data. Rising median incomes therefore describe the neighborhood, not the trajectory of long-time households.
Policy shocks common to all areas (ACA coverage expansion, the COVID-19 pandemic, remote work) are visible in comparators.</p>
<p><b>Statistical conclusion validity.</b> ACS sampling error is propagated and tested with FDR control for community-area indicators; tract-level classes (typology, segments) are reported on point estimates and are sensitive to sampling error; administrative counts are
treated as complete enumerations, but are subject to reporting and classification changes (e.g., CPD categories, license types).
Small counts (e.g., 165 information jobs) are volatile.</p>
<p><b>Measurement and geography.</b> Areal-weighting and the modifiable areal unit problem (Openshaw, 1984) affect tract harmonization; the 2020
census applies differential privacy (Kenny et al., 2021); ACS 2020 data collection was disrupted by the pandemic; LODES reassigns
employer addresses (a 2015–2021 health/education relocation is documented).</p>
<p><b>Survey versus complete counts.</b> Where both exist they are compared. Owner-occupancy is the clearest divergence: ACS estimates for Pilsen
(27% in 2011–15, 32% in 2020–24) run several points above the 2010 and 2020 census counts (24% in both), consistent with lower survey response
among renters; ACS tenure levels are therefore not interpreted.</p>
<p><b>Ecological inference.</b> Area-level associations do not describe individuals (Robinson, 1950). Tract typologies flag places,
not households.</p>
<p><b>External validity.</b> Findings describe Pilsen and its comparators; Chicago's Latino gateway neighborhoods have followed
divergent paths (Betancur, 2011; Hwang & Sampson, 2014).</p>
<p><b>Plan audit.</b> Where the 2017 plan did not document methods, its figures were reverse-engineered; a figure labeled "Not reproduced"
may reflect undocumented choices rather than error.</p>
<p><b>Not covered.</b> Program outputs recorded by partner organizations; resident perceptions (the 2016 survey was not repeated);
qualitative evidence. These are priorities for the next phase.</p>
</div>"""))
    # A6 references
    for i_, pg_ in enumerate(out):
        for t_, v_ in TOK.items():
            pg_ = pg_.replace(t_, v_)
        out[i_] = pg_
    refs = list(REFS) + list(extra_refs)
    refs = sorted(set(refs), key=lambda r: r.lower())
    out.append(page(f"""
<div class="eyebrow">Appendix · References</div>
<h2 class="serif big">References</h2>
<div class="refs">{''.join(f'<p>{r}</p>' for r in refs)}</div>
"""))
    return out
