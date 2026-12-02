"""
Community-area indicators from tract-level Census data (2000 decennial -> ACS 2020-24).

Method
- Tract estimates are allocated to Chicago Community Areas with the crosswalks from
  10_geo_crosswalk.py (2000/2010/2020 tract vintages). ACS 2006-10 ... 2015-19 use 2010 tracts;
  ACS 2020-24 and the 2020 census use 2020 tracts.
- Counts are summed; MOEs of sums use the Census approximation sqrt(sum(w*MOE)^2).
- Shares: MOE via the Census ratio/proportion formula (ACS Handbook, ch. 8).
- Medians (household income, gross rent, home value) are NOT averaged across tracts: they are
  recomputed from the aggregated distribution by linear interpolation within the median bracket
  (Pareto interpolation for open-ended top brackets is not needed: no median falls there).
- Dollars are converted to 2024 dollars with CPI-U (US city average, annual average).
  ACS 5-yr dollars are in the last year's dollars; 2000 census income refers to 1999.
- Significance of change: z = (x2-x1)/sqrt(SE1^2+SE2^2), SE = MOE/1.645; |z|>1.645 -> 90% significant.
Outputs: outputs/tables/census_indicators_ca.csv (long), census_tract_2024.csv, census_tract_2015_on2020.csv
"""
import os, re, json, urllib.request
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, PROC, TAB = ROOT / "data/raw/census", ROOT / "data/processed", ROOT / "outputs/tables"
LAB = RAW / "labels"; LAB.mkdir(exist_ok=True)
KEY = os.environ.get("CENSUS_API_KEY") or Path("~/.config/qof/census_api_key").expanduser().read_text().strip()

CPI = {1999: 166.6, 2000: 172.2, 2010: 218.056, 2015: 237.017, 2017: 245.120, 2019: 255.657, 2024: 313.689}
GEOS = {31: "Lower West Side (Pilsen)", 30: "South Lawndale (Little Village)", 28: "Near West Side",
        60: "Bridgeport", 59: "McKinley Park", 58: "Brighton Park"}
ACS_YEARS = [2010, 2015, 2017, 2019, 2024]
LABEL_YEAR = {2010: "2006–10", 2015: "2011–15", 2017: "2013–17", 2019: "2015–19", 2024: "2020–24"}

xw = {v: pd.read_csv(PROC / f"xwalk_tract{v}_ca.csv", dtype={"geoid": str}) for v in ("00", "10", "20")}


def tract_vintage(year, ds="acs"):
    if ds == "dec":
        return {2000: "00", 2010: "10", 2020: "20"}[year]
    return "20" if year >= 2020 else "10"


def labels(year, ds, table):
    f = LAB / f"{year}_{ds.replace('/', '_')}_{table}.json"
    if not f.exists():
        url = f"https://api.census.gov/data/{year}/{ds}/groups/{table}.json?key={KEY}"
        f.write_text(urllib.request.urlopen(url, timeout=120).read().decode())
    v = json.loads(f.read_text())["variables"]
    return {k: x["label"].replace(":", "") for k, x in v.items()}


def load(year, table, ds="acs/acs5"):
    name = table if ds.startswith("acs") else table
    f = RAW / f"{year}_{name}.csv"
    if not f.exists():
        return None
    d = pd.read_csv(f, dtype=str)
    tr = d.tract.str.zfill(4)
    tr = tr.where(tr.str.len() == 6, tr + "00")  # Census 2000 API returns 4-digit codes for tracts without suffix
    d["geoid"] = "17031" + tr
    num = [c for c in d.columns if c not in ("NAME", "GEO_ID", "state", "county", "tract", "geoid") and not c.endswith("A")]
    for c in num:
        d[c] = pd.to_numeric(d[c], errors="coerce")
        d.loc[d[c] < -1e5, c] = np.nan if c.endswith("E") else 0.0  # annotation sentinels
    return d


