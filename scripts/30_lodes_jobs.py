"""
Jobs & commuting module (LEHD LODES 8) for the Pilsen Quality-of-Life Plan update.

Data
----
U.S. Census Bureau, LEHD Origin-Destination Employment Statistics, version 8
(LODES8, 2020 census blocks), Illinois files from
https://lehd.ces.census.gov/data/lodes/LODES8/il/ :
  * wac/il_wac_S000_JT0{0,1}_YYYY.csv.gz   jobs by workplace block (WAC)
  * rac/il_rac_S000_JT0{0,1}_YYYY.csv.gz   jobs by residence block (RAC)
  * od/il_od_main_JT0{0,1}_YYYY.csv.gz     home block x work block, both in Illinois
  * od/il_od_aux_JT00_YYYY.csv.gz          work block in Illinois, home block in another state
Years 2002-2024 (2024 = latest year published at the time of the analysis).
JT00 = all jobs (a person with two jobs counts twice); JT01 = primary jobs (one job
per worker, the highest-paying one). LODES counts are jobs at the beginning of Q2
(i.e. on April 1) of each year, from UI wage records + OPM federal records.

Geography
---------
block GEOID (15 digits) -> census tract = first 11 digits -> Chicago Community Area via
data/processed/xwalk_tract20_ca.csv (2020 tracts, internal-point assignment, w = 1.0).
Blocks in tracts that are not in the crosswalk are "Illinois outside Chicago" (code 0);
homes in another state (OD aux files) are code -1. Focus area: Lower West Side / Pilsen
(CA 31). Peers: 30 South Lawndale, 28 Near West Side, 60 Bridgeport, 59 McKinley Park,
58 Brighton Park; benchmark: City of Chicago (sum of the 77 CAs).

Method
------
Stage 1 (only when the processed summaries are missing): download each file to
data/raw/lodes/, aggregate to community area, write compact summaries to
data/processed/lodes_*.csv, then delete the OD files (>80 MB uncompressed each). WAC/RAC
files are small and kept.
  * lodes_wac_ca.csv / lodes_rac_ca.csv : year, jt, ca_num, all count fields summed.
  * lodes_od_ca.csv : year, jt, h_ca, w_ca, S000, SA0x, SE0x, SI0x summed (h_ca/w_ca in
    1..77, 0 = rest of Illinois, -1 = out of state; JT01 OD only for 2002/2010/2014/2024).
Stage 2: analyses -> outputs/tables/lodes_*.csv
  1 inflow/outflow for CA 31 (OD): in-commuters = jobs in CA 31 held by people living
    elsewhere (incl. out-of-state homes from the aux file); live & work = h_ca = w_ca = 31;
    out-commuters = CA 31 residents working elsewhere *in Illinois* (Pilsen residents
    working in Indiana/Wisconsin etc. are only in other states' aux files and are excluded).
  2 jobs located in Pilsen by NAICS sector (WAC CNS01-CNS20), 2014 vs latest.
  3 resident-worker profile (RAC sector, earnings, age) and workplace profile (WAC
    race, ethnicity, education, sex, earnings), 2014 vs latest.
  4 knowledge-economy jobs = Information (CNS09) + Finance & insurance (CNS10) +
    Professional, scientific & technical services (CNS12), by workplace and residence,
    2010-latest, Pilsen vs peers vs Chicago.
  5 work destinations of Pilsen residents (OD), latest vs 2014.
  + verification against the 2017 plan (pp. 27-28, OnTheMap / LODES7, Q2 2014).
Stage 3: figures J1-J4 -> outputs/figures/J*.svg/png

Run:  python scripts/30_lodes_jobs.py            (uses cached summaries if present)
      python scripts/30_lodes_jobs.py --rebuild  (re-downloads and re-aggregates)
"""
import gzip
import shutil
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/lodes"
PROC = ROOT / "data/processed"
TAB = ROOT / "outputs/tables"
FIG = ROOT / "outputs/figures"
for d in (RAW, PROC, TAB, FIG):
    d.mkdir(parents=True, exist_ok=True)

BASE = "https://lehd.ces.census.gov/data/lodes/LODES8/il"
YEARS = list(range(2002, 2025))
LATEST = YEARS[-1]
OD_JT01_YEARS = [2002, 2010, 2014, LATEST]
PILSEN = 31
PEERS = {31: "Lower West Side (Pilsen)", 30: "South Lawndale", 28: "Near West Side",
         60: "Bridgeport", 59: "McKinley Park", 58: "Brighton Park"}
