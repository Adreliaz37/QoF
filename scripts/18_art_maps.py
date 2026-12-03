"""
Data-driven illustrations for the report (original artwork, no third-party images).
Source: City of Chicago, Building Footprints (syp8-uezg), active buildings, fields year_built/stories.
  - report/img/cover_buildings.png : figure-ground of every building in and around Pilsen (transparent, for the navy cover)
  - outputs/figures/X1_buildings_by_era.png : every Pilsen building coloured by era of construction (full-page plate)
  - outputs/tables/buildings_by_era.csv
Note: year_built in the footprint file comes from City records of varying completeness; 0/blank = unknown.
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from shapely.geometry import shape, Point
from viz_style import *  # noqa

ROOT = Path(__file__).resolve().parents[1]
IMG = ROOT / "report/img"; IMG.mkdir(parents=True, exist_ok=True)
raw = json.load(open(ROOT / "data/raw/art/footprints_pilsen_box.json"))
ca = {int(f["properties"]["area_numbe"]): shape(f["geometry"]) for f in json.load(open(ROOT / "data/raw/geo/ca_all.geojson"))["features"]}
P = ca[31]

polys, yrs, inside = [], [], []
for r in raw:
    g = r.get("the_geom")
    if not g:
        continue
    for poly in g["coordinates"]:
        ring = np.asarray(poly[0])
        if len(ring) < 3:
            continue
        polys.append(ring)
        y = pd.to_numeric(r.get("year_built"), errors="coerce")
        yrs.append(y if y and 1830 < y <= 2026 else np.nan)
        c = ring.mean(axis=0)
        inside.append(P.contains(Point(c[0], c[1])))
yrs = np.array(yrs); inside = np.array(inside)
ASPECT = 1 / np.cos(np.radians(41.85))

# --- cover: transparent figure-ground, Pilsen bright, context faint
fig = plt.figure(figsize=(8.5, 6.2), dpi=300)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_axis_off()
ctx = [p for p, i in zip(polys, inside) if not i]
pil = [p for p, i in zip(polys, inside) if i]
newer = [p for p, i, y in zip(polys, inside, yrs) if i and y >= 2000]
ax.add_collection(PolyCollection(ctx, facecolors="#ffffff", alpha=0.10, edgecolors="none"))
ax.add_collection(PolyCollection(pil, facecolors="#9fc3ee", alpha=0.85, edgecolors="none"))
ax.add_collection(PolyCollection(newer, facecolors="#f2a600", alpha=0.95, edgecolors="none"))
xs = np.concatenate([p[:, 0] for p in polys]); ys = np.concatenate([p[:, 1] for p in polys])
ax.set_xlim(np.percentile(xs, 1), np.percentile(xs, 99)); ax.set_ylim(np.percentile(ys, 1), np.percentile(ys, 99))
ax.set_aspect(ASPECT)
fig.savefig(IMG / "cover_buildings.png", transparent=True, dpi=300)
plt.close(fig)

# --- plate: Pilsen buildings by era
ERAS = [("Before 1900", 0, 1900, "#0f2a4a"), ("1900–1944", 1900, 1945, "#257de0"), ("1945–1999", 1945, 2000, "#9fc3ee"),
        ("2000–2026", 2000, 2100, "#f47230")]
fig, ax = plt.subplots(figsize=(7.2, 5.6), dpi=220)
ax.set_axis_off()
ax.add_collection(PolyCollection([p for p, i, y in zip(polys, inside, yrs) if i and np.isnan(y)], facecolors="#d9d9d9", edgecolors="none"))
rows = []
for lab, lo, hi, col in ERAS:
    sel = [p for p, i, y in zip(polys, inside, yrs) if i and lo <= y < hi]
    ax.add_collection(PolyCollection(sel, facecolors=col, edgecolors="none"))
    rows.append(dict(era=lab, buildings=len(sel)))
rows.append(dict(era="Unknown", buildings=int((inside & np.isnan(yrs)).sum())))
bx, by = P.exterior.xy if P.geom_type == "Polygon" else max(P.geoms, key=lambda g: g.area).exterior.xy
ax.plot(bx, by, color=INK, lw=0.8)
ax.set_xlim(min(bx) - 0.002, max(bx) + 0.002); ax.set_ylim(min(by) - 0.002, max(by) + 0.002); ax.set_aspect(ASPECT)
B = pd.DataFrame(rows); B["share_known_%"] = (B.buildings / B[B.era != "Unknown"].buildings.sum() * 100).round(1)
B.loc[B.era == "Unknown", "share_known_%"] = np.nan
B.to_csv(ROOT / "outputs/tables/buildings_by_era.csv", index=False)
from matplotlib.patches import Patch
h = [Patch(fc=c, label=f"{l}  ({B.loc[B.era == l, 'share_known_%'].iloc[0]:.0f}%)") for l, _, _, c in ERAS] + [Patch(fc="#d9d9d9", label="Year unknown")]
ax.legend(handles=h, loc="upper left", fontsize=7.2, frameon=False, bbox_to_anchor=(0.0, 0.02), ncol=5, handlelength=1.2, columnspacing=1.2)
fig.text(0, -0.035, "Source: City of Chicago, Building Footprints (syp8-uezg), active buildings; year built as recorded by the City (completeness varies; 1899 is often used for \"before 1900\"). Shares exclude unknown years.",
         fontsize=6, color=INK2)
fig.savefig(ROOT / "outputs/figures/X1_buildings_by_era.png", dpi=220, bbox_inches="tight", pad_inches=0.05)
fig.savefig(ROOT / "outputs/figures/X1_buildings_by_era.svg", bbox_inches="tight", pad_inches=0.05)
plt.close(fig)
print(B.to_string(index=False), "inside:", int(inside.sum()))