def to_ca(d, vint, cols):
    """Allocate tract columns to CAs. Returns DataFrame indexed by ca_num plus 0 = Chicago total."""
    x = xw[vint]
    m = d[["geoid"] + cols].merge(x, on="geoid")
    est = [c for c in cols if not c.endswith("M")]
    moe = [c for c in cols if c.endswith("M")]
    out = m[est].mul(m.w, axis=0).groupby(m.ca_num).sum()
    if moe:
        mm = (m[moe].mul(m.w, axis=0) ** 2).groupby(m.ca_num).sum()
        out = out.join(mm)
    tot = out.sum().to_frame().T; tot.index = [0]
    out = pd.concat([out, tot])
    for c in moe:
        out[c] = np.sqrt(out[c])
    return out


def interp_median(counts, bounds):
    """counts: array per bracket; bounds: list of (lo, hi) with hi=None for open top."""
    counts = np.asarray(counts, float); tot = counts.sum()
    if tot <= 0:
        return np.nan
    half, cum = tot / 2, 0.0
    for c, (lo, hi) in zip(counts, bounds):
        if cum + c >= half and c > 0:
            if hi is None:
                return lo  # open-ended: report lower bound
            return lo + (half - cum) / c * (hi - lo)
        cum += c
    return np.nan


def bracket_bounds(lbls):
    """Parse ACS/decennial bracket labels like 'Less than $10,000', '$10,000 to $14,999', '$200,000 or more'."""
    out = []
    for l in lbls:
        l = l.split("!!")[-1].replace(",", "")
        n = [int(x) for x in re.findall(r"\$(\d+)", l)]
        if l.lower().startswith("less than"):
            out.append((0, n[0]))
        elif "or more" in l:
            out.append((n[0], None))
        elif len(n) == 2:
            out.append((n[0], n[1] + 1))
        else:
            out.append(None)
    return out


ROWS = []


def add(year, src, ind, unit, val_by_ca, moe_by_ca=None, note=""):
    for ca, v in val_by_ca.items():
        if ca in GEOS or ca == 0:
            ROWS.append(dict(geo=GEOS.get(ca, "City of Chicago"), ca_num=ca, year=year,
                             period=LABEL_YEAR.get(year, str(year)) if src.startswith("ACS") else str(year),
                             source=src, indicator=ind, unit=unit, value=v,
                             moe=(moe_by_ca.get(ca) if moe_by_ca is not None else np.nan), note=note))


def share(num_e, num_m, den_e, den_m):
    p = num_e / den_e
    rad = num_m ** 2 - p ** 2 * den_m ** 2
    rad = np.where(rad < 0, num_m ** 2 + p ** 2 * den_m ** 2, rad)
    return p * 100, np.sqrt(rad) / den_e * 100


