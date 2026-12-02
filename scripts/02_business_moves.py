"""
Pilsen business relocations ("movimientos internos"), arrivals and departures.

Inputs
  data/raw/business_licenses_ca31.csv                         all licenses in Community Area 31
  data/raw/business_licenses_same_accounts_outside_ca31.csv  licenses of the SAME account numbers
                                                              anywhere else in Chicago
  data/processed/business_locations_ca31.csv                  (from 01_business_licenses.py)

Method (see docs/metodologia_negocios.md for the full explanation)
  1. Keep fixed-location licenses only (same exclusion rule as script 01).
  2. Build a location = account_number + site_number; merge its license intervals
     into continuous spans, bridging renewal gaps <= 365 days; the end of a license
     gets a 90-day grace period, or the cancellation date if cancelled/revoked.
  3. A RELOCATION is recorded when, for the same account (same owner entity),
       - location A ends (its last span closes) and
       - a NEW location B at a different street address starts between
         120 days before and 365 days after A's end, and
       - the account is not a chain (<= 4 distinct sites ever, citywide), and
       - the business name or the license type is similar (name similarity >= 0.5,
         or same main license type), so that an owner opening an unrelated
         business is not counted as a move.
     Each A is paired with at most one B (closest start date).
  4. A RE-REGISTERED RELOCATION (different account) is also recorded inside Pilsen
     when a location with the same normalized business name (>= 6 characters)
     closes and another with that name opens at another address within the same
     window. These catch owners who re-incorporate when moving.
  5. Moves are classified: Interna (A and B in Pilsen), Salida (A in Pilsen, B
     elsewhere in Chicago; destination community area recorded), Llegada (A
     elsewhere, B in Pilsen; origin recorded).
  6. Separately, EXPANSIONS: an account opens an additional Pilsen site while the
     earlier site stays open (not a move).

Run: python3 scripts/02_business_moves.py  (from repo root, after script 01)
"""
import re, json, difflib
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PROC, TAB = ROOT / "data/processed", ROOT / "outputs/tables"
GRACE, GAP = pd.Timedelta(days=90), pd.Timedelta(days=365)
W_BEFORE, W_AFTER = pd.Timedelta(days=120), pd.Timedelta(days=365)

NON_FIXED = re.compile(
    r"MOBILE|PEDDLER|SPECIAL EVENT|SCAVENGER|STREET PERFORMER|RAFFLE|VALET|POP-UP|"
    r"CERTIFICATE OF FITNESS|SHARED KITCHEN USER|HOME OCCUPATION|HOME REPAIR|ITINERANT|"
    r"CHARITABLE|TOWING|PUBLIC CHAUFFEUR|EXPEDITOR|SECURITY GUARD|AIRPORT")
NON_FIXED_ACT = r"MOBILE FOOD|PEDDLER|SPECIAL EVENT|HOME BASED|MOVING ALONG THE PUBLIC WAY|TRADE SHOW|1-5 DAY SHOW|SCAVENGER"


def load(path):
    d = pd.read_csv(path, dtype=str)
    for c in ["license_start_date", "expiration_date", "license_status_change_date"]:
        d[c] = pd.to_datetime(d[c], errors="coerce")
    for c in ["license_description", "business_activity", "doing_business_as_name", "legal_name",
              "address", "community_area_name"]:
        d[c] = d[c].fillna("").str.upper()
    d = d[~d.license_description.str.contains(NON_FIXED) & ~d.business_activity.str.contains(NON_FIXED_ACT)]
    d = d[d.license_start_date.notna() & d.expiration_date.notna()].copy()
    d["end"] = d.expiration_date + GRACE
    canc = d.license_status.isin(["AAC", "REV"]) & d.license_status_change_date.notna()
    d.loc[canc, "end"] = d.loc[canc, ["end", "license_status_change_date"]].min(axis=1)
    d["loc_id"] = d.account_number + "-" + d.site_number
    return d


ins = load(ROOT / "data/raw/business_licenses_ca31.csv")
out = load(ROOT / "data/raw/business_licenses_same_accounts_outside_ca31.csv")
ins["in_pilsen"], out["in_pilsen"] = True, False
allx = pd.concat([ins, out], ignore_index=True)


