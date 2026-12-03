"""
AI adoption by businesses — U.S. Census Bureau Business Trends and Outlook Survey (BTOS).

Files (www.census.gov/hfp/btos/downloads/): National, State, Top 25 MSA, Sector, Employment Size Class (.xlsx).
Questions used (current wording, fielded from the 202525 cycle, Dec 2025; the survey now calls AI
"Super Intelligence (SI), formerly referred to as Artificial Intelligence or AI"):
  Q7  In the last two weeks, did this business use AI in any of its business functions?   (Yes)
  Q8  In the last two weeks, did employees use generative AI for work-related tasks?       (Yes)
  Q9  Last six months: effect of AI use on total headcount   (Increased / Decreased)
  Q10 Last six months: effect of AI use on new hires          (Increased / Decreased)
  Q28 In the next six months, will this business be using AI?                              (Yes)
These estimates are NOT comparable with BTOS AI estimates before late 2025 (narrower question).
Estimates are shares of employer businesses (not of workers), weighted by the Census Bureau.

Pilsen application ("sector-weighted AI adoption"): national BTOS AI-use rates by 2-digit NAICS sector
(mean of the latest 6 cycles) are weighted by the sector mix of (a) jobs located in Pilsen and (b) jobs held
by Pilsen residents (LODES 8, 2024), compared with Chicago. This is an expected-adoption index for the local job
base assuming national sector rates; it is not a measured local adoption rate.
Outputs: outputs/tables/btos_ai_*.csv, outputs/figures/A1-A3
"""
import re
import numpy as np
import pandas as pd
import openpyxl
import matplotlib.pyplot as plt
from viz_style import *  # noqa

RAW = ROOT / "data/raw/btos"; TAB = ROOT / "outputs/tables"; PROC = ROOT / "data/processed"
SRC = "Source: U.S. Census Bureau, Business Trends and Outlook Survey (BTOS), biweekly cycles Dec 2025–Nov 2026. Share of employer businesses."


def read(fname, key):
    rows = list(openpyxl.load_workbook(RAW / fname, read_only=True)["Response Estimates"].iter_rows(values_only=True))
    se = list(openpyxl.load_workbook(RAW / fname, read_only=True)["Response Standard Errors"].iter_rows(values_only=True))
    h = [str(x) for x in rows[0]]
    nid = h.index("Question ID")
    per = [c for c in h if re.fullmatch(r"\d{6}", c)]
    out = []
    for R, rr in (("est", rows), ("se", se)):
        hh = [str(x) for x in rr[0]]
        for r in rr[1:]:
            if r[nid] in (7, 8, 9, 10, 28):
                g = r[0] if nid > 0 else "US"
                for c in per:
                    if c in hh:
                        v = r[hh.index(c)]
                        vv = pd.to_numeric(str(v).replace("%", ""), errors="coerce")
                        out.append(dict(key=key, geo=str(g), q=r[nid], answer=r[nid + 3], period=c, kind=R, value=vv))
    return pd.DataFrame(out)


frames = [read("National.xlsx", "national"), read("State.xlsx", "state"), read("Top_25_MSA.xlsx", "msa"),
          read("Sector.xlsx", "sector"), read("Employment_Size_Class.xlsx", "size")]
B = pd.concat(frames)
B = B.pivot_table(index=["key", "geo", "q", "answer", "period"], columns="kind", values="value").reset_index()
dates = list(openpyxl.load_workbook(RAW / "National.xlsx", read_only=True)["Collection and Reference Dates"].iter_rows(values_only=True))
dmap = {str(r[3]): r[7] for r in dates[1:] if r[3]}
B["ref_end"] = pd.to_datetime(B.period.map(dmap))
B = B[B.est.notna()]
B.to_csv(TAB / "btos_ai_all.csv", index=False)

GEO = {("national", "US"): "United States", ("state", "IL"): "Illinois", ("msa", "Chicago-Naperville-Elgin, IL-IN-WI MSA"): "Chicago metro"}
ser = B[(B.answer == "Yes") & B.q.isin([7, 8, 28])].copy()
ser["area"] = [GEO.get((k, g)) for k, g in zip(ser.key, ser.geo)]
ser = ser[ser.area.notna()].sort_values("ref_end")
ser.to_csv(TAB / "btos_ai_series.csv", index=False)
latest6 = sorted(B.period.unique())[-6:]
summ = (ser[ser.period.isin(latest6)].groupby(["area", "q"]).est.mean().unstack().round(1)
        .rename(columns={7: "Uses AI now (Q7)", 8: "Employees use generative AI (Q8)", 28: "Expect to use AI in 6 months (Q28)"}))