CHICAGO = 999  # pseudo-CA code for the city total

XW = pd.read_csv(PROC / "xwalk_tract20_ca.csv", dtype={"geoid": str})
TRACT2CA = dict(zip(XW.geoid, XW.ca_num))
CANAME = dict(zip(XW.ca_num, XW.ca_name.str.replace("Mckinley", "McKinley")))
CANAME.update({0: "Illinois outside Chicago", -1: "Outside Illinois (home)", -2: "Outside Illinois (work)",
               CHICAGO: "Chicago"})

SECTORS = {  # LODES CNS codes -> NAICS 2-digit sectors
    "CNS01": "Agriculture, forestry, fishing & hunting (11)", "CNS02": "Mining, oil & gas (21)",
    "CNS03": "Utilities (22)", "CNS04": "Construction (23)", "CNS05": "Manufacturing (31-33)",
    "CNS06": "Wholesale trade (42)", "CNS07": "Retail trade (44-45)",
    "CNS08": "Transportation & warehousing (48-49)", "CNS09": "Information (51)",
    "CNS10": "Finance & insurance (52)", "CNS11": "Real estate, rental & leasing (53)",
    "CNS12": "Professional, scientific & technical services (54)",
    "CNS13": "Management of companies (55)",
    "CNS14": "Administrative & support, waste mgmt (56)", "CNS15": "Educational services (61)",
    "CNS16": "Health care & social assistance (62)", "CNS17": "Arts, entertainment & recreation (71)",
    "CNS18": "Accommodation & food services (72)", "CNS19": "Other services (81)",
    "CNS20": "Public administration (92)"}
KNOW = ["CNS09", "CNS10", "CNS12"]


# ----------------------------------------------------------------------------- stage 1
def fetch(rel):
    dest = RAW / rel.split("/")[-1]
    if not dest.exists():
        tmp = dest.with_suffix(".part")
        with urllib.request.urlopen(f"{BASE}/{rel}", timeout=300) as r, open(tmp, "wb") as f:
            shutil.copyfileobj(r, f)
        tmp.rename(dest)
    return dest


def ca_of(geocode: pd.Series) -> pd.Series:
    """15-digit block -> CA number; 0 = rest of Illinois (all inputs are IL blocks here)."""
    return geocode.str[:11].map(TRACT2CA).fillna(0).astype(int)


def summarize_area(kind, jt, year):
    path = fetch(f"{kind}/il_{kind}_S000_JT{jt}_{year}.csv.gz")
    key = "w_geocode" if kind == "wac" else "h_geocode"
    df = pd.read_csv(path, dtype={key: str}).drop(columns="createdate")
    df["ca_num"] = ca_of(df.pop(key))
    df = df[df.ca_num > 0]
    out = df.groupby("ca_num").sum().reset_index()
    out.insert(0, "jt", jt)
    out.insert(0, "year", year)
    return out


def summarize_od(jt, year, part):
    path = fetch(f"od/il_od_{part}_JT{jt}_{year}.csv.gz")
    parts = []
    for ch in pd.read_csv(path, dtype={"w_geocode": str, "h_geocode": str}, chunksize=2_000_000):
        ch = ch.drop(columns="createdate")
        ch["w_ca"] = ca_of(ch.pop("w_geocode"))
        h = ch.pop("h_geocode")
        ch["h_ca"] = -1 if part == "aux" else ca_of(h)
        ch = ch[(ch.w_ca > 0) | (ch.h_ca > 0)]  # keep flows touching Chicago
        parts.append(ch.groupby(["h_ca", "w_ca"]).sum())
    out = pd.concat(parts).groupby(level=[0, 1]).sum().reset_index()
    out.insert(0, "jt", jt)
    out.insert(0, "year", year)
    path.unlink()  # OD files are large (>80 MB uncompressed): keep only the summary
    return out


def build_summaries():
    tasks = [("wac", jt, y) for jt in ("00", "01") for y in YEARS] + \
            [("rac", jt, y) for jt in ("00", "01") for y in YEARS]
    with ThreadPoolExecutor(6) as ex:
        res = list(ex.map(lambda t: summarize_area(*t), tasks))
    wac = pd.concat([r.assign(kind=t[0]) for r, t in zip(res, tasks)])
    for kind in ("wac", "rac"):
        d = wac[wac.kind == kind].drop(columns="kind")
        d.to_csv(PROC / f"lodes_{kind}_ca.csv", index=False)
        print(kind, len(d))
    od_tasks = [("00", y, p) for y in YEARS for p in ("main", "aux")] + \
               [("01", y, p) for y in OD_JT01_YEARS for p in ("main", "aux")]
    with ThreadPoolExecutor(4) as ex:
        od = pd.concat(ex.map(lambda t: summarize_od(*t), od_tasks))
    od = od.groupby(["year", "jt", "h_ca", "w_ca"]).sum().reset_index()
    od.to_csv(PROC / "lodes_od_ca.csv", index=False)
    print("od", len(od))


