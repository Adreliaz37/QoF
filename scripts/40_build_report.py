"""
Build the print report (HTML -> PDF) for the Pilsen QoL 2026 data update.
Output: report/pilsen_ten_years_on.html and report/Pilsen_Ten_Years_On_2026.pdf (PDF via scripts/41_print_pdf.js)
Text is written for this edition; tables (verification, scorecards, profiles) are generated from outputs/tables.
"""
import html, json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TAB = ROOT / "outputs/tables"
OUT = ROOT / "report"; OUT.mkdir(exist_ok=True)
FIG = "../outputs/figures"
E = html.escape

D = pd.read_csv(TAB / "census_indicators_ca.csv")
A = D[D.source.str.startswith("ACS")]


def v(geo, ind, year):
    s = A[(A.geo == geo) & (A.indicator == ind) & (A.year == year)]
    return s.value.iloc[0] if len(s) else float("nan")


PILSEN, CHI = "Lower West Side (Pilsen)", "City of Chicago"


def cen(geo, ind, year):
    """Decennial census value (complete count)."""
    s_ = D[(D.geo == geo) & (D.indicator == ind) & (D.year == year) & D.source.str.startswith("Census")]
    return s_.value.iloc[0] if len(s_) else float("nan")

# ------------------------------------------------------------------ components
PAGE_NO = [0]
SECTION = ["" ]
TOCMAP = {}


def page(body, cls="", folio=True):
    PAGE_NO[0] += 1
    TOCMAP.setdefault(SECTION[0], PAGE_NO[0])
    f = (f'<div class="folio"><span>Pilsen, Ten Years On<span class="sep">/</span>{E(SECTION[0])}</span>'
         f'<span class="pn">{PAGE_NO[0]:02d}</span></div>') if folio else ""
    return f'<section class="page {cls}">{body}{f}</section>'


SECNUM = [0]
TOCLIST = []


def opener(num, title_, dek, kicker=""):
    SECTION[0] = title_
    if num != "A":
        SECNUM[0] += 1
        num = f"{SECNUM[0]:02d}"
    TOCLIST.append((f"{num} {title_}" if num != "A" else f"A  {title_}", title_))
    return (f'<header class="opener"><div class="onum">{num}</div><div><div class="okick">{E(kicker)}</div>'
            f'<h1>{E(title_)}</h1><p class="dek">{dek}</p></div></header>')


def fig(name, cap, trace, h=None, plan=None):
    style = f' style="max-height:{h}in"' if h else ""
    pl = f'<span class="tag plan">2017 Plan p.{plan}</span>' if plan else ""
    return (f'<figure><img src="{FIG}/{name}.png"{style} alt="{E(cap)}"/>'
            f'<figcaption><span class="cap">{cap}</span><span class="tags"><span class="tag src">{E(trace)}</span>{pl}</span></figcaption></figure>')


def stat(value, label, sub="", tone=""):
    return f'<div class="stat {tone}"><div class="sv">{value}</div><div class="sl">{label}</div><div class="ss">{sub}</div></div>'


def table(df, cls="", widths=None):
    th = "".join(f"<th>{E(str(c))}</th>" for c in df.columns)
    rows = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in df.astype(str).values)
    return f'<table class="{cls}"><thead><tr>{th}</tr></thead><tbody>{rows}</tbody></table>'


def pct(x, d=0):
    return f"{x:.{d}f}%"


def money(x):
    return f"${x/1000:,.1f}k" if x >= 10000 else f"${x:,.0f}"


pages = []

# ------------------------------------------------------------------ 1 cover
pages.append(page(f"""
<div class="cover-art"></div>
<div class="cover-cap">Every building in Pilsen · <b>built since 2000</b></div>
<div class="cover-top">
  <div class="cover-kicker">Lower West Side · Chicago Community Area 31 · 2000–2026</div>
  <h1 class="cover-title">Pilsen,<br/>Ten Years On</h1>
  <p class="cover-sub">A data update, verification and extension of the 2017 Pilsen Quality-of-Life Plan</p>
</div>
<div class="cover-figures">
  <div><span class="cn">{v(PILSEN,'Hispanic or Latino',2015):.0f}% → {v(PILSEN,'Hispanic or Latino',2024):.0f}%</span><span class="cl">Latino share of residents<br/>2011–15 → 2020–24</span></div>
  <div><span class="cn">{money(v(PILSEN,'Median household income (2024 $)',2015))} → {money(v(PILSEN,'Median household income (2024 $)',2024))}</span><span class="cl">Median household income<br/>(2024 dollars)</span></div>
  <div><span class="cn">−{(1 - cen(PILSEN, "Hispanic or Latino population", 2020) / cen(PILSEN, "Hispanic or Latino population", 2000)) * 100:.0f}%</span><span class="cl">Latino residents, 2000 → 2020<br/>(Census complete counts)</span></div>
</div>
<div class="cover-foot"><span>December 2026 · Working edition v1.0</span><span>Prepared for the Pilsen community and its partners</span></div>
""", "cover", folio=False))

# ------------------------------------------------------------------ 2 about + contents
SECTION[0] = "About this update"
TOC_ORDER = [("At a glance", "At a glance"), ("Executive summary", "Executive summary"), ("Study area, data and approach", "Study area, data and approach"),
             ("01 People", "People"), ("02 Income, education & work", "Income, education & work"), ("03 Housing", "Housing"),
             ("04 Neighborhood change", "Neighborhood change"), ("05 Local economy & 18th Street", "Local economy & 18th Street"),
             ("06 Jobs & commuting", "Jobs & commuting"), ("07 Public safety", "Public safety"),
             ("08 Technology, digital access & AI readiness", "Technology, digital access & AI readiness"),
             ("09 Redline: verifying the 2017 plan", "Redline: verifying the 2017 plan"), ("10 The 2017 targets, scored", "The 2017 targets, scored"),
             ("11 What to track next", "What to track next"), ("A  Methodological appendix", "Methodological appendix")]
toc_html = "%%TOC%%"
pages.append(page(f"""
<div class="grid2 about">
  <div>
    <div class="eyebrow">About this update</div>
    <h2 class="serif">Why revisit the plan now</h2>
    <p>The 2017 <i>Pilsen Quality-of-Life Plan</i> (UIC Great Cities Institute for the Pilsen Planning Committee) described a
    community at a turning point: rising housing costs, stagnant incomes and the first signs that Pilsen's role as the center of
    Mexican life in Chicago was under pressure. Its baseline data came mostly from the 2011–15 American Community Survey.</p>
    <p>This edition does three things. It <b>verifies</b> the main quantitative statements in the 2017 plan against the primary
    source; it <b>updates</b> the indicators to the latest data (ACS 2020–24, Census 2020, LODES 2024, city records through
    November 2026); and it <b>extends</b> the analysis with comparisons to neighboring areas, a tract-level typology of
    neighborhood change, a ten-year follow-up of the businesses on 18th Street, and a first look at technology and AI readiness.</p>
    <h3>How to read the source tags</h3>
    <p>Every chart carries a <span class="tag src">source tag</span> naming the dataset and table, and a <span class="tag plan">2017 Plan p.</span>
    tag where it updates a figure printed in the original. In the Redline section, figures the 2017 plan got wrong are shown as
    <del>struck through</del> with the <ins>verified value</ins> beside them.</p>
    <h3>Comparison areas</h3>
    <p>Pilsen (Lower West Side, CA 31) is compared with the City of Chicago and five neighboring community areas: South Lawndale
    (Little Village, CA 30), Near West Side (28), Bridgeport (60), McKinley Park (59) and Brighton Park (58).</p>
  </div>
  <div>
    <div class="eyebrow">Contents</div>
    <ol class="toc">{toc_html}</ol>
    <div class="note">
      <b>Reproducibility.</b> All figures are produced by open scripts from public data
      (project repository). Numbers can be regenerated as new data are released.
    </div>
  </div>
</div>"""))

# ------------------------------------------------------------------ 3 at a glance
_BL = pd.read_csv(ROOT / "data/processed/business_locations_ca31.csv"); _BA = _BL[_BL.active_2026]
BZ_26, BZ_NEW = len(_BA), int((_BA.first_year > 2016).sum())
_AP = pd.read_csv(TAB / "biz_annual_panel.csv").set_index("year")
_BF = pd.read_csv(TAB / "biz_appendixB_followup.csv").status.value_counts()
BF_SAME, BF_MOVED, BF_NOLIC = int(_BF.get("Sigue activo en la misma dirección", 0)), int(_BF.get("Se mudó (activo en otra dirección de Pilsen)", 0)), int(_BF.get("Sin licencia municipal identificable", 0))
BF_N = int(_BF.sum()); BF_TRACE = BF_N - BF_NOLIC
_SEC = pd.read_csv(TAB / "biz_sector_by_year.csv", index_col=0); SECD = (_SEC["2026"] - _SEC["2016"])
SECTION[0] = "At a glance"
def g(ind, d=0, m=False):
    a, b = v(PILSEN, ind, 2015), v(PILSEN, ind, 2024)
    c = v(CHI, ind, 2024)
    f = money if m else (lambda x: pct(x, d))
    return f(a), f(b), f(c)

