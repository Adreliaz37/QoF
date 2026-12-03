"""Census figures (English, print). Run after 12 and 14."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Patch
from shapely.geometry import shape
from viz_style import *  # noqa

TAB = ROOT / "outputs/tables"
D = pd.read_csv(TAB / "census_indicators_ca.csv")
ACS = D[D.source.str.startswith("ACS")]
SRC_ACS = "Source: U.S. Census Bureau, ACS 5-year estimates (tract tables aggregated to community areas). Analysis: Pilsen QoL 2026 Update."
SRC_ALL = "Source: U.S. Census Bureau, Census 2000/2010/2020 and ACS 5-year estimates. Dollars adjusted to 2024 with CPI-U."
PER = {2010: "2006–\n2010", 2015: "2011–\n2015", 2017: "2013–\n2017", 2019: "2015–\n2019", 2024: "2020–\n2024"}
THREE = ["Lower West Side (Pilsen)", "South Lawndale (Little Village)", "City of Chicago"]
C3 = {THREE[0]: PILSEN, THREE[1]: PEER, THREE[2]: CHICAGO}


def val(geo, ind, year, src=None):
    s = D[(D.geo == geo) & (D.indicator == ind) & (D.year == year)]
    if src:
        s = s[s.source.str.contains(src)]
    return s.value.iloc[0] if len(s) else np.nan


def _repel(vals, span, gap=0.075):
    """Return label y-positions separated by at least gap*span, keeping order."""
    order = np.argsort(vals); pos = np.array(vals, float)[order].copy()
    for i in range(1, len(pos)):
        pos[i] = max(pos[i], pos[i - 1] + gap * span)
    out = np.empty_like(pos); out[order] = pos
    return out


def series(ax, ind, geos=THREE, years=(2010, 2015, 2019, 2024), extra2000=False, fmt="{:.0f}%", money=False, ylim=None):
    xs = list(range(len(years) + (1 if extra2000 else 0)))
    labels = (["2000"] if extra2000 else []) + [PER[y] for y in years]
    f = (lambda v: f"${v/1000:,.0f}k" if v >= 10000 else f"${v:,.0f}") if money else (lambda v: fmt.format(v))
    allv, ends, starts = [], [], []
    for g in geos:
        ys = ([val(g, ind, 2000, "2000")] if extra2000 else []) + [val(g, ind, y, "ACS") for y in years]
        ax.plot(xs, ys, color=C3.get(g, color_for(g)), lw=2, marker="o", ms=4.5, mec="white", mew=1.2)
        allv += [v for v in ys if pd.notna(v)]; ends.append(ys[-1]); starts.append(ys[0])
    lo, hi = (ylim if ylim else (0 if not money else min(allv) * 0.8, max(allv) * 1.15))
    ax.set_ylim(lo, hi); span = hi - lo
    for y_, lab_ in zip(_repel(ends, span), ends):
        ax.annotate(f(lab_), (xs[-1], y_), xytext=(7, 0), textcoords="offset points", va="center", fontsize=7.5, color=INK)
    if all(pd.notna(starts)):
        for y_, lab_ in zip(_repel(starts, span), starts):
            ax.annotate(f(lab_), (xs[0], y_), xytext=(-7, 0), textcoords="offset points", va="center", ha="right", fontsize=7.2, color=INK2)
    ax.set_xticks(xs); ax.set_xticklabels(labels); ax.set_xlim(-0.75, len(xs) - 0.2)
    ax.grid(axis="x", visible=False)


def legend3(fig, geos=THREE, y=1.0):
    h = [plt.Line2D([], [], color=C3.get(g, color_for(g)), lw=2, marker="o", ms=4.5, mec="white") for g in geos]
    fig.legend(h, [short(g) for g in geos], loc="upper right", ncol=len(geos), bbox_to_anchor=(1, y), fontsize=7.5)


# P1 population
fig, ax = plt.subplots(figsize=(7, 2.7))
pts = [("1980*", 44951, True), ("1990*", 45654, True), ("2000", val(THREE[0], "Total population", 2000), False),
       ("2010", val(THREE[0], "Total population", 2010, "Census"), False), ("2020", val(THREE[0], "Total population", 2020), False),
       ("2020–24\nACS", val(THREE[0], "Total population", 2024, "ACS"), False)]
for i, (lab_, v, rep) in enumerate(pts):
    ax.bar(i, v, 0.55, color="white" if rep else PILSEN, edgecolor=PILSEN, hatch="////" if rep else None, lw=1)
    ax.text(i, v + 600, f"{v:,.0f}", ha="center", fontsize=8, color=INK)
ax.set_xticks(range(len(pts))); ax.set_xticklabels([p[0] for p in pts]); ax.set_ylim(0, 52000)
ax.yaxis.set_major_formatter(lambda v, p: f"{v/1000:.0f}k"); ax.grid(axis="x", visible=False)
title(ax, "Pilsen population, 1980–2024", "Lower West Side (Community Area 31). *1980/1990 as reported in the 2017 plan (p.8), not re-verified")
save(fig, "P1_population", "Source: U.S. Census Bureau, Census 2000/2010/2020 (SF1, DHC), ACS 2020–24; 1980–90 from 2017 QoL Plan p.8.")

# P2 Latino share dumbbell 2000 -> 2020
fig, ax = plt.subplots(figsize=(7, 3.0))
geos = GEO_ORDER
for i, g in enumerate(geos[::-1]):
    a, b = val(g, "Hispanic or Latino", 2000), val(g, "Hispanic or Latino", 2020)
    ax.plot([a, b], [i, i], color=GRID, lw=3, solid_capstyle="round", zorder=1)
    ax.scatter(a, i, s=36, color=BASE, zorder=2, edgecolor="white", lw=1.2)
    ax.scatter(b, i, s=40, color=color_for(g), zorder=3, edgecolor="white", lw=1.2)
    ax.text(max(a, b) + 2, i, f"{a:.0f}% → {b:.0f}%", va="center", fontsize=7.5, color=INK)
ax.set_yticks(range(len(geos))); ax.set_yticklabels([short(g) for g in geos[::-1]])
for t in ax.get_yticklabels():
    if t.get_text() == "Pilsen":
        t.set_fontweight("bold"); t.set_color(INK)
ax.set_xlim(0, 110); ax.xaxis.set_major_formatter(lambda v, p: f"{v:.0f}%"); ax.grid(axis="y", visible=False)
ax.legend(handles=[plt.Line2D([], [], ls="", marker="o", color=BASE, label="2000"), plt.Line2D([], [], ls="", marker="o", color=PILSEN, label="2020")], loc="lower right", fontsize=7.5)
title(ax, "Latino share of residents, 2000 → 2020", "Decennial census counts; grey = 2000")
save(fig, "P2_latino_share", "Source: U.S. Census Bureau, Census 2000 SF1 (P004), Census 2020 DHC (P9). Tracts allocated to community areas.")

# P3 language
fig, axs = plt.subplots(1, 2, figsize=(7, 2.6))
series(axs[0], "Speaks Spanish at home (pop. 5+)"); title(axs[0], "Speak Spanish at home", "% of residents age 5+")
series(axs[1], "Limited-English-speaking households"); title(axs[1], "Limited-English-speaking households", "% of households")
legend3(fig, y=1.12); fig.tight_layout(); save(fig, "P3_language", SRC_ACS + " Tables B16004, B16002/C16002.")

# P4 income + poverty
fig, axs = plt.subplots(1, 2, figsize=(7, 2.6))
series(axs[0], "Median household income (2024 $)", extra2000=True, money=True)
axs[0].yaxis.set_major_formatter(lambda v, p: f"${v/1000:.0f}k"); title(axs[0], "Median household income", "2024 dollars; medians interpolated from distributions")
series(axs[1], "Poverty rate", extra2000=True); title(axs[1], "Poverty rate", "% of persons")
legend3(fig, y=1.12); fig.tight_layout(); save(fig, "P4_income_poverty", SRC_ALL + " Tables P052/P087, B19001/B17001.")

# P5 education & occupations
fig, axs = plt.subplots(1, 2, figsize=(7, 2.6))
series(axs[0], "Bachelor's degree or higher (25+)", extra2000=True); title(axs[0], "Bachelor's degree or higher", "% of adults 25+")
series(axs[1], "Less than high school (25+)", extra2000=True); title(axs[1], "No high-school diploma", "% of adults 25+")
legend3(fig, y=1.12); fig.tight_layout(); save(fig, "P5_education", SRC_ALL + " Tables P037, B15002.")

# P6 housing costs
fig, axs = plt.subplots(1, 2, figsize=(7, 2.6))
series(axs[0], "Median gross rent (2024 $)", extra2000=True, money=True)
axs[0].yaxis.set_major_formatter(lambda v, p: f"${v:,.0f}"); title(axs[0], "Median gross rent", "2024 dollars per month")
series(axs[1], "Median home value (owner-occupied) (2024 $)", extra2000=True, money=True)
axs[1].yaxis.set_major_formatter(lambda v, p: f"${v/1000:.0f}k"); title(axs[1], "Median home value", "Owner-occupied, 2024 dollars")
legend3(fig, y=1.12); fig.tight_layout(); save(fig, "P6_housing_costs", SRC_ALL + " Tables H062/H084, B25063/B25075.")


# P7 dumbbells: rent burden & ownership 2011-15 -> 2020-24
def dumbbell(ax, ind, y0=2015, y1=2024, xmax=100):
    for i, g in enumerate(GEO_ORDER[::-1]):
        a, b = val(g, ind, y0, "ACS"), val(g, ind, y1, "ACS")
        ax.plot([a, b], [i, i], color=GRID, lw=3, zorder=1)
        ax.scatter(a, i, s=30, color=BASE, zorder=2, edgecolor="white", lw=1)
        ax.scatter(b, i, s=34, color=color_for(g), zorder=3, edgecolor="white", lw=1)
        ax.text(max(a, b) + xmax * 0.03, i, f"{b:.0f}%", va="center", fontsize=7.5, color=INK)
    ax.set_yticks(range(len(GEO_ORDER))); ax.set_yticklabels([short(g) for g in GEO_ORDER[::-1]])
    ax.set_xlim(0, xmax); ax.xaxis.set_major_formatter(lambda v, p: f"{v:.0f}%"); ax.grid(axis="y", visible=False)


fig, axs = plt.subplots(1, 2, figsize=(7, 2.9), sharey=True)
dumbbell(axs[0], "Renters cost-burdened (30%+ of income)", xmax=70); title(axs[0], "Renters paying 30%+ of income", "grey = 2011–15, colour = 2020–24")
dumbbell(axs[1], "Owner-occupied households", xmax=70); title(axs[1], "Owner-occupied households", "% of occupied units")
fig.tight_layout(); save(fig, "P7_burden_ownership", SRC_ACS + " Tables B25070, B25003.")

# P8 digital access
inds = [("Households with broadband subscription", "Broadband subscription"), ("Households with no computer", "No computer"),
        ("Households with smartphone only (no other computer)", "Smartphone only")]
fig, axs = plt.subplots(1, 3, figsize=(7, 2.5), sharey=True)
for ax, (ind, lab_) in zip(axs, inds):
    for j, g in enumerate(THREE):
        a, b = val(g, ind, 2017, "ACS"), val(g, ind, 2024, "ACS")
        ax.bar(j - 0.19, a, 0.36, color=BASE); ax.bar(j + 0.19, b, 0.36, color=C3[g])
        ax.text(j + 0.19, b + 1.5, f"{b:.0f}%", ha="center", fontsize=7.2, color=INK)
        ax.text(j - 0.19, a + 1.5, f"{a:.0f}", ha="center", fontsize=6.5, color=INK2)
    ax.set_xticks(range(3)); ax.set_xticklabels([short(g) for g in THREE], fontsize=7.5)
    ax.set_ylim(0, 105); ax.grid(axis="x", visible=False); title(ax, lab_)
axs[0].yaxis.set_major_formatter(lambda v, p: f"{v:.0f}%")
fig.text(0.0, 1.0, "Grey = 2013–17, colour = 2020–24 (% of households)", fontsize=7.5, color=INK2)
fig.tight_layout(); save(fig, "P8_digital_access", SRC_ACS + " Tables B28001, B28002.")

# P9 tech workforce & remote work
fig, axs = plt.subplots(1, 2, figsize=(7, 2.6))
series(axs[0], "Computer, engineering & science occupations (employed residents)", fmt="{:.1f}%")
title(axs[0], "Computer, engineering & science jobs", "% of employed residents")
series(axs[1], "Works from home (workers 16+)"); title(axs[1], "Work from home", "% of workers 16+")
legend3(fig, y=1.12); fig.tight_layout(); save(fig, "P9_tech_workforce", SRC_ACS + " Tables C24010, B08301.")

# P10 / P11 maps
gj = json.load(open(ROOT / "data/raw/geo/tracts2020_cook.geojson"))["features"]
geom = {f["properties"]["GEOID"]: shape(f["geometry"]) for f in gj}
cas = json.load(open(ROOT / "data/raw/geo/ca_all.geojson"))["features"]
STUDY = [31, 30, 28, 60, 59, 58]
T = pd.read_csv(TAB / "tract_typology.csv", dtype={"geoid": str}).set_index("geoid")
S = pd.read_csv(TAB / "tract_segments_study_area.csv", dtype={"geoid": str}).set_index("geoid")


def draw(ax, g, **kw):
    polys = [g] if g.geom_type == "Polygon" else list(g.geoms)
    for p in polys:
        ax.add_patch(Polygon(np.asarray(p.exterior.coords), closed=True, **kw))


def basemap(ax):
    for f in cas:
        n = int(f["properties"]["area_numbe"])
        if n in STUDY:
            g = shape(f["geometry"])
            draw(ax, g, fc="none", ec=INK, lw=1.1, zorder=5)
            c = g.representative_point()
            ax.text(c.x, c.y, f["properties"]["community"].title().replace("Lower West Side", "PILSEN").replace("South Lawndale", "Little Village").replace("Mckinley", "McKinley"),
                    fontsize=6.8, ha="center", va="center", color=INK, zorder=6, fontweight="semibold",
                    bbox=dict(fc="white", ec="none", alpha=0.75, pad=1))
    ax.set_aspect(1 / np.cos(np.radians(41.85))); ax.axis("off"); ax.autoscale_view()


TYC = {"Gentrifying": CHICAGO, "Above low-income line, both signals": RED, "Early signs of change": YELLOW,
       "Low-income, not gentrifying": PEER, "Above low-income line, fewer signals": "#d9d9d9"}
fig, ax = plt.subplots(figsize=(7, 5.2))
for gid, r in T[T.ca_num.isin(STUDY)].iterrows():
    if gid in geom:
        draw(ax, geom[gid], fc=TYC[r.typology], ec="white", lw=0.6, hatch="xxxx" if r.latino_displacement_signal else None)
basemap(ax)
h = [Patch(fc=c, ec="white", label=k) for k, c in TYC.items()] + [Patch(fc="white", ec=INK2, hatch="xxxx", label="Latino population-loss signal")]
ax.legend(handles=h, loc="lower left", fontsize=7, ncol=2, bbox_to_anchor=(0, -0.13))
title(ax, "Neighborhood change typology, 2011–15 → 2020–24", "Census tracts (2020 geography); method adapted from Freeman (2005) and the Urban Displacement Project")
save(fig, "P10_map_typology", SRC_ACS + " Tracts with <500 residents omitted.")

SEGC = {"Immigrant Mexican core": PEER, "Latino–professional transition": YELLOW, "High-income professional": PILSEN,
        "Low-income renters & students": MAGENTA, "Established Latino working-class": GREEN}
fig, ax = plt.subplots(figsize=(7, 5.2))
for gid, r in S.iterrows():
    if gid in geom and isinstance(r.segment_name, str):
        draw(ax, geom[gid], fc=SEGC[r.segment_name], ec="white", lw=0.6)
basemap(ax)
used = [k for k in SEGC if k in set(S.segment_name.dropna())]
ax.legend(handles=[Patch(fc=SEGC[k], label=k) for k in used], loc="lower left", fontsize=7, ncol=2, bbox_to_anchor=(0, -0.1))
title(ax, "Tract segments, 2020–24", "k-means clustering (k = 4) on nine standardized ACS indicators")
save(fig, "P11_map_segments", SRC_ACS)
print("ok")
