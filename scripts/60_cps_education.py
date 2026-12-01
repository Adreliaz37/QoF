"""
Education & Youth module - Chicago Public Schools (CPS) enrollment, student composition and
high-school outcomes for schools located in the Lower West Side / Pilsen (Community Area 31),
compared with five peer community areas and CPS as a whole.

DATA (City of Chicago Data Portal, Socrata; publisher Chicago Public Schools)
  School Profile Information, one dataset per title year SY2016-17 ... SY2024-25 (8 datasets;
      no SY2019-20 or SY2025-26 dataset is published on the portal). Fields used: school_id,
      long_name, primary_category (ES/MS/HS), network, student_count_total,
      student_count_low_income, student_count_english_learners, student_count_hispanic,
      school_latitude/longitude, school_year (record-level label).
  School Progress Reports SY2015-16 ... SY2024-25 (no SY2019-20 / SY2020-21 reports exist;
      the "SY2324" dataset 2dn2-x66j is a verbatim copy of SY2223 and is ignored for values):
      school_type (governance), freshman on-track, 4- and 5-year cohort graduation, college
      enrollment, student attendance; each report carries "year 1" and "year 2" values plus the
      CPS district value for the same metric and year.
  Older report cards for Juarez graduation 2011-2013: Progress Report Cards 2011-12 (9xs2-f89t),
      High School Progress Report Card 2012-13 (qemx-3d9f), High School Progress Report 2013-14
      (2m8w-izji).
  Raw CSVs (full tables, $limit=50000) and the Socrata metadata JSON are cached in data/raw/cps/.
  Re-running uses the cache; delete a file to re-download it.

GEOGRAPHY
  Each school record is assigned to a community area (CA) by point-in-polygon (shapely) of its
  profile latitude/longitude in data/raw/geo/ca_all.geojson (field area_numbe). "Pilsen schools"
  therefore means CPS schools LOCATED in CA 31, not schools attended by Pilsen children.

YEAR ALIGNMENT (important)
  The profile datasets are "live" during the year and were last refreshed in the autumn after the
  title year (e.g. SY1718 refreshed 2018-10-13), and several records carry a school_year label
  that differs from the title (SY1819 -> "2019-2020", SY2021 -> "2021-2022", SY2324 ->
  "2022-2023"). Counts may therefore refer to the title year or to the following autumn. The
  primary series is indexed by the TITLE year (publisher's label). A sensitivity column with the
  alternative "+1 year" reading is written to cps_snapshot_years.csv and used in the target check.

SECTORS (school_type from the progress report of the same or nearest year, by school_id)
  District neighborhood   = Neighborhood
  Charter / contract      = Charter, Contract
  Options / alternative   = Citywide-Option or profile network "Options"
  District choice/specialty = Magnet, Selective enrollment, Regional gifted center, Classical,
                            Military academy, Career academy, Small, Special Education, Virtual
LEVEL: Elementary = primary_category ES or MS; High school = HS.

OUTPUTS
  outputs/tables/cps_snapshot_years.csv, cps_school_panel.csv, cps_enrollment_by_area.csv,
  cps_enrollment_vs_children.csv, cps_composition_by_area.csv, cps_hs_outcomes.csv,
  cps_juarez_graduation.csv, cps_target_check.csv, cps_verification_2017.csv
  outputs/figures/E1_enrollment_index.*, E2_pilsen_enrollment_by_school.*,
  E3_juarez_graduation.*, E4_composition.*

Run: python3 scripts/60_cps_education.py   (from repo root)
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from shapely.geometry import Point, shape
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from viz_style import *  # noqa: E402,F401,F403
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mtick  # noqa: E402

RAW, TAB = ROOT / "data/raw/cps", ROOT / "outputs/tables"
RAW.mkdir(parents=True, exist_ok=True)
PORTAL = "https://data.cityofchicago.org"
ACCESS = "2026-12-01"

PROFILES = {  # title school year (fall year) -> Socrata id
    2016: "8i6r-et8s", 2017: "w4qj-h7bg", 2018: "kh4r-387c", 2020: "83yd-jxxw",
    2021: "2dem-8rq7", 2022: "9a5f-2r4p", 2023: "cu4u-b4d9", 2024: "3dhs-m3w4"}
REPORTS = {
    2015: "fvrx-esxp", 2016: "cp7s-7gxg", 2017: "wkiz-8iya", 2018: "dw27-rash",
    2021: "ngix-dc87", 2022: "d7as-muwj", 2023: "2dn2-x66j", 2024: "twrw-chuq"}
OLD = {"prc_1112": "9xs2-f89t", "hsprc_1213": "qemx-3d9f", "hspr_1314": "2m8w-izji"}

CAS = {31: "Lower West Side (Pilsen)", 30: "South Lawndale (Little Village)", 28: "Near West Side",
       60: "Bridgeport", 59: "McKinley Park", 58: "Brighton Park"}
JUAREZ = 609764
SRC = ("Source: Chicago Public Schools via City of Chicago Data Portal (School Profile Information "
       "SY2016-17 to SY2024-25; School Progress Reports), accessed 1 Dec 2026. Schools located in each "
       "community area (point-in-polygon).")


def sy(y):
    return f"{y}-{str(y + 1)[-2:]}"


# --------------------------------------------------------------------------- download / cache
def fetch(key, sid, rename=True):
    csv, meta = RAW / f"{key}_{sid}.csv", RAW / f"meta_{sid}.json"
    if not meta.exists():
        r = requests.get(f"{PORTAL}/api/views/{sid}.json", timeout=60)
        r.raise_for_status()
        meta.write_text(r.text)
    if not csv.exists():
        r = requests.get(f"{PORTAL}/resource/{sid}.csv", params={"$limit": 50000}, timeout=300)
        r.raise_for_status()
        csv.write_bytes(r.content)
    m = json.loads(meta.read_text())
    d = pd.read_csv(csv, low_memory=False)
    # normalise truncated SODA field names to the human column names (stable across years)
    if rename:
        d = d.rename(columns={c["fieldName"]: c["name"].lower() for c in m["columns"]})
    return d, m


# --------------------------------------------------------------------------- geography
gj = json.loads((ROOT / "data/raw/geo/ca_all.geojson").read_text())
polys = [shape(f["geometry"]) for f in gj["features"]]
canum = [int(f["properties"]["area_numbe"]) for f in gj["features"]]
tree = STRtree(polys)


def ca_of(lat, lon):
    if pd.isna(lat) or pd.isna(lon):
        return np.nan
    p = Point(lon, lat)
    for i in tree.query(p):
        if polys[i].contains(p):
            return canum[i]
    return np.nan


# --------------------------------------------------------------------------- progress reports
reports, rep_meta = {}, {}
for y, sid in REPORTS.items():
    reports[y], rep_meta[y] = fetch(f"spr_{str(y)[-2:]}{str(y + 1)[-2:]}", sid)
stype = pd.concat([reports[y][["school_id", "school_type"]].assign(ry=y) for y in reports])


def school_type_for(sid, y):
    s = stype[stype.school_id == sid]
    if s.empty:
        return "Unknown"
    return s.iloc[(s.ry - y).abs().argsort().iloc[0]].school_type


def sector(t, network):
    if network == "Options" or t == "Citywide-Option":
        return "Options / alternative"
    if t in ("Charter", "Contract"):
        return "Charter / contract"
    if t == "Neighborhood":
        return "District neighborhood"
    if t == "Unknown":
        return "Unknown"
    return "District choice / specialty"


# --------------------------------------------------------------------------- profiles -> panel
panel, snaps = [], []
for y, sid in PROFILES.items():
    d, m = fetch(f"prof_{str(y)[-2:]}{str(y + 1)[-2:]}", sid)
    d["title_year"] = y
    d["ca"] = [ca_of(a, b) for a, b in zip(d.school_latitude, d.school_longitude)]
    d["level"] = np.where(d.primary_category == "HS", "High school", "Elementary")
    if "network" not in d:
        d["network"] = np.nan
    d["school_type"] = [school_type_for(s, y) for s in d.school_id]
    keep = ["title_year", "school_id", "long_name", "primary_category", "level", "school_type",
            "network", "ca", "student_count_total", "student_count_low_income",
            "student_count_english_learners", "student_count_hispanic", "school_latitude",
            "school_longitude", "school_year"]
    panel.append(d[keep])
    upd = pd.to_datetime(m.get("rowsUpdatedAt"), unit="s").date()
    snaps.append(dict(socrata_id=sid, title=m["name"], title_school_year=sy(y),
                      record_school_year_label="; ".join(sorted(d.school_year.dropna().unique())),
                      created=pd.to_datetime(m.get("createdAt"), unit="s").date(), rows_last_updated=upd,
                      n_schools=len(d), n_unlocated=int(d.ca.isna().sum()),
                      cps_total_students=int(d.student_count_total.sum()),
                      alt_reading_plus1=sy(y + 1)))
panel = pd.concat(panel, ignore_index=True)
# one sector per school across all years (the SY2016-17 profile has no `network` field, so a school
# that is ever in the Options network or typed Citywide-Option is treated as Options throughout)
opt = set(panel[(panel.network == "Options") | (panel.school_type == "Citywide-Option")].school_id)
panel["sector"] = [("Options / alternative" if s in opt else sector(t, None))
                   for s, t in zip(panel.school_id, panel.school_type)]
panel["ca_name"] = panel.ca.map(CAS)
pd.DataFrame(snaps).to_csv(TAB / "cps_snapshot_years.csv", index=False)
panel.drop(columns=["school_latitude", "school_longitude"]).to_csv(TAB / "cps_school_panel.csv", index=False)

# --------------------------------------------------------------------------- enrollment by area
cnt = ["student_count_total", "student_count_low_income", "student_count_english_learners",
       "student_count_hispanic"]


def agg(df, geo):
    g = df.groupby(["title_year", "level"])[cnt].sum().reset_index()
    tot = df.groupby("title_year")[cnt].sum().reset_index().assign(level="All levels")
    g = pd.concat([g, tot])
    n = df.groupby("title_year").school_id.nunique().rename("n_schools_all")
    g = g.merge(n, on="title_year")
    g.insert(0, "geo", geo)
    return g


areas = [agg(panel[panel.ca == c], CAS[c]) for c in CAS] + [agg(panel, "CPS (all schools)")]
enr = pd.concat(areas, ignore_index=True)
enr["school_year"] = enr.title_year.map(sy)
base = enr[enr.title_year == 2016].set_index(["geo", "level"]).student_count_total
enr["index_2016"] = [100 * v / base[(g, lv)] for g, lv, v in zip(enr.geo, enr.level, enr.student_count_total)]
for c in cnt[1:]:
    enr[c.replace("student_count_", "pct_")] = 100 * enr[c] / enr.student_count_total
enr.round(2).to_csv(TAB / "cps_enrollment_by_area.csv", index=False)
comp = enr[enr.level == "All levels"][["geo", "school_year", "title_year", "student_count_total", "pct_low_income",
                                       "pct_english_learners", "pct_hispanic"]]
# The SY1718 dataset's low-income counts are ~12 points lower district-wide than in the adjacent
# snapshots for the same schools (CPS 65.6% vs 77.9% and 78.7%): treated as a capture artefact.
comp["low_income_flag"] = np.where(comp.title_year == 2017, "anomalous snapshot - do not interpret", "")
comp.round(2).to_csv(TAB / "cps_composition_by_area.csv", index=False)

# Pilsen by sector
pil = panel[panel.ca == 31]
by_sector = pil.groupby(["title_year", "sector", "level"]).student_count_total.sum().unstack(["sector", "level"])
pilsen_sector = pil.groupby(["title_year", "sector"]).student_count_total.sum().unstack().fillna(0)

# --------------------------------------------------------------------------- children (ACS)
cen = pd.read_csv(TAB / "census_indicators_ca.csv")
cen = cen[cen.source.str.startswith("ACS") & cen.indicator.isin(["Under 18", "Total population"])]
rows = []
for (geo, yr, per), g in cen.groupby(["geo", "year", "period"]):
    g = g.set_index("indicator")
    P, mP = g.loc["Total population", ["value", "moe"]]
    s, ms = g.loc["Under 18", ["value", "moe"]] / 100
    kids = P * s
    moe = np.sqrt((s * mP) ** 2 + (P * ms) ** 2)  # first-order approximation (Census Bureau, 2020)
    rows.append(dict(geo=geo, acs_year=yr, acs_period=per, under18=round(kids), under18_moe90=round(moe),
                     under18_share=round(100 * s, 2)))
kids = pd.DataFrame(rows)
geo_map = {**{v: v for v in CAS.values()}, "City of Chicago": "CPS (all schools)"}
kids["enroll_geo"] = kids.geo.map(geo_map)
e_all = enr[enr.level == "All levels"].set_index(["geo", "title_year"]).student_count_total
out = []
for g in kids.enroll_geo.dropna().unique():
    k = kids[kids.enroll_geo == g].set_index("acs_year")
    k15, k22 = k.loc[2017], k.loc[2024]
    e16, e24 = e_all[(g, 2016)], e_all[(g, 2024)]
    ch = k22.under18 - k15.under18
    ch_moe = np.sqrt(k22.under18_moe90 ** 2 + k15.under18_moe90 ** 2)
    out.append(dict(geo=g, under18_acs2013_17=k15.under18, under18_acs2020_24=k22.under18,
                    under18_change_pct=round(100 * ch / k15.under18, 1),
                    under18_change_significant_90=bool(abs(ch) > ch_moe),
                    enroll_located_SY2016_17=e16, enroll_located_SY2024_25=e24,
                    enroll_change_pct=round(100 * (e24 / e16 - 1), 1),
                    enrolled_in_area_schools_per_100_resident_children_2016=round(100 * e16 / k15.under18, 1),
                    enrolled_in_area_schools_per_100_resident_children_2024=round(100 * e24 / k22.under18, 1)))
evk = pd.DataFrame(out)
evk.to_csv(TAB / "cps_enrollment_vs_children.csv", index=False)
kids.drop(columns="enroll_geo").to_csv(TAB / "cps_acs_children.csv", index=False)

# --------------------------------------------------------------------------- HS outcomes
metrics = {"graduation_5yr": "graduation_5_year_{w}_pct_year_{k}",
           "graduation_4yr": "graduation_4_year_{w}_pct_year_{k}",
           "freshman_on_track": "freshmen_on_track_{w}_pct_year_{k}",
           "college_enrollment": "college_enrollment_{w}_pct_year_{k}"}
pil_hs = sorted(panel[(panel.ca == 31) & (panel.level == "High school")].school_id.unique())
orec = []
for ry, d in reports.items():
    if ry == 2023:  # 2dn2-x66j duplicates the SY2022-23 report (progress_report_year 2022)
        continue
    for k in (1, 2):
        yr = d[f"other_metrics_year_{k}"].dropna().mode()
        if yr.empty:
            continue
        yr = int(yr.iloc[0])
        for _, r in d[d.school_id.isin(pil_hs)].iterrows():
            for mname, pat in metrics.items():
                col_s, col_c = pat.format(w="school", k=k), pat.format(w="cps", k=k)
                if col_s in d and pd.notna(r.get(col_s)):
                    orec.append(dict(school_id=r.school_id, school=r.long_name, metric=mname, year=yr,
                                     school_value=r[col_s], cps_value=r.get(col_c), report=f"SY{sy(ry)}",
                                     socrata_id=REPORTS[ry]))
            a = r.get(f"student_attendance_year_{k}_pct")
            if pd.notna(a):
                # the report's Student_Attendance_Avg_Pct is one all-grades district value, not a HS benchmark;
                # use the unweighted mean of non-Options CPS high schools for the same report-year instead
                hs = d[(d.primary_category == "HS") & (d.school_type != "Citywide-Option")]
                orec.append(dict(school_id=r.school_id, school=r.long_name, metric="attendance", year=yr,
                                 school_value=a, cps_value=round(hs[f"student_attendance_year_{k}_pct"].mean(), 1),
                                 report=f"SY{sy(ry)}", socrata_id=REPORTS[ry]))
# Juarez, older report cards
o1, _ = fetch("prc_1112", OLD["prc_1112"], rename=False)
o2, _ = fetch("hsprc_1213", OLD["hsprc_1213"], rename=False)
o3, _ = fetch("hspr_1314", OLD["hspr_1314"], rename=False)
j1, j2, j3 = (o[o.school_id == JUAREZ].iloc[0] for o in (o1, o2, o3))
old = [("graduation_5yr", 2011, j2["_5_year_cohort_graduation_rate_2011_percent"], "qemx-3d9f"),
       ("graduation_5yr", 2012, j3["_5_year_graduation_rate_percentage_2012"], "2m8w-izji"),
       ("graduation_5yr", 2013, j3["_5_year_graduation_rate_percentage_2013"], "2m8w-izji"),
       ("graduation_4yr", 2012, j3["_4_year_graduation_rate_percentage_2012"], "2m8w-izji"),
       ("graduation_4yr", 2013, j3["_4_year_graduation_rate_percentage_2013"], "2m8w-izji"),
       ("freshman_on_track", 2011, j2["freshman_on_track_to_graduate_2011_percent"], "qemx-3d9f"),
       ("freshman_on_track", 2012, j3["freshmen_on_track_rate_percentage_2012"], "2m8w-izji"),
       ("freshman_on_track", 2013, j3["freshmen_on_track_rate_percentage_2013"], "2m8w-izji"),
       ("college_enrollment", 2011, j2["college_enrollment_2011_percent"], "qemx-3d9f"),
       ("college_enrollment", 2012, j3["college_enrollment_rate_percentage_2012"], "2m8w-izji"),
       ("college_enrollment", 2013, j3["college_enrollment_rate_percentage_2013"], "2m8w-izji"),
       ("attendance", 2011, j2["student_attendance_2011_percent"], "qemx-3d9f"),
       ("attendance", 2012, j3["student_attendance_percentage_2012"], "2m8w-izji"),
       ("attendance", 2013, j3["student_attendance_percentage_2013"], "2m8w-izji")]
for mname, yr, v, s in old:
    orec.append(dict(school_id=JUAREZ, school=j3.name_of_school, metric=mname, year=yr, school_value=v,
                     cps_value=np.nan, report="older report card", socrata_id=s))
outc = pd.DataFrame(orec)
# where two reports give the same metric-year, keep the later report (latest revision)
outc = outc.sort_values("report").drop_duplicates(["school_id", "metric", "year"], keep="last")
outc = outc.sort_values(["school", "metric", "year"])
outc.to_csv(TAB / "cps_hs_outcomes.csv", index=False)

PLAN_J = {2011: 55.6, 2012: 68.0, 2013: 67.7, 2014: 74.0, 2015: 80.8, 2016: 80.9}
PLAN_C = {2011: 56.9, 2012: 59.3, 2013: 62.5, 2014: 66.3, 2015: 69.9, 2016: 73.5}
jg = outc[(outc.school_id == JUAREZ) & (outc.metric == "graduation_5yr")].set_index("year")
jgr = pd.DataFrame({"year": range(2011, 2024)})
jgr["juarez_5yr_portal"] = jgr.year.map(jg.school_value)
jgr["cps_5yr_portal"] = jgr.year.map(jg.cps_value)
jgr["juarez_5yr_plan"] = jgr.year.map(PLAN_J)
jgr["cps_5yr_plan"] = jgr.year.map(PLAN_C)
j4 = outc[(outc.school_id == JUAREZ) & (outc.metric == "graduation_4yr")].set_index("year")
jgr["juarez_4yr_portal"] = jgr.year.map(j4.school_value)
jgr["cps_4yr_portal"] = jgr.year.map(j4.cps_value)
jgr.to_csv(TAB / "cps_juarez_graduation.csv", index=False)

# --------------------------------------------------------------------------- target check
pe = panel[panel.ca == 31]
plan_named = pe[pe.sector == "District neighborhood"]  # the 11 district schools mapped on plan p.53/54
tc = []
for label, df in [("All CPS schools located in CA 31", pe), ("District neighborhood schools in CA 31", plan_named),
                  ("Elementary (ES/MS) schools in CA 31", pe[pe.level == "Elementary"]),
                  ("District neighborhood elementary in CA 31", plan_named[plan_named.level == "Elementary"])]:
    s = df.groupby("title_year").student_count_total.sum()
    for yr5, alt in [(2022, "title-year reading"), (2021, "+1-year reading (title SY2021-22 = autumn 2022)")]:
        tc.append(dict(universe=label, reading=alt, baseline=f"SY{sy(2016)} (title)", baseline_enrollment=s[2016],
                       year5=f"SY{sy(yr5)} (title)", year5_enrollment=s[yr5],
                       change_pct=round(100 * (s[yr5] / s[2016] - 1), 1), target_pct=20.0,
                       latest=f"SY{sy(2024)} (title)", latest_enrollment=s[2024],
                       change_to_latest_pct=round(100 * (s[2024] / s[2016] - 1), 1)))
tc = pd.DataFrame(tc)
tc.to_csv(TAB / "cps_target_check.csv", index=False)

# --------------------------------------------------------------------------- verification table
el16 = plan_named[(plan_named.title_year == 2016) & (plan_named.level == "Elementary")].student_count_total.sum()
all16 = plan_named[plan_named.title_year == 2016].student_count_total.sum()
el_all16 = pe[(pe.title_year == 2016) & (pe.level == "Elementary")].student_count_total.sum()
P = "City of Chicago Data Portal, CPS School Profile Information SY1617 (8i6r-et8s)"
G = "City of Chicago Data Portal, CPS School Progress Reports SY1617 (cp7s-7gxg)"
ver = [
    dict(indicator="Total yearly enrollment, Pilsen public schools, 2005", plan_value="6,534", plan_page=52,
         recomputed="n/a", status="Not verifiable",
         note="No school-level enrollment for 2005 is published on the City portal (earliest profile dataset is "
              "SY2016-17); CPS's historical enrollment files are on cps.edu, which was not reachable.",
         primary_source="CPS, 2005-2016 enrollment (per plan); not on data portal"),
    dict(indicator="Total yearly enrollment, Pilsen public schools, 2016", plan_value="4,618", plan_page=52,
         recomputed=f"{all16:,} (11 district schools incl. Juarez); {el16:,} (10 district elementary); "
                    f"{el_all16:,} (all elementary incl. charter)",
         status="Not reproduced",
         note="No portal universe reproduces 4,618. 6,534->4,618 is exactly -29.3%, i.e. the plan's 'elementary "
              "declined 29%', so the chart appears to be elementary-only; our 10 district elementary schools give "
              f"{el16:,} ({100 * (el16 / 4618 - 1):+.1f}%). Differences may reflect pre-K inclusion, count date "
              "(20th day vs. profile refresh) or school list.", primary_source=P),
    dict(indicator="Elementary enrollment change 2005-2016", plan_value="-29%", plan_page=52, recomputed="n/a",
         status="Not verifiable", note="2005 baseline not available on the portal. Internally consistent with "
                                       "6,534->4,618 (-29.3%).", primary_source="CPS (per plan)"),
]
for y in range(2011, 2017):
    pv, rv = PLAN_J[y], jg.school_value.get(y, np.nan)
    if pd.isna(rv):
        st, nt = "Not verifiable", "SY2014-15 progress report (class of 2014) is not published on the portal."
    elif abs(pv - rv) <= 0.15:
        st, nt = "Confirmed", ""
    else:
        st, nt = "Not reproduced", (f"Portal value differs by {rv - pv:+.1f} pp. The portal holds the rate as first "
                                    "published in the 2012-13/2013-14 report cards; CPS later re-issued cohort rates "
                                    "after its 2015 dropout-coding audit, and the plan's (lower) values are consistent "
                                    "with that revised vintage, which is not on the portal.")
    ver.append(dict(indicator=f"Juarez 5-year cohort graduation rate, class of {y}", plan_value=f"{pv}%",
                    plan_page=52, recomputed="n/a" if pd.isna(rv) else f"{rv}%", status=st, note=nt,
                    primary_source=f"City of Chicago Data Portal, CPS report card ({jg.socrata_id.get(y, 'n/a')})"))
for y in range(2011, 2017):
    pv, rv = PLAN_C[y], jg.cps_value.get(y, np.nan)
    if pd.isna(rv):
        st, nt = "Not verifiable", "District averages are not included in the 2011-2014 report-card datasets."
    else:
        st, nt = ("Confirmed", "") if abs(pv - rv) <= 0.15 else ("Corrected", f"{rv - pv:+.1f} pp")
    ver.append(dict(indicator=f"CPS 5-year cohort graduation rate, class of {y}", plan_value=f"{pv}%", plan_page=52,
                    recomputed="n/a" if pd.isna(rv) else f"{rv}%", status=st, note=nt, primary_source=G))
d_portal = jg.school_value[2016] - jg.school_value[2011]
ver.append(dict(indicator="Juarez graduation rate change 2011-2016", plan_value="+25 pp", plan_page=52,
                recomputed=f"{d_portal:+.1f} pp", status="Confirmed",
                note=f"Plan chart implies {80.9 - 55.6:+.1f} pp; portal vintages give {d_portal:+.1f} pp, which also "
                     "rounds to 25.", primary_source="9xs2-f89t / qemx-3d9f / cp7s-7gxg"))
t_row = tc[(tc.universe == "All CPS schools located in CA 31") & (tc.reading == "title-year reading")].iloc[0]
t_row2 = tc[(tc.universe == "District neighborhood schools in CA 31") & (tc.reading == "title-year reading")].iloc[0]
ver.append(dict(indicator="Target: +20% enrollment at Pilsen schools by Year 5 (Strategy 1, Action 1.2)",
                plan_value="+20%", plan_page=56,
                recomputed=f"{t_row.change_pct:+.1f}% all CA-31 schools; {t_row2.change_pct:+.1f}% district "
                           f"neighborhood schools (SY2016-17 -> SY2022-23)",
                status="Not met", note=f"Through SY2024-25: {t_row.change_to_latest_pct:+.1f}% (all) / "
                                       f"{t_row2.change_to_latest_pct:+.1f}% (district neighborhood). Robust to the +1-year "
                                       "reading (see cps_target_check.csv).",
                primary_source="CPS School Profile Information SY1617-SY2425"))
ver = pd.DataFrame(ver)
ver.to_csv(TAB / "cps_verification_2017.csv", index=False)

# --------------------------------------------------------------------------- figures
GEOS = list(CAS.values()) + ["CPS (all schools)"]


def gcol(g):
    return PILSEN if "Pilsen" in g else CHICAGO if "CPS" in g else PEER


# E1 enrollment index
fig, ax = plt.subplots(figsize=(7, 3.9))
e = enr[enr.level == "All levels"]
ends = []
for g in GEOS:
    s = e[e.geo == g].sort_values("title_year")
    lw, z = (2.4, 5) if ("Pilsen" in g or "CPS" in g) else (1.1, 3)
    ax.plot(s.title_year, s.index_2016, color=gcol(g), lw=lw, zorder=z, alpha=1 if lw > 2 else .75,
            marker="o", ms=3 if lw > 2 else 0)
    ends.append([s.index_2016.iloc[-1], f"{short(g) if 'CPS' not in g else 'CPS total'}  {s.index_2016.iloc[-1]:.0f}", gcol(g)])
ends.sort(key=lambda x: x[0])
ypos = []
for v, _, _ in ends:  # de-overlap end labels
    y = v if not ypos else max(v, ypos[-1] + 3.6)
    ypos.append(y)
for (v, lab, c), y in zip(ends, ypos):
    ax.text(2024.25, y, lab, color=c, va="center", fontsize=7.5)
ax.axhline(100, color=BASE, lw=.8, zorder=1)
ax.axvline(2019, color=BASE, lw=.8, ls=":")
ax.text(2019.08, 66, "no SY2019-20\nprofile dataset", color=INK2, fontsize=6.5, ha="left", va="bottom")
ax.set_xlim(2015.8, 2026.0)
ax.set_xticks(sorted(PROFILES))
ax.set_xticklabels([sy(y) for y in sorted(PROFILES)], fontsize=7.5)
ax.set_ylabel("Enrollment index (SY2016-17 = 100)")
title(ax, "Enrollment at schools located in Pilsen fell faster than in CPS overall",
      "Students enrolled in CPS schools (district, charter, options) located in each community area; school-year title of the portal dataset")
save(fig, "E1_enrollment_index", SRC)

# E2 Pilsen enrollment by sector, stacked bars
order = ["District neighborhood", "District choice / specialty", "Charter / contract", "Options / alternative", "Unknown"]
cols = {"District neighborhood": PILSEN, "District choice / specialty": VIOLET, "Charter / contract": YELLOW,
        "Options / alternative": MAGENTA, "Unknown": BASE}
lvl = pil.groupby(["title_year", "level"]).student_count_total.sum().unstack()
ps = pilsen_sector.reindex(columns=[c for c in order if c in pilsen_sector.columns])
fig, ax = plt.subplots(figsize=(7, 3.8))
x = np.arange(len(ps))
bottom = np.zeros(len(ps))
for c in ps.columns:
    ax.bar(x, ps[c].values, bottom=bottom, color=cols[c], width=.62, label=c)
    bottom += ps[c].values
for xi, t, es in zip(x, bottom, lvl["Elementary"].values):
    ax.text(xi, t + 80, f"{t:,.0f}", ha="center", fontsize=7.5, color=INK)
ax.set_xticks(x)
ax.set_xticklabels([sy(y) for y in ps.index], fontsize=7.5)
ax.yaxis.set_major_formatter(mtick.StrMethodFormatter("{x:,.0f}"))
ax.set_ylim(0, bottom.max() * 1.22)
ax.legend(ncol=3, fontsize=7, loc="upper right", handlelength=1)
title(ax, "Students enrolled in CPS schools located in Pilsen, by sector",
      "All grades in the profile counts; SY2019-20 has no profile dataset on the portal")
save(fig, "E2_pilsen_enrollment_by_sector", SRC)

# E3 Juarez graduation
fig, ax = plt.subplots(figsize=(7, 3.8))
jj = cc = jgr  # NaN years (2014, 2019) break the lines instead of being interpolated
ax.plot(jj.year, jj.juarez_5yr_portal, color=PILSEN, lw=2.4, marker="o", ms=3.5, label="Juarez (portal)")
ax.plot(cc.year, cc.cps_5yr_portal, color=CHICAGO, lw=2.4, marker="o", ms=3.5, label="CPS (portal)")
pj = jgr.dropna(subset=["juarez_5yr_plan"])
ax.scatter(pj.year, pj.juarez_5yr_plan, facecolor="white", edgecolor=PILSEN, s=22, zorder=6, label="Juarez (2017 plan, p.52)")
ax.scatter(pj.year, pj.cps_5yr_plan, facecolor="white", edgecolor=CHICAGO, s=22, zorder=6, label="CPS (2017 plan, p.52)")
ax.axvspan(2010.6, 2016.4, color=BASE, alpha=.15, lw=0)
ax.text(2010.75, 92, "2017 plan period", fontsize=7, color=INK2)
for yv in (2011, 2016, 2023):
    v = jgr.set_index("year").juarez_5yr_portal.get(yv)
    if pd.notna(v):
        if yv == 2011:
            ax.text(2011.2, v - 4.5, f"{v:.1f}", color=PILSEN, ha="left", fontsize=7.5)
        else:
            ax.text(yv, v + 2.3, f"{v:.1f}", color=PILSEN, ha="center", fontsize=7.5)
v = jgr.set_index("year").cps_5yr_portal.get(2023)
ax.text(2023.2, v - 3, f"{v:.1f}", color=CHICAGO, fontsize=7.5)
ax.set_ylim(40, 96)
ax.set_xlim(2010.5, 2023.9)
ax.set_xticks(range(2011, 2024))
ax.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
ax.legend(ncol=2, fontsize=7, loc="lower right")
ax.set_xlabel("Graduating cohort (class of)")
title(ax, "Juarez's 5-year graduation rate rose 25 points in 2011-16, then moved with CPS",
      "5-year cohort graduation rate; no portal value for 2014 and 2019 (reports not published)")
save(fig, "E3_juarez_graduation", SRC)

# E4 composition: Pilsen vs CPS, three small panels
fig, axs = plt.subplots(1, 3, figsize=(7, 2.7), sharey=False)
for ax, (c, lab) in zip(axs, [("pct_low_income", "Low-income"), ("pct_english_learners", "English learners"),
                               ("pct_hispanic", "Hispanic")]):
    for g in GEOS:
        s = comp[comp.geo == g].sort_values("title_year")
        if c == "pct_low_income":
            s = s[s.title_year != 2017]
        if "Pilsen" in g or "CPS" in g:
            ax.plot(s.title_year, s[c], color=gcol(g), lw=2.2, marker="o", ms=2.5)
            ax.text(s.title_year.iloc[-1] + .3, s[c].iloc[-1], f"{s[c].iloc[-1]:.0f}%", color=gcol(g),
                    fontsize=7, va="center")
        else:
            ax.plot(s.title_year, s[c], color=PEER, lw=.8, alpha=.5)
    ax.set_title(lab, loc="left", fontsize=8.5, color=INK, fontweight="semibold")
    ax.set_xticks([2016, 2020, 2024])
    ax.set_xticklabels(["16-17", "20-21", "24-25"], fontsize=7)
    ax.set_xlim(2015.6, 2026.2)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
axs[0].set_ylim(40, 100)
axs[1].set_ylim(0, 60)
axs[2].set_ylim(0, 100)
fig.text(0, 1.06, "Student composition: schools in Pilsen (blue) vs CPS (orange); peer areas in green",
         fontsize=10, fontweight="semibold", color=INK, transform=fig.transFigure)
fig.text(0, 1.0, "Share of enrolled students; school-year title of the portal dataset; low-income SY2017-18 omitted (anomalous)", fontsize=7.5, color=INK2,
         transform=fig.transFigure)
fig.tight_layout()
save(fig, "E4_composition", SRC)

# --------------------------------------------------------------------------- console summary
print(pd.DataFrame(snaps)[["title_school_year", "record_school_year_label", "rows_last_updated", "cps_total_students"]])
print(enr[(enr.geo.str.contains("Pilsen|CPS"))].pivot_table(index="title_year", columns=["geo", "level"],
                                                            values="student_count_total"))
print(pilsen_sector)
print(evk.T)
print(tc)
print(jgr)
print(ver[["indicator", "plan_value", "recomputed", "status"]].to_string())
