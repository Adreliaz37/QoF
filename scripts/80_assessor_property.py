"""
Property, assessment & tax module - Lower West Side / Pilsen (Chicago Community Area 31) vs. peer
community areas (30 South Lawndale, 28 Near West Side, 60 Bridgeport, 59 McKinley Park,
58 Brighton Park) and the City of Chicago, 2010-2025 (+2026 partial).

DATA (Cook County Open Data, https://datacatalog.cookcountyil.gov, Socrata SODA API).
Only *filtered* pulls are made (City-of-Chicago townships 70-77, residential classes 2xx, or the
assessor neighbourhoods / PIN prefixes that cover the study area) and every pull is cached as a
gzip CSV in data/raw/assessor/ (each < 80 MB). Server-side $group aggregates are used wherever a
median is not needed.
  nj4t-kc8j  Assessor - Parcel Universe (Historical): PIN10 -> Chicago community area (field
             chicago_community_area_num, populated for tax years 2018+), stock counts 2018+.
  wvhk-k5uv  Assessor - Parcel Sales (deeds / MyDec; 1999-present).
  uzyt-m557  Assessor - Assessed Values (mailed / certified / Board of Review AV by PIN-year).
  x54s-btds  Assessor - Residential Single and Multi-Family Improvement Characteristics.
  3r7i-mrz4  Assessor - Residential Condominium Unit Characteristics.
  a536-gjbq  Assessor [Archived] - Residential Exemption Amounts (tax-code level, 2010-2019).
  epxa-9ihc, 9br9-dhca, nk2q-7kjv  Cook County Recorder - Foreclosures (lis pendens) 2011-03/2015.
  55ju-2fs9  Treasurer - Annual Tax Sale (2011-2014).

GEOGRAPHY. Unit = PIN (14-digit Property Index Number). Each PIN is assigned to a community area
(CA) through its PIN10 (area-subarea-block-parcel; condominium unit PINs share the PIN10 of their
building lot) using the Assessor's own CA attribute for tax years 2018-2026 (modal CA if a PIN10
ever changed). PINs whose PIN10 no longer exists in 2018+ (e.g. retired by a later division) fall
back to the modal CA of their 7-digit tax block (area-subarea-block). "Chicago" = all PINs in
CAs 1-77 (the city's eight townships 70-77 are pulled; the small areas of the city that lie in
suburban townships, e.g. O'Hare, are excluded; they contain very few residential sales).

CLASSES (CCAO 2-class residential): single-family = 202-210, 234, 278 (one-story to 2-story
houses, townhouse-style 210, split level 234, large 278); two-to-six flats = 211 (apartment
building 2-6 units, up to 62 yrs) and 212 (mixed use commercial/residential <= 6 units);
condominium = 299 (unit PIN; parking-space and common-area PINs removed using the condo
characteristics flags).

ARM'S-LENGTH FILTER (sales). A sale is kept when ALL hold: sale_filter_less_than_10k = False,
sale_filter_deed_type = False (drops quit-claim, executor, "other" deeds etc. per CCAO),
sale_filter_same_sale_within_365 = False (drops repeat transfers of the same PIN within a year),
is_multisale = False and num_parcels_sale <= 1 (drops multi-PIN portfolio deeds whose price is
not attributable to one PIN), and the PIN is not a condo parking/common-area PIN. Sensitivity:
additionally drop sales with a lender/government/sheriff seller ("distressed" REO sales).

REAL DOLLARS. CPI-U, U.S. city average, annual average (BLS series CUUR0000SA0); 2024 dollars.
2025 and 2026 use the 2024 index (i.e. are left nominal) - flagged in tables.

STATISTICS. Medians with nonparametric bootstrap 95% percentile CIs (B = 2,000 resamples,
seed 2026). Cells with n < 20 sales are suppressed (estimate set to NaN, n kept). Ratio study
(IAAO 2013 Standard on Ratio Studies): ratio = 10 x certified AV (residential level of
assessment 10%) / sale price for arm's-length sales of the same tax year; median ratio, COD and
PRD with bootstrap CIs.

OUTPUTS  outputs/tables/property_*.csv, outputs/figures/R1_*..R4_* (.svg + .png).
Run:     python3 scripts/80_assessor_property.py   (from repo root; needs internet on first run)
"""
import io
import json
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/assessor"; RAW.mkdir(parents=True, exist_ok=True)
TAB = ROOT / "outputs/tables"; TAB.mkdir(parents=True, exist_ok=True)
BASE_URL = "https://datacatalog.cookcountyil.gov/resource/{}.csv"