rows = [("Latino share of residents", "Hispanic or Latino", 0, False),
        ("Speak Spanish at home (age 5+)", "Speaks Spanish at home (pop. 5+)", 0, False),
        ("Adults 25+ with a bachelor's degree", "Bachelor's degree or higher (25+)", 0, False),
        ("Median household income (2024 $)", "Median household income (2024 $)", 0, True),
        ("Poverty rate", "Poverty rate", 0, False),
        ("Working-age adults without health insurance", "Uninsured, age working-age (18/19–64)", 0, False),
        ("Median gross rent (2024 $)", "Median gross rent (2024 $)", 0, True),
        ("Renters paying 30%+ of income on housing", "Renters cost-burdened (30%+ of income)", 0, False),
        ("Family households", "Family households", 0, False),
        ("Residents under 18", "Under 18", 0, False),
        ("Residents in computer, engineering & science jobs", "Computer, engineering & science occupations (employed residents)", 1, False),
        ("Workers who work from home", "Works from home (workers 16+)", 0, False)]
tiles = ""
for lab, ind, d, m in rows:
    a, b, c = g(ind, d, m)
    tiles += f'<div class="glance"><div class="gl">{E(lab)}</div><div class="gv"><span class="g0">{a}</span><span class="arrow">→</span><span class="g1">{b}</span></div><div class="gc">Chicago today: {c}</div></div>'
pages.append(page(f"""
<div class="eyebrow">At a glance</div>
<h2 class="serif big">Nine years that reshaped Pilsen</h2>
<p class="lede">The 2017 plan's baseline (ACS 2011–15) against the latest five-year estimates (ACS 2020–24). Of 43 indicators tested, 32 changed
significantly (90% level, false-discovery rate controlled at 10%); the population total itself did not. Real median household income,
which fell between 2000 and 2011–15, rose 68% in the nine years that followed.</p>
<div class="glance-grid">{tiles}</div>
<div class="grid3 small-stats">
  {stat("158 → 158", "Licensed storefronts on 18th Street", "2016 → 2026: stable count, new occupants")}
  {stat(f"{BZ_NEW / BZ_26 * 100:.0f}%", "of licensed business locations today were first registered after 2016", f"{BZ_NEW} of {BZ_26}; includes changes of owner or account")}
  {stat("3.7%", "of jobs located in Pilsen are held by residents", "798 of 21,611 jobs in 2024 (4.8% in 2014)")}
</div>
<p class="srcline">Sources: U.S. Census Bureau ACS 5-year 2011–15 and 2020–24 (tract tables aggregated to CA 31); City of Chicago Business Licenses; LEHD LODES 8.</p>
"""))

# ------------------------------------------------------------------ 4 executive summary
SECTION[0] = "Executive summary"
TY31 = pd.read_csv(TAB / "tract_typology.csv")
TY31 = TY31[TY31.ca_num == 31]
TYC = TY31.typology.value_counts().to_dict()
_rb = pd.read_csv(TAB / "robust_typology_pilsen.csv")
_rb["gi"] = _rb["Gentrifying"] + _rb["Above low-income line, both signals"]
RB_MIN, RB_MAX = int(_rb.gi.min()), int(_rb.gi.max())
pages.append(page(f"""
<div class="eyebrow">Executive summary</div>
<h2 class="serif big">From a threatened Mexican port of entry to a neighborhood in transition</h2>
<div class="grid2 exec">
<div>
<p class="lede-sm">In 2017 the plan warned that rising housing costs and stagnant wages threatened Pilsen's Latino identity. The
data since then are consistent with that concern: the population size held roughly steady while its make-up changed.
Cross-sectional data cannot say how much of the change reflects households leaving and arriving versus change among those who stayed.</p>
<h3>1. Fewer Latino residents, more households</h3>
<p>Pilsen had {cen(PILSEN, "Hispanic or Latino population", 2000):,.0f} Latino residents in 2000 and {cen(PILSEN, "Hispanic or Latino population", 2020):,.0f} in 2020
(Census) — a loss of {cen(PILSEN, "Hispanic or Latino population", 2000) - cen(PILSEN, "Hispanic or Latino population", 2020):,.0f}, or {(1 - cen(PILSEN, "Hispanic or Latino population", 2020) / cen(PILSEN, "Hispanic or Latino population", 2000)) * 100:.0f}%. Since the plan's baseline the
Latino share fell from 80.5% to 68.2% while the number of households grew 23% (11,958 → 14,718) and housing units
rose 17%. Households are smaller, younger adults and non-Latino White residents are more numerous, and children
fell from one in four residents to one in six.</p>
<h3>2. Incomes rose sharply</h3>
<p>Median household income rose 68% in real terms ($47.8k → $80.3k, 2024 dollars) and is now at the level of the city median
(the difference is within sampling error). Bachelor's-degree attainment almost doubled (23% → 42%). Rent burden fell from 51% to 36% of renters.
Together with the fall in Latino and immigrant residents, this pattern most likely reflects in large part who lives in Pilsen now; these data
cannot separate in-migration from gains among existing households.</p>
<h3>3. No tract is low-income and unchanged</h3>
<p>On point estimates, {TYC.get("Gentrifying", 0)} of Pilsen's {len(TY31)} tracts are classed as <b>gentrifying</b> and {TYC.get("Above low-income line, both signals", 0)} more show both upgrading signals
(rising degree share and rising real rent) from above the low-income line; none is low-income and unchanged. Under 18 alternative specifications,
{RB_MIN}–{RB_MAX} tracts show both signals (Appendix A.8); individual tract classes are sensitive to sampling error. {int(TY31.latino_displacement_signal.sum())} tracts meet a
Latino population-loss threshold (−10% and −5 points); in {int(TY31.latino_decline_significant.sum())} the decline is statistically significant.</p>
</div>
<div>
<h3>4. 18th Street held its count, not its character</h3>
<p>The corridor still has {int(_AP.loc[2026, "corridor18"])} licensed establishments ({int(_AP.loc[2016, "corridor18"])} in 2016). Of the {BF_N} businesses the plan inventoried in 2016, at least
{BF_SAME} ({BF_SAME / BF_N * 100:.0f}%) are still at the same address — {BF_SAME / BF_TRACE * 100:.0f}% of the {BF_TRACE} that can be traced through City licences. The share of
corridor businesses with Spanish-language names fell from about {_AP.loc[2016, "spanish_name_share_18th"]:.0f}% to {_AP.loc[2026, "spanish_name_share_18th"]:.0f}% (an approximate indicator).
Restaurants and cafés grew by {int(SECD["Restaurantes y cafés"])} establishments across Pilsen while manufacturing and food stores declined.</p>
<h3>5. Jobs grew, but not for residents</h3>
<p>Jobs located in Pilsen rose 31% from the plan's 2014 base (16,504 → 21,611), against 11.5% citywide; growth is sensitive to the
base year because two large employers were re-coded in the job records (Section 06). Only 3.7% of these jobs are held by residents, down from 4.8%.
Pilsen residents increasingly commute to the Loop and Near West Side.</p>
<h3>6. Safer than the city in 2025, but not every year</h3>
<p>All three crime rates were below the city's in 2025, but Pilsen's violent-crime rate exceeded the city's in 2021–23 (a robbery spike in 2023),
property crime did so in 2024 and again in 2026 to date, and the property-crime rate is higher than at the plan's 2016 baseline.</p>
<h3>7. The 2017 plan needs a corrected baseline</h3>
<p>%%REDLINE_SUMMARY%%</p>
<div class="callout"><b>Implication.</b> The policy question is shifting from <i>preventing</i> neighborhood change to <i>managing</i> it:
protecting the remaining Mexican immigrant households, legacy businesses and affordable units, and connecting residents to the jobs
located in their own neighborhood.</div>
</div></div>
"""))

# ------------------------------------------------------------------ 5 study area & approach
SECTION[0] = "Study area, data and approach"
src = pd.DataFrame([
    ["U.S. Census Bureau — Census 2000, 2010, 2020", "Population, race/ethnicity, tenure, households", "Tract → community area"],
    ["U.S. Census Bureau — ACS 5-year (2006–10 … 2020–24)", "Income, education, language, housing costs, insurance, internet, occupations", "Tract → community area; MOEs propagated"],
    ["LEHD LODES 8 (2002–2024)", "Jobs located in Pilsen, commuting flows, sectors", "Block → tract → community area"],
    ["City of Chicago — Business Licenses (r5kz-chrr)", "Establishments, sectors, survival, relocations", "Address / account + site"],
    ["City of Chicago — Crimes 2001–present (ijzp-q8t2)", "Violent, property, quality-of-life crime", "Community area"],
    ["City of Chicago — Affordable Rental Housing (s6ha-ppgi)", "Supported affordable units", "Community area"],
    ["2017 Pilsen QoL Plan (GCI)", "Baseline figures, targets, 18th St inventory (App. B)", "Printed page cited"],
], columns=["Source", "Used for", "Geography"])
pages.append(page(f"""
<div class="eyebrow">Study area, data and approach</div>
<h2 class="serif big">Same place, better measurement</h2>
<div class="grid2">
<div>
<p>The study area is <b>Chicago Community Area 31 (Lower West Side)</b>, the geography used by the 2017 plan: 16th Street to
the north, the Chicago River and I-55 to the south and east, and the rail line west of Western Avenue.</p>
<p><b>Tracts to community areas.</b> Census tracts changed in 2010 and 2020. Each tract vintage is assigned to community
areas with the Census Bureau's official relationship files (2000 → 2010 by population, 2010 → 2020 by land area, 2020 tracts
by their internal point). CA 31 contains 15 tracts in 2000 and 11 in 2010 and 2020.</p>
<p><b>Medians are recomputed, not averaged.</b> Neighborhood medians of income, rent and home value are interpolated from the
aggregated distributions — the only correct way to obtain a community-area median. The 2017 plan's inconsistent income
figures appear to stem from this step.</p>
<p><b>Uncertainty.</b> ACS margins of error (90%) are propagated with Census Bureau formulas. A change is called significant
only when it exceeds that uncertainty.</p>
<p><b>Dollars</b> are expressed in 2024 dollars using the CPI-U.</p>
</div>
<div>{table(src, "src-table")}</div>
</div>
<div class="callout soft"><b>What this update cannot see.</b> Program outputs promised by the 2017 plan (workshops, units acquired, tax freezes,
youth served) are recorded by partner organizations, not in public data. The targets section lists the records needed to close that gap.</div>
"""))