def acs_block(year):
    src = f"ACS 5-yr {LABEL_YEAR[year]}"
    v = tract_vintage(year)

    def T(table, cols):
        d = load(year, table)
        if d is None:
            return None
        cols2 = []
        for c in cols:
            cols2 += [c + "E", c + "M"]
        return to_ca(d, v, cols2)

    def S(table, num, den, ind, unit="%", note=""):
        """num, den: lists of variable stubs (summed)."""
        allv = sorted(set(num + den))
        t = T(table, allv)
        if t is None:
            return
        ne = sum(t[c + "E"] for c in num); nm = np.sqrt(sum(t[c + "M"] ** 2 for c in num))
        de = sum(t[c + "E"] for c in den); dm = np.sqrt(sum(t[c + "M"] ** 2 for c in den))
        p, m = share(ne, nm, de, dm)
        add(year, src, ind, unit, p.to_dict(), dict(zip(t.index, m)), note)

    def C(table, var, ind, unit="count"):
        t = T(table, [var])
        if t is not None:
            add(year, src, ind, unit, t[var + "E"].to_dict(), t[var + "M"].to_dict())

    def MED(table, ind, dollars=True, skip_first=1, extra=None):
        d = load(year, table)
        if d is None:
            return
        lb = labels(year, "acs/acs5", table)
        vars_ = sorted([k for k in lb if k.endswith("E") and k.startswith(table + "_")])[skip_first:]
        if extra:
            vars_ = [x for x in vars_ if extra(lb[x])]
        bnds = bracket_bounds([lb[x] for x in vars_])
        keep = [(x, b) for x, b in zip(vars_, bnds) if b is not None]
        t = to_ca(d, v, [x for x, _ in keep])
        med = {ca: interp_median(t.loc[ca, [x for x, _ in keep]].values, [b for _, b in keep]) for ca in t.index}
        add(year, src, ind + " (nominal $)", "$", med)
        if dollars:
            add(year, src, ind + " (2024 $)", "$2024", {k: x * CPI[2024] / CPI[year] for k, x in med.items()})
        return t, keep

    C("B01003", "B01003_001", "Total population")
    S("B03002", ["B03002_012"], ["B03002_001"], "Hispanic or Latino")
    S("B03002", ["B03002_003"], ["B03002_001"], "Non-Hispanic White")
    S("B03002", ["B03002_004"], ["B03002_001"], "Non-Hispanic Black")
    S("B03002", ["B03002_006"], ["B03002_001"], "Non-Hispanic Asian")
    C("B03002", "B03002_012", "Hispanic or Latino population")
    C("B03002", "B03002_003", "Non-Hispanic White population")
    C("B03002", "B03002_004", "Non-Hispanic Black population")
    S("B03001", ["B03001_004"], ["B03001_003"], "Mexican origin (share of Latino pop.)")
    S("B03001", ["B03001_005"], ["B03001_003"], "Puerto Rican origin (share of Latino pop.)")
    S("B05002", ["B05002_013"], ["B05002_001"], "Foreign-born")
    S("B01001", [f"B01001_{i:03d}" for i in (3, 4, 5, 6, 27, 28, 29, 30)], ["B01001_001"], "Under 18")
    S("B01001", [f"B01001_{i:03d}" for i in list(range(20, 26)) + list(range(44, 50))], ["B01001_001"], "Age 65+")
    S("B01001", [f"B01001_{i:03d}" for i in (8, 9, 10, 11, 12, 32, 33, 34, 35, 36)], ["B01001_001"], "Age 20–34")
    S("B11001", ["B11001_002"], ["B11001_001"], "Family households")
    C("B11001", "B11001_001", "Households")
    # language (B16004: pop 5+, three age groups; Spanish blocks start at 04/26/48 (5-17,18-64,65+))
    lb = labels(year, "acs/acs5", "B16004")
    sp = [k[:-1] for k, l in lb.items() if k.endswith("E") and re.search(r"Speak Spanish$", l)]
    sp_lt = [k[:-1] for k, l in lb.items() if k.endswith("E") and "Speak Spanish!!" in l and re.search(r'Speak English "?(well|not well|not at all)"?$', l)]
    S("B16004", sp, ["B16004_001"], "Speaks Spanish at home (pop. 5+)")
    S("B16004", sp_lt, sp, "Spanish speakers who speak English less than 'very well'")
    lt = "C16002" if load(year, "C16002") is not None else "B16002"
    lbl = labels(year, "acs/acs5", lt)
    lim = [k[:-1] for k, l in lbl.items() if k.endswith("E") and (("Limited English speaking household" in l and "Not" not in l.split("!!")[-1]) or "No one 14 and over speaks English" in l)]
    S(lt, lim, [f"{lt}_001"], "Limited-English-speaking households")
    spl = [k[:-1] for k, l in lbl.items() if k.endswith("E") and l.split("!!")[-1].lower().startswith("limited english") and "Spanish" in l]
    # education (B15002: 25+ by sex)
    lb = labels(year, "acs/acs5", "B15002")
    lesshs = [k[:-1] for k, l in lb.items() if k.endswith("E") and re.search(r"(No schooling completed|Nursery to 4th grade|5th and 6th grade|7th and 8th grade|9th grade|10th grade|11th grade|12th grade, no diploma)$", l)]
    ba = [k[:-1] for k, l in lb.items() if k.endswith("E") and re.search(r"(Bachelor's degree|Master's degree|Professional school degree|Doctorate degree)$", l)]
    S("B15002", lesshs, ["B15002_001"], "Less than high school (25+)")
    S("B15002", ba, ["B15002_001"], "Bachelor's degree or higher (25+)")
    # income
    r = MED("B19001", "Median household income")
    t, keep = r
    v_ = [x for x, _ in keep]
    tot = t[v_].sum(axis=1)
    for lab, lo, hi in [("Household income < $25k", 0, 25000), ("Household income $25k–50k", 25000, 50000),
                        ("Household income $50k–100k", 50000, 100000), ("Household income $100k+", 100000, 1e12)]:
        sel = [x for x, b in keep if b[0] >= lo and b[0] < hi]
        add(year, src, lab + " (nominal brackets)", "%", (t[sel].sum(axis=1) / tot * 100).to_dict())
    S("B17001", ["B17001_002"], ["B17001_001"], "Poverty rate")
    if load(year, "B17010") is not None:
        S("B17010", ["B17010_002"], ["B17010_001"], "Family poverty rate")
    if load(year, "B23025") is not None:
        S("B23025", ["B23025_005"], ["B23025_003"], "Unemployment rate (civilian labor force)")
        S("B23025", ["B23025_004"], ["B23025_001"], "Employment-to-population ratio (16+)")
    # health insurance (B27001: by sex x age; 'No health insurance coverage' leaves)
    if load(year, "B27001") is not None:
        lb = labels(year, "acs/acs5", "B27001")
        noins = [k[:-1] for k, l in lb.items() if k.endswith("E") and l.endswith("No health insurance coverage")]
        S("B27001", noins, ["B27001_001"], "Uninsured (all ages)")
        for grp, pat in [("working-age (18/19–64)", r"(18 to 24|19 to 25|25 to 34|26 to 34|35 to 44|45 to 54|55 to 64) years"), ("children (under 18/19)", r"(Under 6|6 to 17|6 to 18) years"), ("65+", r"(65 to 74 years|75 years and over)")]:
            n = [k[:-1] for k, l in lb.items() if k.endswith("E") and l.endswith("No health insurance coverage") and re.search(pat, l)]
            dd = [k[:-1] for k, l in lb.items() if k.endswith("E") and re.search(pat + r"$", l)]
            S("B27001", n, dd, f"Uninsured, age {grp}")
    # housing
    C("B25001", "B25001_001", "Housing units")
    S("B25002", ["B25002_003"], ["B25002_001"], "Vacant housing units")
    S("B25003", ["B25003_002"], ["B25003_001"], "Owner-occupied households")
    MED("B25063", "Median gross rent", skip_first=2, extra=lambda l: "With cash rent!!" in l)
    MED("B25075", "Median home value (owner-occupied)")
    S("B25070", ["B25070_007", "B25070_008", "B25070_009", "B25070_010"], [f"B25070_{i:03d}" for i in range(2, 11)], "Renters cost-burdened (30%+ of income)")
    S("B25070", ["B25070_010"], [f"B25070_{i:03d}" for i in range(2, 11)], "Renters severely cost-burdened (50%+)")
    S("B25091", ["B25091_008", "B25091_009", "B25091_010", "B25091_011"], [f"B25091_{i:03d}" for i in range(3, 12)], "Owners with mortgage cost-burdened (30%+)")
    # long-tenure households: moved in 15+ years before the end of the survey period
    lb = labels(year, "acs/acs5", "B25038")
    old = []
    for k, l in lb.items():
        if k.endswith("E") and "Moved in" in l:
            yrs = [int(x) for x in re.findall(r"(\d{4})", l)]
            if yrs and max(yrs) <= year - 15:
                old.append(k[:-1])
    S("B25038", old, ["B25038_001"], "Householders who moved in 15+ years ago", note="long-tenure proxy; brackets differ by vintage")
    # commute / tech
    S("B08301", ["B08301_021"], ["B08301_001"], "Works from home (workers 16+)")
    S("B08301", ["B08301_010"], ["B08301_001"], "Commutes by public transit")
    if load(year, "B28002") is not None:
        lb = labels(year, "acs/acs5", "B28002")
        bb = [k[:-1] for k, l in lb.items() if k.endswith("E") and l.endswith("Broadband of any type")]
        noint = [k[:-1] for k, l in lb.items() if k.endswith("E") and l.endswith("No Internet access")]
        S("B28002", bb, ["B28002_001"], "Households with broadband subscription")
        S("B28002", noint, ["B28002_001"], "Households with no internet access")
        lb = labels(year, "acs/acs5", "B28001")
        nocomp = [k[:-1] for k, l in lb.items() if k.endswith("E") and l.endswith("No Computer")]
        smart_only = [k[:-1] for k, l in lb.items() if k.endswith("E") and "Smartphone with no other type" in l]
        S("B28001", nocomp, ["B28001_001"], "Households with no computer")
        if smart_only:
            S("B28001", smart_only, ["B28001_001"], "Households with smartphone only (no other computer)")
    lb = labels(year, "acs/acs5", "C24010")
    tech = [k[:-1] for k, l in lb.items() if k.endswith("E") and l.endswith("Computer, engineering, and science occupations")]
    mbsa = [k[:-1] for k, l in lb.items() if k.endswith("E") and re.search(r"Management, business, science, and arts occupations$", l)]
    serv = [k[:-1] for k, l in lb.items() if k.endswith("E") and re.search(r"!!Service occupations$", l)]
    prod = [k[:-1] for k, l in lb.items() if k.endswith("E") and re.search(r"Production, transportation, and material moving occupations$", l)]
    S("C24010", tech, ["C24010_001"], "Computer, engineering & science occupations (employed residents)")
    S("C24010", mbsa, ["C24010_001"], "Management, business, science & arts occupations")
    S("C24010", serv, ["C24010_001"], "Service occupations")
    S("C24010", prod, ["C24010_001"], "Production, transportation & material moving occupations")
    lb = labels(year, "acs/acs5", "C24030")
    info = [k[:-1] for k, l in lb.items() if k.endswith("E") and l.endswith("!!Information")]
    prof = [k[:-1] for k, l in lb.items() if k.endswith("E") and re.search(r"Professional, scientific, and management, and administrative,? and waste management services$", l)]
    S("C24030", info, ["C24030_001"], "Residents employed in Information industry")
    S("C24030", prof, ["C24030_001"], "Residents employed in Professional, scientific, mgmt & admin services")


