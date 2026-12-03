"""
Download tract-level Census tables for Cook County, IL (state 17, county 031).

ACS 5-year vintages: 2010 (2006-10), 2015 (2011-15, the 2017 plan's baseline), 2017 (2013-17,
first 5-yr with computer/internet tables at tract level), 2019 (2015-19) and 2024 (2020-24, latest).
Decennial: 2000 SF1/SF3, 2010 SF1, 2020 DHC.

API key: env CENSUS_API_KEY or ~/.config/qof/census_api_key (never stored in the repo).
Output: data/raw/census/{vintage}_{table}.csv (estimates + MOEs, as returned by the API)
"""
import os, io, time, json, urllib.request, urllib.parse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/raw/census"; OUT.mkdir(parents=True, exist_ok=True)
KEY = os.environ.get("CENSUS_API_KEY") or Path("~/.config/qof/census_api_key").expanduser().read_text().strip()

ACS_TABLES = {
    # table: first vintage available as ACS 5-yr at tract level
    "B01003": 2010, "B03002": 2010, "B03001": 2010, "B01001": 2010, "B11001": 2010,
    "B15002": 2010, "B19001": 2010, "B19013": 2010, "B17001": 2010, "B17010": 2010, "B25001": 2010,
    "B25002": 2010, "B25003": 2010, "B25063": 2010, "B25064": 2010, "B25075": 2010,
    "B25077": 2010, "B25070": 2010, "B25091": 2010, "B16004": 2010, "C16002": 2011, "B16002": 2010,
    "B05002": 2010, "B08301": 2010, "C24010": 2010, "C24030": 2010, "B25038": 2010,
    "B27001": 2012, "B23025": 2011, "B28001": 2017, "B28002": 2017,
}
ACS_YEARS = [2010, 2015, 2017, 2019, 2024]
DEC = {
    ("2000", "dec/sf1"): ["P001001", "P004001", "P004002", "P004005", "P004006", "PCT011001", "PCT011003",
                          "PCT011004", "PCT011005", "H004001", "H004002", "H004003", "P015001", "P018001", "P018002"],
    ("2000", "dec/sf3"): "P052 P053 P087 P090 H062 H063 H084 H085 P037".split(),
    ("2010", "dec/sf1"): ["P001001", "P005001", "P005003", "P005004", "P005010", "PCT011001", "PCT011003",
                          "PCT011004", "PCT011005", "H004001", "H004002", "H004003", "H004004", "P018001", "P018002"],
    ("2020", "dec/dhc"): ["P1_001N", "P9_001N", "P9_002N", "P9_005N", "P9_006N", "H4_001N", "H4_002N",
                          "H4_003N", "H4_004N", "P16_001N", "P16_002N"],
}


def get(url, tries=5):
    for t in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=180) as r:
                return json.loads(r.read())
        except Exception as e:
            if t == tries - 1:
                raise RuntimeError(f"{e} :: {url.split('&key=')[0]}")
            time.sleep(2 * (t + 1))


def fetch(year, ds, get_expr, name):
    f = OUT / f"{year}_{name}.csv"
    if f.exists():
        return f.name, "cached"
    url = (f"https://api.census.gov/data/{year}/{ds}?get=NAME,{get_expr}"
           f"&for=tract:*&in=state:17%20county:031&key={KEY}")
    try:
        rows = get(url)
    except RuntimeError as e:
        return f.name, f"FAILED {e}"
    df = pd.DataFrame(rows[1:], columns=rows[0])
    df["geoid"] = df.state + df.county + df.tract
    df.to_csv(f, index=False)
    return f.name, len(df)


jobs = []
for tab, first in ACS_TABLES.items():
    for y in ACS_YEARS:
        if y >= first:
            jobs.append((y, "acs/acs5", f"group({tab})", tab))
for (y, ds), items in DEC.items():
    if ds == "dec/sf3":
        for g in items:
            jobs.append((y, ds, f"group({g})", f"sf3_{g}"))
    else:
        jobs.append((y, ds, ",".join(items), ds.split("/")[1]))

with ThreadPoolExecutor(4) as ex:
    for name, res in ex.map(lambda j: fetch(*j), jobs):
        if str(res).startswith("FAILED"):
            print(name, res[:160])
missing = [j for j in jobs if not (OUT / f"{j[0]}_{j[3]}.csv").exists()]
print(f"{len(jobs)} requests; missing: {missing}")