STATES = ["ak", "al", "ar", "az", "ca", "co", "ct", "dc", "de", "fl", "ga", "hi", "ia", "id", "in",
          "ks", "ky", "la", "ma", "md", "me", "mi", "mn", "mo", "ms", "mt", "nc", "nd", "ne", "nh",
          "nj", "nm", "nv", "ny", "oh", "ok", "or", "pa", "ri", "sc", "sd", "tn", "tx", "ut", "va",
          "vt", "wa", "wi", "wv", "wy"]
OOS_YEARS = [2014, LATEST]


def summarize_out_of_state(st, year):
    """Other states' OD aux files: jobs in state `st` held by Illinois residents.
    Kept: Chicago residents (h_ca > 0), aggregated by home CA."""
    url = f"https://lehd.ces.census.gov/data/lodes/LODES8/{st}/od/{st}_od_aux_JT00_{year}.csv.gz"
    dest = RAW / f"{st}_od_aux_JT00_{year}.csv.gz"
    try:
        with urllib.request.urlopen(url, timeout=300) as r, open(dest, "wb") as f:
            shutil.copyfileobj(r, f)
    except Exception as e:  # a few states lack some years
        print("missing", st, year, e)
        return None
    df = pd.read_csv(dest, dtype={"w_geocode": str, "h_geocode": str})
    dest.unlink()
    df = df[df.h_geocode.str[:2] == "17"]
    df["h_ca"] = ca_of(df.h_geocode)
    df = df[df.h_ca > 0].drop(columns=["w_geocode", "h_geocode", "createdate"])
    out = df.groupby("h_ca").sum().reset_index()
    out.insert(0, "work_state", st.upper())
    out.insert(0, "year", year)
    return out


def build_out_of_state():
    tasks = [(st, y) for st in STATES for y in OOS_YEARS]
    with ThreadPoolExecutor(8) as ex:
        res = [r for r in ex.map(lambda t: summarize_out_of_state(*t), tasks) if r is not None]
    pd.concat(res).to_csv(PROC / "lodes_od_outofstate_chicago_residents.csv", index=False)


if __name__ == "__main__" and ("--rebuild" in sys.argv or
                               not (PROC / "lodes_od_outofstate_chicago_residents.csv").exists()):
    build_out_of_state()

if __name__ == "__main__" and ("--rebuild" in sys.argv or not (PROC / "lodes_od_ca.csv").exists()):
    build_summaries()


# ----------------------------------------------------------------------------- stage 2
WAC = pd.read_csv(PROC / "lodes_wac_ca.csv", dtype={"jt": str})
RAC = pd.read_csv(PROC / "lodes_rac_ca.csv", dtype={"jt": str})
OD = pd.read_csv(PROC / "lodes_od_ca.csv", dtype={"jt": str})


def with_city(df):
    """Append the Chicago total (sum of the 77 CAs) as ca_num = CHICAGO."""
    city = df.groupby(["year", "jt"]).sum(numeric_only=True).reset_index().assign(ca_num=CHICAGO)
    return pd.concat([df, city], ignore_index=True)


WAC, RAC = with_city(WAC), with_city(RAC)


def area(df, ca, year, jt="00"):
    r = df[(df.ca_num == ca) & (df.year == year) & (df.jt == jt)]
    return r.iloc[0]


# 1. inflow / outflow -------------------------------------------------------------------
rows = []
for (yr, jt), g in OD.groupby(["year", "jt"]):
    live_work = g[(g.h_ca == PILSEN) & (g.w_ca == PILSEN)].S000.sum()
    inc = g[(g.w_ca == PILSEN) & (g.h_ca != PILSEN)]
    out = g[(g.h_ca == PILSEN) & (g.w_ca != PILSEN)]
    rows.append(dict(
        year=yr, jt=jt, live_and_work=live_work, in_commuters=inc.S000.sum(),
        in_commuters_out_of_state=inc[inc.h_ca == -1].S000.sum(),
        out_commuters_in_state=out.S000.sum(),
        out_commuters_rest_of_chicago=out[out.w_ca > 0].S000.sum(),
        out_commuters_outside_chicago=out[out.w_ca == 0].S000.sum()))
