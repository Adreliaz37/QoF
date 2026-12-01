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
def soda(dsid, params, cache, page=50000, order=None, post=None):
    """Paged SODA CSV pull, cached as gzip CSV in data/raw/assessor/ (optional post-processing)."""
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
    if post is not None:
        out = post(out)
    out.to_csv(path, index=False, compression="gzip")
    return out


def fetch_all():
    d = {}
    # 1. PIN10 -> community area (Assessor attribute, tax years 2018+), all of Chicago
    # (ungrouped pulls of three tax years, de-duplicated locally: grouped queries time out)
    p10 = []
    for y in (2018, 2022, 2026):
        p10.append(soda("nj4t-kc8j", {
            "$select": "pin10, chicago_community_area_num as ca",
            "$where": f"year = {y} AND chicago_community_area_num IS NOT NULL"},
            f"pin10_ca_chicago_{y}.csv.gz", order="pin",
            post=lambda df: df.groupby(["pin10", "ca"]).size().rename("n_rows").reset_index()))
    d["pin10"] = (pd.concat(p10).assign(n_rows=lambda x: x["n_rows"].astype(int))
                  .groupby(["pin10", "ca"], as_index=False)["n_rows"].sum())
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


# ----------------------------------------------------------------------------------- helpers
def boot_median(x, B=B_BOOT, rng=RNG):
    """Median with percentile bootstrap 95% CI. Returns (median, lo, hi)."""
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    n = len(x)
    if n == 0:
        return np.nan, np.nan, np.nan
    med = float(np.median(x))
    if n < MIN_N:
        return med, np.nan, np.nan
    meds = np.empty(B)
    step = max(1, int(4e7 // n))           # chunk resamples to bound memory
    for i in range(0, B, step):
        k = min(step, B - i)
        meds[i:i + k] = np.median(x[rng.integers(0, n, size=(k, n))], axis=1)
    lo, hi = np.percentile(meds, [2.5, 97.5])
    return med, float(lo), float(hi)


def wilson(k, n, z=1.96):
    if n == 0:
        return np.nan, np.nan, np.nan
    p = k / n; den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return p, c - h, c + h


def tf(s):
    return s.astype(str).str.lower().isin(["true", "1", "t"])


def class_group(c):
    c = str(c)
    if c in SF_CLASSES: return "Single-family"
    if c in FLAT_CLASSES: return "2-6 flat"
    if c in CONDO_CLASSES: return "Condominium"
    return "Other residential"


def build_ca_lookup(pin10):
    p = pin10.copy(); p["n_rows"] = p["n_rows"].astype(int); p["ca"] = p["ca"].astype(float).astype(int)
    p = p.sort_values(["pin10", "n_rows"], ascending=[True, False])
    multi = p.duplicated("pin10", keep=False).sum()
    m10 = p.drop_duplicates("pin10").set_index("pin10")["ca"]
    blk = m10.reset_index().assign(b=lambda d: d["pin10"].str[:7])
    m7 = blk.groupby("b")["ca"].agg(lambda s: s.value_counts().index[0])
    print(f"PIN10 lookup: {len(m10):,} PIN10s ({multi:,} rows in PIN10s with >1 CA, modal CA used); "
          f"{len(m7):,} tax blocks")
    return m10, m7


def assign_ca(pins, m10, m7):
    p = pins.astype(str).str.replace("-", "", regex=False).str.zfill(14)
    ca = p.str[:10].map(m10)
    how = np.where(ca.notna(), "pin10", None)
    fb = ca.isna()
    ca[fb] = p[fb].str[:7].map(m7)
    how = np.where(fb & ca.notna(), "block7", how)
    return ca, pd.Series(how, index=pins.index)


def geo_rows(df, ca_col="ca"):
    """Yield (geo name, sub-frame) for the six study CAs and Chicago (all CAs 1-77)."""
    for k, v in STUDY.items():
        yield v, df[df[ca_col] == k]
    yield CHI, df[df[ca_col].between(1, 77)]


DISTRESSED = re.compile(r"\bBANK\b|BANCORP|MORTGAGE|FEDERAL NATIONAL|FANNIE|FREDDIE|FEDERAL HOME LOAN|"
                        r"SECRETARY OF HOUSING|\bHUD\b|HOUSING AND URBAN|SHERIFF|JUDICIAL SALE|SAVINGS|"
                        r"CREDIT UNION|LOAN SERVIC|NATIONAL ASSOCIATION|\bN\.?A\.?$|WELLS FARGO|DEUTSCHE|"
                        r"\bMERS\b|VETERANS AFFAIRS|SECRETARY OF VETERANS|CITIMORTGAGE|NATIONSTAR|OCWEN")
CORP_BUYER = re.compile(r"\bL\.?L\.?C\b|\bINC\b|\bCORP|\bL\.?P\.?$|\bLTD\b|\bCOMPANY\b|HOLDINGS?\b|PROPERTIES|"
                        r"INVEST|CAPITAL|REALTY|DEVELOPMENT|\bGROUP\b|VENTURES?\b|PARTNERS|ENTERPRISES?|"
                        r"\bFUND\b|MANAGEMENT|\bHOMES\b")


# ----------------------------------------------------------------------------------- analysis
def prep_sales(d, m10, m7):
    s = d["sales"].copy()
    s["date"] = pd.to_datetime(s["sale_date"].str[:10], errors="coerce")
    s["yr"] = s["date"].dt.year
    s["price"] = pd.to_numeric(s["sale_price"], errors="coerce")
    s["cls"] = s["class"].astype(str).str.strip()
    s["grp"] = s["cls"].map(class_group)
    s["ca"], s["ca_how"] = assign_ca(s["pin"], m10, m7)
    s["pin"] = s["pin"].astype(str).str.zfill(14)
    park = set(d["condo_flag"]["pin"].astype(str).str.zfill(14))
    s["is_parking"] = s["pin"].isin(park)
    nparc = pd.to_numeric(s["num_parcels_sale"], errors="coerce").fillna(1)
    s["arms"] = (~tf(s["sale_filter_less_than_10k"]) & ~tf(s["sale_filter_deed_type"]) &
                 ~tf(s["sale_filter_same_sale_within_365"]) & ~tf(s["is_multisale"]) & (nparc <= 1) &
                 ~s["is_parking"] & s["price"].notna())
    s["distressed"] = s["seller_name"].fillna("").str.upper().str.contains(DISTRESSED)
    bn = s["buyer_name"].fillna("").str.strip().str.upper()
    s["buyer_known"] = ~bn.isin(["", "UNKNOWN"])
    s["corp_buyer"] = s["buyer_name"].fillna("").str.upper().str.contains(CORP_BUYER)
    s["real_price"] = s["price"] * CPI[2024] / s["yr"].map(CPI)
    return s


def sales_tables(s, chars, condo):
    rows, filt = [], []
    for g, sub in geo_rows(s):
        for y in YEARS:
            sy = sub[sub["yr"] == y]
            filt.append(dict(geo=g, year=y, deeds_res_classes=len(sy),
                             arms_length=int(sy["arms"].sum()),
                             arms_sf_flat_condo=int((sy["arms"] & sy["grp"].isin(
                                 ["Single-family", "2-6 flat", "Condominium"])).sum()),
                             unmapped_block_fallback=int((sy["ca_how"] == "block7").sum())))
            for grp in ["Single-family", "2-6 flat", "Condominium", "All (SF + 2-6 flat + condo)"]:
                base = sy[sy["arms"]]
                base = base[base["grp"] == grp] if not grp.startswith("All") else \
                    base[base["grp"].isin(["Single-family", "2-6 flat", "Condominium"])]
                for variant, b in (("arms_length", base), ("arms_length_excl_distressed", base[~base["distressed"]])):
                    n = len(b)
                    med, lo, hi = boot_median(b["price"].values)
                    rmed, rlo, rhi = boot_median(b["real_price"].values)
                    sup = n < MIN_N
                    rows.append(dict(geo=g, year=y, class_group=grp, filter=variant, n_sales=n,
                                     median_nominal=np.nan if sup else med, ci_lo_nominal=lo, ci_hi_nominal=hi,
                                     median_2024usd=np.nan if sup else rmed, ci_lo_2024usd=rlo,
                                     ci_hi_2024usd=rhi, suppressed_n_lt_20=sup,
                                     cpi_note="2024 CPI used (nominal)" if y >= 2025 else "",
                                     partial_year=(y == 2026)))
    med = pd.DataFrame(rows); filt = pd.DataFrame(filt)
    # price per square foot (single-family & 2-6 flats: building sf from 2025 characteristics,
    # single-card PINs only; condos: unit sf where recorded)
    ch = chars.copy(); ch["pin"] = ch["pin"].astype(str).str.zfill(14)
    ch["sf"] = pd.to_numeric(ch["char_bldg_sf"], errors="coerce")
    ncard = ch.groupby("pin")["card"].transform("count")
    sfmap = ch[ncard == 1].set_index("pin")["sf"]
    co = condo.copy(); co["pin"] = co["pin"].astype(str).str.zfill(14)
    usf = pd.to_numeric(co.set_index("pin")["char_unit_sf"], errors="coerce")
    a = s[s["arms"] & s["grp"].isin(["Single-family", "2-6 flat", "Condominium"])].copy()
    a["bsf"] = np.where(a["grp"] == "Condominium", a["pin"].map(usf), a["pin"].map(sfmap))
    a.loc[(a["bsf"] < 300) | (a["bsf"] > 15000), "bsf"] = np.nan
    a["ppsf_2024"] = a["real_price"] / a["bsf"]
    pp = []
    for g, sub in geo_rows(a):
        for y in YEARS:
            for grp in ["Single-family", "2-6 flat", "Condominium"]:
                b = sub[(sub["yr"] == y) & (sub["grp"] == grp)]
                n_all = len(b); b = b[b["ppsf_2024"].notna()]
                m, lo, hi = boot_median(b["ppsf_2024"].values)
                pp.append(dict(geo=g, year=y, class_group=grp, n_with_sqft=len(b), n_sales=n_all,
                               sqft_coverage=round(len(b) / n_all, 3) if n_all else np.nan,
                               median_ppsf_2024usd=np.nan if len(b) < MIN_N else m, ci_lo=lo, ci_hi=hi))
    # buyer composition (corporate / LLC buyers) - all arm's-length SF + flat + condo purchases
    # years in which > 10% of buyer names are blank/"UNKNOWN" city-wide (2015, 2016) are suppressed:
    # in those years the names of entity buyers appear to have been withheld in the source.
    unk = 1 - s.groupby("yr")["buyer_known"].mean()
    cb = []
    for g, sub in geo_rows(a):
        for y in YEARS:
            b = sub[(sub["yr"] == y) & sub["buyer_known"]]
            for grp in ["All", "2-6 flat"]:
                bb = b if grp == "All" else b[b["grp"] == grp]
                p, lo, hi = wilson(int(bb["corp_buyer"].sum()), len(bb))
                bad = unk.get(y, 1) > 0.10 or len(bb) < MIN_N
                cb.append(dict(geo=g, year=y, class_group=grp, n_sales_known_buyer=len(bb),
                               corp_buyers=int(bb["corp_buyer"].sum()),
                               share=np.nan if bad else p, ci_lo=np.nan if bad else lo, ci_hi=np.nan if bad else hi,
                               citywide_unknown_buyer_share=round(unk.get(y, np.nan), 3), suppressed=bad))
    return med, filt, pd.DataFrame(pp), pd.DataFrame(cb), a


def repeat_sales(a, B=300):
    """Bailey-Muth-Nourse repeat-sales index (log price, annual dummies), 2016 = 100.
    Pairs: consecutive arm's-length sales of the same PIN in different calendar years with the same
    class group; pairs with |annualised log change| > 0.4 (likely renovation/teardown or data error)
    are dropped. 95% CIs from a pair bootstrap (B = 300)."""
    out = []
    a = a.sort_values(["pin", "date"])
    a["lp"] = np.log(a["price"])
    prev = a.groupby("pin").shift(1)
    pr = a.assign(y0=prev["yr"], lp0=prev["lp"], g0=prev["grp"]).dropna(subset=["y0"])
    pr = pr[(pr["y0"] < pr["yr"]) & (pr["g0"] == pr["grp"]) & (pr["yr"] <= 2025)]
    pr["dl"] = pr["lp"] - pr["lp0"]
    pr = pr[(pr["dl"].abs() / (pr["yr"] - pr["y0"])) <= 0.4]
    yrs = list(range(2010, 2026))
    def fit(df):
        X = np.zeros((len(df), len(yrs)))
        r = np.arange(len(df))
        X[r, df["yr"].astype(int).values - 2010] += 1
        X[r, df["y0"].astype(int).values - 2010] -= 1
        X = np.delete(X, yrs.index(2016), axis=1)
        beta = np.linalg.lstsq(X, df["dl"].values, rcond=None)[0]
        beta = np.insert(beta, yrs.index(2016), 0.0)
        return 100 * np.exp(beta)
    rng = np.random.default_rng(7)
    for g, sub in geo_rows(pr):
        sub = sub[sub["y0"] >= 2010]
        if len(sub) < 200:
            continue
        est = fit(sub)
        bs = np.array([fit(sub.iloc[rng.integers(0, len(sub), len(sub))]) for _ in range(B)])
        lo, hi = np.percentile(bs, [2.5, 97.5], axis=0)
        for i, y in enumerate(yrs):
            out.append(dict(geo=g, year=y, index_2016_100=est[i], ci_lo=lo[i], ci_hi=hi[i], n_pairs=len(sub),
                            note="nominal index"))
    return pd.DataFrame(out), pr


def prep_av(d, m10, m7):
    av = d["av"].copy()
    av["year"] = pd.to_numeric(av["year"], errors="coerce").astype(int)
    av["pin"] = av["pin"].astype(str).str.zfill(14)
    av["cls"] = av["class"].astype(str).str.strip()
    av["grp"] = av["cls"].map(class_group)
    for c in ("mailed_tot", "certified_tot", "board_tot"):
        av[c] = pd.to_numeric(av[c], errors="coerce")
    # final value = Board of Review if present, else Assessor certified, else Assessor mailed
    av["av_final"] = av["board_tot"].where(av["board_tot"] > 0,
                                           av["certified_tot"].where(av["certified_tot"] > 0, av["mailed_tot"]))
    av["stage"] = np.where(av["board_tot"] > 0, "board", np.where(av["certified_tot"] > 0, "certified", "mailed"))
    av["ca"], av["ca_how"] = assign_ca(av["pin"], m10, m7)
    av = av.drop_duplicates(["pin", "year"])
    return av


def av_tables(av):
    rows = []
    for k, g in STUDY.items():
        sub = av[av["ca"] == k]
        for y in YEARS:
            for grp in ["Single-family", "2-6 flat", "Condominium"]:
                b = sub[(sub["year"] == y) & (sub["grp"] == grp) & (sub["av_final"] > 0)]
                if len(b) == 0:
                    continue
                m, lo, hi = boot_median(b["av_final"].values, B=500)
                rows.append(dict(geo=g, year=y, class_group=grp, n_pins=len(b), median_av=m, ci_lo_av=lo, ci_hi_av=hi,
                                 median_implied_mv=m * 10, median_implied_mv_2024usd=m * 10 * CPI[2024] / CPI[y],
                                 value_stage=b["stage"].mode().iat[0],
                                 reassessment_year=y in (2012, 2015, 2018, 2021, 2024)))
    return pd.DataFrame(rows)


def stock_tables(av, d):
    """PIN counts by class group (study CAs from the AV panel; Chicago from server-side counts)."""
    st = (av.groupby(["ca", "year", "grp"]).size().rename("n_pins").reset_index())
    st = st[st["ca"].isin(STUDY)]
    st["geo"] = st["ca"].astype(int).map(STUDY)
    # condo buildings = distinct PIN10s carrying >= 1 class-299 PIN
    cb = (av[av["grp"] == "Condominium"].assign(p10=lambda x: x["pin"].str[:10])
          .groupby(["ca", "year"])["p10"].nunique().rename("n_pins").reset_index())
    cb = cb[cb["ca"].isin(STUDY)]; cb["geo"] = cb["ca"].astype(int).map(STUDY); cb["grp"] = "Condo buildings (PIN10s)"
    chi = d["av_counts_chi"].copy(); chi["year"] = pd.to_numeric(chi["year"]).astype(int)
    chi["grp"] = chi["class"].map(class_group); chi["n"] = chi["n"].astype(int)
    chi = chi.groupby(["year", "grp"])["n"].sum().rename("n_pins").reset_index(); chi["geo"] = CHI + " (townships 70-77)"
    out = pd.concat([st, cb, chi], ignore_index=True)[["geo", "year", "grp", "n_pins"]]
    out = out[out["year"].between(2010, 2026)].rename(columns={"grp": "class_group"})
    # cross-check with the Parcel Universe CA attribute (2018+)
    u = d["stock_univ"].copy(); u["ca"] = u["ca"].astype(float).astype(int); u["year"] = pd.to_numeric(u["year"]).astype(int)
    u["grp"] = u["class"].map(class_group); u["n"] = u["n"].astype(int)
    uu = u.groupby(["ca", "year", "grp"])["n"].sum().rename("n_pins_universe").reset_index()
    uu["geo"] = uu["ca"].map(STUDY)
    uchi = u[u["ca"].between(1, 77)].groupby(["year", "grp"])["n"].sum().rename("n_pins_universe").reset_index()
    uchi["geo"] = CHI
    uu = pd.concat([uu.dropna(subset=["geo"]), uchi]).rename(columns={"grp": "class_group"})
    out = out.merge(uu[["geo", "year", "class_group", "n_pins_universe"]], on=["geo", "year", "class_group"], how="outer")
    return out.sort_values(["geo", "class_group", "year"])


def conversion_events(av, condo):
    """Condo creation / retirement and 2-6 flat <-> single-family reclassification, from the AV panel.

    Condo conversions usually receive NEW PIN10s (the lot is divided and unit PINs 1001+ are issued),
    so building identity cannot be followed through the PIN. Instead every PIN10 that carries
    class-299 PINs for the first time in tax year t (t > 2010) is a "new condo building"; it is
    classed as a CONVERSION of an existing building when the median year built of its units
    (2025 condo characteristics) is < t - 3, as NEW CONSTRUCTION otherwise. A condo PIN10 whose
    299 PINs all disappear (last year < 2026) is a "retired condo building" (deconversion or
    demolition; the two cannot be separated). Class changes 211/212 -> 2xx single-family on the
    same PIN (and the reverse) are counted separately."""
    co = condo.copy(); co["p10"] = co["pin"].astype(str).str.zfill(14).str[:10]
    yb = pd.to_numeric(co["char_yrblt"], errors="coerce").groupby(co["p10"]).median()
    p = av.assign(p10=av["pin"].str[:10])
    c = p[p["grp"] == "Condominium"]
    span = c.groupby(["ca", "p10"])["year"].agg(["min", "max"]).reset_index()
    units = c.groupby(["p10", "year"]).size()
    span["units_first_year"] = [units.get((r.p10, r.min), 0) for r in span.itertuples()]
    span["yrblt"] = span["p10"].map(yb)
    span["type"] = np.where(span["yrblt"].isna(), "unknown",
                            np.where(span["yrblt"] < span["min"] - 3, "conversion", "new construction"))
    pp = p.sort_values(["pin", "year"]); prev = pp.groupby("pin")[["grp", "year"]].shift(1)
    tr = pp.assign(pg=prev["grp"], py=prev["year"]).dropna(subset=["py"])
    tr = tr[tr["year"] == tr["py"] + 1]
    ev = []
    for k, g in STUDY.items():
        sk = span[span["ca"] == k]; tk = tr[tr["ca"] == k]
        for y in YEARS[1:]:
            new = sk[sk["min"] == y]; ret = sk[(sk["max"] == y - 1)]
            ty = tk[tk["year"] == y]
            ev.append(dict(geo=g, year=y,
                           new_condo_buildings=len(new),
                           new_condo_bldgs_conversion=int((new["type"] == "conversion").sum()),
                           new_condo_bldgs_new_construction=int((new["type"] == "new construction").sum()),
                           new_condo_bldgs_unknown_age=int((new["type"] == "unknown").sum()),
                           new_condo_units=int(new["units_first_year"].sum()),
                           retired_condo_buildings=len(ret),
                           flat_to_single_family=int(((ty["pg"] == "2-6 flat") & (ty["grp"] == "Single-family")).sum()),
                           single_family_to_flat=int(((ty["pg"] == "Single-family") & (ty["grp"] == "2-6 flat")).sum())))
    return pd.DataFrame(ev)


def new_construction(d, m10, m7):
    ch = d["chars"].copy(); ch["pin"] = ch["pin"].astype(str).str.zfill(14)
    ch["yrblt"] = pd.to_numeric(ch["char_yrblt"], errors="coerce")
    ch["apts"] = pd.to_numeric(ch["char_apts"], errors="coerce")
    ch["grp"] = ch["class"].astype(str).map(class_group)
    ch = ch.sort_values("yrblt").drop_duplicates("pin", keep="last")
    ch["ca"], _ = assign_ca(ch["pin"], m10, m7)
    co = d["condo"].copy(); co["pin"] = co["pin"].astype(str).str.zfill(14)
    co["yrblt"] = pd.to_numeric(co["char_yrblt"], errors="coerce")
    co = co[~tf(co["is_parking_space"]) & ~tf(co["is_common_area"])]
    co["ca"], _ = assign_ca(co["pin"], m10, m7)
    rows = []
    for g, sub in geo_rows(ch):
        for grp in ["Single-family", "2-6 flat"]:
            b = sub[sub["grp"] == grp]
            rows.append(dict(geo=g, class_group=grp, stock_2025=len(b),
                             built_2017_or_later=int((b["yrblt"] >= 2017).sum()),
                             built_2010_2016=int(b["yrblt"].between(2010, 2016).sum()),
                             share_2017_or_later=(b["yrblt"] >= 2017).mean()))
    for g, sub in geo_rows(co):
        nb = sub.assign(p10=sub["pin"].str[:10])
        rows.append(dict(geo=g, class_group="Condominium units", stock_2025=len(sub),
                         built_2017_or_later=int((sub["yrblt"] >= 2017).sum()),
                         built_2010_2016=int(sub["yrblt"].between(2010, 2016).sum()),
                         share_2017_or_later=(sub["yrblt"] >= 2017).mean(),
                         note=f"{nb.loc[nb['yrblt'] >= 2017, 'p10'].nunique()} condo buildings (PIN10) built 2017+"))
    return pd.DataFrame(rows)


def ratio_study(s, av, B=1000):
    """IAAO ratio study: ratio = 10 x certified AV (same tax year) / arm's-length sale price.
    Outliers trimmed at 3 x IQR of log ratio (IAAO 2013, Appendix B). Single-family + 2-6 flats."""
    cert = av.set_index(["pin", "year"])["certified_tot"]
    a = s[s["arms"] & ~s["distressed"] & s["grp"].isin(["Single-family", "2-6 flat"]) & s["ca"].isin(STUDY)].copy()
    a["av"] = pd.Series(list(zip(a["pin"], a["yr"])), index=a.index).map(cert)
    a = a[(a["av"] > 0) & (a["price"] > 0)]
    a["ratio"] = a["av"] * 10 / a["price"]
    rows = []
    rng = np.random.default_rng(11)
    for k, g in STUDY.items():
        for y in range(2010, 2026):
            b = a[(a["ca"] == k) & (a["yr"] == y)]
            if len(b) == 0: continue
            lr = np.log(b["ratio"]); q1, q3 = lr.quantile([.25, .75]); iqr = q3 - q1
            b = b[(lr >= q1 - 3 * iqr) & (lr <= q3 + 3 * iqr)]
            n = len(b)
            r = b["ratio"].values; av_, pr = b["av"].values * 10, b["price"].values
            def stats(idx):
                rr = r[idx]; med = np.median(rr)
                return med, 100 * np.mean(np.abs(rr - med)) / med, np.mean(rr) / (av_[idx].sum() / pr[idx].sum())
            est = stats(np.arange(n))
            if n >= MIN_N:
                bs = np.array([stats(rng.integers(0, n, n)) for _ in range(B)])
                lo, hi = np.percentile(bs, [2.5, 97.5], axis=0)
            else:
                lo = hi = [np.nan] * 3
            rows.append(dict(geo=g, year=y, n_sales=n, median_ratio=est[0], ratio_lo=lo[0], ratio_hi=hi[0],
                             cod=est[1], cod_lo=lo[1], cod_hi=hi[1], prd=est[2], prd_lo=lo[2], prd_hi=hi[2],
                             suppressed_n_lt_20=n < MIN_N, reassessment_year=y in (2012, 2015, 2018, 2021, 2024)))
    return pd.DataFrame(rows)


def foreclosure_tables(d, m10, m7):
    fc = d["fc"].copy()
    fc["date"] = pd.to_datetime(fc["recorded_date"].str[:10], errors="coerce"); fc["yr"] = fc["date"].dt.year
    fc = fc[fc["document_type"].str.contains("LIS PENDENS FORECLOSURE", na=False)]
    fc["pin14"] = fc["pin"].astype(str).str.replace("-", "", regex=False).str.zfill(14)
    fc = fc.drop_duplicates(["pin14", "yr"])
    fc["ca"], _ = assign_ca(fc["pin14"], m10, m7)
    ts = d["taxsale"].copy(); ts["pin14"] = ts["pin"].astype(str).str.replace("-", "", regex=False).str.zfill(14)
    ts["yr"] = pd.to_numeric(ts["tax_sale_year"], errors="coerce")
    ts = ts.drop_duplicates(["pin14", "yr"]); ts["ca"], _ = assign_ca(ts["pin14"], m10, m7)
    u = d["stock_univ"].copy(); u["ca"] = u["ca"].astype(float).astype(int); u["year"] = pd.to_numeric(u["year"]).astype(int)
    u["n"] = u["n"].astype(int)
    den = u[u["year"] == 2018].groupby("ca")["n"].sum()
    rows = []
    for g, sub in geo_rows(fc):
        cas = [k for k, v in STUDY.items() if v == g] or list(range(1, 78))
        parcels = int(den.reindex(cas).sum())
        for y, days in ((2011, 365), (2012, 333), (2013, 365), (2014, 365)):
            n = int((sub["yr"] == y).sum())
            if y == 2012:
                n_adj = n * 366 / days
            else:
                n_adj = n
            tsn = int(((ts["yr"] == y) & (ts["ca"].isin(cas))).sum())
            rows.append(dict(geo=g, year=y, foreclosure_filings_pins=n, annualised_filings=round(n_adj),
                             parcels_all_classes_2018=parcels,
                             filings_per_200_parcels=n_adj / parcels * 200,
                             annual_tax_sale_pins_offered=tsn, tax_sale_per_200_parcels=tsn / parcels * 200,
                             note="2012 data cover 1 Jan-29 Nov (annualised)" if y == 2012 else ""))
    return pd.DataFrame(rows)


def exemption_table(d):
    e = d["exe"].copy(); tc = d["taxcode"].copy()
    tc["ca"] = tc["ca"].astype(float).astype(int); tc["n"] = tc["n"].astype(int)
    pil = tc[tc["ca"] == 31].set_index("tax_code")["n"]
    tot = tc.groupby("tax_code")["n"].sum()
    e = e[e["cl_txcd"].isin(pil.index)].copy()
    e["pilsen_pins_2019"] = e["cl_txcd"].map(pil); e["all_pins_in_taxcode_2019"] = e["cl_txcd"].map(tot)
    e["pilsen_share_of_taxcode"] = e["pilsen_pins_2019"] / e["all_pins_in_taxcode_2019"]
    return e.sort_values(["cl_txcd", "tax_year"])


def acs_triangulation(s):
    """Pooled 5-year medians of arm's-length sale prices vs ACS 5-year median owner-reported value."""
    acs = pd.read_csv(TAB / "census_indicators_ca.csv")
    acs = acs[acs["indicator"] == "Median home value (owner-occupied) (nominal $)"]
    rows = []
    a = s[s["arms"] & ~s["distressed"] & s["grp"].isin(["Single-family", "2-6 flat", "Condominium"])]
    for (y0, y1, acsyr) in ((2011, 2015, 2015), (2013, 2017, 2017), (2015, 2019, 2019), (2020, 2024, 2024)):
        for g, sub in geo_rows(a):
            b = sub[sub["yr"].between(y0, y1)]
            m, lo, hi = boot_median(b["price"].values)
            msf, lsf, hsf = boot_median(b.loc[b["grp"] == "Single-family", "price"].values)
            v = acs[(acs["geo"] == g) & (acs["year"] == acsyr)]["value"]
            rows.append(dict(geo=g, window=f"{y0}-{y1}", n_sales=len(b), median_sale_all=m, ci_lo=lo, ci_hi=hi,
                             median_sale_sf=msf, sf_ci_lo=lsf, sf_ci_hi=hsf,
                             acs_median_value=float(v.iat[0]) if len(v) else np.nan,
                             ratio_sale_to_acs=m / float(v.iat[0]) if len(v) else np.nan))
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------------- figures
def figures(med, rsi, stock, cb, ratio):
    sys.path.insert(0, str(ROOT / "scripts"))
    from viz_style import plt, PILSEN, CHICAGO, PEER, BASE, INK, INK2, title, save, short  # noqa: F401
    import matplotlib.ticker as mt
    SRC = ("Source: Cook County Assessor's Office, Parcel Sales (wvhk-k5uv), Parcel Universe (nj4t-kc8j), "
           "Cook County Open Data portal, accessed 1 Dec 2026.\nArm's-length sales; 2024 dollars (CPI-U). "
           "Bands = bootstrap 95% CI; cells with n < 20 suppressed.")
    # R1 - median sale prices by class
    fig, axes = plt.subplots(1, 3, figsize=(7, 3.1), sharey=True)
    m = med[(med["filter"] == "arms_length") & (med["year"] <= 2025)]
    for ax, grp in zip(axes, ["Single-family", "2-6 flat", "Condominium"]):
        for g in GEOS[::-1]:
            d = m[(m["geo"] == g) & (m["class_group"] == grp)].sort_values("year")
            col = PILSEN if "Pilsen" in g else CHICAGO if g == CHI else PEER
            lw, al = (1.8, 1) if col != PEER else (0.7, 0.45)
            ax.plot(d["year"], d["median_2024usd"] / 1e3, color=col, lw=lw, alpha=al, zorder=3 if col != PEER else 1)
            if col != PEER:
                ax.fill_between(d["year"], d["ci_lo_2024usd"] / 1e3, d["ci_hi_2024usd"] / 1e3, color=col, alpha=.15, lw=0)
        ax.axvline(2016, color=BASE, lw=0.8, ls=":")
        ax.set_title({"2-6 flat": "2–6 flat buildings"}.get(grp, grp), loc="left", fontsize=8.5, color=INK)
        ax.yaxis.set_major_formatter(mt.FuncFormatter(lambda v, _: f"${v:,.0f}k"))
        ax.set_xticks([2010, 2016, 2020, 2025]); ax.set_ylim(bottom=0)
    axes[0].set_ylim(0, 900)
    axes[0].text(2010.2, axes[0].get_ylim()[1] * 0.93, "Pilsen", color=PILSEN, fontsize=7.5, fontweight="bold")
    axes[0].text(2010.2, axes[0].get_ylim()[1] * 0.84, "Chicago", color=CHICAGO, fontsize=7.5, fontweight="bold")
    axes[0].text(2010.2, axes[0].get_ylim()[1] * 0.75, "Peer areas", color=PEER, fontsize=7.5)
    axes[0].set_ylim(0, 900)
    fig.text(0.0, 1.06, "Median arm's-length sale price, 2010–2025 (2024 $)", fontsize=10, fontweight="semibold",
             color=INK, ha="left", va="bottom", transform=fig.transFigure)
    fig.text(0.0, 1.015, "Pilsen (CA 31) vs. City of Chicago and five peer community areas; dotted line = 2016 plan baseline",
             fontsize=7.5, color=INK2, ha="left", va="bottom", transform=fig.transFigure)
    fig.tight_layout(w_pad=0.8)
    save(fig, "R1_median_sale_prices_by_class", SRC)

    # R2 - repeat-sales index
    fig, ax = plt.subplots(figsize=(7, 3.2))
    labels = []
    for g in GEOS[::-1]:
        d = rsi[rsi["geo"] == g].sort_values("year")
        if d.empty: continue
        col = PILSEN if "Pilsen" in g else CHICAGO if g == CHI else PEER
        if col == PEER:
            ax.plot(d["year"], d["index_2016_100"], color=PEER, lw=0.7, alpha=.5)
        else:
            ax.plot(d["year"], d["index_2016_100"], color=col, lw=2, zorder=3)
            ax.fill_between(d["year"], d["ci_lo"], d["ci_hi"], color=col, alpha=.15, lw=0)
        labels.append([d["index_2016_100"].iat[-1], short(g), col])
    labels.sort(key=lambda x: x[0])                      # nudge end labels apart (min gap 11 index pts)
    for i in range(1, len(labels)):
        labels[i][0] = max(labels[i][0], labels[i - 1][0] + 11)
    for yv, lab, col in labels:
        ax.text(2025.2, yv, lab, fontsize=7.5 if col != PEER else 6.5, color=col, va="center",
                fontweight="bold" if col != PEER else "normal")
    ax.axhline(100, color=BASE, lw=0.8); ax.set_xlim(2010, 2027.3); ax.set_xticks(range(2010, 2026, 3))
    ax.set_ylabel("Index, 2016 = 100 (nominal)")
    title(ax, "Repeat-sales price index (same property resold), 2010–2025",
          "Bailey–Muth–Nourse index on arm's-length resales of single-family, 2–6 flat and condo PINs; band = 95% pair-bootstrap CI")
    fig.tight_layout()
    save(fig, "R2_repeat_sales_index", SRC.replace("2024 dollars (CPI-U). ", "").replace("cells with n < 20 suppressed", "areas with < 200 pairs omitted"))

    # R3 - 2-6 flat stock (index) and corporate-buyer share
    fig, axes = plt.subplots(1, 2, figsize=(7, 3.0))
    ax = axes[0]
    st = stock[stock["class_group"] == "2-6 flat"].copy()
    st["geo2"] = st["geo"].str.replace(" (townships 70-77)", "", regex=False)
    for g in GEOS[::-1]:
        d = st[(st["geo2"] == g) & st["n_pins"].notna()].sort_values("year")
        if g == CHI:
            d = st[(st["geo"] == CHI + " (townships 70-77)")].sort_values("year")
        d = d[d["year"].between(2010, 2026)]
        if d.empty: continue
        b = d.loc[d["year"] == 2010, "n_pins"].iat[0]
        col = PILSEN if "Pilsen" in g else CHICAGO if g == CHI else PEER
        ax.plot(d["year"], 100 * d["n_pins"] / b, color=col, lw=2 if col != PEER else .7, alpha=1 if col != PEER else .5)
        if col != PEER:
            ax.text(2026.3, 100 * d["n_pins"].iat[-1] / b, short(g), color=col, fontsize=7.5, fontweight="bold", va="center")
    ax.set_xlim(2010, 2029.5)
    ax.axhline(100, color=BASE, lw=.8); ax.set_xticks([2010, 2016, 2020, 2026])
    ax.set_ylabel("Class 211/212 PINs, 2010 = 100")
    title(ax, "Stock of 2–6 flat buildings", "Assessor class 211 + 212 PINs per tax year")
    ax = axes[1]
    for g in [CHI, "Lower West Side (Pilsen)"]:
        d = cb[(cb["geo"] == g) & (cb["class_group"] == "All") & (cb["year"] <= 2025)].sort_values("year")
        col = PILSEN if "Pilsen" in g else CHICAGO
        ax.plot(d["year"], 100 * d["share"], color=col, lw=2)
        ax.fill_between(d["year"], 100 * d["ci_lo"], 100 * d["ci_hi"], color=col, alpha=.15, lw=0)
        ax.plot(d["year"], 100 * d["share"], color=col, lw=0, marker="o", ms=2.5)
        ax.text(2025.3, 100 * d["share"].iat[-1], short(g), color=col, fontsize=7.5, fontweight="bold", va="center")
    ax.set_xlim(2010, 2027.8); ax.set_xticks([2010, 2016, 2020, 2025]); ax.set_ylim(bottom=0)
    ax.yaxis.set_major_formatter(mt.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    title(ax, "Purchases by companies (LLC, Inc., etc.)", "Share of arm's-length purchases; 95% Wilson CI; 2015–16 n/a")
    fig.tight_layout(w_pad=2)
    save(fig, "R3_flat_stock_and_corporate_buyers",
         "Source: Cook County Assessor's Office, Assessed Values (uzyt-m557) and Parcel Sales (wvhk-k5uv), accessed 1 Dec 2026.\n"
         "Buyer type from buyer-name keywords (land trusts counted as individuals). Left: peers in green. Right: 2015–16 omitted: buyer names withheld for >10% of sales.")

    # R4 - assessment ratio study (Pilsen vs peers)
    fig, axes = plt.subplots(1, 2, figsize=(7, 2.9))
    for ax, (col_, lo_, hi_, lab) in zip(axes, [("median_ratio", "ratio_lo", "ratio_hi", "Median ratio (AV×10 / price)"),
                                                ("cod", "cod_lo", "cod_hi", "COD (%)")]):
        for g in list(STUDY.values())[::-1]:
            d = ratio[(ratio["geo"] == g) & ~ratio["suppressed_n_lt_20"]].sort_values("year")
            c = PILSEN if "Pilsen" in g else PEER
            ax.plot(d["year"], d[col_], color=c, lw=2 if c == PILSEN else .7, alpha=1 if c == PILSEN else .5,
                    marker="o" if c == PILSEN else None, ms=2.5)
            if c == PILSEN:
                ax.errorbar(d["year"], d[col_], yerr=[d[col_] - d[lo_], d[hi_] - d[col_]], fmt="none",
                            ecolor=PILSEN, elinewidth=.7, capsize=0)
        if col_ == "median_ratio":
            ax.axhspan(0.9, 1.1, color=BASE, alpha=.18, lw=0); ax.text(2025.4, 1.0, "IAAO\n0.90–1.10", fontsize=6.3, color=INK2, va="center")
        else:
            ax.axhspan(5, 15, color=BASE, alpha=.18, lw=0); ax.text(2025.4, 10, "IAAO\n5–15", fontsize=6.3, color=INK2, va="center")
        for y in (2012, 2015, 2018, 2021, 2024):
            ax.axvline(y, color=BASE, lw=.5, ls=":")
        ax.set_xticks([2010, 2015, 2018, 2021, 2024]); ax.set_ylabel(lab); ax.set_ylim(bottom=0); ax.set_xlim(2009.5, 2027.5)
    title(axes[0], "Assessment level", "Pilsen (blue, 95% CI) vs. peers; dotted = city reassessment years")
    title(axes[1], "Assessment uniformity", "Coefficient of dispersion; lower = more uniform")
    fig.tight_layout(w_pad=2)
    save(fig, "R4_assessment_ratio_study",
         "Source: Cook County Assessor's Office, Assessed Values (uzyt-m557) and Parcel Sales (wvhk-k5uv), accessed 1 Dec 2026.\n"
         "Single-family + 2–6 flat arm's-length, non-distressed sales; certified AV of the sale year; 3×IQR trimming.")


# ----------------------------------------------------------------------------------- main
def main():
    d = fetch_all()
    m10, m7 = build_ca_lookup(d["pin10"])
    s = prep_sales(d, m10, m7)
    print("sales rows", len(s), "mapped", s["ca"].notna().mean().round(4),
          "block fallback", (s["ca_how"] == "block7").mean().round(4))
    med, filt, pp, cb, a = sales_tables(s, d["chars"], d["condo"])
    med.to_csv(TAB / "property_sales_medians.csv", index=False)
    filt.to_csv(TAB / "property_sales_filter_counts.csv", index=False)
    pp.to_csv(TAB / "property_price_per_sqft.csv", index=False)
    cb.to_csv(TAB / "property_corporate_buyers.csv", index=False)
    rsi, pairs = repeat_sales(a[~a["distressed"]])
    rsi.to_csv(TAB / "property_repeat_sales_index.csv", index=False)
    av = prep_av(d, m10, m7)
    avt = av_tables(av); avt.to_csv(TAB / "property_assessed_values.csv", index=False)
    stock = stock_tables(av, d); stock.to_csv(TAB / "property_stock_by_class.csv", index=False)
    conv = conversion_events(av, d["condo"]); conv.to_csv(TAB / "property_condo_conversions.csv", index=False)
    nc = new_construction(d, m10, m7); nc.to_csv(TAB / "property_new_construction.csv", index=False)
    ratio = ratio_study(s, av); ratio.to_csv(TAB / "property_ratio_study.csv", index=False)
    fct = foreclosure_tables(d, m10, m7); fct.to_csv(TAB / "property_foreclosure_taxsale_2011_2014.csv", index=False)
    exe = exemption_table(d); exe.to_csv(TAB / "property_exemptions_taxcode_suppression.csv", index=False)
    tri = acs_triangulation(s); tri.to_csv(TAB / "property_acs_triangulation.csv", index=False)
    verification(med, stock, fct, exe, tri, conv)
    figures(med, rsi, stock, cb, ratio)
    print("done")


def verification(med, stock, fct, exe, tri, conv):
    P = "Lower West Side (Pilsen)"
    t = tri[(tri["geo"] == P) & (tri["window"] == "2011-2015")].iloc[0]
    fp = fct[fct["geo"] == P].set_index("year")
    fchi = fct[fct["geo"] == CHI].set_index("year")
    fl = stock[(stock["geo"] == P) & (stock["class_group"] == "2-6 flat")].set_index("year")["n_pins"]
    sup = exe["suppression_flag"].astype(str).eq("1").mean() if len(exe) else np.nan
    big = exe.sort_values("pilsen_pins_2019").iloc[-1] if len(exe) else None
    rows = [
        dict(indicator="Median home value, Pilsen (ACS 2011-15 owner-reported)", plan_value="$198,006", plan_page=17,
             recomputed=f"ACS $198,277; assessor median arm's-length sale 2011-15 = ${t.median_sale_all:,.0f} "
                        f"(95% CI {t.ci_lo:,.0f}-{t.ci_hi:,.0f}; n={t.n_sales}); single-family ${t.median_sale_sf:,.0f}",
             status="Triangulated (different concepts)",
             note="ACS value is self-reported by owner-occupants (all structure types); sales are transacted prices of units "
                  "that sold (SF, 2-6 flat, condo). Ratio sale/ACS = %.2f." % t.ratio_sale_to_acs,
             primary_source="ACS 5-yr 2011-15 B25077; CCAO Parcel Sales wvhk-k5uv"),
        dict(indicator="Housing 4.5: property tax freezes/exemptions initiated (100 yr1; 240 yr3; 500 yr5)",
             plan_value="100 / 240 / 500", plan_page=23,
             recomputed=f"Not computable: no PIN-level exemption data on the open portal; the archived tax-code table "
                        f"(a536-gjbq, 2010-19) suppresses {sup:.0%} of the tax-code x year rows covering Pilsen, and the main "
                        f"tax code ({big.cl_txcd}) holds {big.pilsen_pins_2019:,.0f} Pilsen PINs = only "
                        f"{big.pilsen_share_of_taxcode:.0%} of its {big.all_pins_in_taxcode_2019:,.0f} PINs",
             status="Not verifiable with public data",
             note="Even with exemption counts, totals would not isolate exemptions/freezes initiated by the program "
                  "(exemptions auto-renew; senior freeze requires annual application).",
             primary_source="CCAO a536-gjbq; nj4t-kc8j (tax_code by CA)"),
        dict(indicator="Housing 4.2: foreclosure rate (Year 5 target <= 1 per 200 parcels)", plan_value="1 per 200 parcels",
             plan_page=23,
             recomputed="Baseline only: Pilsen lis pendens filings per 200 parcels = " +
                        "; ".join(f"{y}: {fp.loc[y, 'filings_per_200_parcels']:.2f}" for y in fp.index) +
                        " (Chicago " + "; ".join(f"{y}: {fchi.loc[y, 'filings_per_200_parcels']:.2f}" for y in fchi.index) + ")",
             status="Not verifiable for target year (no public filings after Mar 2015)",
             note="Recorder foreclosure files on the portal end 27 Mar 2015; denominator = all PINs in the CA (2018 universe). "
                  "Pilsen fell from ~4 to ~2 filings per 200 parcels in 2011-14 (i.e. 1 per ~50-100), still about twice the "
                  "Year-5 target; one filing per PIN-year, condo units count as parcels.",
             primary_source="Cook County Recorder epxa-9ihc, 9br9-dhca, nk2q-7kjv"),
        dict(indicator="Housing 3.1 context: stock of 2-6 flat buildings (class 211+212 PINs), Pilsen",
             plan_value="Preserve 75 2-7 unit properties (yr5)", plan_page=22,
             recomputed=f"2010: {fl.get(2010, np.nan):,.0f}; 2016: {fl.get(2016, np.nan):,.0f}; 2021: {fl.get(2021, np.nan):,.0f}; "
                        f"2025: {fl.get(2025, np.nan):,.0f} ({(fl.get(2025) / fl.get(2016) - 1) * 100:+.1f}% vs 2016)",
             status="Context (outcome, not program output)",
             note="Public data cannot attribute preservation to the program; net stock change reflects conversions, "
                  "deconversions, demolitions and reclassification.",
             primary_source="CCAO Assessed Values uzyt-m557"),
    ]
    pd.DataFrame(rows).to_csv(TAB / "property_verification_2017.csv", index=False)


if __name__ == "__main__":
    main()