for y in ACS_YEARS:
    acs_block(y)
    print("ACS", y, "done")

# ---------------- decennial
def dec(year, table, cols):
    d = load(year, table)
    return to_ca(d, tract_vintage(year, "dec"), cols)

t = dec(2000, "sf1", ["P001001", "P004001", "P004002", "P004005", "P004006", "PCT011003", "PCT011004", "PCT011005", "H004001", "H004002", "P015001"])
add(2000, "Census 2000 SF1", "Total population", "count", t.P001001.to_dict())
add(2000, "Census 2000 SF1", "Hispanic or Latino population", "count", t.P004002.to_dict())
add(2000, "Census 2000 SF1", "Non-Hispanic White population", "count", t.P004005.to_dict())
add(2000, "Census 2000 SF1", "Non-Hispanic Black population", "count", t.P004006.to_dict())
add(2000, "Census 2000 SF1", "Hispanic or Latino", "%", (t.P004002 / t.P004001 * 100).to_dict())
add(2000, "Census 2000 SF1", "Mexican origin (share of Latino pop.)", "%", (t.PCT011004 / t.PCT011003 * 100).to_dict())
add(2000, "Census 2000 SF1", "Owner-occupied households", "%", (t.H004002 / t.H004001 * 100).to_dict())
add(2000, "Census 2000 SF1", "Households", "count", t.H004001.to_dict())
for g, var, ind, cpiyear in [("P052", None, "Median household income", 1999), ("H062", None, "Median gross rent", 2000), ("H084", None, "Median home value (owner-occupied)", 2000)]:
    d = load(2000, f"sf3_{g}")
    lb = labels(2000, "dec/sf3", g)
    vars_ = sorted(k for k in lb if re.fullmatch(g + r"\d{3}", k))[1:]
    if g == "H062":
        vars_ = [x for x in vars_ if "With cash rent!!" in lb[x]]
    b = bracket_bounds([lb[x] for x in vars_])
    keep = [(x, bb) for x, bb in zip(vars_, b) if bb is not None]
    tt = to_ca(d, "00", [x for x, _ in keep])
    med = {ca: interp_median(tt.loc[ca, [x for x, _ in keep]].values, [bb for _, bb in keep]) for ca in tt.index}
    add(2000, "Census 2000 SF3", ind + " (nominal $)", "$", med)
    add(2000, "Census 2000 SF3", ind + " (2024 $)", "$2024", {k: x * CPI[2024] / CPI[cpiyear] for k, x in med.items()})
    if g == "P052":
        tot = tt.sum(axis=1)
        for lab, lo, hi in [("Household income < $25k", 0, 25000), ("Household income $25k–50k", 25000, 50000),
                            ("Household income $50k–100k", 50000, 100000), ("Household income $100k+", 100000, 1e12)]:
            sel = [x for x, bb in keep if bb[0] >= lo and bb[0] < hi]
            add(2000, "Census 2000 SF3", lab + " (nominal brackets)", "%", (tt[sel].sum(axis=1) / tot * 100).to_dict())
