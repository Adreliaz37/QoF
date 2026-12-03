"""
Robustness checks for the tract typology and the k-means segmentation (run after 14).

1) Typology sensitivity: re-classify every Chicago tract under alternative specifications
   - eligibility threshold: 30th / 40th (baseline) / 50th percentile of 2011-15 tract median income
   - change signals: city median (baseline) vs city mean vs 60th percentile of the change distributions
   - education signal measured as BA+ share change (baseline) vs BA+ count growth
   Report, for Pilsen's 11 tracts, how often each tract is classified "gentrifying or higher-income intensifying".
2) Segmentation diagnostics: silhouette coefficient for k = 2..7; stability of the k = 4 solution as the mean
   adjusted Rand index (ARI) between the full-sample solution and solutions fitted on 200 bootstrap resamples
   (Hennig 2007), predicted on all tracts.
3) Displacement-signal sensitivity: Latino loss thresholds (5/10/15% and 3/5/8 pp).
Outputs: outputs/tables/robust_typology.csv, robust_typology_pilsen.csv, robust_kmeans.csv, robust_displacement.csv
"""
import itertools
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score, adjusted_rand_score
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
TAB = ROOT / "outputs/tables"
T = pd.read_csv(TAB / "tract_typology.csv", dtype={"geoid": str}).set_index("geoid")
T["ba_cnt_growth"] = (T.pct_ba_24 * 1) / T.pct_ba_15.replace(0, np.nan) - 1  # proxy if counts unavailable

rows, pil = [], []
for pct, stat, edu in itertools.product([0.30, 0.40, 0.50], ["median", "mean", "p60"], ["share_pp", "share_ratio"]):
    elig = T.med_income_15 <= T.med_income_15.quantile(pct)
    dba = T.d_ba if edu == "share_pp" else T.ba_cnt_growth
    thr = {"median": lambda s: s.median(), "mean": lambda s: s.mean(), "p60": lambda s: s.quantile(.6)}[stat]
    a, b = dba > thr(dba), T.g_rent > thr(T.g_rent)
    typ = np.select([elig & a & b, elig & (a | b), elig, ~elig & a & b],
                    ["Gentrifying", "Early signs of change", "Low-income, not gentrifying", "Above low-income line, both signals"], "Above low-income line, fewer signals")
    spec = f"inc≤p{int(pct*100)} | signal={stat} | edu={edu}"
    s = pd.Series(typ, index=T.index)
    for ca, g in T.groupby("ca_num"):
        if ca in (31, 30, 28, 60, 59, 58):
            vc = s[g.index].value_counts()
            rows.append(dict(spec=spec, ca_num=ca, **vc.to_dict()))
    p = s[T.ca_num == 31]
    pil.append(dict(spec=spec, **{k: (p == k).sum() for k in ["Gentrifying", "Above low-income line, both signals", "Early signs of change", "Low-income, not gentrifying", "Above low-income line, fewer signals"]}))
R = pd.DataFrame(rows).fillna(0); R.to_csv(TAB / "robust_typology.csv", index=False)
P = pd.DataFrame(pil).set_index("spec"); P.to_csv(TAB / "robust_typology_pilsen.csv")
P["gent_or_intens"] = P["Gentrifying"] + P["Above low-income line, both signals"]
print(P.to_string()); print("Pilsen tracts gentrifying-or-intensifying across 18 specs: min", P.gent_or_intens.min(), "max", P.gent_or_intens.max(), "median", P.gent_or_intens.median())

# displacement signal sensitivity
D = []
for loss, pp in itertools.product([0.05, 0.10, 0.15], [3, 5, 8]):
    sig = (T.latino_24 / T.latino_15 - 1 <= -loss) & (T.pct_latino_24 - T.pct_latino_15 <= -pp)
    D.append(dict(latino_loss=f"≥{int(loss*100)}%", share_drop=f"≥{pp} pp", pilsen_tracts=int(sig[T.ca_num == 31].sum()),
                  little_village=int(sig[T.ca_num == 30].sum()), chicago_tracts=int(sig.sum())))
