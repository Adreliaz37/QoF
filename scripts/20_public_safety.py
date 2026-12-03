"""
Public safety module - crime trends 2007-2025 (+ 2026 year-to-date) for the Lower West Side /
Pilsen (Community Area 31) vs. Chicago and peer community areas.

DATA
  Crimes:      City of Chicago Data Portal, "Crimes - 2001 to Present" (Socrata id ijzp-q8t2).
               Only SoQL *server-side aggregates* are requested (counts grouped by year x community
               area x primary_type, etc.); no raw incident rows are downloaded.
  Population:  U.S. Census Bureau API - 2010 Decennial SF1 (P001001) and 2020 Decennial
               Redistricting PL 94-171 (P1_001N), census tracts of Cook County (17/031).
               Tract counts are allocated to the 77 community areas (CAs) with the crosswalks
               data/processed/xwalk_tract10_ca.csv and xwalk_tract20_ca.csv (count x w).
               The API key is read at run time from env CENSUS_API_KEY, else from
               ~/.config/qof/census_api_key. It is never printed or written to disk.

CATEGORIES (CPD primary_type / description, Illinois UCR-based classification)
  violent         HOMICIDE, CRIMINAL SEXUAL ASSAULT, CRIM SEXUAL ASSAULT (pre-2019 label), ROBBERY,
                  plus BATTERY and ASSAULT incidents whose description contains "AGGRAVATED"
                  (aggravated battery / aggravated assault, incl. domestic, P.O., protected employee).
  property        BURGLARY, THEFT, MOTOR VEHICLE THEFT, ARSON.
  quality_of_life NARCOTICS, CRIMINAL DAMAGE, PUBLIC PEACE VIOLATION, LIQUOR LAW VIOLATION,
                  PROSTITUTION, GAMBLING, CRIMINAL TRESPASS (seven types; INTERFERENCE WITH PUBLIC
                  OFFICER, WEAPONS VIOLATION etc. are deliberately excluded).
  all_offenses    every record (context only).
  A record counts once (one incident = one record = its most serious offense).

POPULATION / RATES
  rate_per_1000 = count / population * 1000. Population is linearly interpolated between the
  2010 and 2020 censuses (2011-2019), held at the 2010 value for 2007-2009 and at the 2020 value
  for 2021-2026. Chicago = sum of CAs 1-77 for both counts and population; records without a
  valid community area (null or 0) are excluded from all CA figures and reported separately.

2026 is a PARTIAL year (records through the latest date in the portal, ~7-day reporting lag).
  Its rates are year-to-date and are not comparable to full years; a same-window comparison
  (Jan 1 - same month/day, every year) is written to crime_ytd_same_window.csv.

OUTPUTS
  outputs/tables/crime_by_ca_year.csv, crime_ranks_2016_2025.csv, crime_verification_2017.csv,
  crime_unassigned_ca_by_year.csv, crime_ytd_same_window.csv, crime_definition_variants_2016.csv
  outputs/figures/C1_*, C2_*, C3_* (.svg + .png @200 dpi)

Run:  python3 scripts/20_public_safety.py   (from repo root; needs internet access)
      Optional: QOF_CACHE=/some/dir caches the aggregate API responses between runs.
"""
import io
import json
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker

ROOT = Path(__file__).resolve().parents[1]
PROC, TAB, FIG = ROOT / "data/processed", ROOT / "outputs/tables", ROOT / "outputs/figures"
for p in (TAB, FIG):
    p.mkdir(parents=True, exist_ok=True)
CACHE = Path(os.environ["QOF_CACHE"]) if os.environ.get("QOF_CACHE") else None

SODA = "https://data.cityofchicago.org/resource/ijzp-q8t2.json"
Y0, Y1, YTD_YEAR = 2007, 2025, 2026
LWS = 31
PEERS = {30: "South Lawndale", 28: "Near West Side", 60: "Bridgeport", 59: "McKinley Park", 58: "Brighton Park"}

VIOLENT = ["HOMICIDE", "CRIMINAL SEXUAL ASSAULT", "CRIM SEXUAL ASSAULT", "ROBBERY"]
AGG_TYPES = ["BATTERY", "ASSAULT"]            # + description LIKE '%AGGRAVATED%'
PROPERTY = ["BURGLARY", "THEFT", "MOTOR VEHICLE THEFT", "ARSON"]
QOL = ["NARCOTICS", "CRIMINAL DAMAGE", "PUBLIC PEACE VIOLATION", "LIQUOR LAW VIOLATION",
       "PROSTITUTION", "GAMBLING", "CRIMINAL TRESPASS"]