def norm_name(n):
    n = re.sub(r"[^A-Z0-9 ]", " ", str(n).upper())
    n = re.sub(r"\b(INC|LLC|LTD|CORP|CORPORATION|CO|THE|CHICAGO|PILSEN|RESTAURANT|RESTAURANTE|NO|#)\b", " ", n)
    return " ".join(n.split())


SUFFIX = r"(ST|AVE|BLVD|RD|PL|DR|CT|PKWY|PARKWAY|ROAD|STREET|AVENUE)"


def norm_addr(a):
    """Return (low_number, high_number, 'DIR STREET SUFFIX') or None."""
    a = re.sub(r"\s*-\s*0*", "-", str(a).upper().replace(".", ""))
    m = re.match(r"^(\d+)(?:-(\d+))?\s+([NSEW])\s+(.*?\b" + SUFFIX + r")\b", a)
    if not m:
        return None
    lo = int(m.group(1)); hi = int(m.group(2)) if m.group(2) else lo
    if hi < lo:  # e.g. 1538-40 shorthand
        hi = int(str(lo)[: len(str(lo)) - len(str(hi))] + str(hi)) if len(str(hi)) < len(str(lo)) else lo
    return (lo, max(hi, lo), f"{m.group(3)} {m.group(4)}")


def same_place(a, b):
    if a is None or b is None:
        return False
    return a[2] == b[2] and a[0] - 4 <= b[1] and b[0] - 4 <= a[1]


# ---- locations with merged spans
rows = []
for lid, g in allx.sort_values("license_start_date").groupby("loc_id"):
    cs = ce = None
    for st, en in zip(g.license_start_date, g.end):
        if cs is None:
            cs, ce = st, en
        elif st <= ce + GAP:
            ce = max(ce, en)
        else:
            cs, ce = st, max(ce, en)  # long gap: keep first start, extend (conservative)
    last = g.iloc[-1]
    rows.append(dict(loc_id=lid, account=last.account_number, start=g.license_start_date.min(), end=ce,
                     dba=last.doing_business_as_name or last.legal_name, legal=last.legal_name,
                     name=norm_name(last.doing_business_as_name or last.legal_name),
                     address=last.address, addr=norm_addr(last.address), ca=last.community_area_name,
                     in_pilsen=bool(g.in_pilsen.iloc[0]), lic_type=g.license_description.mode().iloc[0],
                     lat=last.latitude, lon=last.longitude))
L = pd.DataFrame(rows)
L["addr_key"] = L.addr.map(lambda x: f"{x[2]}|{x[0]//10}" if x else None)
sites_per_acct = L.groupby("account").addr_key.nunique()
L["chain"] = L.account.map(sites_per_acct) > 4
corr = L.address.str.extract(r"^(\d+)\S*\s+W\.?\s+18TH\s+ST")[0].astype(float)
L["corridor18"] = corr.between(700, 2099) & L.in_pilsen

TODAY = pd.Timestamp("2026-12-01")


def sim(a, b):
    if not a or not b:
        return 0.0
    s = difflib.SequenceMatcher(None, a, b).ratio()
    if min(len(a), len(b)) >= 5 and (a in b or b in a):
        s = max(s, 0.9)
    return s