# ------------------------------------------------------------------ plate: building by building
SECTION[0] = "Pilsen, building by building"
be = pd.read_csv(TAB / "buildings_by_era.csv").set_index("era")
pages.append(page(f"""
<div class="plate">
<div class="eyebrow">Plate</div>
<h2 class="serif big">Pilsen, building by building</h2>
<p class="lede-sm">Each of the {int(be.buildings.sum()):,} active buildings in the community area, coloured by recorded year of construction. The
nineteenth-century worker-cottage grid north of the rail line still defines the neighborhood; most construction since 2000
({int(be.loc['2000–2026','buildings'])} buildings) sits in the industrial corridor and along the edges of the residential grid.</p>
{fig("X1_buildings_by_era", "Active buildings by recorded year built. A large share of records lack a year; '1899' is often used by the City for buildings built before 1900.", "City of Chicago Building Footprints syp8-uezg", 7.0)}
</div>"""))

# ------------------------------------------------------------------ 6-7 people
demo_inds = [("Population (2020–24)", "Total population", "{:,.0f}"), ("Latino", "Hispanic or Latino", "{:.0f}%"),
             ("Mexican origin (of Latinos)", "Mexican origin (share of Latino pop.)", "{:.0f}%"),
             ("Foreign-born", "Foreign-born", "{:.0f}%"), ("Speak Spanish at home", "Speaks Spanish at home (pop. 5+)", "{:.0f}%"),
             ("Limited-English households", "Limited-English-speaking households", "{:.0f}%"), ("Under 18", "Under 18", "{:.0f}%"),
             ("Age 65+", "Age 65+", "{:.0f}%"), ("Family households", "Family households", "{:.0f}%")]
GEOS = [PILSEN, "South Lawndale (Little Village)", "Near West Side", "Bridgeport", "McKinley Park", "Brighton Park", CHI]
SH = {PILSEN: "Pilsen", "South Lawndale (Little Village)": "Little Village", CHI: "Chicago"}
dt = pd.DataFrame([[lab] + [fmt.format(v(gg, ind, 2024)) for gg in GEOS] for lab, ind, fmt in demo_inds],
                  columns=["2020–24"] + [SH.get(gg, gg) for gg in GEOS])
pages.append(page(opener("01", "People", "Pilsen kept roughly the same number of residents since the plan, but not the same residents.", "Section") + f"""
<div class="grid-side">
<div class="side">
<p><b>Population.</b> After losing 8,300 residents between 2000 and 2010, Pilsen's population has been roughly flat
(33,751 in 2020; 33,446 ± ACS margin in 2020–24).</p>
<p><b>Who lives here changed.</b> The Latino share fell from 89% (2000) to 71% (2020) and to 68% in 2020–24. Non-Hispanic White
residents nearly doubled (3,587 → 7,225).</p>
<p>Little Village, the plan's natural comparison, remains 81% Latino.</p>
</div>
<div>{fig("P1_population", "Population, 1980–2024. Hatched bars are reported, not re-verified.", "Census 2000–2020 SF1/DHC; ACS 2020–24 B01003", 2.45, 8)}
{fig("P2_latino_share", "Latino share of residents, 2000 → 2020 (decennial counts).", "Census 2000 SF1 P004; Census 2020 DHC P9", 2.75, 8)}</div>
</div>"""))
pages.append(page(f"""
{fig("P3_language", "Spanish at home and limited-English households. Pilsen's Spanish-speaking share fell 13 points since 2011–15; it is now closer to McKinley Park than to Little Village.", "ACS B16004, B16002/C16002", 2.5)}
<div class="grid-side">
<div class="side"><p><b>Smaller, older households.</b> Family households fell from 57% to 48% of all households, children from 25% to
17% of residents, and residents 65+ rose from 8% to 12%. This matters for the plan's school-enrollment goals (see “The 2017 targets, scored”).</p>
<p><b>Language as a service metric.</b> Even after the decline, one in seven Pilsen households (14%) is limited-English-speaking —
about 2,100 households who need services in Spanish.</p></div>
<div>{table(dt, "data-table compact")}<p class="srcline">ACS 5-year 2020–24; tract tables aggregated to community areas. MOEs in outputs/tables/census_indicators_ca.csv.</p></div>
</div>"""))

# ------------------------------------------------------------------ 8 income
pages.append(page(opener("02", "Income, education & work", "Incomes rose and poverty fell as the population changed.", "Section") + f"""
{fig("P4_income_poverty", "Median household income (2024 dollars) and poverty rate. Pilsen's 2020–24 median is at the level of Chicago's (difference within sampling error).", "Census 2000 SF3 P052/P087; ACS B19001, B17001", 2.4, "9–10, 27")}
{fig("P5_education", "Bachelor's degree or higher, and adults without a high-school diploma.", "Census 2000 SF3 P037; ACS B15002", 2.4, 9)}
<div class="grid2 tight"><p>Unemployment fell from 11.4% to 7.0% and working-age adults without health insurance from 41% to 16% (ACA and
state coverage expansions apply citywide). Households earning $100,000+ rose from 9% to 39% (nominal brackets).</p>
<p>Little Village shows the same direction but far smaller change (income $40.6k → $54.6k; BA+ 6% → 15%), which suggests that
Pilsen's change is driven by in-migration rather than by gains for long-time residents.</p></div>
"""))

# ------------------------------------------------------------------ 9 housing
pages.append(page(opener("03", "Housing", "Real rents up 24% and home values up 38% since the plan's baseline — far faster than Chicago.", "Section") + f"""
{fig("P6_housing_costs", "Median gross rent and median home value, 2024 dollars.", "Census 2000 SF3 H062/H084; ACS B25063/B25075", 2.05, "17–18")}
{fig("P7_burden_ownership", "Cost-burdened renters and owner-occupancy, 2011–15 (grey) to 2020–24 (ACS estimates; see the note on ownership below).", "ACS B25070, B25003", 2.05, "17–18")}
<div class="grid2 tight">
<p><b>Lower burden is not more affordability.</b> The share of renters paying 30%+ of income fell from 51% to 36% — now well below
Chicago (48%) — even though rents rose faster than the city's — a pattern consistent with higher-income renters, not with cheaper housing.</p>
<p><b>Ownership: read with care.</b> The ACS suggests owner-occupancy rose from {v(PILSEN, "Owner-occupied households", 2015):.0f}% to {v(PILSEN, "Owner-occupied households", 2024):.0f}% (±3), but the
complete-count censuses found {cen(PILSEN, "Owner-occupied households", 2010):.1f}% in 2010 and {cen(PILSEN, "Owner-occupied households", 2020):.1f}% in 2020 — no change. The ACS has run several points above
the census in Pilsen since 2006–10, so neither its level nor its apparent rise should be relied on. Occupied units grew from
{cen(PILSEN, "Households", 2010):,.0f} to {cen(PILSEN, "Households", 2020):,.0f} between the two censuses (+{(cen(PILSEN, "Households", 2020) / cen(PILSEN, "Households", 2010) - 1) * 100:.0f}%).</p>
<div class="callout soft"><b>Affordable inventory.</b> The City's affordable rental list shows <b>352 supported units in 15
properties</b> in Pilsen, 13 of them owned or managed by The Resurrection Project, and only <b>11 units under the Affordable
Requirements Ordinance</b> — far from the plan's target of 250 inclusionary units (p.20).</div>
</div>"""))