STUDY = {31: "Lower West Side (Pilsen)", 30: "South Lawndale (Little Village)", 28: "Near West Side",
         60: "Bridgeport", 59: "McKinley Park", 58: "Brighton Park"}
CHI = "City of Chicago"
GEOS = list(STUDY.values()) + [CHI]
CHI_TWP = ("70", "71", "72", "73", "74", "75", "76", "77")
TWP_IN = "(" + ",".join(f"'{t}'" for t in CHI_TWP) + ")"
YEARS = list(range(2010, 2027))

CPI = {2010: 218.056, 2011: 224.939, 2012: 229.594, 2013: 232.957, 2014: 236.736, 2015: 237.017,
       2016: 240.007, 2017: 245.120, 2018: 251.107, 2019: 255.657, 2020: 258.811, 2021: 270.970,
       2022: 292.655, 2023: 304.702, 2024: 313.689}
CPI[2025] = CPI[2026] = CPI[2024]     # no full-year index available -> kept at 2024 (flagged)

SF_CLASSES = {"202", "203", "204", "205", "206", "207", "208", "209", "210", "234", "278"}
FLAT_CLASSES = {"211", "212"}
CONDO_CLASSES = {"299"}
MIN_N = 20
B_BOOT = 2000
RNG = np.random.default_rng(2026)


# ----------------------------------------------------------------------------------- fetching
def soda(dsid, params, cache, page=50000, order=None):
    """Paged SODA CSV pull, cached as gzip CSV in data/raw/assessor/."""
    path = RAW / cache
    if path.exists():
        return pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[""])
    frames, off = [], 0
    while True:
        p = dict(params); p["$limit"] = page; p["$offset"] = off
        if order: p["$order"] = order
        for attempt in range(6):
            try:
                r = requests.get(BASE_URL.format(dsid), params=p, timeout=900)
                r.raise_for_status(); break
            except Exception as e:  # noqa: BLE001
                print("  retry", dsid, attempt, str(e)[:120]); time.sleep(10 * (attempt + 1))
        else:
            raise RuntimeError(f"failed {dsid} {p}")
        df = pd.read_csv(io.StringIO(r.text), dtype=str, keep_default_na=False, na_values=[""])
        frames.append(df); print(f"  {cache}: +{len(df)} (offset {off})", flush=True)
        if len(df) < page:
            break
        off += page
    out = pd.concat(frames, ignore_index=True)
    out.to_csv(path, index=False, compression="gzip")
    return out


