"""
Census tract -> Chicago Community Area crosswalks for 2000, 2010 and 2020 tract vintages.

2020 tracts: assigned by internal point (Census Gazetteer INTPTLAT/LONG) in CA polygon.
2010 tracts: Census 2020<->2010 tract relationship file; a 2010 tract's weight in a CA is
             the share of its land area that falls in 2020 tracts belonging to that CA.
2000 tracts: Census 2000<->2010 tract relationship file; a 2000 tract is allocated to 2010
             tracts by the 2010 population living in each part (POP10PT), then to CAs as above.
Count variables are allocated with these weights; tracts with weight < 0.5% are dropped.
Output: data/processed/xwalk_tract{00,10,20}_ca.csv  (geoid, ca_num, ca_name, w)
"""
import json
from pathlib import Path
import pandas as pd
from shapely.geometry import shape, Point
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parents[1]
G = ROOT / "data/raw/geo"
OUT = ROOT / "data/processed"; OUT.mkdir(parents=True, exist_ok=True)

ca = json.load(open(G / "ca_all.geojson"))["features"]
polys = [shape(f["geometry"]) for f in ca]
nums = [int(f["properties"]["area_numbe"]) for f in ca]
names = {int(f["properties"]["area_numbe"]): f["properties"]["community"].title() for f in ca}
tree = STRtree(polys)

g20 = pd.read_csv(G / "gaz2020.txt", sep="\t", dtype={"GEOID": str})
g20.columns = [c.strip() for c in g20.columns]
g20 = g20[g20.GEOID.str.startswith("17031")]
rows = []
for gid, lat, lon in zip(g20.GEOID, g20.INTPTLAT, g20.INTPTLONG):
    p = Point(lon, lat)
    for i in tree.query(p):
        if polys[i].contains(p):
            rows.append((gid, nums[i], 1.0)); break
x20 = pd.DataFrame(rows, columns=["geoid", "ca_num", "w"])

r = pd.read_csv(G / "rel1020.txt", sep="|", dtype=str, encoding="utf-8-sig")
r = r[r.GEOID_TRACT_10.str.startswith("17031")]
r["part"] = pd.to_numeric(r.AREALANDPART if "AREALANDPART" in r else r.iloc[:, -2], errors="coerce")
r["tot10"] = pd.to_numeric(r.AREALAND_TRACT_10, errors="coerce")
r = r.merge(x20[["geoid", "ca_num"]], left_on="GEOID_TRACT_20", right_on="geoid")
r["w"] = r.part / r.tot10
x10 = r.groupby(["GEOID_TRACT_10", "ca_num"]).w.sum().reset_index().rename(columns={"GEOID_TRACT_10": "geoid"})

c = ["S00", "C00", "T00", "GEOID00", "POP00", "HU00", "PART00", "AREA00", "AREALAND00",
     "S10", "C10", "T10", "GEOID10", "POP10", "HU10", "PART10", "AREA10", "AREALAND10",
     "AREAPT", "AREALANDPT", "AREAPCT00PT", "ARELANDPCT00PT", "AREAPCT10PT", "AREALANDPCT10PT",
     "POP10PT", "POPPCT00", "POPPCT10", "HU10PT", "HUPCT00", "HUPCT10"]
r0 = pd.read_csv(G / "rel0010.txt", header=None, names=c, dtype=str)
r0 = r0[r0.GEOID00.str.startswith("17031")].copy()
r0["pop"] = pd.to_numeric(r0.POP10PT); r0["area"] = pd.to_numeric(r0.AREALANDPT)
tot = r0.groupby("GEOID00")[["pop", "area"]].transform("sum")
r0["w0"] = (r0["pop"] / tot["pop"]).where(tot["pop"] > 0, r0.area / tot["area"])
r0 = r0.merge(x10, left_on="GEOID10", right_on="geoid")
r0["w"] = r0.w0 * r0.w
x00 = r0.groupby(["GEOID00", "ca_num"]).w.sum().reset_index().rename(columns={"GEOID00": "geoid"})

for nm, x in [("00", x00), ("10", x10), ("20", x20)]:
    x = x[x.w >= 0.005].copy()
    x["ca_name"] = x.ca_num.map(names)
    x.to_csv(OUT / f"xwalk_tract{nm}_ca.csv", index=False)
    lws = x[x.ca_num == 31]
    print(nm, "tracts:", x.geoid.nunique(), "| CA31 tracts:", len(lws), "sum w:", round(lws.w.sum(), 2))