CATS = ["violent", "property", "quality_of_life"]
AGG_WHERE = "primary_type in('BATTERY','ASSAULT') and upper(description) like '%AGGRAVATED%'"


# ------------------------------------------------------------------ helpers: Socrata
def soql(name, params, page=50000):
    """Run an aggregate SoQL query with paging; optional on-disk cache of the aggregate result."""
    if CACHE and (CACHE / f"{name}.csv").exists():
        return pd.read_csv(CACHE / f"{name}.csv", dtype=str)
    rows, off = [], 0
    while True:
        q = dict(params, **{"$limit": page, "$offset": off})
        for attempt in range(4):
            try:
                r = requests.get(SODA, params=q, timeout=300)
                r.raise_for_status()
                break
            except requests.RequestException:
                if attempt == 3:
                    raise
                time.sleep(5 * (attempt + 1))
        chunk = r.json()
        rows += chunk
        if len(chunk) < page:
            break
        off += page
    df = pd.DataFrame(rows)
    if CACHE:
        CACHE.mkdir(parents=True, exist_ok=True)
        df.to_csv(CACHE / f"{name}.csv", index=False)
    return df


def tidy(df):
    df = df.copy()
    df["n"] = df["n"].astype(int)
    if "year" in df:
        df["year"] = df["year"].astype(int)
    if "community_area" in df:
        df["ca"] = pd.to_numeric(df["community_area"], errors="coerce").fillna(0).astype(int)
    return df


yr_where = f"year between {Y0} and {YTD_YEAR}"
grp = "year,community_area,primary_type"

maxd = soql("maxdate", {"$select": "max(date) as maxd", "$where": f"year={YTD_YEAR}"})
THROUGH = pd.Timestamp(maxd.maxd.iloc[0]).normalize()
M, D = THROUGH.month, THROUGH.day
ytd_where = f"(date_extract_m(date) < {M} or (date_extract_m(date) = {M} and date_extract_d(date) <= {D}))"

by_type = tidy(soql("by_type", {"$select": f"{grp},count(*) as n", "$where": yr_where, "$group": grp}))
agg = tidy(soql("agg", {"$select": f"{grp},count(*) as n", "$where": f"{yr_where} and {AGG_WHERE}", "$group": grp}))
by_fbi = tidy(soql("by_fbi", {"$select": "year,community_area,fbi_code,count(*) as n",
                             "$where": yr_where, "$group": "year,community_area,fbi_code"}))
ytd_type = tidy(soql(f"ytd_type_{M:02d}{D:02d}", {"$select": f"{grp},count(*) as n",
                                                  "$where": f"{yr_where} and {ytd_where}", "$group": grp}))
ytd_agg = tidy(soql(f"ytd_agg_{M:02d}{D:02d}", {"$select": f"{grp},count(*) as n",
                                                "$where": f"{yr_where} and {ytd_where} and {AGG_WHERE}", "$group": grp}))
allyrs = tidy(soql("missing_ca_all_years", {
    "$select": "year,count(*) as n,sum(case(community_area is null or community_area='0',1,true,0)) as missing",
    "$group": "year"}))


def categorize(bt, ag):
    """Return long df year, ca, category, count."""
    out = []
    for cat, types in [("violent", VIOLENT), ("property", PROPERTY), ("quality_of_life", QOL)]:
        s = bt[bt.primary_type.isin(types)].groupby(["year", "ca"]).n.sum()
        if cat == "violent":
            s = s.add(ag.groupby(["year", "ca"]).n.sum(), fill_value=0)
        out.append(s.rename("count").reset_index().assign(category=cat))
    out.append(bt.groupby(["year", "ca"]).n.sum().rename("count").reset_index().assign(category="all_offenses"))
    return pd.concat(out)


# ------------------------------------------------------------------ population
def census_key():
    k = os.environ.get("CENSUS_API_KEY")
    if not k:
        k = (Path.home() / ".config/qof/census_api_key").read_text().strip()
    return k