def fetch_all():
    d = {}
    # 1. PIN10 -> community area (Assessor attribute, tax years 2018+), all of Chicago
    d["pin10"] = soda("nj4t-kc8j", {
        "$select": "pin10, chicago_community_area_num as ca, count(*) as n_rows",
        "$where": "year >= '2018' AND chicago_community_area_num IS NOT NULL",
        "$group": "pin10, chicago_community_area_num"}, "pin10_ca_chicago_2018_2026.csv.gz",
        page=100000, order="pin10, ca")
    # 2. stock by CA x class x year, 2018+ (server-side aggregate)
    d["stock_univ"] = soda("nj4t-kc8j", {
        "$select": "year, chicago_community_area_num as ca, class, count(*) as n",
        "$where": "year >= '2018' AND chicago_community_area_num IS NOT NULL",
        "$group": "year, chicago_community_area_num, class"}, "universe_counts_ca_class_year.csv.gz",
        order="year, ca, class")
    # 3. study-area assessor neighbourhoods (for AV pulls)
    nb = soda("nj4t-kc8j", {
        "$select": "chicago_community_area_num as ca, nbhd_code, count(*) as n",
        "$where": "year >= '2018' AND chicago_community_area_num IN ('31','30','28','60','59','58')",
        "$group": "chicago_community_area_num, nbhd_code"}, "study_nbhd_codes.csv.gz", order="ca, nbhd_code")
    d["nbhd"] = nb
    nbhds = sorted(set(nb["nbhd_code"].dropna()))
    nb_in = "(" + ",".join(f"'{x}'" for x in nbhds) + ")"
    # 4. residential sales, Chicago townships, by sale year
    sales = []
    for y in YEARS:
        sales.append(soda("wvhk-k5uv", {
            "$select": "pin, class, sale_date, sale_price, doc_no, deed_type, is_multisale, num_parcels_sale,"
                       " sale_filter_same_sale_within_365, sale_filter_less_than_10k, sale_filter_deed_type,"
                       " seller_name, buyer_name",
            "$where": f"township_code IN {TWP_IN} AND class like '2%' AND "
                      f"sale_date >= '{y}-01-01T00:00:00' AND sale_date < '{y + 1}-01-01T00:00:00'"},
            f"sales_chi_res_{y}.csv.gz", order="pin, doc_no"))
    d["sales"] = pd.concat(sales, ignore_index=True)
    # 5. assessed values, study-area neighbourhoods, residential classes
    av = []
    for y in YEARS:
        av.append(soda("uzyt-m557", {
            "$select": "pin, year, class, nbhd, mailed_tot, certified_tot, board_tot",
            "$where": f"year = '{y}' AND nbhd IN {nb_in} AND class like '2%'"},
            f"av_study_nbhds_{y}.csv.gz", order="pin"))
    d["av"] = pd.concat(av, ignore_index=True)
    # 6. Chicago-wide PIN counts by class & year (server-side), for the 2-6 flat stock
    d["av_counts_chi"] = soda("uzyt-m557", {
        "$select": "year, class, count(*) as n",
        "$where": f"year >= '2010' AND township_code IN {TWP_IN} AND class IN ('211','212','299','202','203','204','205','206','207','208','209','210','234','278')",
        "$group": "year, class"}, "av_counts_chicago_class_year.csv.gz", order="year, class")
    # 7. improvement characteristics (latest full year), Chicago townships
    d["chars"] = soda("x54s-btds", {
        "$select": "pin, card, class, char_yrblt, char_bldg_sf, char_apts",
        "$where": f"year = '2025' AND township_code IN {TWP_IN}"}, "chars_sf_mf_chicago_2025.csv.gz",
        page=100000, order="pin, card")
    d["condo"] = soda("3r7i-mrz4", {
        "$select": "pin, pin10, char_yrblt, char_unit_sf, char_building_pins, is_parking_space, is_common_area",
        "$where": f"year = '2025' AND township_code IN {TWP_IN}"}, "chars_condo_chicago_2025.csv.gz",
        page=100000, order="pin")
    d["condo_flag"] = soda("3r7i-mrz4", {
        "$select": "pin, count(*) as n",
        "$where": f"township_code IN {TWP_IN} AND (is_parking_space = true OR is_common_area = true)",
        "$group": "pin"}, "condo_parking_common_pins_chicago.csv.gz", page=100000, order="pin")
    # 8. foreclosure filings (Recorder) and annual tax sale - Chicago PIN areas only
    areas = sorted(set(d["pin10"]["pin10"].str[:2]))
    like = " OR ".join(f"pin like '{a}-%'" for a in areas)
    d["fc"] = pd.concat([
        soda("epxa-9ihc", {"$select": "pin, doc_type as document_type, recorded_date", "$where": like},
             "foreclosures_2011.csv.gz", order="pin"),
        soda("9br9-dhca", {"$select": "pin, doc_type as document_type, recorded_date", "$where": like},
             "foreclosures_2012.csv.gz", order="pin"),
        soda("nk2q-7kjv", {"$select": "pin, document_type, recorded_date", "$where": like},
             "foreclosures_2013_2015q1.csv.gz", order="pin")], ignore_index=True)
    d["taxsale"] = soda("55ju-2fs9", {
        "$select": "tax_sale_year, pin, classification, sold_at_sale, total_tax_and_penalty_amount_offered",
        "$where": like}, "annual_tax_sale_2011_2014.csv.gz", order="pin, tax_sale_year")
    # 9. exemptions: archived tax-code table, tax codes touching the study area (2019 universe)
    tc = soda("nj4t-kc8j", {
        "$select": "chicago_community_area_num as ca, tax_code, count(*) as n",
        "$where": "year = '2019' AND chicago_community_area_num IS NOT NULL",
        "$group": "chicago_community_area_num, tax_code"}, "taxcode_ca_2019.csv.gz", order="ca, tax_code")
    d["taxcode"] = tc
    stc = sorted(set(tc.loc[tc["ca"].astype(int).isin(STUDY), "tax_code"]))
    d["exe"] = soda("a536-gjbq", {
        "$select": "cl_txcd, tax_year, pins, total_exempt_eav, ho_c, hs_c, sf_c, suppression_flag",
        "$where": "cl_txcd IN (" + ",".join(f"'{t}'" for t in stc) + ")"},
        "exemptions_taxcode_study.csv.gz", order="cl_txcd, tax_year")
    return d


if __name__ == "__main__" and "--fetch-only" in sys.argv:
    fetch_all(); sys.exit(0)
