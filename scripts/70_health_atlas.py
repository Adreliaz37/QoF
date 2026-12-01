"""
70_health_atlas.py -- HEALTH module of the Pilsen Quality-of-Life Plan update (2017 -> 2026).

Study area: Lower West Side / Pilsen (Chicago Community Area 31). Peers: CA 30 South Lawndale,
28 Near West Side, 60 Bridgeport, 59 McKinley Park, 58 Brighton Park; benchmark: City of Chicago.

DATA (raw API responses cached in data/raw/health/, re-used if present; delete to refresh)
  1. Chicago Health Atlas public API v1 (Metopio / CDPH), https://chicagohealthatlas.org/api/v1/
       /topics/?limit=1000                               -> topics.json  (indicator catalogue + metadata)
       /data/?layer=neighborhood&geography=1714000-NN    -> geo_NN.json  (all indicators, one CA)
       /data/?layer=place&geography=1714000              -> geo_chicago.json
     Each record: a = indicator key, p = population stratum ('' = total), d = period, v = value,
     se = standard error (when published).  Only p == '' (total population) is used.
  2. City of Chicago Data Portal (Socrata), CDPH "Public Health Statistics ... Historical" tables
     (life expectancy 1990/2000/2010 with 95% CI; selected indicators by CA; causes of death 2004-08;
     low birth weight 1999-2009; infant mortality 2004-08) -> data/raw/health/portal/cdph_<id>.json
  3. Chicago Park District park boundaries (ejsh-fztr, "as of November 4, 2016", rows last updated
     2022-05) and the deprecated park-locations table (wwy2-k7b3, pre-November 2016, with acreage).
  4. Population denominators: outputs/tables/census_indicators_ca.csv (Census 2010 SF1, 2020 DHC,
     ACS 5-year) produced by scripts/12_census_indicators.py.

METHOD
  * Periods. Baseline = the period closest to the 2017 plan's evidence base (c. 2011-2016):
    vital statistics 2012-2016 (5-yr pooled); Healthy Chicago Survey (HCS) earliest community-area
    pooled estimate (2014-2016, or 2015-2017 where 2014-2016 is not published); environment 2014-2017.
    Latest = most recent published (vital 2020-2024, HCS 2023-2024).  Vital-statistics windows
    are non-overlapping, so baseline and latest estimates are independent.  A pre-COVID window
    (2015-2019) is also reported because 2020-2024 contains the pandemic mortality shock.
  * Chicago HCS estimates are published by single year for 2014-2018; when the CA estimate is pooled
    (e.g. 2014-2016) the Chicago comparator is the mean of the single years in the window, with
    SE = sqrt(sum se_i^2)/n (independent annual samples).
  * Uncertainty. 95% CI = v +/- 1.96*SE when the Atlas publishes an SE.  For infant mortality and
    low birth weight in periods without a published SE, CIs are computed from the published counts
    (exact Poisson CI for infant deaths per 1,000 births; Wilson score interval for the LBW
    proportion).  Change over time and Pilsen-vs-Chicago gaps are tested with a two-sided z-test,
    z = (v2 - v1) / sqrt(se1^2 + se2^2); a difference is called significant only if p < 0.05.
    (Pilsen is ~1.2% of the city population, so the covariance with the city estimate is ignored.)
    Indicators published without any error estimate (life expectancy, modeled environmental
    exposures, composite indices) are reported descriptively and never labelled significant.
  * Parks. Acreage of Chicago Park District (CPD) properties is attributed to the CA containing
    the park polygon (>50% of the polygon area); listed CPD acreage is used, with the polygon area
    clipped to the CA boundary as a sensitivity check.  Acres per 1,000 residents use Census 2010 /
    2020 counts and ACS 5-year totals.
OUTPUTS  outputs/tables/health_*.csv, outputs/figures/H1-H4_*.png/.svg
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from scipy import stats
from shapely.geometry import shape, Point

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from viz_style import *  # noqa: E402,F401
import matplotlib.pyplot as plt  # noqa: E402

RAW = ROOT / "data/raw/health"; RAW.mkdir(parents=True, exist_ok=True)
PORTAL = RAW / "portal"; PORTAL.mkdir(exist_ok=True)
TAB = ROOT / "outputs/tables"
ATLAS = "https://chicagohealthatlas.org/api/v1"
SODA = "https://data.cityofchicago.org/resource"
ACCESS = "2026-12-01"

CAS = {31: "Lower West Side (Pilsen)", 30: "South Lawndale (Little Village)", 28: "Near West Side",
       60: "Bridgeport", 59: "McKinley Park", 58: "Brighton Park"}
CHI = "City of Chicago"


# --------------------------------------------------------------------------- fetch / cache
def fetch_json(url, path, params=None):
    path = Path(path)
    if path.exists() and path.stat().st_size > 100:
        return json.loads(path.read_text())
    r = requests.get(url, params=params, timeout=180)
    r.raise_for_status()
    path.write_text(r.text)
    return r.json()


topics = {t["key"]: t for t in fetch_json(f"{ATLAS}/topics/", RAW / "topics.json", {"limit": 1000})["results"]}
recs = []
for ca, name in CAS.items():
    for r in fetch_json(f"{ATLAS}/data/", RAW / f"geo_{ca}.json",
                        {"layer": "neighborhood", "geography": f"1714000-{ca}", "limit": 20000})["results"]:
        recs.append({**r, "geo": name, "ca_num": ca})
for r in fetch_json(f"{ATLAS}/data/", RAW / "geo_chicago.json",
                    {"layer": "place", "geography": "1714000", "limit": 60000})["results"]:
    recs.append({**r, "geo": CHI, "ca_num": 0})
A = pd.DataFrame(recs)
A = A[A.p == ""].rename(columns={"a": "key", "d": "period", "v": "value"})[["geo", "ca_num", "key", "period", "value", "se"]]

PORTAL_IDS = {"qjr3-bm53": "Life expectancy by CA 1990/2000/2010", "iqnk-2tcu": "Selected indicators by CA",
              "j6cj-r444": "Underlying causes of death 2004-2008 by CA", "fbxr-9u99": "Low birth weight by CA 1999-2009",
              "bfhr-4ckq": "Infant mortality by CA 2004-2008"}
P = {i: pd.DataFrame(fetch_json(f"{SODA}/{i}.json", PORTAL / f"cdph_{i}.json", {"$limit": 50000})) for i in PORTAL_IDS}
parks_poly = fetch_json(f"{SODA}/ejsh-fztr.geojson", PORTAL / "park_boundaries_ejsh-fztr.geojson", {"$limit": 50000})
parks_pts = fetch_json(f"{SODA}/wwy2-k7b3.json", PORTAL / "parks_locations_2016.json", {"$limit": 50000})

# --------------------------------------------------------------------------- indicator catalogue
# key -> (label, domain, direction: +1 higher is better / -1 higher is worse / 0 neutral)
IND = {
    "VRLE": ("Life expectancy at birth (years)", "Mortality", +1),
    "VRDTHR": ("All-cause mortality, age-adjusted (per 100k)", "Mortality", -1),
    "YPLL": ("Years of potential life lost before 75 (per 100k)", "Mortality", -1),
    "VRHDR": ("Heart disease mortality, age-adj. (per 100k)", "Mortality", -1),
    "VRCAR": ("Cancer mortality, age-adj. (per 100k)", "Mortality", -1),
    "VRSTR": ("Stroke mortality, age-adj. (per 100k)", "Mortality", -1),
    "VRDIBR": ("Diabetes-related mortality, age-adj. (per 100k)", "Mortality", -1),
    "VRINR": ("Injury mortality, age-adj. (per 100k)", "Mortality", -1),
    "VRDOR": ("Drug overdose mortality, age-adj. (per 100k)", "Mortality", -1),
    "VRHOR": ("Homicide mortality, age-adj. (per 100k)", "Mortality", -1),
    "CDCOVDR": ("COVID-19 mortality, age-adj. (per 100k)", "Mortality", -1),
    "VRIMR": ("Infant mortality (per 1,000 live births)", "Birth outcomes", -1),
    "VRBWP": ("Low birthweight (% of births)", "Birth outcomes", -1),
    "VRPTP": ("Preterm births (% of births)", "Birth outcomes", -1),
    "VRTEENR": ("Teen birth rate (per 1,000 females 15-19)", "Birth outcomes", -1),
    "HCSOBP": ("Adult obesity (%)", "Healthy Chicago Survey", -1),
    "HCSDIAP": ("Adult diabetes (%)", "Healthy Chicago Survey", -1),
    "HCSHYTP": ("Adult hypertension (%)", "Healthy Chicago Survey", -1),
    "HCSSMKP": ("Adult smoking (%)", "Healthy Chicago Survey", -1),
    "HCSFAIR": ("Fair or poor self-rated health (%)", "Healthy Chicago Survey", -1),
    "HCSPAP": ("Adult physical inactivity (%)", "Healthy Chicago Survey", -1),
    "HCSAPDP": ("Moderate or serious psychological distress (%)", "Healthy Chicago Survey", -1),
    "CHAQUJH": ("Worried about running out of food (%)", "Healthy Chicago Survey", -1),
    "CHAWKYM": ("Skipped or cut meals because of cost (%)", "Healthy Chicago Survey", -1),
    "HCSFVAP": ("Easy access to fruits and vegetables (%)", "Healthy Chicago Survey", +1),
    "HCSNCP": ("Received needed care (%)", "Healthy Chicago Survey", +1),
    "HCSPCPP": ("Has a primary care provider (%)", "Healthy Chicago Survey", +1),
    "HCSRCP": ("Routine checkup in past year (%)", "Healthy Chicago Survey", +1),
    "HCSHCP": ("Satisfied with health care (%)", "Healthy Chicago Survey", +1),
    "NHI": ("Uninsured adults 18-64, CDC PLACES model (%)", "Access", -1),
    "SRH": ("Fair/poor health, CDC PLACES model (%)", "Access", -1),
    "AST": ("Adult asthma, CDC PLACES model (%)", "Environment", -1),
    "PMC": ("PM2.5 annual mean (ug/m3)", "Environment", -1),
    "DPM": ("Diesel particulate matter (ug/m3)", "Environment", -1),
    "OOO": ("Ozone (ppb)", "Environment", -1),
    "TRF": ("Traffic proximity (distance-weighted vehicles)", "Environment", -1),
    "TSD": ("Proximity to hazardous-waste facilities", "Environment", -1),
    "CHM": ("Proximity to chemical-accident (RMP) sites", "Environment", -1),
    "LDPP": ("Children 1-5 with blood lead >=5 ug/dL (%)", "Environment", -1),
    "UTC": ("Urban tree canopy (% of land)", "Environment", +1),
    "HDX": ("Hardship Index (0-100, higher = worse)", "Social context", -1),
    "CHACFZN": ("Child Opportunity Index 3.0 (1-100)", "Social context", +1),
    "CHAPYEB": ("COVID-19 primary-series vaccination (%)", "COVID-19", +1),
}
# fair/poor health = 100 - (good/very good/excellent)
fp = A[A.key == "HCSOHSP"].copy(); fp["key"] = "HCSFAIR"; fp["value"] = 100 - fp["value"]
A = pd.concat([A, fp], ignore_index=True)


def pooled_chicago(key, period):
    """Chicago comparator for a pooled window a-b: published value if present, else mean of singles."""
    s = A[(A.geo == CHI) & (A.key == key)]
    hit = s[s.period == period]
    if len(hit):
        return hit.value.iloc[0], hit.se.iloc[0]
    if "-" not in period:
        return np.nan, np.nan
    a, b = map(int, period.split("-"))
    singles = s[s.period.isin([str(y) for y in range(a, b + 1)])]
    if len(singles) != b - a + 1:
        return np.nan, np.nan
    se = math.sqrt((singles.se.astype(float) ** 2).sum()) / len(singles) if singles.se.notna().all() else np.nan
    return singles.value.mean(), se


def counts_ci(key_n, key_d, mult, geo, period):
    """Rate and 95% CI from published counts (exact Poisson for IMR, Wilson for LBW proportion)."""
    def cnt(k):
        s = A[(A.geo == geo) & (A.key == k)]
        hit = s[s.period == period]
        if len(hit):
            return hit.value.iloc[0]
        a, b = map(int, period.split("-"))
        singles = s[s.period.isin([str(y) for y in range(a, b + 1)])]
        return singles.value.sum() if len(singles) == b - a + 1 else np.nan
    n, d = cnt(key_n), cnt(key_d)
    if not (n == n and d == d) or d == 0:
        return (np.nan,) * 5
    if mult == 1000:   # Poisson
        lo = stats.chi2.ppf(0.025, 2 * n) / 2 if n > 0 else 0.0
        hi = stats.chi2.ppf(0.975, 2 * n + 2) / 2
        v, lo, hi = n / d * mult, lo / d * mult, hi / d * mult
        se = math.sqrt(max(n, 1)) / d * mult
    else:              # Wilson score, percent
        p = n / d; z = 1.96
        c = (p + z * z / (2 * d)) / (1 + z * z / d)
        h = z * math.sqrt(p * (1 - p) / d + z * z / (4 * d * d)) / (1 + z * z / d)
        v, lo, hi, se = p * 100, (c - h) * 100, (c + h) * 100, math.sqrt(p * (1 - p) / d) * 100
    return v, se, lo, hi, n


def get(key, geo, period):
    """Return value, se, lci, uci, note for one indicator/geo/period."""
    if key in ("VRIMR", "VRBWP"):
        num = "VRIM" if key == "VRIMR" else "VRBW"
        v, se, lo, hi, n = counts_ci(num, "VRBI", 1000 if key == "VRIMR" else 100, geo, period)
        if v == v:
            return v, se, lo, hi, f"CI from counts (n={int(n)})"
    if geo == CHI:
        v, se = pooled_chicago(key, period)
    else:
        s = A[(A.geo == geo) & (A.key == key) & (A.period == period)]
        v, se = (s.value.iloc[0], s.se.iloc[0]) if len(s) else (np.nan, np.nan)
    se = float(se) if se is not None and se == se else np.nan
    lo, hi = (v - 1.96 * se, v + 1.96 * se) if se == se else (np.nan, np.nan)
    return v, se, lo, hi, ""


def ztest(v1, s1, v2, s2):
    if any(x != x for x in (v1, s1, v2, s2)) or (s1 == 0 and s2 == 0):
        return np.nan, np.nan
    z = (v2 - v1) / math.sqrt(s1 ** 2 + s2 ** 2)
    return z, 2 * (1 - stats.norm.cdf(abs(z)))


# --------------------------------------------------------------------------- 1. long table
keep = A[A.key.isin(IND)].copy()
keep["indicator"] = keep.key.map(lambda k: IND[k][0])
keep["domain"] = keep.key.map(lambda k: IND[k][1])
keep["units"] = keep.key.map(lambda k: topics.get(k, topics.get("HCSOHSP"))["units"])
keep["dataset"] = keep.key.map(lambda k: "; ".join(d["dataset"]["name"] for d in topics.get(k, topics["HCSOHSP"])["datasets"]))
keep["lci"] = keep.value - 1.96 * keep.se.astype(float)
keep["uci"] = keep.value + 1.96 * keep.se.astype(float)
keep.sort_values(["domain", "key", "geo", "period"]).to_csv(TAB / "health_atlas_long.csv", index=False)

# --------------------------------------------------------------------------- 2. baseline vs latest
PERIODS = {  # key -> (baseline, pre-COVID / alt, latest)
    **{k: ("2012-2016", "2015-2019", "2020-2024") for k in
       ["VRDTHR", "YPLL", "VRHDR", "VRCAR", "VRSTR", "VRDIBR", "VRINR", "VRDOR", "VRHOR", "VRIMR", "VRBWP", "VRPTP", "VRTEENR"]},
    "CDCOVDR": (None, None, "2020-2024"),
    **{k: ("2014-2016", None, "2023-2024") for k in ["HCSOBP", "HCSDIAP", "HCSHYTP", "HCSFAIR", "HCSPAP", "HCSFVAP", "HCSPCPP", "HCSRCP"]},
    **{k: ("2015-2017", None, "2023-2024") for k in ["HCSSMKP", "HCSNCP", "HCSHCP"]},
    "HCSAPDP": ("2021-2022", None, "2023-2024"), "CHAQUJH": (None, None, "2023-2024"), "CHAWKYM": (None, None, "2023-2024"),
    "NHI": ("2015", None, "2023"), "SRH": ("2019", None, "2023"), "AST": ("2015", None, "2023"),
    "PMC": ("2015", None, "2022"), "DPM": ("2014", None, "2021"), "OOO": ("2015", None, "2022"),
    "TRF": ("2016", "2019", "2020"), "TSD": ("2016", None, "2024"), "CHM": ("2016", None, "2024"),
    "LDPP": ("2017", None, "2025"), "UTC": ("2017", None, "2023"),
    "HDX": ("2011-2015", None, "2020-2024"), "CHACFZN": ("2015", None, "2023"), "CHAPYEB": (None, None, "2022"),
}
rows = []
for key, (pb, pm, pl) in PERIODS.items():
    for geo in list(CAS.values()) + [CHI]:
        r = {"key": key, "indicator": IND[key][0], "domain": IND[key][1], "direction": IND[key][2], "geo": geo}
        for tag, per in (("base", pb), ("mid", pm), ("latest", pl)):
            if per is None:
                continue
            v, se, lo, hi, note = get(key, geo, per)
            r.update({f"{tag}_period": per, f"{tag}_value": v, f"{tag}_se": se, f"{tag}_lci": lo, f"{tag}_uci": hi})
            if note:
                r[f"{tag}_note"] = note
        if pb:
            r["change"] = r["latest_value"] - r["base_value"]
            r["change_z"], r["change_p"] = ztest(r["base_value"], r["base_se"], r["latest_value"], r["latest_se"])
        rows.append(r)
C = pd.DataFrame(rows)
# Pilsen vs Chicago gap at latest and baseline
for tag in ("base", "latest"):
    chi = C[C.geo == CHI].set_index("key")
    C[f"gap_vs_chicago_{tag}"] = C.apply(lambda r: r.get(f"{tag}_value") - chi.loc[r.key, f"{tag}_value"], axis=1)
    zp = C.apply(lambda r: ztest(chi.loc[r.key, f"{tag}_value"], chi.loc[r.key, f"{tag}_se"],
                                 r.get(f"{tag}_value"), r.get(f"{tag}_se")), axis=1)
    C[f"gap_{tag}_p"] = [x[1] for x in zp]


def sig_label(p, se_available=True):
    if p != p:
        return "not testable (no SE)"
    return "significant (p<0.05)" if p < 0.05 else "not significant"




# Infant mortality: counts are tiny (Pilsen 4-9 deaths per 5 years), so the normal approximation is
# replaced by exact tests: conditional binomial test for change over time (deaths split by births)
# and an exact Poisson test of the Pilsen count against the Chicago rate for the gap.
def births(geo, per):
    s = A[(A.geo == geo) & (A.key == "VRBI")]
    hit = s[s.period == per]
    if len(hit):
        return hit.value.iloc[0]
    a, b = map(int, per.split("-"))
    return s[s.period.isin([str(y) for y in range(a, b + 1)])].value.sum()


for i, r in C[C.key == "VRIMR"].iterrows():
    d1, d2 = counts_ci("VRIM", "VRBI", 1000, r.geo, r.base_period)[4], counts_ci("VRIM", "VRBI", 1000, r.geo, r.latest_period)[4]
    b1, b2 = births(r.geo, r.base_period), births(r.geo, r.latest_period)
    if d1 + d2 > 0:
        C.loc[i, "change_p"] = stats.binomtest(int(d2), int(d1 + d2), b2 / (b1 + b2)).pvalue
    if r.geo != CHI:
        mu = b2 * C.loc[(C.key == "VRIMR") & (C.geo == CHI), "latest_value"].iloc[0] / 1000
        C.loc[i, "gap_latest_p"] = min(1.0, 2 * min(stats.poisson.cdf(d2, mu), stats.poisson.sf(d2 - 1, mu)))
C["change_sig"] = C.change_p.map(sig_label)
C["gap_latest_sig"] = C.gap_latest_p.map(sig_label)
C.loc[C.geo == CHI, ["gap_vs_chicago_base", "gap_vs_chicago_latest", "gap_base_p", "gap_latest_p", "gap_latest_sig"]] = np.nan
C.to_csv(TAB / "health_change_baseline_latest.csv", index=False)

# environmental exposures: full annual series and Pilsen-to-Chicago ratio (robust to the
# methodological breaks in EPA's modeled series, which shift all areas at once)
ENVK = ["PMC", "DPM", "OOO", "TRF", "TSD", "CHM", "ICR", "UTC", "LDPP", "AST"]
E = A[A.key.isin(ENVK)].pivot_table(index=["key", "period"], columns="geo", values="value").reset_index()
E = E[["key", "period"] + [g for g in GEO_ORDER if g in E.columns]]
E["pilsen_to_chicago_ratio"] = E[CAS[31]] / E[CHI]
E["peer_rank_pilsen_of_6_high_is_1"] = E[list(CAS.values())].rank(axis=1, ascending=False)[CAS[31]]
E.to_csv(TAB / "health_environment.csv", index=False)

# --------------------------------------------------------------------------- 3. life expectancy
le = A[(A.key == "VRLE")].pivot_table(index="period", columns="geo", values="value")
le.index = le.index.astype(int)
le = le.reindex(columns=[g for g in GEO_ORDER if g in le.columns])
hist = P["qjr3-bm53"].copy()
hist["geo"] = hist.community_area.str.strip().map(lambda s: CHI if s.upper() == "CHICAGO" else s)
hrows = []
for _, h in hist.iterrows():
    ca = h.get("ca")
    geo = CHI if h.geo == CHI else CAS.get(int(ca)) if isinstance(ca, str) and ca.isdigit() else None
    if geo is None:
        continue
    for y in (1990, 2000, 2010):
        hrows.append({"geo": geo, "year": y, "value": float(h[f"_{y}_life_expectancy"]),
                      "lci": float(h[f"_{y}_lower_95_ci"]), "uci": float(h[f"_{y}_upper_95_ci"]),
                      "source": "CDPH, Life Expectancy by CA - Historical (qjr3-bm53)"})
LEH = pd.DataFrame(hrows)
lel = le.reset_index().melt(id_vars="period", var_name="geo", value_name="value").rename(columns={"period": "year"})
lel["lci"] = np.nan; lel["uci"] = np.nan; lel["source"] = "Chicago Health Atlas VRLE (IDPH death certificates)"
LE = pd.concat([LEH, lel], ignore_index=True).sort_values(["geo", "year", "source"])
LE.to_csv(TAB / "health_life_expectancy.csv", index=False)
le3 = pd.DataFrame({"2014-2016 mean": le.loc[2014:2016].mean(), "2017-2019 mean": le.loc[2017:2019].mean(),
                    "2020-2021 mean": le.loc[2020:2021].mean(), "2022-2024 mean": le.loc[2022:2024].mean()})
le3["change 2014-16 to 2022-24"] = le3["2022-2024 mean"] - le3["2014-2016 mean"]
le3.round(2).to_csv(TAB / "health_life_expectancy_3yr.csv")

# --------------------------------------------------------------------------- 4. causes of death (Pilsen)
cod = P["j6cj-r444"]
cod31 = cod[cod.community_area == "31"].copy()
cod31 = cod31[~cod31.cause_of_death.str.contains("All causes", case=False)]
cod31["deaths_2004_2008"] = cod31.cumulative_deaths_2004_2008.astype(float)
cod31 = cod31.sort_values("deaths_2004_2008", ascending=False)
CAUSES = {"VRHD": "Heart disease (all)", "VRCHD": "  of which coronary heart disease", "VRCA": "Cancer (all sites)",
          "VRLB": "  of which lung cancer", "VRIN": "Injury (all intents)", "VRAC": "  of which unintentional (accidents)",
          "VRST": "Stroke", "VRDIA": "Diabetes (underlying)", "VRDIB": "Diabetes-related (any mention)",
          "CDCOVD": "COVID-19", "VFHO": "Homicide", "VRDO": "Drug overdose", "VRNE": "Kidney disease",
          "VRLV": "Chronic liver disease", "VRFLU": "Influenza & pneumonia", "VRLR": "Chronic lower respiratory",
          "VRAD": "Alzheimer's disease", "VRSU": "Suicide", "VRDTH": "All causes"}
crow = []
for k, lab in CAUSES.items():
    r = {"key": k, "cause": lab}
    for per in ("2012-2016", "2015-2019", "2020-2024"):
        s = A[(A.geo == CAS[31]) & (A.key == k) & (A.period == per)]
        r[f"deaths_{per}"] = s.value.iloc[0] if len(s) else np.nan
    crow.append(r)
COD = pd.DataFrame(crow)
COD.to_csv(TAB / "health_causes_of_death_pilsen.csv", index=False)
cod31[["cause_of_death", "deaths_2004_2008", "average_adjusted_rate_2004_2008", "adjusted_rate_lower_ci",
       "adjusted_rate_upper_ci", "adjusted_rate_rank", "warning"]].to_csv(TAB / "health_causes_of_death_pilsen_2004_2008.csv", index=False)

# --------------------------------------------------------------------------- 5. CDPH historical indicators (peers)
hi = P["iqnk-2tcu"].copy()
hi = hi[hi.community_area.astype(int).isin(CAS)]
hi.insert(0, "geo", hi.community_area.astype(int).map(CAS))
hi.to_csv(TAB / "health_cdph_historical_ca.csv", index=False)

# --------------------------------------------------------------------------- 6. parks
CAG = {int(f["properties"]["area_numbe"]): shape(f["geometry"]) for f in
       json.load(open(ROOT / "data/raw/geo/ca_all.geojson"))["features"]}
prow = []
for f in parks_poly["features"]:
    g = shape(f["geometry"]).buffer(0)
    p = f["properties"]
    best = max(CAG, key=lambda n: g.intersection(CAG[n]).area if g.intersects(CAG[n]) else 0)
    frac = {n: g.intersection(CAG[n]).area / g.area for n in CAG if g.intersects(CAG[n])}
    prow.append({"park_no": p.get("park_no"), "park": p.get("park"), "park_class": p.get("park_class"),
                 "acres_listed": float(p.get("acres") or 0), "acres_polygon": float(p.get("shape_area") or 0) / 43560,
                 "ca_num": best, "share_in_ca": frac.get(best, 0),
                 **{f"acres_clip_ca{n}": float(p.get("shape_area") or 0) / 43560 * frac.get(n, 0) for n in CAS}})
PK = pd.DataFrame(prow)
PK[PK.ca_num.isin(CAS)].sort_values(["ca_num", "acres_listed"], ascending=[True, False]).to_csv(
    TAB / "health_parks_inventory_ca.csv", index=False)
# deprecated (pre-Nov 2016) location table: point-in-CA and listed acres
lrow = []
for r in parks_pts:
    loc = r.get("location") or {}
    if "longitude" not in loc:
        continue
    pt = Point(float(loc["longitude"]), float(loc["latitude"]))
    ca = next((n for n, g in CAG.items() if g.contains(pt)), None)
    lrow.append({"park": r["park_name"], "acres": float(r.get("acres") or 0), "ca_num": ca})
PL = pd.DataFrame(lrow)

pop = pd.read_csv(TAB / "census_indicators_ca.csv")
pop = pop[pop.indicator == "Total population"].drop_duplicates(["ca_num", "source"])
POPSRC = {"Census 2010": "Census 2010 SF1", "ACS 2011-15": "ACS 5-yr 2011–15", "Census 2020": "Census 2020 DHC",
          "ACS 2020-24": "ACS 5-yr 2020–24"}
park_rows = []
for n, geo in list(CAS.items()) + [(0, CHI)]:
    if n:
        a_list = PK.loc[PK.ca_num == n, "acres_listed"].sum()
        a_clip = PK[f"acres_clip_ca{n}"].sum()
        a_2016 = PL.loc[PL.ca_num == n, "acres"].sum()
        n_parks = int((PK.ca_num == n).sum())
    else:
        a_list, a_clip, a_2016, n_parks = PK.acres_listed.sum(), PK.acres_polygon.sum(), PL.acres.sum(), len(PK)
    r = {"geo": geo, "ca_num": n, "n_parks": n_parks, "acres_2016_locations_table": round(a_2016, 2),
         "acres_boundaries_listed": round(a_list, 2), "acres_boundaries_clipped": round(a_clip, 2)}
    for lab, src in POPSRC.items():
        pv = pop[(pop.ca_num == n) & (pop.source == src)].value
        if len(pv):
            r[f"pop_{lab}"] = round(pv.iloc[0])
            r[f"acres_per_1000_{lab}"] = round(a_list / pv.iloc[0] * 1000, 3)
    park_rows.append(r)
PARK = pd.DataFrame(park_rows)
p31 = PARK[PARK.ca_num == 31].iloc[0]
PARK["ratio_change_2010_to_2020_pct"] = (PARK["acres_per_1000_Census 2020"] / PARK["acres_per_1000_Census 2010"] - 1) * 100
PARK.to_csv(TAB / "health_parks_acreage_ca.csv", index=False)

# --------------------------------------------------------------------------- 7. verification vs 2017 plan
def cval(key, geo, tag):
    r = C[(C.key == key) & (C.geo == geo)].iloc[0]
    return r


pils_list = PL[PL.ca_num == 31].set_index("park").acres
harr, dvo = pils_list.get("HARRISON (CARTER)"), pils_list.get("DVORAK (ANTON)")
harr_b = PK[(PK.park == "HARRISON (CARTER)")].acres_listed.iloc[0]
dvo_b = PK[(PK.park == "DVORAK (ANTON)")].acres_listed.iloc[0]
top3_0408 = ", ".join(cod31.cause_of_death.head(4).tolist())
c1216 = COD.set_index("key")["deaths_2012-2016"]
V = [
    {"indicator": "Open space per 1,000 residents (Pilsen)", "plan_value": "roughly 1 acre per 1,000 (vs 2-acre guideline)",
     "plan_page": "p.41",
     "recomputed": f"{p31['acres_per_1000_Census 2010']:.2f} acres/1,000 (2010 pop {int(p31['pop_Census 2010']):,}); "
                   f"{p31['acres_per_1000_Census 2020']:.2f} (2020 pop {int(p31['pop_Census 2020']):,}); "
                   f"{int(p31.n_parks)} CPD parks, {p31.acres_boundaries_listed:.1f} listed acres",
     "status": "Confirmed",
     "note": "CPD properties only (excludes school campus parks, community gardens, river edge). Using the pre-2016 "
             f"locations table acreage ({p31.acres_2016_locations_table:.1f} ac) gives "
             f"{p31.acres_2016_locations_table / p31['pop_Census 2010'] * 1000:.2f}. Pilsen remains about half of the 2-acre guideline.",
     "primary_source": "Chicago Park District park boundaries (data portal ejsh-fztr) + Census 2010 SF1 / 2020 DHC"},
    {"indicator": "Harrison Park acreage", "plan_value": "17.4 acres", "plan_page": "p.41",
     "recomputed": f"{harr} acres (CPD locations table); {harr_b} acres (CPD boundary file)", "status": "Confirmed",
     "note": "Plan matches the CPD listed acreage; the 2016 boundary polygon file lists a larger figure.",
     "primary_source": "Chicago Park District, Parks - Locations (wwy2-k7b3) and Park Boundaries (ejsh-fztr)"},
    {"indicator": "Dvorak Park acreage", "plan_value": "5.6 acres", "plan_page": "p.41",
     "recomputed": f"{dvo} acres (CPD locations table); {dvo_b} acres (CPD boundary file)", "status": "Confirmed",
     "note": "As above.", "primary_source": "Chicago Park District, Parks - Locations (wwy2-k7b3) and Park Boundaries (ejsh-fztr)"},
    {"indicator": "Obesity among Pilsen kindergarteners, 6th and 9th graders, 2010-2011", "plan_value": "47%-53%",
     "plan_page": "p.42", "recomputed": "n/a", "status": "Not verifiable",
     "note": "Source (CDPH/CPS, 'Overweight and Obesity among CPS Students 2010-2011', Feb 2013) is a PDF report; no "
             "CA-level student BMI data are published on the data portal or Health Atlas, and cityofchicago.org was not reachable. "
             "Values near 50% are more typical of combined overweight-plus-obesity than of obesity alone; the label should be "
             "checked against the original report before re-use.",
     "primary_source": "CDPH & CPS (2013) report; not in open data"},
    {"indicator": "Top three causes of death in Pilsen", "plan_value": "coronary heart disease, stroke, diabetes",
     "plan_page": "p.40",
     "recomputed": f"CDPH 2004-08 (deaths): {top3_0408}. Health Atlas 2012-16 deaths: heart disease {c1216['VRHD']:.0f} "
                   f"(CHD {c1216['VRCHD']:.0f}), cancer {c1216['VRCA']:.0f}, injury {c1216['VRIN']:.0f} "
                   f"(accidents {c1216['VRAC']:.0f}), stroke {c1216['VRST']:.0f}, diabetes {c1216['VRDIA']:.0f}",
     "status": "Not reproduced",
     "note": "Coronary heart disease is the leading specific cause, but cancer (all sites) and injuries outrank stroke and "
             "diabetes in both CDPH 2004-08 and IDPH 2012-16 counts. Diabetes ranks third only as a 'diabetes-related' "
             "(any mention) cause, which is not comparable with underlying-cause rankings.",
     "primary_source": "CDPH Selected underlying causes of death 2006-2010 release (j6cj-r444); Chicago Health Atlas (IDPH death files)"},
    {"indicator": "Survey: health care rated available/very available", "plan_value": "34%", "plan_page": "p.40, p.42 (table p.104)",
     "recomputed": "6.0% + 28.4% = 34.4% (n=116)", "status": "Not verifiable",
     "note": "Internally consistent with Appendix C, but the GCI convenience survey microdata are not public and no "
             "external survey asks the same question. Nearest public analogue: HCS 'received needed care' (see results).",
     "primary_source": "GCI Quality-of-Life Survey (2016), Appendix C"},
    {"indicator": "Survey: health-care quality good/very good; poor/very poor", "plan_value": "25%; 32%", "plan_page": "p.42 (table p.104)",
     "recomputed": "4.5% + 20.5% = 25.0%; 25.0% + 7.1% = 32.1% (n=112)", "status": "Not verifiable",
     "note": "Arithmetic consistent with the appendix table; not externally verifiable.", "primary_source": "GCI survey, Appendix C"},
    {"indicator": "Survey: mental-health services little/no availability", "plan_value": "50%", "plan_page": "p.40, p.42 (table p.104)",
     "recomputed": "30.8% + 19.6% = 50.4% (n=107)", "status": "Not verifiable",
     "note": "Arithmetic consistent; not externally verifiable.", "primary_source": "GCI survey, Appendix C"},
    {"indicator": "Survey: healthy food available/very available", "plan_value": "36%", "plan_page": "p.42 (table p.104)",
     "recomputed": "5.1% + 31.4% = 36.4% (n=118)", "status": "Not verifiable",
     "note": "Arithmetic consistent; nearest public analogue is HCS 'easy access to fruits and vegetables'.",
     "primary_source": "GCI survey, Appendix C"},
    {"indicator": "Health insurance coverage by age, Pilsen vs Chicago (ACS 2011-15)", "plan_value": "57%-78% coverage ages 18-64 vs 73%-96% Chicago",
     "plan_page": "p.41", "recomputed": "see verification_2017_plan_census.csv / census_indicators_ca.csv",
     "status": "See census module", "note": "Computed in scripts/12-13 from ACS B27001; not duplicated here.",
     "primary_source": "ACS 5-year 2011-2015, table B27001"},
]
# plan targets
r20 = p31["acres_per_1000_Census 2020"] / p31["acres_per_1000_Census 2010"] - 1
V.append({"indicator": "TARGET: +10% green-space ratio (acres per 1,000)", "plan_value": "+10%", "plan_page": "p.48 (Health Action 4.3, Year 5)",
          "recomputed": f"{r20 * 100:+.1f}% (2010->2020 census population, constant CPD acreage); no new CPD parkland in "
                        "the public boundary file since 2016",
          "status": "Not met",
          "note": "The ratio rose only because population fell; CPD acreage in CA 31 is unchanged in the open data "
                  "(boundary file last refreshed 2022). Urban tree canopy rose from 5.8% (2017) to 8.4% (2023), but the two "
                  "canopy vintages use different imagery and are not strictly comparable.",
          "primary_source": "CPD park boundaries (ejsh-fztr); Census 2010/2020; Health Atlas UTC (Trees at Work)"})
V.append({"indicator": "TARGET: +10% insurance enrollment ages 18-64", "plan_value": "+10%", "plan_page": "p.45 (Health Action 2.4, Year 5)",
          "recomputed": "scored in census module (ACS B27001)", "status": "See census module",
          "note": "CDC PLACES modeled uninsured 18-64 fell from %.1f%% (2015) to %.1f%% (2023) - corroborating direction only."
                  % (cval("NHI", CAS[31], "").base_value, cval("NHI", CAS[31], "").latest_value),
          "primary_source": "ACS; CDC PLACES via Chicago Health Atlas"})
VER = pd.DataFrame(V)[["indicator", "plan_value", "plan_page", "recomputed", "status", "note", "primary_source"]]
VER.to_csv(TAB / "health_verification_2017.csv", index=False)

# --------------------------------------------------------------------------- 8. provenance
prov = []
for k in list(IND) + ["VRIM", "VRBI", "VRBW", "HCSOHSP"]:
    t = topics.get(k)
    if not t:
        continue
    per = sorted(A[(A.key == k) & (A.geo == CAS[31])].period.unique())
    prov.append({"publisher": "; ".join(str(d["dataset"].get("source") or d.get("source") or "") for d in t["datasets"]),
                 "dataset": "; ".join(d["dataset"]["name"] for d in t["datasets"]),
                 "indicator": t["name"], "code": k, "units": t["units"],
                 "periods_ca31": f"{per[0]} .. {per[-1]} ({len(per)})" if per else "",
                 "geography": "Chicago community area; City of Chicago", "access_date": ACCESS,
                 "url": f"{ATLAS}/data/?layer=neighborhood&geography=1714000-31 (key {k})"})
for i, lab in PORTAL_IDS.items():
    prov.append({"publisher": "Chicago Department of Public Health", "dataset": f"Public Health Statistics - {lab} (Historical)",
                 "indicator": lab, "code": i, "geography": "Chicago community area", "access_date": ACCESS,
                 "url": f"https://data.cityofchicago.org/d/{i}"})
for i, lab in {"ejsh-fztr": "Parks - Park Boundaries (as of Nov 4, 2016)", "wwy2-k7b3": "Parks - Locations (deprecated Nov 2016)"}.items():
    prov.append({"publisher": "Chicago Park District", "dataset": lab, "indicator": "Park acreage", "code": i,
                 "geography": "Park polygon / point", "access_date": ACCESS, "url": f"https://data.cityofchicago.org/d/{i}"})
pd.DataFrame(prov).to_csv(TAB / "health_provenance.csv", index=False)

# =========================================================================== FIGURES
SRC_ATLAS = "Source: Chicago Health Atlas API (CDPH/IDPH/Healthy Chicago Survey), accessed 2026-12-01; analysis: scripts/70_health_atlas.py."
LBL = {g: short(g) for g in GEO_ORDER}

# ---- H1 life expectancy
fig, ax = plt.subplots(figsize=(7, 3.9))
for g in GEO_ORDER:
    if g not in le.columns:
        continue
    pil, chi = "Pilsen" in g, g == CHI
    ax.plot(le.index, le[g], color=color_for(g), lw=2.2 if (pil or chi) else 0.9,
            alpha=1 if (pil or chi) else 0.45, zorder=3 if pil else 2)
    if pil or chi:
        ax.text(2024.3, le[g].iloc[-1], f"{LBL[g]} {le[g].iloc[-1]:.1f}", color=color_for(g), va="center",
                fontsize=8, fontweight="semibold")
for g in (CAS[31], CHI):
    h = LEH[LEH.geo == g]
    ax.errorbar(h.year, h.value, yerr=[h.value - h.lci, h.uci - h.value], fmt="o", ms=4, color=color_for(g),
                elinewidth=0.8, capsize=2, zorder=4)
ax.text(1990, 85.2, "1990-2010: CDPH estimates with 95% CI", fontsize=7, color=INK2)
ax.text(2010.2, 70.6, "Thin green lines: five peer community areas", fontsize=7, color=PEER)
ax.axvspan(2019.5, 2021.5, color=GRID, alpha=0.6, lw=0)
ax.text(2020.5, 86.2, "COVID-19", ha="center", fontsize=7, color=INK2)
ax.set_xlim(1988, 2029); ax.set_ylim(69, 87)
ax.set_ylabel("Years at birth")
title(ax, "Life expectancy: Pilsen has outlived the city average since at least 1990",
      "Life expectancy at birth, 1990-2024. Annual Atlas estimates (2010-24) are published without CIs; CDPH 2010 CI is about ±1.5 years")
save(fig, "H1_life_expectancy", SRC_ATLAS + " CDPH data portal qjr3-bm53.")

# ---- H2 Healthy Chicago Survey small multiples
H2K = ["HCSOBP", "HCSDIAP", "HCSHYTP", "HCSSMKP", "HCSFAIR", "HCSNCP"]
fig, axes = plt.subplots(2, 3, figsize=(7, 5.6), sharey=True)
order = list(reversed(GEO_ORDER))
for ax, k in zip(axes.flat, H2K):
    sub = C[C.key == k].set_index("geo")
    for i, g in enumerate(order):
        r = sub.loc[g]
        c = color_for(g)
        if r.base_value == r.base_value:
            ax.plot([r.base_lci, r.base_uci], [i + 0.18] * 2, color=BASE, lw=0.8)
            ax.plot(r.base_value, i + 0.18, "o", mfc="white", mec=BASE, ms=4.2)
        ax.plot([r.latest_lci, r.latest_uci], [i - 0.12] * 2, color=c, lw=0.9)
        ax.plot(r.latest_value, i - 0.12, "o", color=c, ms=5)
    ax.set_title(IND[k][0].replace(" (%)", ""), loc="left", fontsize=8.5, color=INK, fontweight="semibold")
    ax.set_yticks(range(len(order))); ax.set_yticklabels([LBL[g] for g in order])
    for t in ax.get_yticklabels():
        if "Pilsen" in t.get_text():
            t.set_color(PILSEN); t.set_fontweight("bold")
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:.0f}%"))
    ax.grid(axis="y", visible=False)
    bp, lp = sub.loc[CAS[31], "base_period"], sub.loc[CAS[31], "latest_period"]
    ax.text(0, -0.17, f"hollow = {bp}, solid = {lp}", transform=ax.transAxes, fontsize=6.5, color=INK2)
fig.subplots_adjust(hspace=0.55, wspace=0.12, top=0.86)
fig.suptitle("Healthy Chicago Survey: few Pilsen changes are distinguishable from noise", x=0.01, ha="left",
             fontsize=10, fontweight="semibold", color=INK, y=0.985)
fig.text(0.01, 0.935, "Adult prevalence, % with 95% CI. Hollow grey = baseline (2014-16 or 2015-17), solid = 2023-24. "
         "Chicago baseline = mean of annual estimates.", fontsize=7.2, color=INK2)
save(fig, "H2_healthy_chicago_survey", SRC_ATLAS + " HCS changed mode in 2020; compare levels with care.")

# ---- H3 mortality and birth outcomes
fig, axes = plt.subplots(1, 2, figsize=(7, 3.4), gridspec_kw={"width_ratios": [1.3, 1]})
per5 = ["2010-2014", "2011-2015", "2012-2016", "2013-2017", "2014-2018", "2015-2019", "2016-2020",
        "2017-2021", "2018-2022", "2019-2023", "2020-2024"]
xs = np.arange(len(per5))
ax = axes[0]
for g in GEO_ORDER:
    s = A[(A.geo == g) & (A.key == "VRDTHR")].set_index("period").reindex(per5)
    pil, chi = "Pilsen" in g, g == CHI
    ax.plot(xs, s.value, color=color_for(g), lw=2 if (pil or chi) else 0.8, alpha=1 if (pil or chi) else 0.45)
    if pil:
        ax.errorbar(xs, s.value, yerr=1.96 * s.se.astype(float), fmt="none", ecolor=PILSEN, elinewidth=0.6, capsize=0, alpha=0.6)
    if pil or chi:
        ax.text(xs[-1] + 0.25, s.value.iloc[-1], LBL[g], color=color_for(g), va="center", fontsize=7.5, fontweight="semibold")
ax.set_xticks(xs[::2]); ax.set_xticklabels([p.replace("20", "", 1).replace("-20", "–") for p in per5[::2]], fontsize=7)
ax.set_xlim(-0.4, len(per5) + 1.4)
ax.set_ylabel("Deaths per 100,000 (age-adjusted)")
title(ax, "All-cause mortality", "5-year pooled windows; Pilsen with 95% CI")
ax = axes[1]
labs = ["2012-2016", "2020-2024"]
for j, g in enumerate(GEO_ORDER):
    for t, per in enumerate(labs):
        v, se, lo, hi, _ = get("VRBWP", g, per)
        y = j + (0.18 if t == 0 else -0.18)
        c = color_for(g) if t == 1 else BASE
        ax.plot([lo, hi], [y, y], color=c, lw=0.9)
        ax.plot(v, y, "o", ms=4.5 if t else 4, color=c, mfc=c if t else "white", mec=c)
ax.set_yticks(range(len(GEO_ORDER))); ax.set_yticklabels([LBL[g] for g in GEO_ORDER], fontsize=7.5)
ax.set_ylim(len(GEO_ORDER) - 0.5, -0.6); ax.grid(axis="y", visible=False)
ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:.0f}%"))
ax.set_xlabel("% of live births < 2,500 g")
title(ax, "Low birthweight", "Hollow grey = 2012-16, solid = 2020-24, 95% CI")
fig.subplots_adjust(wspace=0.45)
save(fig, "H3_mortality_birth_outcomes", SRC_ATLAS + " IDPH death and birth certificate files.")

# ---- H4 environment and green space
fig, axes = plt.subplots(1, 3, figsize=(7, 3.3), gridspec_kw={"width_ratios": [1.25, 1, 1]})
ax = axes[0]
for g in GEO_ORDER:
    s = A[(A.geo == g) & (A.key == "DPM")].copy(); s["y"] = s.period.astype(int); s = s[s.y >= 2011].sort_values("y")
    pil, chi = "Pilsen" in g, g == CHI
    ax.plot(s.y, s.value, "-o", ms=2.5 if (pil or chi) else 0, color=color_for(g), lw=2 if (pil or chi) else 0.8,
            alpha=1 if (pil or chi) else 0.45)
    if pil or chi:
        ax.text(2021.4, s.value.iloc[-1], LBL[g], color=color_for(g), va="center", fontsize=7.5, fontweight="semibold")
ax.set_xlim(2010.5, 2024.6); ax.set_ylabel("µg/m³")
title(ax, "Diesel particulate matter", "EPA NATA/AirToxScreen, modeled")
ax = axes[1]
u = A[A.key == "UTC"].pivot_table(index="geo", columns="period", values="value").reindex(GEO_ORDER)
for j, g in enumerate(GEO_ORDER):
    ax.barh(j + 0.2, u.loc[g, "2017"], 0.38, color=BASE)
    ax.barh(j - 0.2, u.loc[g, "2023"], 0.38, color=color_for(g))
ax.set_yticks(range(len(GEO_ORDER))); ax.set_yticklabels([LBL[g] for g in GEO_ORDER], fontsize=7)
ax.set_ylim(len(GEO_ORDER) - 0.4, -0.9); ax.grid(axis="y", visible=False)
ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:.0f}%"))
title(ax, "Tree canopy", "Grey 2017, colour 2023")
ax = axes[2]
pk = PARK.set_index("geo").reindex(GEO_ORDER)
col = "acres_per_1000_Census 2020"
ax.barh(range(len(GEO_ORDER)), pk[col], color=[color_for(g) for g in GEO_ORDER])
for j, g in enumerate(GEO_ORDER):
    ax.text(pk.loc[g, col] + 0.08, j, f"{pk.loc[g, col]:.1f}", va="center", fontsize=7, color=INK2,
            bbox=dict(fc="white", ec="none", pad=0.6))
ax.axvline(2, color=INK, lw=0.8, ls="--", zorder=0)
ax.text(2.06, -0.5, "2-acre guideline", fontsize=6.5, color=INK, va="bottom")
ax.set_yticks(range(len(GEO_ORDER))); ax.set_yticklabels([])
ax.set_ylim(len(GEO_ORDER) - 0.4, -0.9); ax.grid(axis="y", visible=False)
ax.set_xlim(0, max(pk[col].max(), 2) * 1.25)
title(ax, "Park acres per 1,000", "CPD parks, 2020 population")
fig.subplots_adjust(wspace=0.38)
save(fig, "H4_environment_green_space", SRC_ATLAS + " Chicago Park District boundaries (ejsh-fztr); Census 2020 DHC.")

print(VER[["indicator", "status", "recomputed"]].to_string())
print(PARK[["geo", "n_parks", "acres_boundaries_listed", "acres_per_1000_Census 2010", "acres_per_1000_Census 2020"]])
