"""
Tract-level segmentation for Chicago (2020 tract geography).

1) Harmonize ACS 2011-15 (2010 tracts) onto 2020 tracts with the Census 2010->2020 tract
   relationship file, allocating counts by share of the 2010 tract's land area.
2) Neighborhood-change typology, 2011-15 -> 2020-24 (adapted from Freeman 2005 and the
   Urban Displacement Project), for every Chicago tract with >= 500 residents:
     Eligible (vulnerable) in 2011-15: tract median household income below the 40th
       percentile of Chicago tracts.
     Signals of change: (a) gain in bachelor's-degree share above the Chicago tract median
       gain; (b) real median gross rent growth above the Chicago tract median.
     Types: Gentrifying (eligible + a + b) | Early signs (eligible + a or b) |
            Low-income, not gentrifying (eligible, neither) |
            Above low-income line, both signals (not eligible, a + b) | Above low-income line, fewer signals (other).
     Flag: Latino population-loss signal = Latino population down >= 10% AND Latino share down >= 5 pp.
3) Profile segmentation (k-means, k=4) of 2020-24 tracts in the study area (Pilsen + peers) on
   standardized: % Latino, % foreign-born, % speaking Spanish, % BA+, median income, % renters,
   % renters cost-burdened, % households with broadband, % working from home.
Outputs: outputs/tables/tract_typology.csv, tract_segments_study_area.csv, tract_typology_summary.csv
"""
import re, json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
RAW, PROC, TAB = ROOT / "data/raw/census", ROOT / "data/processed", ROOT / "outputs/tables"
CPI = {2015: 237.017, 2024: 313.689}
STUDY = {31: "Lower West Side", 30: "South Lawndale", 28: "Near West Side", 60: "Bridgeport", 59: "McKinley Park", 58: "Brighton Park"}


def lab(year, table):
    v = json.loads((RAW / "labels" / f"{year}_acs_acs5_{table}.json").read_text())["variables"]
    return {k[:-1]: x["label"].replace(":", "") for k, x in v.items() if k.endswith("E") and k.startswith(table + "_")}


def load(year, table):
    d = pd.read_csv(RAW / f"{year}_{table}.csv", dtype=str)
    d["geoid"] = "17031" + d.tract.str.zfill(6)
    cols = [c for c in d.columns if c.endswith("E") and c.startswith(table)]
    out = d[["geoid"] + cols].copy()
    for c in cols:
        out[c] = pd.to_numeric(out[c], errors="coerce")
        out.loc[out[c] < -1e5, c] = np.nan
    out.columns = ["geoid"] + [c[:-1] for c in cols]
    return out.set_index("geoid")


def pick(lb, pattern, full=False):
    return [k for k, l in lb.items() if (re.fullmatch if full else re.search)(pattern, l)]


def bounds(lbls):
    out = []
    for l in lbls:
        l = l.split("!!")[-1].replace(",", "")
        n = [int(x) for x in re.findall(r"\$(\d+)", l)]
        out.append((0, n[0]) if l.lower().startswith("less than") else (n[0], None) if "or more" in l else (n[0], n[1] + 1))
    return out


def medians(df, cols, bnds):
    a = df[cols].to_numpy(float); tot = a.sum(axis=1); res = np.full(len(df), np.nan)
    for i in range(len(df)):
        if tot[i] <= 0:
            continue
        half, cum = tot[i] / 2, 0
        for c, (lo, hi) in zip(a[i], bnds):
            if cum + c >= half and c > 0:
                res[i] = lo if hi is None else lo + (half - cum) / c * (hi - lo); break
            cum += c
    return pd.Series(res, index=df.index)