io = pd.DataFrame(rows)
# WAC / RAC totals (WAC C000 = jobs_in_pilsen; RAC C000 = all resident workers, any state)
io["wac_C000"] = [area(WAC, PILSEN, y, j).C000 for y, j in zip(io.year, io.jt)]
io["rac_C000"] = [area(RAC, PILSEN, y, j).C000 for y, j in zip(io.year, io.jt)]
io["jobs_in_pilsen"] = io.live_and_work + io.in_commuters
io["resident_workers_in_state"] = io.live_and_work + io.out_commuters_in_state
io["pct_jobs_held_by_residents"] = (100 * io.live_and_work / io.jobs_in_pilsen).round(1)
io["net_inflow"] = io.in_commuters - io.out_commuters_in_state
OOS = pd.read_csv(PROC / "lodes_od_outofstate_chicago_residents.csv")
oos = OOS[OOS.h_ca == PILSEN].groupby("year").S000.sum()
# The IL RAC file counts IL residents' jobs in every state, so RAC C000 - in-state OD total
# = Pilsen residents' jobs located in other states (cross-checked against the other states'
# aux files for 2014 and the latest year: column out_of_state_check_from_aux).
io["out_commuters_out_of_state"] = io.rac_C000 - io.resident_workers_in_state
io["out_commuters_all_states"] = io.out_commuters_in_state + io.out_commuters_out_of_state
io["out_of_state_check_from_aux"] = np.where(io.jt == "00", io.year.map(oos), np.nan)
io["pct_residents_working_in_pilsen"] = (100 * io.live_and_work / io.rac_C000).round(1)
io = io.sort_values(["jt", "year"])
io.to_csv(TAB / "lodes_inflow_outflow_series.csv", index=False)


# 2. sectors of jobs located in Pilsen --------------------------------------------------
def sector_table(df, ca, years, label):
    out = []
    for c, name in SECTORS.items():
        r = dict(sector_code=c, sector=name)
        for y in years:
            a, city = area(df, ca, y), area(df, CHICAGO, y)
            r[f"{label}_{y}"] = int(a[c])
            r[f"pct_{y}"] = round(100 * a[c] / a.C000, 1)
            r[f"chicago_pct_{y}"] = round(100 * city[c] / city.C000, 1)
        out.append(r)
    t = pd.DataFrame(out)
    y0, y1 = years
    t["change"] = t[f"{label}_{y1}"] - t[f"{label}_{y0}"]
    t["pct_change"] = (100 * t.change / t[f"{label}_{y0}"].replace(0, np.nan)).round(1)
    t[f"location_quotient_{y1}"] = (t[f"pct_{y1}"] / t[f"chicago_pct_{y1}"]).round(2)
    t[f"rank_{y0}"] = t[f"{label}_{y0}"].rank(ascending=False, method="min").astype(int)
    t[f"rank_{y1}"] = t[f"{label}_{y1}"].rank(ascending=False, method="min").astype(int)
    tot = {"sector_code": "C000", "sector": "All jobs"}
    for y in years:
        tot[f"{label}_{y}"] = int(area(df, ca, y).C000)
        tot[f"pct_{y}"] = 100.0
        tot[f"chicago_pct_{y}"] = 100.0
    tot["change"] = tot[f"{label}_{y1}"] - tot[f"{label}_{y0}"]
    tot["pct_change"] = round(100 * tot["change"] / tot[f"{label}_{y0}"], 1)
    return pd.concat([t.sort_values(f"{label}_{y1}", ascending=False), pd.DataFrame([tot])])


sec = sector_table(WAC, PILSEN, (2014, LATEST), "jobs")
sec.to_csv(TAB / "lodes_sectors_wac_2014_latest.csv", index=False)