def tract_pop(year):
    name = f"census_tract_pop_{year}"
    if CACHE and (CACHE / f"{name}.csv").exists():
        return pd.read_csv(CACHE / f"{name}.csv", dtype={"geoid": str})
    ds, var = {2010: ("dec/sf1", "P001001"), 2020: ("dec/pl", "P1_001N")}[year]
    r = requests.get(f"https://api.census.gov/data/{year}/{ds}",
                     params={"get": var, "for": "tract:*", "in": "state:17 county:031", "key": census_key()},
                     timeout=120)
    r.raise_for_status()
    j = r.json()
    df = pd.DataFrame(j[1:], columns=j[0])
    df = pd.DataFrame({"geoid": df.state + df.county + df.tract, "pop": df[var].astype(int)})
    if CACHE:
        df.to_csv(CACHE / f"{name}.csv", index=False)
    return df


def ca_pop(year):
    xw = pd.read_csv(PROC / f"xwalk_tract{str(year)[2:]}_ca.csv", dtype={"geoid": str})
    m = xw.merge(tract_pop(year), on="geoid", how="left")
    m["p"] = m["pop"].fillna(0) * m.w
    return m.groupby("ca_num").p.sum()


p10, p20 = ca_pop(2010), ca_pop(2020)
xw20 = pd.read_csv(PROC / "xwalk_tract20_ca.csv")
CA_NAMES = xw20.drop_duplicates("ca_num").set_index("ca_num").ca_name.sort_index()
assert len(CA_NAMES) == 77
pop = []
for y in range(Y0, YTD_YEAR + 1):
    t = min(max((y - 2010) / 10, 0), 1)
    pop.append(((1 - t) * p10 + t * p20).rename("population").reset_index().assign(year=y))
pop = pd.concat(pop).rename(columns={"ca_num": "ca"})


def build(bt, ag):
    c = categorize(bt[bt.ca.between(1, 77)], ag[ag.ca.between(1, 77)])
    full = pd.MultiIndex.from_product([range(Y0, YTD_YEAR + 1), range(1, 78), CATS + ["all_offenses"]],
                                      names=["year", "ca", "category"]).to_frame(index=False)
    c = full.merge(c, how="left").fillna({"count": 0}).merge(pop, on=["year", "ca"])
    chi = c.groupby(["year", "category"])[["count", "population"]].sum().reset_index().assign(ca=0)
    c = pd.concat([c, chi])
    c["ca_name"] = c.ca.map(CA_NAMES).fillna("Chicago")
    c["rate_per_1000"] = c["count"] / c.population * 1000
    return c


T = build(by_type, agg)
T["partial_year"] = T.year == YTD_YEAR
T["data_through"] = np.where(T.partial_year, THROUGH.date().isoformat(), "")
out = T.rename(columns={"ca": "ca_num"})[["year", "ca_num", "ca_name", "category", "count", "population",
                                          "rate_per_1000", "partial_year", "data_through"]]
out["count"] = out["count"].astype(int)
out["population"] = out.population.round(0).astype(int)
out["rate_per_1000"] = out.rate_per_1000.round(2)
out.sort_values(["year", "ca_num", "category"]).to_csv(TAB / "crime_by_ca_year.csv", index=False)

# ------------------------------------------------------------------ ranks 2016-2025 (1 = highest rate)
R = T[(T.ca > 0) & T.year.between(2016, Y1) & T.category.isin(CATS)].copy()
R["rank_of_77"] = R.groupby(["year", "category"]).rate_per_1000.rank(ascending=False, method="min").astype(int)
R = R.rename(columns={"ca": "ca_num"})[["year", "ca_num", "ca_name", "category", "count", "rate_per_1000", "rank_of_77"]]
R["rate_per_1000"] = R.rate_per_1000.round(2)
R.sort_values(["year", "category", "rank_of_77"]).to_csv(TAB / "crime_ranks_2016_2025.csv", index=False)

# ------------------------------------------------------------------ unassigned community area
by_type["unassigned"] = ~by_type.ca.between(1, 77)
un = by_type.groupby("year").apply(lambda g: pd.Series({
    "records_total": g.n.sum(), "records_no_valid_ca": g.loc[g.unassigned, "n"].sum()}), include_groups=False)