# ------------------------------------------------------------------ property market & assessment (module 80)
PROPERTY_REFS = []
if (TAB / "property_sales_medians.csv").exists():
    PROPERTY_REFS = [
        "Bailey, M. J., Muth, R. F., & Nourse, H. O. (1963). A regression method for real estate price index construction. <i>Journal of the American Statistical Association, 58</i>(304), 933–942.",
        "Case, K. E., & Shiller, R. J. (1989). The efficiency of the market for single-family homes. <i>American Economic Review, 79</i>(1), 125–137.",
        "International Association of Assessing Officers. (2013). <i>Standard on ratio studies</i>. IAAO.",
        "Cook County Assessor's Office. (2026). <i>Assessor – Parcel Sales</i> [wvhk-k5uv]; <i>Assessed Values</i> [uzyt-m557]; <i>Parcel Universe (Historical)</i> [nj4t-kc8j]; <i>Residential characteristics</i> [x54s-btds, 3r7i-mrz4]. Cook County Open Data. Retrieved December 1, 2026.",
        "Cook County Recorder of Deeds. (2015). <i>Foreclosures, 2011–March 2015</i> [epxa-9ihc, 9br9-dhca, nk2q-7kjv]. Cook County Open Data. Retrieved December 1, 2026.",
    ]
    PS_ = pd.read_csv(TAB / "property_sales_medians.csv"); PS_ = PS_[PS_["filter"] == "arms_length"]
    ALLC = "All (SF + 2-6 flat + condo)"

    def ps(geo, yr, cls=ALLC, col="median_2024usd"):
        return PS_[(PS_.geo == geo) & (PS_.year == yr) & (PS_.class_group == cls)][col].iloc[0]

    k = lambda x: f"${x/1000:,.0f}k"
    RSI = pd.read_csv(TAB / "property_repeat_sales_index.csv"); RSI = RSI[RSI.year == 2025].set_index("geo")
    STK = pd.read_csv(TAB / "property_stock_by_class.csv"); STK = STK[STK.geo == PILSEN].set_index(["class_group", "year"]).n_pins
    CB = pd.read_csv(TAB / "property_corporate_buyers.csv"); CB = CB[CB.class_group == "All"].set_index(["geo", "year"])
    RSY = pd.read_csv(TAB / "property_ratio_study.csv"); RSY = RSY[RSY.geo == PILSEN].set_index("year")
    TRI = pd.read_csv(TAB / "property_acs_triangulation.csv"); TRI = TRI[TRI.geo == PILSEN].set_index("window")
    CCV = pd.read_csv(TAB / "property_condo_conversions.csv"); CCV = CCV[CCV.geo == PILSEN]
    PPSF = pd.read_csv(TAB / "property_price_per_sqft.csv"); PPSF = PPSF[PPSF.class_group == "2-6 flat"].set_index(["geo", "year"]).median_ppsf_2024usd
    FCL = pd.read_csv(TAB / "property_foreclosure_taxsale_2011_2014.csv"); FCL = FCL[FCL.geo == PILSEN].set_index("year").filings_per_200_parcels
    real_p = (ps(PILSEN, 2024) / ps(PILSEN, 2016) - 1) * 100
    real_c = (ps(CHI, 2024) / ps(CHI, 2016) - 1) * 100
    pages.append(page(opener("", "Property market & assessment", f"Homes that sell in Pilsen cost {real_p:.0f}% more in real terms than in 2016 — and assessments weigh hardest on lower-priced homes.", "Section · New in this edition") + f"""
{fig("R1_median_sale_prices_by_class", "Median arm's-length sale price by property class, 2024 dollars, with bootstrap 95% confidence intervals. Cells with fewer than 20 sales are suppressed.", "Cook County Assessor, Parcel Sales wvhk-k5uv", 2.75, 17)}
<div class="grid2 tight">
<p><b>Prices.</b> The median arm's-length residential sale in Pilsen rose from {k(ps(PILSEN, 2016))} in 2016 (95% CI {k(ps(PILSEN, 2016, col="ci_lo_2024usd"))}–{k(ps(PILSEN, 2016, col="ci_hi_2024usd"))};
n = {ps(PILSEN, 2016, col="n_sales"):.0f}) to {k(ps(PILSEN, 2024))} in 2024 ({k(ps(PILSEN, 2024, col="ci_lo_2024usd"))}–{k(ps(PILSEN, 2024, col="ci_hi_2024usd"))}; n = {ps(PILSEN, 2024, col="n_sales"):.0f}), +{real_p:.0f}% in 2024 dollars;
Chicago rose {real_c:.0f}% ({k(ps(CHI, 2016))} → {k(ps(CHI, 2024))}). The 2025 median was {k(ps(PILSEN, 2025, col="median_nominal"))} (nominal; n = {ps(PILSEN, 2025, col="n_sales"):.0f}).
Two-to-six-flat buildings — the core of Pilsen's housing stock — sold for {k(ps(PILSEN, 2016, "2-6 flat"))} in 2016 and {k(ps(PILSEN, 2024, "2-6 flat"))} in 2024
(${PPSF[(PILSEN, 2016)]:.0f} → ${PPSF[(PILSEN, 2025)]:.0f} per square foot by 2025; Chicago ${PPSF[(CHI, 2016)]:.0f} → ${PPSF[(CHI, 2025)]:.0f}).</p>
<p><b>Same homes, resold.</b> A repeat-sales index, which holds the mix of properties constant (Bailey, Muth & Nourse, 1963; Case & Shiller, 1989),
puts Pilsen at {RSI.loc[PILSEN, "index_2016_100"]:.0f} in 2025 (2016 = 100; 95% CI {RSI.loc[PILSEN, "ci_lo"]:.0f}–{RSI.loc[PILSEN, "ci_hi"]:.0f}; {RSI.loc[PILSEN, "n_pairs"]:.0f} sale pairs) against {RSI.loc[CHI, "index_2016_100"]:.0f} for Chicago.
Several neighbors rose faster — Little Village {RSI.loc["South Lawndale (Little Village)", "index_2016_100"]:.0f}, McKinley Park {RSI.loc["McKinley Park", "index_2016_100"]:.0f}, Brighton Park {RSI.loc["Brighton Park", "index_2016_100"]:.0f} —
so Pilsen's appreciation is part of a wider Southwest Side wave whose frontier has moved beyond it.</p>
</div>
{fig("R2_repeat_sales_index", "Repeat-sales price index (2016 = 100, nominal), with bootstrap confidence bands.", "Cook County Assessor, Parcel Sales; pairs of arm's-length sales of the same parcel", 2.6)}
"""))
    pages.append(page(f"""
{fig("R3_flat_stock_and_corporate_buyers", "Stock of two-to-six-flat buildings and condominiums, and share of purchases by companies (LLC, Inc., trusts excluded).", "Cook County Assessor, Assessed Values uzyt-m557 and Parcel Sales", 2.9)}
{fig("R4_assessment_ratio_study", "Assessment ratio study: level (median ratio), uniformity (COD) and vertical equity (PRD).", "Cook County Assessor; IAAO (2013) standards", 2.75)}
<div class="grid2 tight" style="font-size:8pt">
<p><b>Stock and buyers.</b> The number of two-to-six-flat buildings was stable ({STK[("2-6 flat", 2016)]:,.0f} in 2016, {STK[("2-6 flat", 2025)]:,.0f} in 2025) while condominium units rose
from {STK[("Condominium", 2016)]:,.0f} to {STK[("Condominium", 2025)]:,.0f} PINs (including some deeded parking spaces) and condominium buildings from {STK[("Condo buildings (PIN10s)", 2016)]:,.0f} to {STK[("Condo buildings (PIN10s)", 2025)]:,.0f}.
Of {CCV.new_condo_buildings.sum():.0f} condominium buildings created since 2011, {CCV.new_condo_bldgs_new_construction.sum():.0f} were new construction and {CCV.new_condo_bldgs_conversion.sum():.0f} conversions of older buildings.
Companies bought {CB.loc[(PILSEN, 2017), "share"] * 100:.0f}% of the homes sold in Pilsen in 2017 (95% CI {CB.loc[(PILSEN, 2017), "ci_lo"] * 100:.0f}–{CB.loc[(PILSEN, 2017), "ci_hi"] * 100:.0f}%; Chicago {CB.loc[(CHI, 2017), "share"] * 100:.0f}%)
and {CB.loc[(PILSEN, 2025), "share"] * 100:.0f}% in 2025 (Chicago {CB.loc[(CHI, 2025), "share"] * 100:.0f}%).</p>
<p><b>Assessments.</b> By IAAO standards Pilsen's assessments are neither uniform nor neutral: in 2025 the coefficient of dispersion was {RSY.loc[2025, "cod"]:.0f}
(standard: ≤ 15) and the price-related differential {RSY.loc[2025, "prd"]:.2f} (95% CI {RSY.loc[2025, "prd_lo"]:.2f}–{RSY.loc[2025, "prd_hi"]:.2f}; standard: 0.98–1.03), meaning lower-priced
homes are assessed at a higher share of their sale price than expensive ones. Both measures improved since 2016 ({RSY.loc[2016, "cod"]:.0f}; {RSY.loc[2016, "prd"]:.2f}).
<b>Triangulation:</b> homes that sold in 2011–15 went for {TRI.loc["2011-2015", "ratio_sale_to_acs"] * 100:.0f}% of the value owners reported to the ACS; in 2020–24, for {TRI.loc["2020-2024", "ratio_sale_to_acs"] * 100:.0f}% —
the market now prices Pilsen above what long-time owners believe their homes are worth.</p>
</div>
<p class="small"><b>Plan targets.</b> Foreclosure filings fell from {FCL[2011]:.1f} to {FCL[2014]:.1f} per 200 parcels between 2011 and 2014 (target: 1), after which the Recorder's public files end.
Property-tax exemptions and freezes cannot be scored: no parcel-level exemption data are published. Full methods: docs/property_methods_findings.md.</p>
"""))

# ------------------------------------------------------------------ 10-11 neighborhood change
thr = json.load(open(TAB / "tract_typology_thresholds.json"))
ts = pd.read_csv(TAB / "tract_typology_summary.csv").rename(columns={"ca_name": "Area"})
ts["Area"] = ts["Area"].replace({"Lower West Side": "Pilsen", "South Lawndale": "Little Village", "Mckinley Park": "McKinley Park"})
cols = ["Area", "Gentrifying", "Above low-income line, both signals", "Early signs of change", "Low-income, not gentrifying", "Above low-income line, fewer signals", "Latino population-loss signal"]
ts = ts[[c for c in cols if c in ts.columns]]
pages.append(page(opener("04", "Neighborhood change", "No Pilsen tract is low-income and unchanged; most show both upgrading signals.", "Section · New in this edition") + f"""
{fig("P10_map_typology", "Neighborhood-change typology, 2011–15 → 2020–24. Hatching marks a Latino population-loss signal.", "ACS 5-yr 2011–15 harmonized to 2020 tracts; ACS 2020–24", 4.55)}
{table(ts, "data-table compact")}
<p class="srcline">Eligible (low-income) tracts: 2011–15 median household income below the 40th percentile of Chicago tracts (${thr['income_40th_pct_2011_15']:,}).
Change signals: gain in bachelor's share above the city tract median ({thr['median_gain_ba_pp']} pts) and real rent growth above the city median ({thr['median_real_rent_growth']}%).</p>
"""))
sp = pd.read_csv(TAB / "tract_segments_profile.csv")
sp = sp[["segment_name", "tracts", "pct_latino_24", "pct_fb_24", "pct_ba_24", "med_income_24", "pct_renter_24", "pct_rent_burden_24", "pct_broadband_24"]]
sp.columns = ["Segment", "Tracts", "% Latino", "% foreign-born", "% BA+", "Median income", "% renters", "% rent-burdened", "% broadband"]
sp["Median income"] = sp["Median income"].map(lambda x: f"${x/1000:.0f}k")
for c in ["% Latino", "% foreign-born", "% BA+", "% renters", "% rent-burdened", "% broadband"]:
    sp[c] = sp[c].map(lambda x: f"{x:.0f}")
