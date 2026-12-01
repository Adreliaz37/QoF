"""English business-license figures (B1-B8) for the report. Run after 01 and 02."""
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
from viz_style import *  # noqa

TAB, PROC = ROOT / "outputs/tables", ROOT / "data/processed"
SRC = "Source: City of Chicago Data Portal, Business Licenses (r5kz-chrr). Fixed-location establishments (account + site). Analysis: Pilsen QoL 2026 Update."
SECT = {"Manufactura, mayoreo e industria": "Manufacturing, wholesale & industrial",
        "Servicios personales": "Personal services", "Restaurantes y cafés": "Restaurants & cafés",
        "Tiendas de alimentos y licorerías": "Food & liquor stores", "Comercio minorista": "Retail",
        "Otros servicios / sin clasificar": "Other / unclassified", "Oficinas y servicios profesionales": "Offices & professional services",
        "Automotriz y estacionamiento": "Automotive & parking", "Bares, música y entretenimiento": "Bars, music & entertainment",
        "Construcción y oficios": "Construction & trades"}
A = pd.read_csv(TAB / "biz_annual_panel.csv")

# B1
fig, axs = plt.subplots(1, 2, figsize=(7, 2.5))
for ax, col, t in [(axs[0], "establishments", "All of Pilsen"), (axs[1], "corridor18", "18th Street corridor (Halsted–Damen)")]:
    ax.plot(A.year, A[col], color=PILSEN, lw=2)
    for i in (0, 10, len(A) - 1):
        ax.scatter(A.year.iloc[i], A[col].iloc[i], s=24, color=PILSEN, zorder=3, edgecolor="white", lw=1.2)
        ax.annotate(f"{A[col].iloc[i]:,}", (A.year.iloc[i], A[col].iloc[i]), xytext=(0, 7), textcoords="offset points", ha="center", fontsize=7.5, color=INK)
    ax.set_ylim(0, A[col].max() * 1.22); ax.set_xticks([2006, 2011, 2016, 2021, 2026]); ax.grid(axis="x", visible=False)
    title(ax, t, "Licensed fixed-location establishments, July 1")
fig.tight_layout(); save(fig, "B1_establishments", SRC)

# B2 sectors 2016 vs 2026
S = pd.read_csv(TAB / "biz_sector_by_year.csv", index_col=0)[["2016", "2026"]]
S = S[~S.index.str.startswith("Alimentos (sin")].rename(index=SECT).sort_values("2026")
fig, ax = plt.subplots(figsize=(7, 3.3))
y = np.arange(len(S)); h = 0.36
ax.barh(y + h / 2 + 0.02, S["2016"], h, color=BASE, label="2016")
ax.barh(y - h / 2 - 0.02, S["2026"], h, color=PILSEN, label="2026")
for i, (a, b) in enumerate(zip(S["2016"], S["2026"])):
    ax.text(max(a, b) + 3, i, f"{b - a:+d}", va="center", fontsize=7.5, color=INK)
ax.set_yticks(y); ax.set_yticklabels(S.index); ax.grid(axis="y", visible=False); ax.legend(loc="lower right", fontsize=7.5)
title(ax, "Business mix, 2016 vs 2026", "Establishments by sector; figure = net change. Pre-2012 records are less detailed ('Other' shrinks partly for that reason)")
save(fig, "B2_sectors", SRC)

# B3 survival
F = pd.read_csv(TAB / "biz_fate_2016_to_2026.csv", index_col=0)
tot = F.loc["TOTAL", "supervivencia_%"]
F = F.drop(index=["TOTAL"] + [i for i in F.index if i.startswith("Alimentos (sin")]).rename(index=SECT).sort_values("supervivencia_%")
fig, ax = plt.subplots(figsize=(7, 3.0))
ax.barh(F.index, F["supervivencia_%"], color=PILSEN, height=0.55)
for i, (v, n) in enumerate(zip(F["supervivencia_%"], F.activos_2016)):
    ax.text(v + 1, i, f"{v:.0f}%  (of {n:.0f})", va="center", fontsize=7.5, color=INK)
ax.axvline(tot, color=INK2, lw=0.8, ls="--"); ax.text(tot + 0.6, len(F) - 0.45, f"All: {tot:.0f}%", fontsize=7.5, color=INK2)
ax.set_xlim(0, 70); ax.xaxis.set_major_formatter(lambda v, p: f"{v:.0f}%"); ax.grid(axis="y", visible=False)
title(ax, "Ten-year survival: 2016 establishments still licensed in 2026", "Same account and site")
save(fig, "B3_survival", SRC)

# B4 Spanish-language names
fig, ax = plt.subplots(figsize=(7, 2.4))
for col, lab_, c in [("spanish_name_share_18th", "18th Street", PILSEN), ("spanish_name_share", "All Pilsen", PEER)]:
    ax.plot(A.year, A[col], color=c, lw=2)
    ax.annotate(f"{lab_} {A[col].iloc[-1]:.0f}%", (A.year.iloc[-1], A[col].iloc[-1]), xytext=(6, 0), textcoords="offset points", va="center", fontsize=7.5, color=INK)
    ax.annotate(f"{A[col].iloc[0]:.0f}%", (A.year.iloc[0], A[col].iloc[0]), xytext=(-6, 0), textcoords="offset points", va="center", ha="right", fontsize=7.5, color=INK2)