un["share_pct"] = (un.records_no_valid_ca / un.records_total * 100).round(3)
allyrs["missing"] = allyrs.missing.astype(int)
early = allyrs[allyrs.year < Y0].set_index("year").rename(columns={"n": "records_total", "missing": "records_no_valid_ca"})
early["share_pct"] = (early.records_no_valid_ca / early.records_total * 100).round(3)
un = pd.concat([early[un.columns], un]).astype({"records_total": int, "records_no_valid_ca": int})
un.reset_index().to_csv(TAB / "crime_unassigned_ca_by_year.csv", index=False)

# ------------------------------------------------------------------ same-window YTD (Jan 1 - through date)
Yt = build(ytd_type, ytd_agg)
Yt = Yt[Yt.ca.isin([0, LWS, *PEERS]) & Yt.category.isin(CATS)]
Yt = Yt.rename(columns={"ca": "ca_num", "count": "count_ytd"})[["year", "ca_num", "ca_name", "category", "count_ytd"]]
Yt["window"] = f"Jan 1 - {THROUGH.strftime('%b %d')}"
Yt["count_ytd"] = Yt.count_ytd.astype(int)
Yt.sort_values(["ca_num", "category", "year"]).to_csv(TAB / "crime_ytd_same_window.csv", index=False)

# ------------------------------------------------------------------ verification vs. 2017 plan (p. 75)
def lws(y, cat, col="count", df=T):
    return float(df[(df.ca == LWS) & (df.year == y) & (df.category == cat)][col].iloc[0])


def chi(y, cat, col="rate_per_1000"):
    return float(T[(T.ca == 0) & (T.year == y) & (T.category == cat)][col].iloc[0])


# definition variants (2016 and 2007/2011/2015) to diagnose differences with the plan
def variant_counts(defs):
    """defs: name -> (primary types, include aggravated batt/assault?, fbi codes)."""
    res = []
    bt = by_type[by_type.ca.between(1, 77)]
    ag = agg[agg.ca.between(1, 77)]
    fb = by_fbi[by_fbi.ca.between(1, 77)]
    for name, (types, use_agg, fbi) in defs.items():
        if fbi:
            s = fb[fb.fbi_code.isin(fbi)].groupby(["year", "ca"]).n.sum()
        else:
            s = bt[bt.primary_type.isin(types)].groupby(["year", "ca"]).n.sum()
            if use_agg:
                s = s.add(ag.groupby(["year", "ca"]).n.sum(), fill_value=0)
        res.append(s.rename("count").reset_index().assign(variant=name))
    v = pd.concat(res).merge(pop, on=["year", "ca"])
    v["rate"] = v["count"] / v.population * 1000
    v["rank"] = v.groupby(["year", "variant"]).rate.rank(ascending=False, method="min")
    c = v.groupby(["year", "variant"])[["count", "population"]].sum()
    c["chi_rate"] = c["count"] / c.population * 1000
    v = v[v.ca == LWS].merge(c.chi_rate.reset_index(), on=["year", "variant"])
    return v


VARIANTS = {
    "V1 violent (this study)": (VIOLENT, True, None),
    "V2 violent + ALL battery & assault": (VIOLENT + AGG_TYPES, False, None),
    "V3 violent FBI index (01A,02,03,04A,04B)": (None, False, ["01A", "02", "03", "04A", "04B"]),
    "P1 property (this study)": (PROPERTY, False, None),
    "P2 property FBI index (05,06,07,09)": (None, False, ["05", "06", "07", "09"]),
    "P3 property + DECEPTIVE PRACTICE": (PROPERTY + ["DECEPTIVE PRACTICE"], False, None),
    "Q1 QoL 7 types (this study)": (QOL, False, None),
    "Q2 QoL without CRIMINAL DAMAGE": ([t for t in QOL if t != "CRIMINAL DAMAGE"], False, None),
    "Q3 QoL without NARCOTICS": ([t for t in QOL if t != "NARCOTICS"], False, None),
    "Q4 QoL 7 types + INTERFERENCE + WEAPONS": (QOL + ["INTERFERENCE WITH PUBLIC OFFICER", "WEAPONS VIOLATION"], False, None),
    "Q5 QoL = CRIMINAL DAMAGE + NARCOTICS only": (["CRIMINAL DAMAGE", "NARCOTICS"], False, None),
    "Q6 QoL = CRIMINAL DAMAGE + NARCOTICS + PROSTITUTION": (["CRIMINAL DAMAGE", "NARCOTICS", "PROSTITUTION"], False, None),
}
VV = variant_counts(VARIANTS)
VV16 = VV[VV.year == 2016][["variant", "count", "population", "rate", "rank", "chi_rate"]].copy()
VV16[["rate", "chi_rate"]] = VV16[["rate", "chi_rate"]].round(1)
VV16["rank"] = VV16["rank"].astype(int)
VV16.to_csv(TAB / "crime_definition_variants_2016.csv", index=False)
VVt = VV[VV.year.isin([2007, 2011, 2015])].pivot(index="variant", columns="year", values="count").astype(int)