pages.append(page(f"""
<div class="grid-side">
<div class="side">
<div class="eyebrow">Segmentation</div>
<h3 class="serif">Four kinds of neighborhood</h3>
<p>To segment the study area, its 74 tracts were clustered on nine 2020–24 indicators (language, nativity, education, income,
tenure, rent burden, broadband and remote work).</p>
<p><b>In the four-group solution</b>, 9 of Pilsen's 11 tracts fall in the <i>Latino–professional transition</i> group — mixed Latino
and non-Latino, 37% with degrees, $73k median income — and one in the <i>Immigrant Mexican core</i> that defines most of Little Village (14 tracts)
and Brighton Park (9). The grouping depends on the number of clusters: with two or three groups, 7 of Pilsen's 11 tracts group with Little Village's
core. The clusters are weak (Appendix A.8) and describe tracts, not households.</p>
<p>Used with care, the segments can help plan services: limited-English and immigrant households remain numerous in Pilsen (14% of households
are limited-English) and in the neighborhoods to its west and south.</p>
</div>
<div>{fig("P11_map_segments", "Tract segments, 2020–24 (k-means, k = 4).", "ACS 5-yr 2020–24, 9 indicators, standardized", 5.6)}</div>
</div>
{table(sp, "data-table compact")}
<p class="srcline">Segment averages across tracts (unweighted). Full tract table: outputs/tables/tract_segments_study_area.csv.</p>
"""))

# ------------------------------------------------------------------ 12-14 business
pages.append(page(opener("05", "Local economy & 18th Street", "The corridor kept its storefront count; its business mix changed.", "Section") + f"""
{fig("B1_establishments", "Licensed fixed-location establishments, Pilsen and the 18th Street corridor.", "Chicago Business Licenses r5kz-chrr; account+site, July 1", 2.35, 28)}
{fig("B2_sectors", "Business mix, 2016 vs 2026.", "Chicago Business Licenses; sector from license type, activity and name", 3.0, 28)}
"""))
pages.append(page(f"""
{fig("B3_survival", f"{pd.read_csv(TAB / 'biz_fate_2016_to_2026.csv', index_col=0).loc['TOTAL', 'supervivencia_%']:.0f}% of the establishments licensed in 2016 still hold a licence at the same site in 2026 — similar to the 38% of 2006 establishments still licensed in 2016: turnover is high but not new.", "Chicago Business Licenses; same account and site", 2.5)}
{fig("B4_spanish_names", "Share of establishments with Spanish-language names — a proxy for Mexican/Latino-identified commerce.", "Chicago Business Licenses; name-based indicator (see Methods)", 2.3)}
{fig("B5_18th_followup", "Follow-up of the 2016 walking inventory of 18th Street (plan Appendix B).", "Plan App. B matched to licenses by address ±4 and name similarity", 2.0, "95–98")}
"""))
FT = pd.read_csv(TAB / "biz_moves_flow_tests.csv")
pages.append(page(f"""
<div class="grid-side">
<div class="side">
<div class="eyebrow">Relocations</div>
<h3 class="serif">Fewer business moves within Pilsen</h3>
<p>Matching each business's city-wide license history identifies {len(pd.read_csv(TAB / "biz_moves.csv"))} relocations since 2006.</p>
<p>Moves <i>within</i> Pilsen fell from {FT.loc[2, "k_2006_16"]:.0f} in 2006–16 ({FT.loc[2, "share_2006_16"]:.1f} a year) to {FT.loc[2, "k_2017_26"]:.0f} in 2017–26 ({FT.loc[2, "share_2017_26"]:.1f} a year):
moves within the neighborhood have become less common. Detected moves are a lower bound and are not adjusted for the number of businesses at risk.</p>
<p>Among departures, the share going to Southwest Side community areas (Little Village, Back of the Yards, Brighton Park, McKinley Park,
Bridgeport and others) fell from {FT.loc[0, "share_2006_16"]:.0f}% ({FT.loc[0, "k_2006_16"]:.0f} of {FT.loc[0, "n_2006_16"]:.0f}) to {FT.loc[0, "share_2017_26"]:.0f}% ({FT.loc[0, "k_2017_26"]:.0f} of {FT.loc[0, "n_2017_26"]:.0f};
Fisher exact p = {FT.loc[0, "p_fisher"]:.2f}; suggestive given the small numbers). Among arrivals, the share from central and North Side areas rose from {FT.loc[1, "share_2006_16"]:.0f}% to {FT.loc[1, "share_2017_26"]:.0f}%,
a difference that is <b>not statistically significant</b> (p = {FT.loc[1, "p_fisher"]:.2f}) with {FT.loc[1, "n_2006_16"]:.0f} and {FT.loc[1, "n_2017_26"]:.0f} cases.</p>
<p class="small">Counts are a lower bound: moves with a new owner and a new name are not detected.</p>
</div>
<div>{fig("B6_relocations", "Business relocations by period.", "Chicago Business Licenses, same accounts citywide (46,483 records)", 2.35)}
{fig("B7_map_businesses", "Businesses open in 2026, by opening period, and moves within Pilsen since 2017.", "Chicago Business Licenses; geocoded by the City", 4.4)}</div>
</div>"""))

# ------------------------------------------------------------------ 15-16 jobs
pages.append(page(opener("06", "Jobs & commuting", "Jobs located in Pilsen grew strongly — and residents hold a smaller share of them.", "Section") + f"""
{fig("J1_inflow_outflow_2002_2024", "Jobs located in Pilsen and commuting flows, 2002–2024.", "LEHD LODES 8 OD/WAC/RAC, JT00", 3.7, 28)}
<div class="grid2 tight"><p>The 2014 inflow/outflow figures in the plan are reproduced exactly (794 / 15,710 / 11,850). By 2024, 20,813 workers commuted
in and 13,035 residents commuted out; only 798 both lived and worked in Pilsen.</p>
<p>Caution: health-care and education jobs fall sharply in 2015 and return in 2022–23, consistent with large employers' jobs being re-coded to
other addresses; 2014 education is also anomalously high. Excluding these two sectors, jobs grew 44% from 2014 and 22% from the 2015–19 average,
so growth is real but its size depends on the base year.</p></div>
"""))
pages.append(page(f"""
{fig("J2_sectors_2014_2024", "Jobs located in Pilsen by sector, 2014 and 2024. The plan's 2014 values are reproduced exactly (see Redline); 2014 education and 2015–21 health care are affected by employer re-coding.", "LODES 8 WAC CNS01–CNS20", 3.75, 27)}
{fig("J3_knowledge_jobs_2010_2024", "Knowledge-economy jobs (Information, Finance, Professional/technical): share of jobs held by residents vs located in Pilsen.", "LODES 8 WAC/RAC", 2.3)}
{fig("J4_destinations_2014_2024", "Where Pilsen residents work.", "LODES 8 OD", 2.4)}
"""))