d = load(2000, "sf3_P087"); tt = to_ca(d, "00", ["P087001", "P087002"])
add(2000, "Census 2000 SF3", "Poverty rate", "%", (tt.P087002 / tt.P087001 * 100).to_dict())
d = load(2000, "sf3_P090"); tt = to_ca(d, "00", ["P090001", "P090002"])
add(2000, "Census 2000 SF3", "Family poverty rate", "%", (tt.P090002 / tt.P090001 * 100).to_dict())
# households below $25,000 in 2015 dollars (= $17,573 in 1999 dollars), interpolated within the P052 bracket
d = load(2000, "sf3_P052"); lb = labels(2000, "dec/sf3", "P052")
vars_ = sorted(k for k in lb if re.fullmatch(r"P052\d{3}", k))[1:]
bb = bracket_bounds([lb[x] for x in vars_]); tt = to_ca(d, "00", vars_)
thr = 25000 * CPI[1999] / CPI[2015]
def _below(row):
    tot = sum(row[x] for x in vars_); acc = 0.0
    for x, (lo, hi) in zip(vars_, bb):
        if hi is not None and hi <= thr: acc += row[x]
        elif lo < thr: acc += row[x] * (thr - lo) / ((hi or thr) - lo)
    return acc / tot * 100
add(2000, "Census 2000 SF3", "Household income < $25k (2015 dollars)", "%", {ca: _below(tt.loc[ca]) for ca in tt.index})
d = load(2000, "sf3_P037"); lb = labels(2000, "dec/sf3", "P037")
ba = [k for k, l in lb.items() if re.fullmatch(r"P037\d{3}", k) and re.search(r"(Bachelor's degree|Master's degree|Professional school degree|Doctorate degree)$", l)]
lh = [k for k, l in lb.items() if re.fullmatch(r"P037\d{3}", k) and re.search(r"(No schooling completed|Nursery to 4th grade|5th and 6th grade|7th and 8th grade|9th grade|10th grade|11th grade|12th grade, no diploma)$", l)]
tt = to_ca(d, "00", ["P037001"] + ba + lh)
add(2000, "Census 2000 SF3", "Bachelor's degree or higher (25+)", "%", (tt[ba].sum(axis=1) / tt.P037001 * 100).to_dict())
add(2000, "Census 2000 SF3", "Less than high school (25+)", "%", (tt[lh].sum(axis=1) / tt.P037001 * 100).to_dict())

