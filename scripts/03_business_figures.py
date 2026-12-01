"""Figures for the business-license analysis (print-ready SVG + PNG). Run after scripts 01 and 02."""
import json
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon

ROOT = Path(__file__).resolve().parents[1]
TAB, FIG, PROC = ROOT / "outputs/tables", ROOT / "outputs/figures", ROOT / "data/processed"
FIG.mkdir(parents=True, exist_ok=True)

# reference categorical palette (light mode, print)
S1, S2, S3 = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRID,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True})
SRC = "Fuente: Portal de Datos de Chicago, Business Licenses (r5kz-chrr). Análisis propio."


def save(fig, name, src=SRC):
    fig.text(0.01, 0.005, src, fontsize=6.5, color=INK2, ha="left", va="bottom")
    for ext in ("svg", "png"):
        fig.savefig(FIG / f"{name}.{ext}", dpi=200, bbox_inches="tight")
    plt.close(fig)


def title(ax, t, sub=None):
    ax.set_title(t, loc="left", fontsize=11, fontweight="bold", color=INK, pad=18 if sub else 8)
    if sub:
        ax.text(0, 1.02, sub, transform=ax.transAxes, fontsize=8, color=INK2)


A = pd.read_csv(TAB / "biz_annual_panel.csv")

# F1 establishments: two panels (no dual axis)
fig, axs = plt.subplots(1, 2, figsize=(9, 3.2))
for ax, col, t, c in [(axs[0], "establishments", "Pilsen (Área Comunitaria 31)", S1),
                      (axs[1], "corridor18", "Corredor de 18th St (Halsted–Damen)", S1)]:
    ax.plot(A.year, A[col], color=c, lw=2)
    ax.scatter(A.year.iloc[[0, 10, -1]], A[col].iloc[[0, 10, -1]], s=22, color=c, zorder=3,
               edgecolor="white", linewidth=1.5)
    for i in (0, 10, -1):
        ax.annotate(f"{A[col].iloc[i]:,}", (A.year.iloc[i], A[col].iloc[i]), textcoords="offset points",
                    xytext=(0, 7), ha="center", fontsize=8, color=INK)
    ax.set_ylim(0, A[col].max() * 1.2); ax.set_xticks([2006, 2011, 2016, 2021, 2026])
    title(ax, t)
fig.suptitle("Establecimientos fijos con licencia activa (1 de julio de cada año)", x=0.01, ha="left",
             fontsize=12, fontweight="bold", color=INK, y=1.04)
fig.tight_layout(); save(fig, "F1_establecimientos_2006_2026")

# F2 sectors 2016 vs 2026
S = pd.read_csv(TAB / "biz_sector_by_year.csv", index_col=0)
S = S[["2016", "2026"]].drop(index=[i for i in S.index if i.startswith("Alimentos (sin")], errors="ignore")
S = S.sort_values("2026")
fig, ax = plt.subplots(figsize=(7.5, 4.2))
y = range(len(S)); h = 0.38
ax.barh([i + h / 2 + 0.02 for i in y], S["2016"], h, color=S2, label="2016")
ax.barh([i - h / 2 - 0.02 for i in y], S["2026"], h, color=S1, label="2026")
for i, (a, b) in enumerate(zip(S["2016"], S["2026"])):
    d = b - a
    ax.text(max(a, b) + 3, i, f"{'+' if d > 0 else ''}{d}", va="center", fontsize=8, color=INK)
ax.set_yticks(list(y)); ax.set_yticklabels(S.index); ax.grid(axis="y", visible=False)
ax.legend(frameon=False, loc="lower right")
title(ax, "Giros: 2016 vs. 2026", "Número de establecimientos fijos activos; la cifra indica el cambio neto")
fig.tight_layout(); save(fig, "F2_giros_2016_2026")

# F3 survival of 2016 establishments
F = pd.read_csv(TAB / "biz_fate_2016_to_2026.csv", index_col=0)
tot = F.loc["TOTAL", "supervivencia_%"]
F = F.drop(index=["TOTAL"] + [i for i in F.index if i.startswith("Alimentos (sin")]).sort_values("supervivencia_%")
fig, ax = plt.subplots(figsize=(7.5, 3.8))
ax.barh(F.index, F["supervivencia_%"], color=S1, height=0.6)
for i, (v, n) in enumerate(zip(F["supervivencia_%"], F.activos_2016)):
    ax.text(v + 1, i, f"{v:.0f}%  (de {n:.0f})", va="center", fontsize=8, color=INK)
ax.axvline(tot, color=INK2, lw=1, ls="--"); ax.text(tot + 0.5, len(F) - 0.4, f"Total {tot:.0f}%", fontsize=8, color=INK2)
ax.set_xlim(0, 70); ax.grid(axis="y", visible=False)
title(ax, "¿Cuántos negocios de 2016 siguen abiertos en 2026?", "% de establecimientos activos en 2016 que mantienen licencia en 2026 (misma cuenta y sitio)")
fig.tight_layout(); save(fig, "F3_supervivencia_2016_2026")

# F4 spanish-name share
fig, ax = plt.subplots(figsize=(7.5, 3.2))
for col, lab, c in [("spanish_name_share_18th", "Corredor de 18th St", S1), ("spanish_name_share", "Todo Pilsen", S2)]:
    ax.plot(A.year, A[col], color=c, lw=2)
    ax.text(A.year.iloc[-1] + 0.3, A[col].iloc[-1], f"{lab} {A[col].iloc[-1]:.0f}%", va="center", fontsize=8, color=INK)
    ax.text(A.year.iloc[0] - 0.3, A[col].iloc[0], f"{A[col].iloc[0]:.0f}%", va="center", ha="right", fontsize=8, color=INK)