# ------------------------------------------------------------------ health (module 70)
EXTRA_REFS = list(PROPERTY_REFS)
if (TAB / "health_change_baseline_latest.csv").exists():
    EXTRA_REFS += [
        "Chicago Department of Public Health. (2026). <i>Chicago Health Atlas</i> [Data set; API v1]. Retrieved December 1, 2026, from chicagohealthatlas.org.",
        "Chicago Department of Public Health. (various years). <i>Healthy Chicago Survey</i>. City of Chicago.",
        "Markides, K. S., & Coreil, J. (1986). The health of Hispanics in the southwestern United States: An epidemiologic paradox. <i>Public Health Reports, 101</i>(3), 253–265.",
        "Chicago Park District. (2016–2022). <i>Parks – Locations</i> [wwy2-k7b3] and <i>Park Boundaries</i> [ejsh-fztr]. Chicago Data Portal. Retrieved December 1, 2026.",
    ]
    pages.append(page(opener("", "Health", "Pilsen still outlives Chicago by four years — but chronic-disease, mental-health and environmental burdens persist.", "Section · New in this edition") + f"""
{fig("H1_life_expectancy", "Life expectancy at birth, Pilsen vs peers and Chicago. Three-year means smooth single-year noise in small populations.", "IDPH death certificates via Chicago Health Atlas (VRLE); CDPH 1990–2010", 3.2)}
<div class="grid2 tight">
<p><b>Mortality.</b> Age-adjusted all-cause mortality in 2020–24 was 561 per 100,000 (95% CI 485–638), 27% below Chicago (771; 761–780).
The four-year life-expectancy advantage (82.5 vs 78.5) dates back to 1990 and is consistent with the documented Latino mortality advantage
(Markides & Coreil, 1986). Causes are shifting between 2012–16 and 2020–24: coronary deaths fell (84 → 55) while injury (79 → 109), overdose (27 → 41) and
diabetes-related deaths (77 → 103) rose. On death counts (exact Poisson tests) the coronary, injury and diabetes changes are significant and the overdose rise
is not; on age-adjusted rates with the Atlas's published errors, none is.</p>
<p><b>Uncertainty rule.</b> Differences are called significant only when a two-sided z-test on published standard errors gives p &lt; 0.05;
infant deaths use exact Poisson tests. Indicators without published error (life expectancy, EPA models, canopy, composite indices) are described,
never tested. About 280 births and 160 deaths occur each year, so most within-Pilsen changes are not statistically distinguishable.</p>
</div>"""))
    pages.append(page(f"""
{fig("H2_healthy_chicago_survey", "Healthy Chicago Survey measures, baseline (2014–17) and latest (2023–24), with 95% confidence intervals.", "CDPH Healthy Chicago Survey via Chicago Health Atlas", 4.3)}
{fig("H4_environment_green_space", "Environmental burden and green space relative to Chicago.", "EPA EJScreen/AirToxScreen via Health Atlas; Chicago tree canopy; Park District acreage", 2.75, 41)}
<p class="small"><b>Reading the evidence.</b> No chronic-disease measure changed significantly in Pilsen (obesity 28.7%, 95% CI 20.0–37.4, vs 34.3% citywide), while
citywide obesity, diabetes and hypertension rose. Psychological distress (56.7% vs 47.9%, p = 0.08), food worry and fair/poor health are higher than the city
but not significantly. Diesel particulate exposure is 1.4–1.8× the city, proximity to chemical-accident facilities about 2.2×, tree canopy 8.4% (lowest of the
seven areas) and park land 1.18 acres per 1,000 residents (city 3.2). Survey mode changed in 2020; EPA methods change between vintages, so only same-year ratios are interpreted.</p>
"""))
    pages.append(page(f"""
{fig("H3_mortality_birth_outcomes", "Mortality and birth outcomes, 2012–16 vs 2020–24.", "IDPH vital records via Chicago Health Atlas", 3.4)}
<div class="callout soft"><b>Composition, again.</b> Economic hardship fell (index 87.7 → 66.1) and the Child Opportunity Index rose (7 → 33), probably in large part because
the population changed. Births fell 40% between 2012–16 and 2020–24. Health gains measured at the neighborhood level therefore partly reflect who lives
in Pilsen now as well as any change in health for long-time residents — the same caution that applies to income (see “Income, education & work”).</div>
<p class="small">Full methods, provenance and verification: docs/health_methods_findings.md.</p>
"""))

# ------------------------------------------------------------------ education (module 60)
if (TAB / "cps_enrollment_by_area.csv").exists():
    EXTRA_REFS += [
        "Chicago Public Schools. (2017–2025). <i>Chicago Public Schools – School Profile Information</i> (SY2016-17 to SY2024-25) and <i>School Progress Reports</i> (SY2015-16 to SY2024-25) [Data sets]. Chicago Data Portal. Retrieved December 1, 2026.",
        "Chicago Public Schools. (2012–2014). <i>Progress Report Cards</i> (SY2011-12 to SY2013-14) [Data sets: 9xs2-f89t, qemx-3d9f, 2m8w-izji]. Chicago Data Portal. Retrieved December 1, 2026.",
    ]
    pages.append(page(opener("", "Education & youth", "Enrollment fell 23%, in line with the decline in resident children. English learners now make up half of students.", "Section") + f"""
{fig("E1_enrollment_index", "Enrollment at CPS schools located in each area, indexed to SY2016-17 = 100.", "CPS School Profile Information, SY2016-17 to SY2024-25 (Chicago Data Portal)", 2.4, 53)}
<div class="grid2 tight">
<p><b>Enrollment.</b> The 15 CPS schools located in Pilsen enrolled 6,989 students in SY2016-17 and 5,403 in SY2024-25 (−22.7%; CPS −11.9%).
Elementary fell 24% and high school 20% (Juarez 1,739 → 1,508). No school opened or closed. Resident children (ACS under-18) fell by the same
proportion (−23%, significant), so the ratio of students in Pilsen schools to resident children barely moved (96 → 97 per 100):
the enrollment decline is consistent with demographic decline; market share cannot be measured without student-residence data.
The first profile file, labelled SY2016-17 by the portal, appears to hold autumn-2017 counts, so the change covers about seven years.</p>
<p><b>Unit of analysis.</b> These are schools <i>located</i> in Pilsen, not the schools Pilsen children attend — student residence is not public.
Profile files carry uncertain year labels (some counts may refer to the following school year); results were re-run with a one-year shift and
conclusions do not change. SY2019-20 profiles and SY2019-21 progress reports were not published; the SY2023-24 progress file duplicates SY2022-23 and was excluded.</p>
</div>
{fig("E2_pilsen_enrollment_by_sector", "Pilsen enrollment by school type and level.", "CPS School Profile Information", 2.6)}
"""))
    pages.append(page(f"""
{fig("E3_juarez_graduation", "Benito Juárez Community Academy five-year graduation rate vs CPS.", "CPS Progress Reports & Report Cards (Chicago Data Portal)", 2.75, 53)}
{fig("E4_composition", "Student composition in Pilsen schools vs CPS: low-income (definition changes; SY2017-18 omitted), English learners and Hispanic students.", "CPS School Profile Information", 2.3)}
<div class="grid2 tight">
<p><b>Outcomes.</b> Juárez's graduation rate rose from 56.2% (class of 2011) to 80.9% (2016), fell below CPS in 2020–2022 and reached 86.6% in 2023 (CPS 85.6%).
Freshman on-track was 86.0% (CPS 88.7%). Attendance fell from about 90% to 76–79% after 2020, in line with other CPS high schools. College enrollment was
46.5% in 2022 (CPS 61.8%); a reported 79.5% for 2023 is a 33-point one-year jump and should be confirmed with CPS before use.</p>
<p><b>Who the students are.</b> English learners rose from 31.5% to 51.4% of students in Pilsen schools (CPS 17.4% → 27.3%), with a jump in SY2024-25 consistent with
recent newcomer arrivals. Low-income shares are not comparable over time because CPS changed its measure (SY2017-18 values are anomalous district-wide).
<b>Implication:</b> a shrinking but increasingly English-learning student body — the opposite of the resident population's trend — points to schools as
the main remaining anchor of Pilsen's immigrant families.</p>
</div>
<p class="small">Full methods and verification: docs/education_methods_findings.md. Blocked: cps.edu historical enrollment (2005–2016) and ISBE report cards.</p>
"""))

# ------------------------------------------------------------------ 17 crime
pages.append(page(opener("07", "Public safety", "Below the city rate in 2025 — but not in every recent year.", "Section") + f"""
{fig("C1_rates_lws_vs_chicago_2007_2025", "Crime rates per 1,000 residents, Pilsen vs Chicago, 2007–2025.", "Chicago Crimes ijzp-q8t2; Census 2010/2020 population", 2.35, 75)}
{fig("C2_rates_2025_lws_peers_chicago", "2025 rates: Pilsen, peers and Chicago. Definitions in Methods; the 2017 plan counted all battery and assault as violent (see Redline).", "Chicago Crimes ijzp-q8t2", 2.15)}
{fig("C3_ytd_2026_vs_2025", "2026 to date vs the same period of 2025 (Jan 1–Nov 23).", "Chicago Crimes ijzp-q8t2", 2.15)}
"""))

# ------------------------------------------------------------------ 18-19 tech & AI
pages.append(page(opener("08", "Technology, digital access & AI readiness", "Pilsen closed its home-internet gap; the next questions are skills and who benefits from new tech jobs.", "Section · New in this edition") + f"""
{fig("P8_digital_access", "Household computer and internet access, 2013–17 and 2020–24.", "ACS B28001, B28002", 2.05)}
{fig("P9_tech_workforce", "Residents in computer, engineering & science occupations, and remote work.", "ACS C24010, B08301", 2.05)}
<div class="grid3 small-stats">
  {stat("89%", "of households have broadband", "73% in 2013–17; equal to Chicago")}
  {stat("1 in 10", "households rely on a smartphone only", "21% in Little Village")}
  {stat("9.8%", "of employed residents work in computer, engineering & science jobs", "4.4% in 2011–15; Chicago 7.9%")}
</div>
<div class="grid2 tight">
<p><b>Infrastructure is already here.</b> City licenses show a large data-center campus at 2800 S Ashland Avenue — Quality
Technology Services (licensed since 2015) and Amazon Data Services (since 2022) — inside Pilsen's industrial corridor. Data
centers are the physical layer of AI, with high power demand and few local jobs; their footprint belongs in the environmental-health
and land-use agenda.</p>
<p><b>Remote work arrived.</b> Workers working from home rose from 2% to 19%, tracking Chicago (21%). Yet knowledge-economy jobs are
only 5.9% of jobs located in Pilsen (Chicago 25.6%), while 16.1% of resident workers hold one — the tech economy lives in
Pilsen but works elsewhere.</p>
</div>"""))
ai = pd.DataFrame([
    ["AI adoption by businesses", "Census Business Trends & Outlook Survey (BTOS) — biweekly AI-use questions since 2023", "U.S., Illinois, Chicago metro; sector; firm size", "Included (next page)"],
    ["AI exposure of residents' jobs", "Occupation-level AI exposure scores (academic indices) × ACS occupations of residents (C24010)", "Community area / tract", "Proposed — method defined"],
    ["Digital skills & AI use by residents", "Short module in a new Pilsen Quality-of-Life survey (the 2016 survey had none)", "Pilsen", "Proposed — needs survey"],
    ["Home internet & devices", "ACS B28001/B28002", "Tract", "Included (this section)"],
    ["Tech workforce & remote work", "ACS C24010/C24030/B08301; LODES knowledge jobs", "Tract / CA", "Included (Jobs; this section)"],
    ["Digital infrastructure", "City business licenses, building permits (data centers, telecom)", "Address", "Included (this section)"],
    ["Student CS / digital learning", "CPS school-level computer-science and device data", "School", "Proposed"],
], columns=["Indicator", "Source", "Geography", "Status"])
pages.append(page(f"""
<div class="eyebrow">Technology & AI</div>
<h2 class="serif big">Measuring AI readiness in a neighborhood</h2>
<div class="grid2">
<div><p>The decennial census and the ACS do not yet ask about artificial intelligence. Three sources can fill the gap: the Census
Bureau's <b>Business Trends and Outlook Survey</b>, which since 2023 asks firms whether they use AI to produce goods or
services; occupation-level <b>AI exposure</b> measures that can be applied to the jobs residents hold; and a
<b>local survey module</b> on digital skills and AI use.</p>
<p>The baseline is favorable on access — broadband parity with Chicago — and mixed on opportunity. Management,
business, science and arts occupations — among the most exposed to generative AI — grew from 27% to 48% of employed residents,
while production and transportation occupations fell from 19% to 10%. The residents most affected by AI, for better or worse,
are increasingly the newcomers; long-time residents risk being left out of both its gains and its training.</p></div>
<div class="callout"><b>Recommended addition to the plan.</b> Adopt an <i>AI & Digital Opportunity</i> indicator set: broadband and
device access (ACS), residents in tech occupations (ACS), knowledge jobs located in Pilsen (LODES), business AI adoption (BTOS,
metro), and a survey module on digital skills — reported every two years.</div>
</div>
{table(ai, "data-table compact")}
"""))