def vtxt(prefix, col="rate", y=2016):
    sub = VV[(VV.year == y) & VV.variant.str.startswith(prefix)]
    f = (lambda r: f"{r[col]:.1f}") if col in ("rate", "chi_rate") else (lambda r: f"{int(r[col])}")
    return "; ".join(f"{r.variant.split(' ', 1)[0]}={f(r)}" for _, r in sub.iterrows())


rank16 = R[(R.year == 2016) & (R.ca_num == LWS)].set_index("category").rank_of_77
P16 = lws(2016, "violent", "population")
plan = []
lab = {"violent": "Violent", "property": "Property", "quality_of_life": "Quality-of-life"}
pref = {"violent": "V", "property": "P", "quality_of_life": "Q"}
pv = {"violent": (23.1, 30.1, 36, 317, 232, 228, -28), "property": (24.7, 32.2, 44, 1287, 1133, 729, -43),
      "quality_of_life": (14.0, 16.5, 34, 1049, 787, 508, -52)}
for cat in CATS:
    a, b, rk, c07, c11, c15, pch = pv[cat]
    p = pref[cat]
    plan.append([f"{lab[cat]} rate per 1,000, Lower West Side, 2016", a, 75, round(lws(2016, cat, "rate_per_1000"), 1),
                 f"Count {int(lws(2016, cat))}, pop. {P16:,.0f}. Plan implies ~{a * P16 / 1000:,.0f} incidents at this pop. "
                 f"Variant rates: {vtxt(p)}"])
    plan.append([f"{lab[cat]} rate per 1,000, Chicago, 2016", b, 75, round(chi(2016, cat), 1),
                 f"Variant rates: {vtxt(p, 'chi_rate')}"])
    plan.append([f"{lab[cat]} rate rank of LWS among 77 CAs, 2016 (1 = highest)", rk, 75, int(rank16[cat]),
                 f"Variant ranks: {vtxt(p, 'rank')}"])
    for y, v in [(2007, c07), (2011, c11), (2015, c15)]:
        plan.append([f"{lab[cat]} crimes, Pilsen (count), {y}", v, 75, int(lws(y, cat)),
                     "Plan source: Chicago Tribune 'Crime in Chicagoland' (neighborhood boundary, definitions unknown). "
                     f"Variant counts: {'; '.join(f'{k.split(chr(32), 1)[0]}={VVt.loc[k, y]}' for k in VVt.index if k.startswith(p))}"])
    ch = (lws(2015, cat) / lws(2007, cat) - 1) * 100
    plan.append([f"{lab[cat]} crime change 2007-2015, Pilsen (%)", pch, 75, round(ch, 0),
                 f"Variants: {'; '.join(f'{k.split(chr(32), 1)[0]}={(VVt.loc[k, 2015] / VVt.loc[k, 2007] - 1) * 100:.0f}%' for k in VVt.index if k.startswith(p))}"])
V = pd.DataFrame(plan, columns=["indicator", "plan_value", "plan_page", "recomputed", "note"])
V.to_csv(TAB / "crime_verification_2017.csv", index=False)

# ------------------------------------------------------------------ summary json (for the write-up)
summ = {"data_through": THROUGH.date().isoformat(),
        "pop": {"LWS_2010": round(p10[LWS]), "LWS_2020": round(p20[LWS]),
                "CHI_2010": round(p10.sum()), "CHI_2020": round(p20.sum())},
        "unassigned_2007_2026": int(un.loc[Y0:, "records_no_valid_ca"].sum()),
        "unassigned_2001_2002": {int(k): int(v) for k, v in un.loc[:2002, "records_no_valid_ca"].items()}}
print(json.dumps(summ, indent=1))

# ------------------------------------------------------------------ figures
S1, S2, S3 = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
from matplotlib import font_manager as _fm
for _f in (Path(__file__).resolve().parents[1] / "report/fonts").glob("*.ttf"):
    _fm.fontManager.addfont(str(_f))