ax.set_ylim(0, 40); ax.set_xlim(2004.5, 2030); ax.set_xticks([2006, 2011, 2016, 2021, 2026])
ax.yaxis.set_major_formatter(lambda v, p: f"{v:.0f}%")
title(ax, "Negocios con nombre comercial en español", "Indicador aproximado de comercio de identidad mexicana/latina; ver metodología")
fig.tight_layout(); save(fig, "F4_nombres_en_espanol")

# F5 entries/exits (2-yr moving average)
fig, ax = plt.subplots(figsize=(7.5, 3.2))
for col, lab, c in [("entries", "Aperturas", S3), ("exits", "Cierres", S2)]:
    s = A.set_index("year")[col].rolling(2).mean().dropna()
    ax.plot(s.index, s.values, color=c, lw=2, label=lab)
ax.legend(frameon=False, loc="upper right"); ax.set_xticks([2008, 2012, 2016, 2020, 2024, 2026]); ax.set_ylim(0)
title(ax, "Aperturas y cierres por año", "Promedio móvil de 2 años (las renovaciones son bienales)")
fig.tight_layout(); save(fig, "F5_aperturas_cierres")

# F6 appendix B follow-up
B = pd.read_csv(TAB / "biz_appendixB_followup.csv")
order = ["Sigue activo en la misma dirección", "Se mudó (activo en otra dirección de Pilsen)",
         "Cerró o dejó de renovar licencia", "Sin licencia municipal identificable"]
cnt = B.status.value_counts().reindex(order).fillna(0)
fig, ax = plt.subplots(figsize=(7.5, 2.6))
ax.barh(order[::-1], cnt[::-1], color=S1, height=0.6)
for i, v in enumerate(cnt[::-1]):
    ax.text(v + 1, i, f"{v:.0f}  ({v / cnt.sum() * 100:.0f}%)", va="center", fontsize=8, color=INK)
ax.grid(axis="y", visible=False); ax.set_xlim(0, cnt.max() * 1.3)
title(ax, f"Los {int(cnt.sum())} negocios del inventario de 18th St (2016), diez años después",
      "Cruce del Apéndice B del plan con licencias municipales 2026")
fig.tight_layout(); save(fig, "F6_inventario_18th_seguimiento",
                         "Fuentes: Pilsen QoL Plan 2017, Apéndice B (GCI, 2016); Portal de Datos de Chicago. Análisis propio.")

# F7 moves: internal / in / out by period
M = pd.read_csv(TAB / "biz_moves.csv")
P = M.pivot_table(index="periodo", columns="tipo", values="name_to", aggfunc="count", fill_value=0)
P = P[["Interna", "Llegada", "Salida"]]
fig, ax = plt.subplots(figsize=(7.5, 3))
x = range(len(P.columns)); w = 0.36
for k, (per, c) in enumerate(zip(P.index, [S2, S1])):
    xs = [i + (k - 0.5) * (w + 0.03) for i in x]
    ax.bar(xs, P.loc[per], w, color=c, label=per)
    for xi, v in zip(xs, P.loc[per]):
        ax.text(xi, v + 2, str(v), ha="center", fontsize=8, color=INK)
ax.set_xticks(list(x)); ax.set_xticklabels(["Mudanzas internas\n(dentro de Pilsen)", "Llegadas\n(desde otra zona)", "Salidas\n(hacia otra zona)"])
ax.grid(axis="x", visible=False); ax.legend(frameon=False); ax.set_ylim(0, P.values.max() * 1.25)
title(ax, "Mudanzas de negocios: Pilsen y el resto de Chicago", "Negocios que cierran en un sitio y reabren en otro (misma cuenta o mismo nombre)")
fig.tight_layout(); save(fig, "F7_mudanzas_por_periodo")

# F8 map: 2026 establishments + internal moves
gj = json.load(open(ROOT / "data/raw/community_area_31.geojson"))
L = pd.read_csv(PROC / "business_locations_ca31.csv")
L = L[L.active_2026 & L.lat.notna()]
fig, ax = plt.subplots(figsize=(8, 5.6))
geom = gj["features"][0]["geometry"]
polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
for poly in polys:
    ax.add_patch(Polygon(poly[0], closed=True, fc="#f4f4f4", ec="#9c9c9c", lw=0.8))
old = L[L.first_year <= 2016]; new = L[L.first_year > 2016]
ax.scatter(old.lon, old.lat, s=9, color=S1, label=f"Abiertos desde 2016 o antes ({len(old)})", edgecolor="white", linewidth=0.4)
ax.scatter(new.lon, new.lat, s=9, color=S2, label=f"Abiertos 2017–2026 ({len(new)})", edgecolor="white", linewidth=0.4)
I = M[(M.tipo == "Interna") & M.lat_from.notna() & M.lat_to.notna() & (M.year >= 2017)]
for r in I.itertuples():
    ax.annotate("", xy=(r.lon_to, r.lat_to), xytext=(r.lon_from, r.lat_from),
                arrowprops=dict(arrowstyle="-|>", color=INK, lw=0.7, alpha=0.7, mutation_scale=7))
ax.plot([], [], color=INK, lw=0.8, label=f"Mudanza interna 2017–2026 ({len(I)})")
ax.set_aspect(1 / 0.745); ax.axis("off"); ax.autoscale_view()
ax.legend(frameon=False, loc="lower left", fontsize=8)
title(ax, "Negocios activos en 2026 y mudanzas internas")
fig.tight_layout(); save(fig, "F8_mapa_negocios_mudanzas")
print(sorted(p.name for p in FIG.glob("*.png")))