# 3. resident-worker and workplace profiles ---------------------------------------------
DIMS = {
    "Age": {"CA01": "29 or younger", "CA02": "30 to 54", "CA03": "55 or older"},
    "Monthly earnings (nominal)": {"CE01": "$1,250 or less", "CE02": "$1,251 to $3,333",
                                   "CE03": "More than $3,333"},
    "Race": {"CR01": "White alone", "CR02": "Black alone", "CR03": "American Indian/Alaska Native alone",
             "CR04": "Asian alone", "CR05": "Native Hawaiian/Pacific Islander alone",
             "CR07": "Two or more races"},
    "Ethnicity": {"CT01": "Not Hispanic or Latino", "CT02": "Hispanic or Latino"},
    "Educational attainment (workers 30+)": {
        "CD01": "Less than high school", "CD02": "High school or equivalent",
        "CD03": "Some college or associate degree", "CD04": "Bachelor's degree or higher"},
    "Sex": {"CS01": "Male", "CS02": "Female"},
    "Industry (NAICS sector)": {c: n for c, n in SECTORS.items()},
}
prof = []
for universe, df in (("Resident workers (RAC: Pilsen residents, jobs in any state)", RAC),
                     ("Jobs located in Pilsen (WAC)", WAC)):
    for jt in ("00", "01"):
        a0, a1 = area(df, PILSEN, 2014, jt), area(df, PILSEN, LATEST, jt)
        c0, c1 = area(df, CHICAGO, 2014, jt), area(df, CHICAGO, LATEST, jt)
        for dim, cats in DIMS.items():
            base = (lambda a: a.CA02 + a.CA03) if dim.startswith("Educ") else (lambda a: a.C000)
            for code, cat in cats.items():
                prof.append(dict(universe=universe, job_type="JT" + jt, dimension=dim,
                                 code=code, category=cat,
                                 pilsen_2014=int(a0[code]), pilsen_2014_pct=round(100 * a0[code] / base(a0), 1),
                                 pilsen_latest=int(a1[code]), pilsen_latest_pct=round(100 * a1[code] / base(a1), 1),
                                 change=int(a1[code] - a0[code]),
                                 chicago_2014_pct=round(100 * c0[code] / base(c0), 1),
                                 chicago_latest_pct=round(100 * c1[code] / base(c1), 1)))
        prof.append(dict(universe=universe, job_type="JT" + jt, dimension="Total", code="C000",
                         category="All jobs", pilsen_2014=int(a0.C000), pilsen_2014_pct=100.0,
                         pilsen_latest=int(a1.C000), pilsen_latest_pct=100.0,
                         change=int(a1.C000 - a0.C000), chicago_2014_pct=100.0, chicago_latest_pct=100.0))
prof = pd.DataFrame(prof)
prof.insert(0, "latest_year", LATEST)
prof.to_csv(TAB / "lodes_rac_profile.csv", index=False)

# 4. knowledge-economy jobs ---------------------------------------------------------------
kn = []
for basis, df in (("Jobs located in area (WAC)", WAC), ("Resident workers (RAC)", RAC)):
    for jt in ("00", "01"):
        d = df[(df.jt == jt) & df.ca_num.isin(list(PEERS) + [CHICAGO])]
        for _, r in d.iterrows():
            k = r[KNOW].sum()
            kn.append(dict(basis=basis, job_type="JT" + jt, year=r.year, ca_num=r.ca_num,
                           area=PEERS.get(r.ca_num, CANAME[r.ca_num]), all_jobs=int(r.C000),
                           information=int(r.CNS09), finance=int(r.CNS10),
                           professional_scientific_technical=int(r.CNS12),
                           knowledge_jobs=int(k), knowledge_share_pct=round(100 * k / r.C000, 2)))
kn = pd.DataFrame(kn).sort_values(["basis", "job_type", "ca_num", "year"])
kn.to_csv(TAB / "lodes_knowledge_jobs_series.csv", index=False)

# 5. destinations of Pilsen residents -------------------------------------------------------
dest = []
for jt in ("00", "01"):
    g = OD[(OD.jt == jt) & (OD.h_ca == PILSEN)]
    for y in (2014, LATEST):
        gy = g[g.year == y].groupby("w_ca").S000.sum()
        gy.loc[-2] = area(RAC, PILSEN, y, jt).C000 - gy.sum()  # jobs in other states (RAC - OD)
        for w, v in gy.items():
            dest.append(dict(job_type="JT" + jt, year=y, w_ca=w, destination=CANAME[w], workers=int(v),
                             pct=round(100 * v / gy.sum(), 1)))
dest = pd.DataFrame(dest)
dw = dest.pivot_table(index=["job_type", "w_ca", "destination"], columns="year",
                      values=["workers", "pct"], fill_value=0)