import sys as _sys; _sys.path.insert(0, str(Path(__file__).resolve().parent)); import viz_style  # noqa: E401  (text scaling at save)
plt.rcParams.update({"font.family": "IBM Plex Sans", "font.size": 9, "axes.edgecolor": GRID,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
                     "figure.facecolor": "white", "axes.facecolor": "white", "svg.fonttype": "none"})
SRC = ("Source: City of Chicago, Crimes 2001–present (ijzp-q8t2); U.S. Census Bureau (2010 SF1, 2020 PL). "
       "Analysis: Pilsen QoL Plan update, public safety module.")
TITLES = {"violent": "Violent crime", "property": "Property crime", "quality_of_life": "Quality-of-life crime"}


def save(fig, name):
    fig.text(0.01, 0.005, SRC, fontsize=6.5, color=INK2, ha="left", va="bottom")
    for ext in ("svg", "png"):
        fig.savefig(FIG / f"{name}.{ext}", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# C1 - rates LWS vs Chicago 2007-2025, small multiples
F = T[T.year.between(Y0, Y1) & T.category.isin(CATS)]
fig, axs = plt.subplots(1, 3, figsize=(10, 3.6), sharey=False)
for ax, cat in zip(axs, CATS):
    for ca, c, name in [(LWS, S1, "Lower West Side"), (0, S2, "Chicago")]:
        s = F[(F.ca == ca) & (F.category == cat)].sort_values("year")
        ax.plot(s.year, s.rate_per_1000, color=c, lw=2, label=name)
        for i in (0, -1):
            ax.scatter(s.year.iloc[i], s.rate_per_1000.iloc[i], s=18, color=c, zorder=3, edgecolor="white", lw=1)
        ax.annotate(f"{s.rate_per_1000.iloc[0]:.0f}", (s.year.iloc[0], s.rate_per_1000.iloc[0]),
                    textcoords="offset points", xytext=(-4, 0), ha="right", va="center", fontsize=8, color=c)
        other = F[(F.ca == (0 if ca == LWS else LWS)) & (F.category == cat) & (F.year == Y1)].rate_per_1000.iloc[0]
        close = abs(other - s.rate_per_1000.iloc[-1]) < 0.08 * F[F.category == cat].query("ca in [0, 31]").rate_per_1000.max()
        dy = 0 if not close else (5 if s.rate_per_1000.iloc[-1] >= other else -5)
        ax.annotate(f"{s.rate_per_1000.iloc[-1]:.0f}", (s.year.iloc[-1], s.rate_per_1000.iloc[-1]),
                    textcoords="offset points", xytext=(4, dy), ha="left", va="center", fontsize=8, color=c)
    ymax = F[F.category == cat].query("ca in [0, 31]").rate_per_1000.max()
    ax.set_ylim(0, ymax * 1.12)
    ax.set_xlim(Y0 - 2.2, Y1 + 2.2)
    ax.set_xticks([2007, 2013, 2019, 2025])
    ax.set_title(TITLES[cat], loc="left", fontsize=10, fontweight="bold", color=INK)
axs[0].set_ylabel("Incidents per 1,000 residents")
h, l = axs[0].get_legend_handles_labels()
fig.legend(h, l, loc="upper right", ncol=2, frameon=False, bbox_to_anchor=(0.995, 0.955), fontsize=9)
fig.suptitle("Crime rates per 1,000 residents, Lower West Side (Pilsen) vs. Chicago, 2007–2025",
             x=0.01, ha="left", fontsize=12, fontweight="bold", color=INK, y=0.995)
fig.text(0.01, 0.905, "Each panel has its own scale. Categories as defined in the methods note; "
         "2026 (partial year) not shown.", fontsize=8, color=INK2, ha="left")
fig.subplots_adjust(left=0.07, right=0.97, top=0.76, bottom=0.16, wspace=0.22)
save(fig, "C1_rates_lws_vs_chicago_2007_2025")

# C2 - 2025 rates, LWS vs peers vs Chicago
order_ca = [LWS, *PEERS, 0]
F = T[(T.year == Y1) & T.ca.isin(order_ca) & T.category.isin(CATS)].copy()
SHORT = {31: "Lower West Side (Pilsen)", 30: "South Lawndale (Little Village)", 28: "Near West Side",
         60: "Bridgeport", 59: "McKinley Park", 58: "Brighton Park", 0: "Chicago"}
fig, axs = plt.subplots(1, 3, figsize=(10, 3.4), sharey=False)
for k, (ax, cat) in enumerate(zip(axs, CATS)):
    s = F[F.category == cat].sort_values("rate_per_1000")
    cols = [S1 if c == LWS else S2 if c == 0 else S3 for c in s.ca]
    ax.barh(range(len(s)), s.rate_per_1000, color=cols, height=0.65)
    for i, v in enumerate(s.rate_per_1000):
        ax.text(v + s.rate_per_1000.max() * 0.02, i, f"{v:.1f}", va="center", fontsize=8, color=INK)
    ax.set_yticks(range(len(s)))
    ax.set_yticklabels([SHORT[c] for c in s.ca], fontsize=8)
    for t, c in zip(ax.get_yticklabels(), s.ca):
        if c in (LWS, 0):
            t.set_fontweight("bold"); t.set_color(INK)
    ax.set_xlim(0, s.rate_per_1000.max() * 1.18)
    ax.grid(axis="y", visible=False)
    ax.set_title(TITLES[cat], loc="left", fontsize=10, fontweight="bold", color=INK)
    ax.set_xlabel("per 1,000 residents")
fig.suptitle("Crime rates per 1,000 residents in 2025: Lower West Side, peer community areas and Chicago",
             x=0.01, ha="left", fontsize=12, fontweight="bold", color=INK, y=0.995)
fig.tight_layout(rect=(0, 0.04, 1, 0.93))
save(fig, "C2_rates_2025_lws_peers_chicago")

# C3 - same-window YTD 2025 vs 2026 (% change), LWS / peers / Chicago
Yw = Yt[Yt.year.isin([Y1, YTD_YEAR])].pivot_table(index=["ca_num", "category"], columns="year", values="count_ytd")
Yw["chg"] = (Yw[YTD_YEAR] / Yw[Y1] - 1) * 100
Yw = Yw.reset_index()
fig, axs = plt.subplots(1, 3, figsize=(10, 3.4), gridspec_kw={"width_ratios": [1.35, 1, 1]})
for ax, cat in zip(axs, CATS):
    s = Yw[Yw.category == cat].set_index("ca_num").loc[order_ca[::-1]]
    cols = [S1 if c == LWS else S2 if c == 0 else S3 for c in s.index]
    ax.barh(range(len(s)), s.chg, color=cols, height=0.65)
    lo, hi = min(s.chg.min(), 0), max(s.chg.max(), 0)
    pad = (hi - lo) * 0.04
    for i, (v, a, b) in enumerate(zip(s.chg, s[Y1], s[YTD_YEAR])):
        ax.text(v + (pad if v >= 0 else -pad), i, f"{v:+.0f}%", va="center",
                ha="left" if v >= 0 else "right", fontsize=8, color=INK)
    ax.axvline(0, color=INK2, lw=0.8)
    ax.set_xlim(lo - (hi - lo) * 0.35 - 3, hi + (hi - lo) * 0.35 + 3)
    ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(3))
    ax.set_yticks(range(len(s)))
    if cat == CATS[0]:
        ax.set_yticklabels([SHORT[c] for c in s.index], fontsize=8)
        for t, c in zip(ax.get_yticklabels(), s.index):
            if c in (LWS, 0):
                t.set_fontweight("bold"); t.set_color(INK)
    else:
        ax.tick_params(axis="y", length=0, labelleft=False)
    ax.grid(axis="y", visible=False)
    ax.xaxis.set_major_formatter(lambda v, p: f"{v:+.0f}%")
    ax.set_title(TITLES[cat], loc="left", fontsize=10, fontweight="bold", color=INK)
fig.suptitle(f"2026 year-to-date vs. same period of 2025 (Jan 1 – {THROUGH.strftime('%b')} {THROUGH.day})",
             x=0.01, ha="left", fontsize=12, fontweight="bold", color=INK, y=0.995)
fig.text(0.01, 0.905, "Percent change in recorded incidents. 2026 is a partial year; recent weeks may still be "
         "revised upward as reports are processed.", fontsize=8, color=INK2, ha="left")
fig.subplots_adjust(left=0.2, right=0.98, top=0.76, bottom=0.16, wspace=0.08)
save(fig, "C3_ytd_2026_vs_2025")
print("done")