ax.set_ylim(0, 40); ax.set_xlim(2004.8, 2030.5); ax.set_xticks([2006, 2011, 2016, 2021, 2026]); ax.grid(axis="x", visible=False)
ax.yaxis.set_major_formatter(lambda v, p: f"{v:.0f}%")
title(ax, "Businesses with Spanish-language names", "Proxy for Mexican/Latino-identified commerce (see Methods)")
save(fig, "B4_spanish_names", SRC)

# B5 appendix B follow-up
B = pd.read_csv(TAB / "biz_appendixB_followup.csv")
order = ["Sigue activo en la misma dirección", "Se mudó (activo en otra dirección de Pilsen)", "Cerró o dejó de renovar licencia", "Sin licencia municipal identificable"]
en = ["Still open,\nsame address", "Moved,\nstill in Pilsen", "Closed /\nlicense lapsed", "No city license\nto trace"]
cnt = B.status.value_counts().reindex(order).fillna(0)
fig, ax = plt.subplots(figsize=(7, 1.9))
left = 0
cols = [PILSEN, PEER, CHICAGO, BASE]
for v, lab_, c in zip(cnt, en, cols):
    ax.barh(0, v, left=left, color=c, height=0.5, edgecolor="white", lw=2)
    ax.text(left + v / 2, 0, f"{v:.0f}", ha="center", va="center", fontsize=8.5, color="white" if c != BASE else INK, fontweight="semibold")
    ax.text(left + v / 2, -0.42, lab_, ha="center", va="top", fontsize=7.2, color=INK)
    left += v
ax.set_xlim(0, left); ax.set_ylim(-0.8, 0.4); ax.axis("off")
title(ax, f"The {int(cnt.sum())} businesses inventoried on 18th Street in 2016, ten years later", "Plan Appendix B (GCI walking survey) matched to 2026 city licenses by address and name")
save(fig, "B5_18th_followup", "Sources: 2017 Pilsen QoL Plan, Appendix B (pp. 95–98); City of Chicago Business Licenses. Analysis: Pilsen QoL 2026 Update.")

# B6 relocations
M = pd.read_csv(TAB / "biz_moves.csv")
P = M.pivot_table(index="periodo", columns="tipo", values="name_to", aggfunc="count", fill_value=0)[["Interna", "Llegada", "Salida"]]
fig, ax = plt.subplots(figsize=(7, 2.5))
x = np.arange(3); w = 0.34
for k, (per, c, lab_) in enumerate(zip(P.index, [BASE, PILSEN], ["2006–2016", "2017–2026"])):
    xs = x + (k - 0.5) * (w + 0.03)
    ax.bar(xs, P.loc[per], w, color=c, label=lab_)
    for xi, v in zip(xs, P.loc[per]):
        ax.text(xi, v + 2, str(v), ha="center", fontsize=7.5, color=INK)
ax.set_xticks(x); ax.set_xticklabels(["Moves within Pilsen", "Arrivals from elsewhere in Chicago", "Departures to elsewhere in Chicago"])
ax.grid(axis="x", visible=False); ax.legend(fontsize=7.5); ax.set_ylim(0, P.values.max() * 1.25)
title(ax, "Business relocations", "Same business closes at one address and reopens at another within a year")
save(fig, "B6_relocations", SRC + " Citywide licenses of the same accounts.")

# B7 map
gj = json.load(open(ROOT / "data/raw/community_area_31.geojson"))
L = pd.read_csv(PROC / "business_locations_ca31.csv"); L = L[L.active_2026 & L.lat.notna()]
fig, ax = plt.subplots(figsize=(7, 4.6))
geom = gj["features"][0]["geometry"]
for poly in (geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]):
    ax.add_patch(Polygon(poly[0], closed=True, fc="#f4f4f4", ec="#9c9c9c", lw=0.8))
old, new = L[L.first_year <= 2016], L[L.first_year > 2016]
ax.scatter(old.lon, old.lat, s=8, color=PILSEN, label=f"Open since 2016 or earlier ({len(old)})", edgecolor="white", lw=0.3)
ax.scatter(new.lon, new.lat, s=8, color=CHICAGO, label=f"Opened 2017–2026 ({len(new)})", edgecolor="white", lw=0.3)
I = M[(M.tipo == "Interna") & M.lat_from.notna() & M.lat_to.notna() & (M.year >= 2017)]
for r in I.itertuples():
    ax.annotate("", xy=(r.lon_to, r.lat_to), xytext=(r.lon_from, r.lat_from), arrowprops=dict(arrowstyle="-|>", color=INK, lw=0.6, alpha=0.65, mutation_scale=6))
ax.plot([], [], color=INK, lw=0.8, label=f"Move within Pilsen, 2017–2026 ({len(I)})")
ax.set_aspect(1 / np.cos(np.radians(41.85))); ax.axis("off"); ax.autoscale_view(); ax.legend(loc="lower left", fontsize=7.2)
title(ax, "Businesses open in 2026 and moves within Pilsen")
save(fig, "B7_map_businesses", SRC)
print("ok")