dw.columns = [f"{a}_{b}" for a, b in dw.columns]
dw = dw.reset_index()
dw["change"] = dw[f"workers_{LATEST}"] - dw["workers_2014"]
dw[f"rank_{LATEST}"] = dw.groupby("job_type")[f"workers_{LATEST}"].rank(ascending=False, method="min").astype(int)
dw["rank_2014"] = dw.groupby("job_type")["workers_2014"].rank(ascending=False, method="min").astype(int)
for c in dw.columns:
    if c.startswith("workers_"):
        dw[c] = dw[c].astype(int)
dw = dw.sort_values(["job_type", f"rank_{LATEST}"])
dw.to_csv(TAB / "lodes_destinations.csv", index=False)

# verification against the 2017 plan ------------------------------------------------------
i14 = io[(io.year == 2014) & (io.jt == "00")].iloc[0]
s14 = sec.set_index("sector_code")
top5 = s14.drop("C000").jobs_2014.nlargest(5)
VNOTE_OD = ("OD JT00 2014; plan used OnTheMap (LODES7, 2010 blocks), recomputed with LODES8 "
            "(2020 blocks) aggregated to CA 31 via its 11 2020 tracts")
ver = [
    ("Work and live in Pilsen, 2014", 794, "p.28", i14.live_and_work, VNOTE_OD),
    ("Work in Pilsen, live outside, 2014", 15710, "p.28", i14.in_commuters,
     VNOTE_OD + f"; includes {int(i14.in_commuters_out_of_state)} out-of-state residents (OD aux)"),
    ("Live in Pilsen, work outside, 2014", 11850, "p.28", i14.out_commuters_in_state,
     VNOTE_OD + "; in-state destinations only (IL OD main)"),
    ("Live in Pilsen, work outside, 2014 - incl. jobs in other states", 11850, "p.28",
     i14.out_commuters_all_states, VNOTE_OD + f"; adds {int(i14.out_commuters_out_of_state)} jobs "
     "in other states (RAC total minus in-state OD; confirmed with the other states' OD aux files), "
     "as OnTheMap does"),
    ("Total jobs located in Pilsen, 2014 (implied: 15,710 + 794)", 16504, "p.28", i14.jobs_in_pilsen, VNOTE_OD),
    ("Employed residents, 2014 (implied: 11,850 + 794)", 12644, "p.28", i14.rac_C000,
     "RAC JT00 2014 (IL residents' jobs in all states); in-state OD only: "
     f"{int(i14.resident_workers_in_state):,}"),
]
for code, plan in (("CNS05", 2063), ("CNS06", 2519), ("CNS14", 1856), ("CNS15", 1853), ("CNS16", 3169)):  # values as printed above each bar on plan p.27
    same = s14.drop("C000").index[s14.drop("C000").jobs_2014 == plan].tolist()
    hint = (f"; the plan's value {plan:,} equals LODES8 2014 jobs in {SECTORS[same[0]]}"
            if same and same[0] != code else "")
    ver.append((f"Jobs in Pilsen, {SECTORS[code]}, 2014", plan, "p.27", s14.loc[code, "jobs_2014"],
                f"WAC JT00 2014; rank in LODES8: {int(s14.loc[code, 'rank_2014'])}" + hint))
ver.append(("Top 5 sectors' share of jobs in Pilsen, 2014 (%)", "nearly 70", "p.27",
            round(100 * top5.sum() / s14.loc["C000", "jobs_2014"], 1),
            "LODES8 top 5 = " + ", ".join(SECTORS[c].split(" (")[0] for c in top5.index)))
ver = pd.DataFrame(ver, columns=["indicator", "plan_value", "plan_page", "recomputed", "note"])
ver["recomputed"] = pd.Series([v if float(v) % 1 else int(v) for v in ver.recomputed], dtype=object)
num = pd.to_numeric(ver.plan_value, errors="coerce")
exact = pd.to_numeric(ver.recomputed) == num
ver.loc[exact, "note"] = "Exact match. " + ver.loc[exact, "note"]
ver.insert(4, "difference_pct", (100 * (pd.to_numeric(ver.recomputed) - num) / num).round(1))
ver.to_csv(TAB / "lodes_verification_2017.csv", index=False)
print(ver.to_string())


# ----------------------------------------------------------------------------- stage 3
S1, S2, S3 = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID, MUTED = "#191919", "#666666", "#e6e6e6", "#b8b8b8"
from matplotlib import font_manager as _fm
for _f in (Path(__file__).resolve().parents[1] / "report/fonts").glob("*.ttf"):
    _fm.fontManager.addfont(str(_f))