moves, expansions, used_B = [], [], set()
# ---- same-account relocations / expansions
for acct, g in L[~L.chain].groupby("account"):
    if len(g) < 2 or not g.in_pilsen.any():
        continue
    g = g.sort_values("start")
    for A in g.itertuples():
        if A.end >= TODAY:      # still open -> cannot be origin of a move
            continue
        cands = g[np.array([not same_place(A.addr, x) for x in g.addr], dtype=bool) & (g.start >= A.end - W_BEFORE) & (g.start <= A.end + W_AFTER)
                  & (g.start > A.start) & ~g.loc_id.isin(used_B)]
        cands = cands.loc[np.array([sim(A.name, n) >= 0.5 or t == A.lic_type for n, t in zip(cands.name, cands.lic_type)], dtype=bool)]
        if cands.empty or not (A.in_pilsen or cands.in_pilsen.any()):
            continue
        B = cands.iloc[(cands.start - A.end).abs().argsort()].iloc[0]
        used_B.add(B.loc_id)
        moves.append(dict(method="misma cuenta", account=acct, name_from=A.dba, name_to=B.dba,
                          addr_from=A.address, addr_to=B.address, ca_from=A.ca, ca_to=B.ca,
                          pilsen_from=A.in_pilsen, pilsen_to=B.in_pilsen,
                          corr_from=A.corridor18, corr_to=B.corridor18,
                          closed=A.end.date(), opened=B.start.date(), year=B.start.year,
                          lic_type=A.lic_type, lat_from=A.lat, lon_from=A.lon, lat_to=B.lat, lon_to=B.lon))
    # expansions: a later Pilsen site opens while an earlier site is still open
    for B in g[g.in_pilsen].itertuples():
        earlier_open = g[(g.start < B.start - pd.Timedelta(days=180)) & (g.end > B.start + pd.Timedelta(days=365)) & np.array([not same_place(B.addr, x) for x in g.addr], dtype=bool)]
        if len(earlier_open):
            expansions.append(dict(account=acct, name=B.dba, new_address=B.address, opened=B.start.date(),
                                   year=B.start.year, existing=("; ".join(earlier_open.address))[:120]))

# ---- re-registered moves inside Pilsen (different account, same name)
P = L[L.in_pilsen & ~L.chain & (L.name.str.len() >= 6)]
moved_acct_pairs = {(m["addr_from"], m["addr_to"]) for m in moves}
for name, g in P.groupby("name"):
    if g.account.nunique() < 2:
        continue
    g = g.sort_values("start")
    for A in g.itertuples():
        if A.end >= TODAY:
            continue
        c = g[(g.account != A.account) & np.array([not same_place(A.addr, x) for x in g.addr], dtype=bool) & (g.start >= A.end - W_BEFORE)
              & (g.start <= A.end + W_AFTER) & ~g.loc_id.isin(used_B)]
        if c.empty:
            continue
        B = c.iloc[(c.start - A.end).abs().argsort()].iloc[0]
        if (A.address, B.address) in moved_acct_pairs:
            continue
        used_B.add(B.loc_id)
        moves.append(dict(method="mismo nombre, nueva cuenta", account=f"{A.account}->{B.account}",
                          name_from=A.dba, name_to=B.dba, addr_from=A.address, addr_to=B.address,
                          ca_from=A.ca, ca_to=B.ca, pilsen_from=True, pilsen_to=True,
                          corr_from=A.corridor18, corr_to=B.corridor18, closed=A.end.date(),
                          opened=B.start.date(), year=B.start.year, lic_type=A.lic_type,
                          lat_from=A.lat, lon_from=A.lon, lat_to=B.lat, lon_to=B.lon))

M = pd.DataFrame(moves)
M = M.drop_duplicates(["addr_from", "addr_to", "opened"])
M["tipo"] = np.select([M.pilsen_from & M.pilsen_to, M.pilsen_from], ["Interna", "Salida"], "Llegada")


def corr_flow(r):
    if r.tipo != "Interna":
        return ""
    return {(True, True): "dentro de 18th St", (True, False): "de 18th St a otra calle",
            (False, True): "de otra calle a 18th St"}.get((r.corr_from, r.corr_to), "fuera de 18th St")


M["flujo_18th"] = M.apply(corr_flow, axis=1)
M["periodo"] = np.where(M.year <= 2016, "2006–2016 (antes del plan)", "2017–2026 (después del plan)")
M = M[M.year >= 2006].sort_values(["year", "tipo"])
M.to_csv(TAB / "biz_moves.csv", index=False)

E = pd.DataFrame(expansions).drop_duplicates(["account", "new_address"])
E = E[E.year >= 2006]
E.to_csv(TAB / "biz_expansions.csv", index=False)