summ.to_csv(TAB / "btos_ai_summary_latest6.csv")
print(summ)

# sector & size (national, mean of latest 6 cycles)
SECT = {"11": "Agriculture", "21": "Mining", "22": "Utilities", "23": "Construction", "31": "Manufacturing", "42": "Wholesale trade",
        "44": "Retail trade", "48": "Transportation & warehousing", "51": "Information", "52": "Finance & insurance",
        "53": "Real estate", "54": "Professional, scientific & technical", "55": "Management of companies",
        "56": "Admin & support, waste mgmt", "61": "Educational services", "62": "Health care & social assistance",
        "71": "Arts, entertainment & recreation", "72": "Accommodation & food services", "81": "Other services"}
sec = B[(B.key == "sector") & (B.q == 7) & (B.answer == "Yes") & B.period.isin(latest6)].groupby("geo").est.mean()
sec = sec[sec.index.isin(SECT)].rename(index=SECT).sort_values()
sec.to_csv(TAB / "btos_ai_by_sector.csv", header=["ai_use_pct"])
SIZE = {"A": "1–4", "B": "5–9", "C": "10–\n19", "D": "20–\n49", "E": "50–\n99", "F": "100–\n249", "G": "250+"}
siz = B[(B.key == "size") & (B.q == 7) & (B.answer == "Yes") & B.period.isin(latest6)].groupby("geo").est.mean()
siz = siz[siz.index.isin(SIZE)].rename(index=SIZE)
siz.to_csv(TAB / "btos_ai_by_size.csv", header=["ai_use_pct"])
emp = B[(B.key == "national") & B.q.isin([9, 10]) & B.answer.isin(["Increased", "Decreased"]) & B.period.isin(latest6)].groupby(["q", "answer"]).est.mean().round(1)
emp.to_csv(TAB / "btos_ai_employment_effects.csv")
print(siz.round(1)); print(emp)

# sector-weighted index for Pilsen (LODES 2024)
CNS = {"CNS01": "11", "CNS02": "21", "CNS03": "22", "CNS04": "23", "CNS05": "31", "CNS06": "42", "CNS07": "44", "CNS08": "48",
       "CNS09": "51", "CNS10": "52", "CNS11": "53", "CNS12": "54", "CNS13": "55", "CNS14": "56", "CNS15": "61", "CNS16": "62",
       "CNS17": "71", "CNS18": "72", "CNS19": "81"}
rate = B[(B.key == "sector") & (B.q == 7) & (B.answer == "Yes") & B.period.isin(latest6)].groupby("geo").est.mean()
rows = []
for f, lab in [("lodes_wac_ca.csv", "Jobs located in the area"), ("lodes_rac_ca.csv", "Jobs held by residents")]:
    w = pd.read_csv(PROC / f)
    w = w[(w.year == w.year.max()) & (w.jt.astype(str).str.zfill(2) == "00")]
    for geo, sel in [("Pilsen", w.ca_num == 31), ("Little Village", w.ca_num == 30), ("Chicago", w.ca_num.between(1, 77))]:
        jobs = w[sel][list(CNS)].sum()
        r_ = np.array([rate.get(CNS[c], np.nan) for c in CNS])
        ok = ~np.isnan(r_)
        rows.append(dict(base=lab, geo=geo, year=int(w.year.max()),
                         weighted_ai_use=round(float((jobs.values[ok] * r_[ok]).sum() / jobs.values[ok].sum()), 1)))
J = pd.DataFrame(rows); J.to_csv(TAB / "btos_ai_jobmix_weighted.csv", index=False); print(J)