# ------------------------------------------------------------------ BTOS AI adoption
bt = pd.read_csv(TAB / "btos_ai_summary_latest6.csv").set_index("area")
jm = pd.read_csv(TAB / "btos_ai_jobmix_weighted.csv").set_index(["base", "geo"]).weighted_ai_use
ee = pd.read_csv(TAB / "btos_ai_employment_effects.csv").set_index(["q", "answer"]).est
pages.append(page(f"""
<div class="eyebrow">Technology & AI · Business adoption</div>
<h2 class="serif big">One in four Chicago-area businesses now uses AI</h2>
<p class="lede-sm">{bt.loc['Chicago metro','Uses AI now (Q7)']:.0f}% of Chicago-metro employer businesses used AI in the last two weeks (16% a year earlier; U.S. {bt.loc['United States','Uses AI now (Q7)']:.0f}%), and {bt.loc['Chicago metro','Employees use generative AI (Q8)']:.0f}% report employees using generative AI for work tasks.</p>
{fig("A1_btos_ai_use_series", "Share of employer businesses using AI, and expecting to use it, Dec 2025 – Nov 2026.", "Census BTOS Q7, Q28 · National, State, Top 25 MSA files", 1.85)}
{fig("A2_btos_ai_sector_size", "AI use by sector and by firm size (U.S., mean of the latest six cycles). Pilsen's largest employment sectors sit in the middle and bottom of the ranking.", "Census BTOS Q7 · Sector, Employment Size Class files", 2.15)}
{fig("A3_ai_jobmix_index", "Expected AI adoption of the local job base: national sector rates weighted by 2024 jobs by sector.", "Census BTOS × LEHD LODES 8 (2024)", 1.35)}
<div class="grid2 tight" style="font-size:7.9pt">
<p><b>What this means for Pilsen.</b> Adoption is concentrated in information, professional services and finance (40–47%) and in large firms (42% at 250+
employees, 24% at 1–4). The jobs located in Pilsen — logistics, wholesale, food service, health and administrative support — are in sectors
with below-average adoption, and most of its roughly {BZ_26} licensed business locations are small. Pilsen's job base therefore sits about five points below
Chicago's on expected AI use (22% vs 27%), while its residents, who increasingly work downtown, are close to the city average (25% vs 26%).</p>
<p><b>Jobs.</b> Nationally, among the roughly one in four businesses that use AI, {ee.loc[(9,'Increased')]:.0f}% said it increased their headcount over
six months and {ee.loc[(9,'Decreased')]:.1f}% that it decreased it; for new hires, decreases ({ee.loc[(10,'Decreased')]:.1f}%) exceeded increases ({ee.loc[(10,'Increased')]:.1f}%). These questions
cover only two recent cycles. <b>Caveats:</b> the survey now labels AI "Super Intelligence (SI),
formerly referred to as AI"; the current question (any business function) began in late 2025 and is not comparable with earlier, narrower BTOS
estimates. Estimates are shares of firms, not workers; metro estimates carry standard errors of ±2–3 points.</p>
</div>"""))

# ------------------------------------------------------------------ 20-21 redline
SECTION[0] = "Redline: verifying the 2017 plan"
vc = pd.read_csv(TAB / "verification_2017_plan_census.csv")
crime = pd.read_csv(TAB / "crime_verification_2017.csv")
lodes = pd.read_csv(TAB / "lodes_verification_2017.csv")

def red(plan, ours, status):
    if status in ("Corrected", "Not reproduced"):
        return f"<del>{E(str(plan))}</del>", f"<ins>{E(str(ours))}</ins>"
    return E(str(plan)), E(str(ours))

R = []
for r in vc.itertuples():
    p_, o_ = red(r.plan_2017_value, r.recomputed_value, r.status)
    R.append([E(r.topic), E(r.indicator), p_, o_, f"p.{r.plan_page}", f'<span class="st {r.status.split()[0].lower()}">{E(r.status)}</span>', E(r.primary_source)])
def crime_status(r):
    return "Confirmed" if abs(float(r.recomputed) - float(r.plan_value)) <= max(1, abs(float(r.plan_value)) * 0.03) else "Re-defined"
for r in crime.itertuples():
    if "rank" in r.indicator.lower():
        continue
    st = crime_status(r)
    p_, o_ = (f"<del>{r.plan_value:g}</del>", f"<ins>{r.recomputed:g}</ins>") if st != "Confirmed" else (f"{r.plan_value:g}", f"{r.recomputed:g}")
    R.append(["Public safety", E(r.indicator), p_, o_, f"p.{r.plan_page}", f'<span class="st {"confirmed" if st=="Confirmed" else "corrected"}">{st}</span>', "CPD via Data Portal"])
def _fmt(x):
    if x is None or (isinstance(x, float) and pd.isna(x)) or str(x).strip().lower() in ("nan", "n/a", "none", ""):
        return "—"
    if isinstance(x, float) and x.is_integer():
        return f"{int(x):,}"
    if isinstance(x, (int,)) and not isinstance(x, bool):
        return f"{x:,}"
    return str(x)


def _pg(x):
    x = str(x).strip()
    return x if x.startswith("p.") else f"p.{x}"


for r in lodes.itertuples():
    if r.indicator == "Live in Pilsen, work outside, 2014":
        continue
    st = "Confirmed" if r.difference_pct == 0 or str(r.difference_pct) == "nan" else "Corrected"
    pv, rv = E(_fmt(r.plan_value)), E(_fmt(r.recomputed))
    p_, o_ = (f"<del>{pv}</del>", f"<ins>{rv}</ins>") if st != "Confirmed" else (pv, rv)
    R.append(["Jobs", E(r.indicator), p_, o_, _pg(r.plan_page), f'<span class="st {st.lower()}">{st}</span>', "LEHD LODES 8"])
for fn, topic in [("health_verification_2017.csv", "Health"), ("cps_verification_2017.csv", "Education"), ("property_verification_2017.csv", "Property")]:
    if (TAB / fn).exists():
        for r in pd.read_csv(TAB / fn).itertuples():
            st = str(r.status)
            if st.startswith(("See census", "Left to")):
                continue  # duplicates a census row already in the table
            for long_, short_ in [("Not verifiable", "Not verifiable"), ("Triangulated", "Triangulated"), ("Context", "Context only"),
                                  ("Not reproduced", "Not reproduced"), ("Not met", "Not met"), ("Confirmed", "Confirmed"), ("Corrected", "Corrected")]:
                if st.startswith(long_):
                    st = short_
            k = "confirmed" if st.startswith(("Confirmed", "Met")) else "corrected" if st.startswith(("Corrected", "Not reproduced")) else "not"
            pv, rv = E(_fmt(r.plan_value)), E(_fmt(r.recomputed))
            p_, o_ = (f"<del>{pv}</del>", f"<ins>{rv}</ins>") if st in ("Corrected", "Not reproduced") else (pv, rv)
            R.append([topic, E(str(r.indicator)), p_, o_, _pg(r.plan_page), f'<span class="st {k}">{E(st)}</span>', E(_fmt(r.primary_source))])
RT = pd.DataFrame(R, columns=["Topic", "Indicator", "2017 plan", "Verified", "Page", "Status", "Primary source"])
counts = RT.Status.str.extract(r">([^<]+)<")[0].value_counts()
half = 24
def rt_table(df):
    th = "".join(f"<th>{c}</th>" for c in df.columns)
    rows = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in df.values)
    return f'<table class="data-table redline"><thead><tr>{th}</tr></thead><tbody>{rows}</tbody></table>'