t = dec(2010, "sf1", ["P001001", "P005001", "P005003", "P005004", "P005010", "PCT011003", "PCT011004", "H004001", "H004002", "H004003", "P018001", "P018002"])
src = "Census 2010 SF1"
add(2010, src, "Total population", "count", t.P001001.to_dict())
add(2010, src, "Hispanic or Latino population", "count", t.P005010.to_dict())
add(2010, src, "Non-Hispanic White population", "count", t.P005003.to_dict())
add(2010, src, "Non-Hispanic Black population", "count", t.P005004.to_dict())
add(2010, src, "Hispanic or Latino", "%", (t.P005010 / t.P005001 * 100).to_dict())
add(2010, src, "Mexican origin (share of Latino pop.)", "%", (t.PCT011004 / t.PCT011003 * 100).to_dict())
add(2010, src, "Owner-occupied households", "%", ((t.H004002 + t.H004003) / t.H004001 * 100).to_dict())
add(2010, src, "Family households", "%", (t.P018002 / t.P018001 * 100).to_dict())
add(2010, src, "Households", "count", t.H004001.to_dict())
t = dec(2020, "dhc", ["P1_001N", "P9_001N", "P9_002N", "P9_005N", "P9_006N", "H4_001N", "H4_002N", "H4_003N", "P16_001N", "P16_002N"])
src = "Census 2020 DHC"
add(2020, src, "Total population", "count", t.P1_001N.to_dict())
add(2020, src, "Hispanic or Latino population", "count", t.P9_002N.to_dict())
add(2020, src, "Non-Hispanic White population", "count", t.P9_005N.to_dict())
add(2020, src, "Non-Hispanic Black population", "count", t.P9_006N.to_dict())
add(2020, src, "Hispanic or Latino", "%", (t.P9_002N / t.P9_001N * 100).to_dict())
add(2020, src, "Owner-occupied households", "%", ((t.H4_002N + t.H4_003N) / t.H4_001N * 100).to_dict())
add(2020, src, "Family households", "%", (t.P16_002N / t.P16_001N * 100).to_dict())
add(2020, src, "Households", "count", t.H4_001N.to_dict())