# ---------------- figures
fig, axs = plt.subplots(1, 2, figsize=(7, 2.6), sharey=True)
COL = {"Chicago metro": PILSEN, "Illinois": PEER, "United States": CHICAGO}
for ax, q, t in [(axs[0], 7, "Uses AI in any business function"), (axs[1], 28, "Expects to use AI in the next six months")]:
    ends = []
    for a in ["United States", "Illinois", "Chicago metro"]:
        s = ser[(ser.q == q) & (ser.area == a)]
        ax.plot(s.ref_end, s.est, color=COL[a], lw=1.8 if a != "Chicago metro" else 2.2, label=a)
        ends.append((s.est.iloc[-1], s.ref_end.iloc[-1], COL[a]))
    ends.sort()
    ys = [e[0] for e in ends]
    for i in range(1, len(ys)):
        ys[i] = max(ys[i], ys[i - 1] + 2.2)
    for (val_, x_, c_), y_ in zip(ends, ys):
        ax.annotate(f"{val_:.0f}%", (x_, y_), xytext=(5, 0), textcoords="offset points", fontsize=7.2, va="center", color=INK)
    ax.set_ylim(0, 40); ax.yaxis.set_major_formatter(lambda v, p: f"{v:.0f}%"); ax.grid(axis="x", visible=False)
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b %Y")) if False else None
    import matplotlib.dates as mdates
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10])); ax.xaxis.set_major_formatter(mdates.DateFormatter("%b\n%Y"))
    title(ax, t, "% of employer businesses, biweekly")
axs[1].legend(loc="lower right", fontsize=7.2)
fig.tight_layout(); save(fig, "A1_btos_ai_use_series", SRC + "")

fig, axs = plt.subplots(1, 2, figsize=(7, 3.6), gridspec_kw=dict(width_ratios=[1.35, 1]))
w = pd.read_csv(PROC / "lodes_wac_ca.csv"); w = w[(w.year == w.year.max()) & (w.jt.astype(str).str.zfill(2) == "00") & (w.ca_num == 31)]
pj = {SECT[CNS[c]]: int(w[c].sum()) for c in CNS}
top = sorted(pj, key=pj.get, reverse=True)[:5]
ax = axs[0]
ax.barh(sec.index, sec.values, color=[PILSEN if s in top else BASE for s in sec.index], height=0.65)
for i, (s, v_) in enumerate(sec.items()):
    ax.text(v_ + 0.5, i, f"{v_:.0f}%", va="center", fontsize=6.8, color=INK)
ax.tick_params(axis="y", labelsize=7); ax.set_xlim(0, sec.max() * 1.2); ax.grid(axis="y", visible=False)
ax.xaxis.set_major_formatter(lambda v, p: f"{v:.0f}%")
title(ax, "AI use by sector (U.S.)", "Blue = Pilsen's five largest employment sectors")
ax = axs[1]
ax.bar(range(len(siz)), siz.values, color=PILSEN, width=0.6)
for i, v_ in enumerate(siz.values):
    ax.text(i, v_ + 0.6, f"{v_:.0f}", ha="center", fontsize=7, color=INK)
ax.set_xticks(range(len(siz))); ax.set_xticklabels(siz.index, fontsize=6.8); ax.set_ylim(0, siz.max() * 1.25)
ax.yaxis.set_major_formatter(lambda v, p: f"{v:.0f}%"); ax.grid(axis="x", visible=False)
title(ax, "AI use by firm size (U.S.)", "Employees")
fig.tight_layout(); save(fig, "A2_btos_ai_sector_size", SRC + " Mean of the latest six cycles.")

fig, ax = plt.subplots(figsize=(7, 2.1))
JJ = J.pivot(index="geo", columns="base", values="weighted_ai_use").loc[["Pilsen", "Little Village", "Chicago"]]
y = np.arange(len(JJ)); h = 0.36
for k, (col, c) in enumerate([("Jobs located in the area", PILSEN), ("Jobs held by residents", PEER)]):
    ax.barh(y + (0.5 - k) * (h + 0.04), JJ[col], h, color=c, label=col)
    for yi, v_ in zip(y + (0.5 - k) * (h + 0.04), JJ[col]):
        ax.text(v_ + 0.3, yi, f"{v_:.1f}%", va="center", fontsize=7.2, color=INK)
ax.set_yticks(y); ax.set_yticklabels(JJ.index); ax.invert_yaxis(); ax.set_xlim(0, JJ.values.max() * 1.55)
ax.xaxis.set_major_formatter(lambda v, p: f"{v:.0f}%"); ax.grid(axis="y", visible=False); ax.legend(fontsize=7, loc="center right")
title(ax, "Expected AI adoption of the local job base", "National sector AI-use rates weighted by each area's 2024 jobs by sector (an index, not a local survey)")
save(fig, "A3_ai_jobmix_index", "Sources: Census BTOS (sector AI use, latest six cycles); LEHD LODES 8, 2024. Analysis: Pilsen QoL 2026 Update.")
print("ok")