summary_chips = " ".join(f'<span class="chip">{E(k)}: <b>{n}</b></span>' for k, n in counts.items())
pages.append(page(opener("09", "Redline: verifying the 2017 plan", "The 2017 plan's main figures, traced back to their primary sources.", "Section · Verification") + f"""
<p class="lede-sm">{len(RT)} figures checked. {summary_chips}</p>
{rt_table(RT.iloc[:17])}
"""))
NOTES = """<div class="callout soft"><b>Notes.</b> "Re-defined" crime rows: the plan's violent-crime rate (23.1) is reproduced only if all battery and assault are
counted (23.5); its Tribune counts match the narrower FBI-style definition used here. Quality-of-life rates match criminal damage
plus narcotics only. Module rows (health, education, property)
use the status vocabulary of their own methods notes.</div>"""
def _lines(row):
    txt = [re.sub("<[^>]+>", "", str(x)) for x in row]
    widths = [12, 40, 22, 26, 6, 14, 18]  # approx characters per line per column
    return max(1, max(-(-len(t) // w) for t, w in zip(txt, widths)))
import re
rest = RT.iloc[17:]
BUDGET = 48
chunks, cur, used = [], [], 0
for _, r in rest.iterrows():
    h = _lines(r.values) + 0.6
    if used + h > BUDGET and cur:
        chunks.append(pd.DataFrame(cur)); cur, used = [], 0
    cur.append(r); used += h
if cur:
    chunks.append(pd.DataFrame(cur))
for i, ch in enumerate(chunks):
    last = i == len(chunks) - 1
    fits = last and sum(_lines(r.values) + 0.6 for _, r in ch.iterrows()) <= BUDGET - 12
    pages.append(page(rt_table(ch) + (NOTES if fits else "")))
    if last and not fits:
        pages.append(page(NOTES))

# ------------------------------------------------------------------ targets scorecard
SECTION[0] = "The 2017 targets, scored"
sc = pd.DataFrame([
    ["Housing 1.1", "Develop 75 affordable units with CHA vouchers / LIHTC (5 yrs)", "No public build dates; city lists 352 supported units in CA 31", "Cannot assess — request TRP/SCH records", "na"],
    ["Housing 1.2", "250 affordable units via 21% inclusionary zoning (3 yrs)", "City ARO inventory lists 11 ARO units in CA 31", "Far below target", "miss"],
    ["Housing 3.1", "Preserve 75 two-to-seven-unit properties (5 yrs)", "Stock of 2–6 flat buildings stable: 3,491 (2016) → 3,513 (2025); cannot be attributed to the program", "Context only", "na"],
    ["Housing 4.2", "Foreclosure rate 1 per 200 parcels (5 yrs)", "Filings per 200 parcels: 4.05 (2011) → 2.04 (2014); Recorder data on the portal end in March 2015", "Cannot assess (baseline only)", "na"],
    ["Housing 4.5", "500 property-tax exemptions/freezes (5 yrs)", "No parcel-level exemption data on the open portal; the tax-code table suppresses 88% of Pilsen rows", "Cannot assess", "na"],
    ["Jobs 3", "Reduce 18th St vacancy rate to 5%", "Licensed storefronts flat at 158; vacancy needs a walking survey", "Cannot assess — repeat survey", "na"],
    ["Jobs 5", "+5% residents employed in the Pilsen Industrial Corridor", "Residents working in Pilsen: 6.3% (2014) → 5.8% (2024)", "Not met", "miss"],
    ["Jobs 5", "Industrial vacancy from 11.7% to 9%", "Jobs located in Pilsen +31%; vacancy data not public", "Direction positive", "part"],
    ["Health 2", "+10% insurance enrollment, ages 18–64", "Uninsured working-age: 40.9% → 15.6%", "Met (policy-driven)", "met"],
    ["Health 5", "+10% green-space ratio", "Park acres per 1,000 residents +6% (2010 → 2020), only because population fell; no new Park District acreage", "Not met", "miss"],
    ["Education 1", "+20% enrollment at Pilsen schools", "Enrollment at the 15 CPS schools in Pilsen −22.7% (SY2016-17 → SY2024-25), tracking a −23% drop in resident children", "Not met", "miss"],
    ["Arts 4.4", "5 new murals in 5 years", "No public registry used", "Cannot assess", "na"],
    ["Coordination 1", "100% of resources on a community website", "Qualitative", "Ask PPC", "na"],
], columns=["Plan ref.", "2017 target", "Evidence 2026", "Assessment", "k"])
sc["Assessment"] = [f'<span class="st {k}">{E(a)}</span>' for a, k in zip(sc.Assessment, sc.k)]
sc = sc.drop(columns="k")
pages.append(page(opener("10", "The 2017 targets, scored", "Public data can score a handful of the plan's five-year targets; most need partner records.", "Section") + f"""
{table(sc, "data-table scorecard")}
<div class="callout soft"><b>Records requested from partners</b> to complete this scorecard: affordable units developed and preserved (TRP, SCH, ESDC);
workshop and counseling participants (SCH, TRP); property-tax exemptions initiated (Alderman's office / Assessor); artists trained
(ESDC, PACC); murals and public art (PACC, ElevArte); historical enrollment 2005–2016 and student residence (CPS).</div>
"""))

# ------------------------------------------------------------------ what to track
SECTION[0] = "What to track next"
track = pd.DataFrame([
    ["Displacement", "Latino population and share by tract; long-tenure households", "ACS 5-yr (annual)", "Latino share ≥ 65%"],
    ["Housing", "Real median rent; renters burdened; affordable & ARO units", "ACS; City inventory", "+250 ARO units"],
    ["Legacy business", "Survival of 2016 inventory; Spanish-named share on 18th St", "City licenses (annual)", "Spanish-named share stable or rising"],
    ["Local hiring", "Share of Pilsen jobs held by residents", "LODES (annual)", "≥ 6% by 2030"],
    ["Language access", "Limited-English households", "ACS", "Service coverage, not a target"],
    ["Health", "Working-age uninsured", "ACS", "≤ Chicago rate"],
    ["Digital & AI", "Broadband; smartphone-only; tech occupations; AI module", "ACS; survey; BTOS", "Smartphone-only ≤ 5%"],
    ["Safety", "Violent & property rates vs Chicago", "CPD (monthly)", "Below city rate every year"],
], columns=["Domain", "Indicator", "Source & frequency", "Suggested benchmark"])
pages.append(page(opener("11", "What to track next", "A compact dashboard of indicators that can be refreshed every year from public data.", "Section") + f"""
{table(track, "data-table")}
<div class="grid2">
<div><h3>Five recommendations</h3>
<ol class="recs">
<li><b>Re-baseline the plan</b> with the verified figures in the Redline section before setting new targets.</li>
<li><b>Keep services where immigrant households are:</b> one in seven Pilsen households is limited-English; plan language access for Pilsen and the neighborhoods to its west and south together.</li>
<li><b>Protect legacy businesses:</b> follow the {BF_SAME + BF_MOVED} businesses from the 2016 inventory still licensed in Pilsen and offer lease and succession support</li>
<li><b>Local hiring from local growth:</b> pair job growth in Pilsen — largest in administrative support, wholesale, logistics and food service — with resident hiring agreements</li>
<li><b>Add an AI & digital opportunity agenda</b> and repeat the community survey with a digital-skills module.</li>
</ol></div>
<div><h3>Next phase of this study</h3>
<ul class="recs"><li>CPS student residence data (where Pilsen children attend school), via data-sharing agreement.</li>
<li>Parcel-level property-tax exemptions and bills (Cook County PTAXSIM), to score the plan's tax-relief targets.</li>
<li>Building permits and demolitions; a repeat of the 18th Street walking survey with the 2016 protocol.</li>
<li>A new community survey (the 2016 survey was not repeated), with a digital-skills and AI module.</li>
<li>Partner program records for the targets that public data cannot score.</li></ul></div>
</div>"""))

# ------------------------------------------------------------------ methodological appendix
import sys
sys.path.insert(0, str(ROOT / "scripts"))
from report_appendix import appendix_pages
pages += appendix_pages(page, opener, table, TAB, SECTION, extra_refs=globals().get("EXTRA_REFS", ()))

# ------------------------------------------------------------------ back cover
pages.append(page("""
<div class="back">
<p class="serif">Pilsen, Ten Years On</p>
<p>A data update to the 2017 Pilsen Quality-of-Life Plan.<br/>Working edition, December 2026.</p>
<p class="small">Data, code and tables are available from the project team. All data are public. Figures may be reproduced with attribution.</p>
</div>""", "backcover", folio=False))

CSS = (ROOT / "report/report.css").read_text()
TOC_FULL = [("At a glance", "At a glance"), ("Executive summary", "Executive summary"),
            ("Study area, data and approach", "Study area, data and approach"), ("Pilsen, building by building", "Pilsen, building by building")] + TOCLIST
_c = RT.Status.str.extract(r">([^<]+)<")[0]
_n = lambda *keys: int(sum(_c.str.startswith(k).sum() for k in keys))
REDLINE_SUMMARY = (f"Of {len(RT)} figures and targets checked against primary sources, {_n('Confirmed', 'Met')} are confirmed. "
                   f"{_n('Corrected')} are corrected, {_n('Re-defined')} crime figures are re-defined because "
                   f"the plan mixed definitions, {_n('Not reproduced', 'Not met')} could not be reproduced or were not met, and the remaining "
                   f"{len(RT) - _n('Confirmed', 'Met', 'Corrected', 'Re-defined', 'Not reproduced', 'Not met')} are context rows or cannot be verified with public data.")
pages = [pg.replace("%%REDLINE_SUMMARY%%", REDLINE_SUMMARY) for pg in pages]
toc_real = "".join(f'<li><span>{E(t)}</span><span class="dots"></span><span>{TOCMAP.get(k, 0):02d}</span></li>' for t, k in TOC_FULL)
pages = [pg.replace("%%TOC%%", toc_real) for pg in pages]
doc = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"/><title>Pilsen, Ten Years On</title>
<style>{CSS}</style></head><body>{''.join(pages)}</body></html>"""
(OUT / "pilsen_ten_years_on.html").write_text(doc)
print("pages:", PAGE_NO[0] + 2, "redline rows:", len(RT))