def counts(year):
    """Return tract-level count frame for an ACS vintage (native tract geography)."""
    F = {}
    t = load(year, "B03002"); F["pop"] = t.B03002_001; F["latino"] = t.B03002_012; F["nhwhite"] = t.B03002_003
    t = load(year, "B05002"); F["fb"] = t.B05002_013
    t = load(year, "B16004"); lb = lab(year, "B16004")
    F["pop5"] = t.B16004_001; F["spanish"] = t[pick(lb, r"Speak Spanish$")].sum(axis=1)
    t = load(year, "B15002"); lb = lab(year, "B15002")
    F["pop25"] = t.B15002_001
    F["ba"] = t[pick(lb, r"(Bachelor's degree|Master's degree|Professional school degree|Doctorate degree)$")].sum(axis=1)
    t = load(year, "B19001"); lb = lab(year, "B19001"); ic = sorted(k for k in lb if k != "B19001_001")
    for c in ic:
        F[c] = t[c]
    t = load(year, "B25003"); F["hh"] = t.B25003_001; F["renters"] = t.B25003_003
    t = load(year, "B25070"); F["rent_den"] = t[[f"B25070_{i:03d}" for i in range(2, 11)]].sum(axis=1)
    F["rent_burd"] = t[[f"B25070_{i:03d}" for i in range(7, 11)]].sum(axis=1)
    t = load(year, "B25063"); lb = lab(year, "B25063")
    rc = sorted(k for k, l in lb.items() if "With cash rent!!" in l)  # sorted: the API label JSON is not in bracket order
    for c in rc:
        F["R_" + c] = t[c]
    t = load(year, "B08301"); F["workers"] = t.B08301_001; F["wfh"] = t.B08301_021
    t = load(year, "B17001"); F["pov_den"] = t.B17001_001; F["pov"] = t.B17001_002
    try:
        t = load(year, "B28002"); lb = lab(year, "B28002")
        F["bb"] = t[pick(lb, r"Broadband of any type$")].sum(axis=1); F["int_den"] = t.B28002_001
    except FileNotFoundError:
        pass
    return pd.DataFrame(F), ic, bounds([lab(year, "B19001")[c] for c in ic]), rc, bounds([lab(year, "B25063")[c].split("With cash rent!!")[-1] for c in rc])


# ---- 2010 -> 2020 tract allocation (land-area weights)
r = pd.read_csv(ROOT / "data/raw/geo/rel1020.txt", sep="|", dtype=str, encoding="utf-8-sig")
r = r[r.GEOID_TRACT_10.str.startswith("17031")]
r["w"] = pd.to_numeric(r.AREALAND_PART) / pd.to_numeric(r.AREALAND_TRACT_10)
r = r[r.w > 0.001]

c15, ic15, ib15, rc15, rb15 = counts(2015)
c15 = c15.reindex(r.GEOID_TRACT_10).mul(r.w.values, axis=0)
c15.index = r.GEOID_TRACT_20.values
c15 = c15.groupby(level=0).sum(min_count=1)
c24, ic24, ib24, rc24, rb24 = counts(2024)

x20 = pd.read_csv(PROC / "xwalk_tract20_ca.csv", dtype={"geoid": str}).set_index("geoid")


def derive(c, ic, ib, rc, rb, year):
    o = pd.DataFrame(index=c.index)
    o["pop"] = c["pop"]
    o["pct_latino"] = c.latino / c["pop"] * 100
    o["latino"] = c.latino
    o["pct_fb"] = c.fb / c["pop"] * 100
    o["pct_spanish"] = c.spanish / c.pop5 * 100
    o["pct_ba"] = c.ba / c.pop25 * 100
    o["med_income"] = medians(c, ic, ib)
    o["med_income_real24"] = o.med_income * CPI[2024] / CPI[year]
    o["pct_renter"] = c.renters / c.hh * 100
    o["pct_rent_burden"] = c.rent_burd / c.rent_den * 100
    o["med_rent"] = medians(c, ["R_" + x for x in rc], rb)
    o["med_rent_real24"] = o.med_rent * CPI[2024] / CPI[year]
    o["pct_wfh"] = c.wfh / c.workers * 100
    o["pct_poverty"] = c.pov / c.pov_den * 100
    if "bb" in c:
        o["pct_broadband"] = c.bb / c.int_den * 100
    return o


t15 = derive(c15, ic15, ib15, rc15, rb15, 2015).add_suffix("_15")
t24 = derive(c24, ic24, ib24, rc24, rb24, 2024).add_suffix("_24")
T = t24.join(t15, how="left").join(x20[["ca_num", "ca_name"]], how="inner")
T = T[(T.pop_24 >= 500) & (T.pop_15 >= 500)].copy()

# ---- typology
T["d_ba"] = T.pct_ba_24 - T.pct_ba_15
T["g_rent"] = T.med_rent_real24_24 / T.med_rent_real24_15 - 1
inc40 = T.med_income_15.quantile(0.40)
T["eligible"] = T.med_income_15 <= inc40
a = T.d_ba > T.d_ba.median(); b = T.g_rent > T.g_rent.median()
T["typology"] = np.select(
    [T.eligible & a & b, T.eligible & (a | b), T.eligible, ~T.eligible & a & b],
    ["Gentrifying", "Early signs of change", "Low-income, not gentrifying", "Above low-income line, both signals"],
    "Above low-income line, fewer signals")