import sys as _sys; _sys.path.insert(0, str(Path(__file__).resolve().parent)); import viz_style  # noqa: E401  (text scaling at save)
plt.rcParams.update({"font.family": "IBM Plex Sans", "font.size": 9, "axes.edgecolor": MUTED,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
                     "svg.fonttype": "none"})
SRC = ("Source: U.S. Census Bureau, LEHD Origin-Destination Employment Statistics (LODES 8), "
       "all jobs (JT00), Q2 of each year. Analysis: Pilsen QoL Plan update.")
thousands = matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}")


def save(fig, name, src=SRC):
    fig.text(0.01, 0.005, src, fontsize=6.5, color=INK2, ha="left", va="bottom")
    for ext in ("svg", "png"):
        fig.savefig(FIG / f"{name}.{ext}", dpi=200, bbox_inches="tight")
    plt.close(fig)


def title(fig, t, sub):
    fig.text(0.01, 0.985, t, fontsize=11.5, fontweight="bold", color=INK, va="top")
    fig.text(0.01, 0.925, sub, fontsize=8.5, color=INK2, va="top")


# J1 inflow / outflow series
s = io[io.jt == "00"].set_index("year")
fig, ax = plt.subplots(figsize=(8, 4.2))
fig.subplots_adjust(top=0.80, bottom=0.12, left=0.09, right=0.80)
title(fig, "Pilsen is a net importer of workers",
      "Lower West Side (CA 31): jobs and workers by place of work and residence, 2002–%d" % LATEST)
series = [("in_commuters", "Work in Pilsen,\nlive outside", S1),
          ("out_commuters_all_states", "Live in Pilsen,\nwork outside", S2),
          ("live_and_work", "Live and work\nin Pilsen", S3)]
for col, lab, c in series:
    ax.plot(s.index, s[col], color=c, lw=2)
    ax.annotate(f"{lab}\n{s[col].iloc[-1]:,.0f}", (s.index[-1], s[col].iloc[-1]),
                xytext=(8, 0), textcoords="offset points", va="center", fontsize=8, color=c)
plan = {"in_commuters": 15710, "out_commuters_all_states": 11850, "live_and_work": 794}
for (col, _, c) in series:
    ax.plot(2014, plan[col], marker="o", mfc="white", mec=c, mew=1.4, ms=6, ls="none")
ax.annotate("Hollow dots: 2017 plan values for 2014\n(LODES 8 reproduces them exactly)", (2014, plan["in_commuters"]),
            xytext=(0, 18), textcoords="offset points", ha="center", fontsize=7, color=INK2)
ax.set_xlim(2002, LATEST)
ax.set_xticks(range(2002, LATEST + 1, 2))
ax.set_ylim(0, None)
ax.yaxis.set_major_formatter(thousands)
ax.set_ylabel("Jobs (Q2)")
ax.grid(axis="x", visible=False)
save(fig, "J1_inflow_outflow_2002_%d" % LATEST,
     SRC + "\nIncludes workers living (in-commuters) or working (out-commuters) outside Illinois.")

# J2 sectors 2014 vs latest
t = sec[sec.sector_code != "C000"].copy()
t = t[(t.jobs_2014 >= 150) | (t[f"jobs_{LATEST}"] >= 150)].sort_values(f"jobs_{LATEST}")
fig, ax = plt.subplots(figsize=(8, 5.6))
fig.subplots_adjust(top=0.86, bottom=0.10, left=0.38, right=0.95)
tot0, tot1 = int(s14.loc["C000", "jobs_2014"]), int(s14.loc["C000", f"jobs_{LATEST}"])
title(fig, "Jobs located in Pilsen by sector, 2014 and %d" % LATEST,
      f"Lower West Side (CA 31), all jobs: {tot0:,} in 2014 and {tot1:,} in {LATEST}. "
      "Sectors with 150+ jobs in either year.")
y = np.arange(len(t))
h = 0.36
ax.barh(y + h / 2, t.jobs_2014, height=h, color="#b5b5b5", label="2014")
ax.barh(y - h / 2, t[f"jobs_{LATEST}"], height=h, color=S1, label=str(LATEST))
for yi, v, v0 in zip(y, t[f"jobs_{LATEST}"], t.jobs_2014):
    ax.text(max(v, v0) + 30, yi - h / 2, f"{v:,}", va="center", fontsize=7, color=INK2)
ax.set_yticks(y, t.sector.str.replace(r" \(.*\)$", "", regex=True))
ax.tick_params(axis="y", length=0)
ax.xaxis.set_major_formatter(thousands)
ax.grid(axis="y", visible=False)
ax.legend(frameon=False, loc="lower right", fontsize=8)
save(fig, "J2_sectors_2014_%d" % LATEST)