summ = M.pivot_table(index="periodo", columns="tipo", values="name_to", aggfunc="count", fill_value=0)
dest = M[M.tipo == "Salida"].ca_to.value_counts()
orig = M[M.tipo == "Llegada"].ca_from.value_counts()
flow18 = M[M.tipo == "Interna"].flujo_18th.value_counts()
annual = M.pivot_table(index="year", columns="tipo", values="name_to", aggfunc="count", fill_value=0)
annual.to_csv(TAB / "biz_moves_by_year.csv")
pd.DataFrame({"salidas_destino": dest}).to_csv(TAB / "biz_moves_destinations.csv")
pd.DataFrame({"llegadas_origen": orig}).to_csv(TAB / "biz_moves_origins.csv")
json.dump(dict(total=len(M), by_period=summ.to_dict(), destinations=dest.head(15).to_dict(),
               origins=orig.head(15).to_dict(), internal_18th=flow18.to_dict(),
               by_method=M.method.value_counts().to_dict(), expansions=len(E),
               chains_excluded_accounts=int(L[L.chain & L.in_pilsen].account.nunique())),
          open(TAB / "biz_moves_summary.json", "w"), indent=1, ensure_ascii=False, default=str)
print(summ); print(dest.head(12)); print(orig.head(12)); print(flow18); print(M.method.value_counts())
print("expansions", len(E))
print(M[M.tipo == "Interna"].sample(min(15, len(M)), random_state=3)[["name_from", "addr_from", "addr_to", "closed", "opened", "method"]].to_string())

# ---------------------------------------------------------------- origin/destination shares by period, with tests
# Community-area groups used in the report (documented in docs/negocios_metodologia_y_hallazgos.md):
SOUTHWEST = {"NEW CITY", "SOUTH LAWNDALE", "BRIGHTON PARK", "MCKINLEY PARK", "BRIDGEPORT", "WEST LAWN", "CLEARING",
             "CHICAGO LAWN", "GAGE PARK", "ARCHER HEIGHTS", "WEST ELSDON", "GARFIELD RIDGE", "NORTH LAWNDALE"}
CENTRAL_NORTH = {"NEAR WEST SIDE", "WEST TOWN", "LOOP", "NEAR NORTH SIDE", "LOGAN SQUARE", "LINCOLN PARK", "LAKE VIEW",
                 "NEAR SOUTH SIDE"}
from scipy.stats import fisher_exact
P0, P1 = "2006–2016 (antes del plan)", "2017–2026 (después del plan)"
tests = []
for tipo, col, grp, lab in [("Salida", "ca_to", SOUTHWEST, "Departures to Southwest Side areas"),
                            ("Llegada", "ca_from", CENTRAL_NORTH, "Arrivals from central/North Side areas")]:
    sub = M[M.tipo == tipo]
    a, b = sub[sub.periodo == P0], sub[sub.periodo == P1]
    k0, n0, k1, n1 = int(a[col].isin(grp).sum()), len(a), int(b[col].isin(grp).sum()), len(b)
    pp = (k0 + k1) / (n0 + n1)
    z = (k1 / n1 - k0 / n0) / np.sqrt(pp * (1 - pp) * (1 / n0 + 1 / n1))
    _, p_f = fisher_exact([[k0, n0 - k0], [k1, n1 - k1]])
    tests.append(dict(flow=lab, k_2006_16=k0, n_2006_16=n0, share_2006_16=round(k0 / n0 * 100, 1),
                      k_2017_26=k1, n_2017_26=n1, share_2017_26=round(k1 / n1 * 100, 1),
                      z=round(float(z), 2), p_fisher=round(float(p_f), 3)))
# internal moves per year (2006-2016 = 11 years; 2017 to the extraction month of 2026 ~ 9.9 years)
yrs0, yrs1 = 11.0, 9 + 11 / 12
n_int0 = int(((M.tipo == "Interna") & (M.periodo == P0)).sum()); n_int1 = int(((M.tipo == "Interna") & (M.periodo == P1)).sum())
tests.append(dict(flow="Moves within Pilsen (count; per year)", k_2006_16=n_int0, n_2006_16=yrs0, share_2006_16=round(n_int0 / yrs0, 1),
                  k_2017_26=n_int1, n_2017_26=round(yrs1, 2), share_2017_26=round(n_int1 / yrs1, 1), z=np.nan, p_fisher=np.nan))
FT = pd.DataFrame(tests); FT.to_csv(TAB / "biz_moves_flow_tests.csv", index=False)
print(FT.to_string(index=False))