T["latino_displacement_signal"] = (T.latino_24 / T.latino_15 - 1 <= -0.10) & (T.pct_latino_24 - T.pct_latino_15 <= -5)
# significance of the tract-level Latino population change (ACS sampling error; 2011-15 MOEs allocated to 2020 tracts)
def _moe(year):
    d = pd.read_csv(RAW / f"{year}_B03002.csv", dtype=str)
    d["geoid"] = "17031" + d.tract.str.zfill(6)
    m = pd.to_numeric(d.B03002_012M, errors="coerce").clip(lower=0)
    return pd.Series(m.values, index=d.geoid)
m15 = _moe(2015).reindex(r.GEOID_TRACT_10).fillna(0).values * r.w.values
m15 = pd.Series(m15 ** 2, index=r.GEOID_TRACT_20.values).groupby(level=0).sum() ** 0.5
m24 = _moe(2024)
T["latino_moe_15"] = m15.reindex(T.index); T["latino_moe_24"] = m24.reindex(T.index)
T["latino_change_z"] = (T.latino_24 - T.latino_15) / np.sqrt((T.latino_moe_15 / 1.645) ** 2 + (T.latino_moe_24 / 1.645) ** 2)
T["latino_decline_significant"] = T.latino_displacement_signal & (T.latino_change_z < -1.645)
T.to_csv(TAB / "tract_typology.csv")
thr = dict(income_40th_pct_2011_15=round(inc40), median_gain_ba_pp=round(T.d_ba.median(), 2), median_real_rent_growth=round(T.g_rent.median() * 100, 1))
json.dump(thr, open(TAB / "tract_typology_thresholds.json", "w"), indent=1)

S = T[T.ca_num.isin(STUDY)].copy()
summ = S.groupby(["ca_name", "typology"]).size().unstack(fill_value=0)
summ["Latino population-loss signal"] = S.groupby("ca_name").latino_displacement_signal.sum()
city = T.typology.value_counts(); city.name = "Chicago (all tracts)"
summ.to_csv(TAB / "tract_typology_summary.csv")
print(thr); print(summ.to_string()); print(city.to_string())

# ---- k-means segmentation of study-area tracts (2020-24)
feats = ["pct_latino_24", "pct_fb_24", "pct_spanish_24", "pct_ba_24", "med_income_24", "pct_renter_24",
         "pct_rent_burden_24", "pct_broadband_24", "pct_wfh_24"]
X = S[feats].dropna()
Z = StandardScaler().fit_transform(X)
inert = {k: KMeans(k, n_init=50, random_state=7).fit(Z).inertia_ for k in range(2, 8)}
km = KMeans(4, n_init=50, random_state=7).fit(Z)
X = X.assign(segment=km.labels_)
prof = X.groupby("segment")[feats].mean().round(1)
prof["tracts"] = X.segment.value_counts()
# name segments from their profile
names = {}
for sgi, rr in prof.iterrows():
    if rr.pct_latino_24 >= 75 and rr.pct_fb_24 >= 30:
        names[sgi] = "Immigrant Mexican core"
    elif rr.pct_ba_24 >= 60 or rr.med_income_24 >= 100000:
        names[sgi] = "High-income professional"
    elif rr.pct_renter_24 >= 75 and rr.med_income_24 < 50000:
        names[sgi] = "Low-income renters & students"
    elif 30 <= rr.pct_latino_24 < 75 and rr.pct_ba_24 >= 30:
        names[sgi] = "Latino–professional transition"
    else:
        names[sgi] = "Established Latino working-class"
prof["segment_name"] = prof.index.map(names)
X["segment_name"] = X.segment.map(names)
S2 = S.join(X[["segment", "segment_name"]])
S2.to_csv(TAB / "tract_segments_study_area.csv")
prof.to_csv(TAB / "tract_segments_profile.csv")
print({k: round(v, 1) for k, v in inert.items()})
print(prof.to_string())
print(S2.groupby(["ca_name", "segment_name"]).size().unstack(fill_value=0).to_string())
print(S2[S2.ca_num == 31][["typology", "segment_name", "pct_latino_15", "pct_latino_24", "pct_ba_15", "pct_ba_24", "med_rent_real24_15", "med_rent_real24_24", "latino_displacement_signal"]].round(1).to_string())