D = pd.DataFrame(ROWS)
D["value"] = D.value.astype(float).round(2); D["moe"] = D.moe.astype(float).round(2)
D.to_csv(TAB / "census_indicators_ca.csv", index=False)

# significance 2011-15 -> 2020-24 (ACS, same-unit indicators)
a = D[D.source.str.startswith("ACS")]
p = a.pivot_table(index=["geo", "indicator", "unit"], columns="year", values=["value", "moe"])
rows = []
for (g, ind, u), r in p.iterrows():
    for y0, y1 in [(2010, 2024), (2015, 2024)]:
        v0, v1 = r.get(("value", y0)), r.get(("value", y1))
        m0, m1 = r.get(("moe", y0)), r.get(("moe", y1))
        if pd.notna(v0) and pd.notna(v1):
            z = (v1 - v0) / np.sqrt((m0 / 1.645) ** 2 + (m1 / 1.645) ** 2) if pd.notna(m0) and pd.notna(m1) and (m0 + m1) > 0 else np.nan
            rows.append(dict(geo=g, indicator=ind, unit=u, base=LABEL_YEAR[y0], end=LABEL_YEAR[y1], v0=v0, v1=v1,
                             change=v1 - v0, z=round(z, 2) if pd.notna(z) else np.nan,
                             significant_90=(abs(z) > 1.645) if pd.notna(z) else None))
pd.DataFrame(rows).to_csv(TAB / "census_change_significance.csv", index=False)
print(len(D), "rows")
w = D[D.ca_num.isin([31, 0])].pivot_table(index="indicator", columns=["ca_num", "year"], values="value")
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
print(w.round(1).to_string())