# J3 knowledge-economy share, WAC and RAC
fig, axs = plt.subplots(1, 2, figsize=(10, 4.4), sharey=True)
fig.subplots_adjust(top=0.78, bottom=0.12, left=0.06, right=0.86, wspace=0.42)
title(fig, "Knowledge-economy jobs: Pilsen vs. peers and Chicago",
      "Information + Finance & insurance + Professional, scientific & technical services, "
      "share of all jobs (%%), 2010–%d" % LATEST)
for ax, basis, sub in zip(axs, ["Jobs located in area (WAC)", "Resident workers (RAC)"],
                          ["Jobs located in the area", "Jobs held by residents of the area"]):
    d = kn[(kn.basis == basis) & (kn.job_type == "JT00") & (kn.year >= 2010)]
    for ca in [30, 28, 60, 59, 58]:
        g = d[d.ca_num == ca]
        ax.plot(g.year, g.knowledge_share_pct, color=MUTED, lw=1)
    for ca, c, lab in ((CHICAGO, S2, "Chicago"), (PILSEN, S1, "Pilsen")):
        g = d[d.ca_num == ca]
        ax.plot(g.year, g.knowledge_share_pct, color=c, lw=2.2)
    ax.set_title(sub, loc="left", fontsize=9, color=INK)
    ax.set_xlim(2010, LATEST)
    ax.grid(axis="x", visible=False)
    ax.set_xticks(range(2010, LATEST + 1, 2))
# direct labels on right panel (resident workers) and left panel (jobs)
for ax, basis in zip(axs, ["Jobs located in area (WAC)", "Resident workers (RAC)"]):
    d = kn[(kn.basis == basis) & (kn.job_type == "JT00") & (kn.year == LATEST)].set_index("ca_num")
    labs = [(ca, d.loc[ca, "knowledge_share_pct"]) for ca in list(PEERS) + [CHICAGO]]
    labs.sort(key=lambda x: x[1])
    placed = []
    for ca, v in labs:  # simple vertical de-overlap
        yv = v if not placed else max(v, placed[-1] + 1.6)
        placed.append(yv)
        name = {CHICAGO: "Chicago", PILSEN: "Pilsen"}.get(ca, PEERS.get(ca))
        col = {CHICAGO: S2, PILSEN: S1}.get(ca, INK2)
        ax.annotate(f"{name} {v:.1f}", (LATEST, v), xytext=(LATEST + 0.3, yv),
                        textcoords="data", va="center", fontsize=7, color=col,
                        annotation_clip=False)
axs[0].set_ylabel("% of all jobs")
axs[0].set_ylim(0, None)
save(fig, "J3_knowledge_jobs_2010_%d" % LATEST)

# J4 destinations of Pilsen residents
d = dw[dw.job_type == "JT00"].copy()
top = d.nsmallest(10, f"rank_{LATEST}").sort_values(f"pct_{LATEST}")
fig, ax = plt.subplots(figsize=(8, 4.6))
fig.subplots_adjust(top=0.84, bottom=0.10, left=0.30, right=0.95)
n0, n1 = int(d.workers_2014.sum()), int(d[f"workers_{LATEST}"].sum())
title(fig, "Where Pilsen residents work, 2014 and %d" % LATEST,
      f"Share of jobs held by Lower West Side residents, by work location (top 10). "
      f"All resident jobs: {n0:,} (2014), {n1:,} ({LATEST}).")
y = np.arange(len(top))
ax.barh(y + h / 2, top.pct_2014, height=h, color="#b5b5b5", label="2014")
ax.barh(y - h / 2, top[f"pct_{LATEST}"], height=h, color=S1, label=str(LATEST))
for yi, v in zip(y, top[f"pct_{LATEST}"]):
    ax.text(v + 0.3, yi - h / 2, f"{v:.1f}%", va="center", fontsize=7, color=INK2)
ax.set_yticks(y, top.destination.replace({"Lower West Side": "Pilsen itself (Lower West Side)",
                                          "Illinois outside Chicago": "Rest of Illinois (suburbs etc.)",
                                          "Outside Illinois (work)": "Other states"}))
ax.tick_params(axis="y", length=0)
ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
ax.grid(axis="y", visible=False)
ax.legend(frameon=False, loc="lower right", fontsize=8)
save(fig, "J4_destinations_2014_%d" % LATEST)
print("done")