D = pd.DataFrame(D); D.to_csv(TAB / "robust_displacement.csv", index=False); print(D.to_string(index=False))

# k-means diagnostics
S = pd.read_csv(TAB / "tract_segments_study_area.csv", dtype={"geoid": str}).set_index("geoid")
feats = ["pct_latino_24", "pct_fb_24", "pct_spanish_24", "pct_ba_24", "med_income_24", "pct_renter_24",
         "pct_rent_burden_24", "pct_broadband_24", "pct_wfh_24"]
X = S[feats].dropna(); Z = StandardScaler().fit_transform(X)
K = []
rng = np.random.default_rng(7)
for k in range(2, 8):
    base = KMeans(k, n_init=50, random_state=7).fit(Z)
    sil = silhouette_score(Z, base.labels_)
    aris = []
    for _ in range(200):
        idx = rng.integers(0, len(Z), len(Z))
        m = KMeans(k, n_init=10, random_state=int(rng.integers(1e9))).fit(Z[idx])
        aris.append(adjusted_rand_score(base.labels_, m.predict(Z)))
    K.append(dict(k=k, silhouette=round(sil, 3), ari_mean=round(np.mean(aris), 3), ari_p05=round(np.quantile(aris, .05), 3),
                  inertia=round(base.inertia_, 1)))
K = pd.DataFrame(K); K.to_csv(TAB / "robust_kmeans.csv", index=False); print(K.to_string(index=False))

# 4) Multiple-comparison control for Pilsen's 2011-15 -> 2020-24 change tests (Benjamini & Hochberg 1995)
from math import erf, sqrt
Z = pd.read_csv(TAB / "census_change_significance.csv")
Z = Z[(Z.geo == "Lower West Side (Pilsen)") & (Z.base == "2011–15") & Z.z.notna()].copy()
Z["p"] = [2 * (1 - 0.5 * (1 + erf(abs(z) / sqrt(2)))) for z in Z.z]
Z = Z.sort_values("p"); m = len(Z)
Z["q_bh"] = (Z.p * m / np.arange(1, m + 1))[::-1].cummin()[::-1].clip(upper=1)
Z["significant_fdr10"] = Z.q_bh < 0.10
Z.to_csv(TAB / "robust_change_fdr_pilsen.csv", index=False)
print(f"Pilsen change tests: {m}; significant at 90% (unadjusted): {(Z.p < .10).sum()}; after BH FDR 10%: {Z.significant_fdr10.sum()}")
print(Z.loc[~Z.significant_fdr10, ["indicator", "v0", "v1", "z", "q_bh"]].to_string(index=False))

# 5) Validation of the median-interpolation routine: interpolated tract medians (from distributions) vs the
#    medians published by the Census Bureau for the same tracts (ACS 2020-24: B25064 gross rent, B19013 income).
RAWC = ROOT / "data/raw/census"
def _published(table):
    d = pd.read_csv(RAWC / f"2024_{table}.csv", dtype=str)
    v = pd.to_numeric(d[f"{table}_001E"], errors="coerce"); v[v < 0] = np.nan
    return pd.Series(v.values, index="17031" + d.tract.str.zfill(6))
val = []
for lab_, col, tab in [("Median gross rent", "med_rent_24", "B25064"), ("Median household income", "med_income_24", "B19013")]:
    pub = _published(tab).reindex(T.index); x = T[col]; ok = pub.notna() & x.notna()
    rel = (x[ok] / pub[ok] - 1).abs()
    val.append(dict(measure=lab_, table=tab, tracts=int(ok.sum()), pearson_r=round(float(np.corrcoef(x[ok], pub[ok])[0, 1]), 4),
                    median_abs_rel_error_pct=round(float(rel.median() * 100), 2), p95_abs_rel_error_pct=round(float(rel.quantile(.95) * 100), 2)))
V = pd.DataFrame(val); V.to_csv(TAB / "robust_median_validation.csv", index=False); print(V.to_string(index=False))
