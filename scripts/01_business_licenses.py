"""
Pilsen (Lower West Side, Community Area 31) - Business license longitudinal analysis.

Source: City of Chicago Data Portal, "Business Licenses" (r5kz-chrr), all records with
community_area = 31, downloaded to data/raw/business_licenses_ca31.csv.

Unit of analysis: a *business location* = account_number + site_number (the City's
identifier for one business at one site). A location is counted as active on a
snapshot date if any of its licenses covers that date (start <= date <= expiration
+ 90-day renewal grace) and the license was not cancelled/revoked before that date.

Only fixed-location establishments are counted. Mobile vendors, peddlers, special
events, private scavenger vehicles, street performers, raffles, valet, pop-ups,
certificates of fitness, shared-kitchen users, home occupations and home-repair
contractors are excluded (they are registered at an address but do not occupy a
storefront or building in Pilsen).

Run:  python3 scripts/01_business_licenses.py   (from repo root)
"""
import re, json, difflib
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/business_licenses_ca31.csv"
PROC = ROOT / "data/processed"
TAB = ROOT / "outputs/tables"
for p in (PROC, TAB):
    p.mkdir(parents=True, exist_ok=True)

YEARS = list(range(2006, 2027))
GRACE = pd.Timedelta(days=90)

# ------------------------------------------------------------------ load
d = pd.read_csv(RAW, dtype=str)
for c in ["license_start_date", "expiration_date", "license_status_change_date"]:
    d[c] = pd.to_datetime(d[c], errors="coerce")
d["loc_id"] = d.account_number + "-" + d.site_number
for c in ["license_description", "business_activity", "doing_business_as_name", "legal_name", "address"]:
    d[c] = d[c].fillna("").str.upper()

NON_FIXED = re.compile(
    r"MOBILE|PEDDLER|SPECIAL EVENT|SCAVENGER|STREET PERFORMER|RAFFLE|VALET|POP-UP|"
    r"CERTIFICATE OF FITNESS|SHARED KITCHEN USER|HOME OCCUPATION|HOME REPAIR|ITINERANT|"
    r"CHARITABLE|TOWING|PUBLIC CHAUFFEUR|EXPEDITOR|SECURITY GUARD|AIRPORT"
)
d["fixed"] = ~d.license_description.str.contains(NON_FIXED) & ~d.business_activity.str.contains(
    r"MOBILE FOOD|PEDDLER|SPECIAL EVENT|HOME BASED|MOVING ALONG THE PUBLIC WAY|TRADE SHOW|1-5 DAY SHOW"
)
lic = d[d.fixed & d.license_start_date.notna() & d.expiration_date.notna()].copy()
lic["end"] = lic.expiration_date + GRACE
cancel = lic.license_status.isin(["AAC", "REV"]) & lic.license_status_change_date.notna()
lic.loc[cancel, "end"] = lic.loc[cancel, ["end", "license_status_change_date"]].min(axis=1)

# ------------------------------------------------------------------ sector per location
RESTO = r"RESTAURANT|TAQUER|TACO|CAFE|COFFEE|PIZZ|GRILL|BURGER|KITCHEN|BISTRO|BIRRIER|CARNITAS|MARISCOS|COCINA|COMEDOR|FONDA|WINGS|SUSHI|THAI|CHINESE|SUBWAY|DUNKIN|MCDONALD|DINER|TAMAL|POLLO|CREPER|JIBARITO|BBQ|BAKEHOUSE|BRUNCH|EATERY|RAMEN|NOODLE|DELI|PALETER|NIEVE|ICE CREAM|JUICE|TEA "
GROC = r"FOOD MART|MARKET|MERCADO|GROCER|CARNICER|MEAT|SUPERMER|MINI MART|ABARROTE|LIQUOR|TIENDA|PANADER|BAKERY|DULCER|TORTILLER|FRUTER|DOLLAR|WALGREEN|CVS|7-ELEVEN|FOODS?$"

def sector(txt_lic, txt_act, txt_name):
    L, A, N = txt_lic, txt_act, txt_name
    if re.search(r"TAVERN|PUBLIC PLACE OF AMUSEMENT|AMUSEMENT|ENTERTAINMENT", L + A) or (
        "CONSUMPTION OF LIQUOR" in A and not re.search(r"DINING|SEATING|PREPARED", A) and not re.search(RESTO, N)):
        return "Bares, música y entretenimiento"
    if re.search(r"DINING|SEATING|PREPARED ONSITE|PREPARATION OF FOOD", A) or (
        "RETAIL FOOD" in L and re.search(RESTO, N)):
        return "Restaurantes y cafés"
    if re.search(r"PERISHABLE|PACKAGED LIQUOR|PACKAGE GOODS|NON-PERISHABLE", A + L) or (
        "RETAIL FOOD" in L and re.search(GROC, N)):
        return "Tiendas de alimentos y licorerías"
    if "RETAIL FOOD" in L:
        return "Alimentos (sin detalle)"
    if re.search(r"MANUFACTUR|WHOLESALE|HAZARDOUS|WAREHOUSE|DIRECT FOOD SALES TO BUSINESSES", L + A):
        return "Manufactura, mayoreo e industria"
    if re.search(r"MOTOR VEHICLE|FILLING STATION|TIRE|AUTO|GARAGE|CAR WASH|PARKING", L + A + N):
        return "Automotriz y estacionamiento"
    if re.search(r"HAIR|NAIL|BARBER|SALON|BEAUTY|BELLEZA|PELUQUER|TATTOO|BODY ART|MASSAGE|SPA|LAUNDR|LAVANDER|CLEANER|TAILOR|SASTRER|SHOE REPAIR|TAX PREP|CURRENCY|PAWN|ENVIOS|PAQUETER|TRAVEL|PHOTO|FITNESS|GYM|YOGA|DAY CARE|CHILD", A + N + L):
        return "Servicios personales"
    if re.search(r"CONSTRUCT|DRYWALL|MECHANICAL|PLUMB|ELECTRIC(AL)? CONT|ROOFING|WOODWORK|CABINET|UPHOLSTER|REMODEL|CARPENT|MASONRY|PAINTING|LANDSCAP|HVAC|HEATING|WELDING|IRON WORK|GLASS|LOCK", N + A):
        return "Construcción y oficios"
    if re.search(r"WASTE|SCAVENGER|RECYCL|DISPOSAL|REPUBLIC SERVICES|TRUCKING|TRANSPORT|LOGISTIC|FREIGHT|EXPRESS|STORAGE|MOVING", N + A):
        return "Manufactura, mayoreo e industria"
    if re.search(r"TAX|FUNERAL|TELECOM|WIRELESS|CELLULAR|ELECTRONIC|REPAIR|DOLEX|MONEY|ENVIO|INCOME|NUTRICI|HEALTH|SALUD|MEDIC|DENTAL|CLINIC|OPTICAL|PHARM|FARMACIA|SCHOOL|ACADEMY|LEARNING|TUTOR|DRIVING|SHARED HOUSING|HOTEL|HOSTEL|STAY", N + A + L):
        return "Servicios personales"
    if re.search(r"ADMINISTRATIVE COMMERCIAL OFFICE|GRAPHIC DESIGN|ADVERTISING|MARKETING|CONSULT|REAL ESTATE|DEVELOPER|BROKER|ARCHITECT|ENGINEER|INSURANCE|LAW|LEGAL|ACCOUNT|SOFTWARE|STUDIO|MEDIA", A + N + L):
        return "Oficinas y servicios profesionales"
    if re.search(r"GENERAL MERCHANDISE|CLOTHING|CELL PHONE|SECONDHAND|RESELLING|FURNITURE|TOBACCO|JEWEL|FLOWER|GIFT|BOOK|RECORD|VINTAGE|BOUTIQUE|HARDWARE|APPLIANCE|ART|GALLER|THRIFT|VARIEDADES|NOVEDADES|SKATE|MUSIC|BED|MATTRESS|HOME FURNISH|SUPPLY|BIKE|BICYCLE", A + N + L):
        return "Comercio minorista"
    return "Otros servicios / sin clasificar"

loc = (lic.sort_values("license_start_date")
          .groupby("loc_id")
          .agg(account=("account_number", "first"),
               dba=("doing_business_as_name", "last"),
               legal=("legal_name", "last"),
               address=("address", "last"),
               lat=("latitude", "last"), lon=("longitude", "last"),
               lic_txt=("license_description", lambda s: " | ".join(sorted(set(s)))),
               act_txt=("business_activity", lambda s: " | ".join(sorted(set(s) - {""}))),
               first_start=("license_start_date", "min"),
               last_end=("end", "max")))
loc["sector"] = [sector(a, b, c + " " + e) for a, b, c, e in zip(loc.lic_txt, loc.act_txt, loc.dba, loc.legal)]

# Spanish-language business name (proxy for Latino/Mexican-identified commerce)
SPAN = re.compile(
    r"[ÁÉÍÓÚÑ]|\b(LA|EL|LOS|LAS|DEL|DE|MI|MIS|SU|TU|Y|DON|DOÑA|CASA|TAQUERIA|PANADERIA|CARNICERIA|"
    r"TIENDA|MERCADO|RESTAURANTE|SALON|BELLEZA|PELUQUERIA|TORTILLERIA|PALETERIA|DULCERIA|MARISCOS|"
    r"BIRRIERIA|CARNITAS|NUEVO|NUEVA|MEXICO|MEXICANA|MEXICANO|JALISCO|MICHOACAN|GUERRERO|PUEBLA|"
    r"OAXACA|GUADALUPE|SANTA|SAN|LUPITA|LUPITAS|AZTECA|TAPATIO|RANCHO|RANCHITO|CHAVEZ|GARCIA|"
    r"HERNANDEZ|LOPEZ|MARTINEZ|RODRIGUEZ|GONZALEZ|PEREZ|SANCHEZ|RAMIREZ|FLORES|TORRES|LAVANDERIA|"
    r"ENVIOS|PAQUETERIA|SERVICIOS|LLANTERA|ZAPATERIA|MUEBLERIA|FERRETERIA|FRUTERIA|CREMERIA|"
    r"ABARROTES|BOTANICA|LIBRERIA|JOYERIA|FLORERIA|NOVEDADES|BOUTIQUE DE|COCINA|SABOR|SABINAS)\b")
loc["spanish_name"] = loc.dba.where(loc.dba != "", loc.legal).map(lambda x: bool(SPAN.search(x)))

# 18th Street corridor: W 18th St, Halsted (800 W) to Damen/Wolcott (2099 W)
m = loc.address.str.extract(r"^(\d+)\S*\s+W\.?\s+18TH\s+ST")
loc["num18"] = pd.to_numeric(m[0], errors="coerce")
loc["corridor18"] = loc.num18.between(700, 2099)

# ------------------------------------------------------------------ annual panel (July 1)
# Merge each location's license intervals, bridging renewal gaps of up to 365 days
# (late biennial renewals otherwise create artificial exits/re-entries).
GAP = pd.Timedelta(days=365)
spans = []
for lid, g in lic.sort_values("license_start_date").groupby("loc_id"):
    cs, ce = None, None
    for st, en in zip(g.license_start_date, g.end):
        if cs is None:
            cs, ce = st, en
        elif st <= ce + GAP:
            ce = max(ce, en)
        else:
            spans.append((lid, cs, ce)); cs, ce = st, en
    spans.append((lid, cs, ce))
spans = pd.DataFrame(spans, columns=["loc_id", "start", "end"])
spans.to_csv(PROC / "business_spans_ca31.csv", index=False)
active = {}
for y in YEARS:
    t = pd.Timestamp(f"{y}-07-01")
    active[y] = set(spans.loc[(spans.start <= t) & (spans.end >= t), "loc_id"])
panel = pd.DataFrame({y: loc.index.isin(list(active[y])) for y in YEARS}, index=loc.index)
loc["first_year"] = panel.idxmax(axis=1).where(panel.any(axis=1))
loc["last_year"] = panel.loc[:, ::-1].idxmax(axis=1).where(panel.any(axis=1))
loc["active_2016"] = panel[2016]; loc["active_2026"] = panel[2026]
loc.to_csv(PROC / "business_locations_ca31.csv")
panel.to_csv(PROC / "business_panel_ca31.csv")

rows = []
for y in YEARS:
    a = loc[panel[y]]
    prev = loc[panel[y - 1]] if y - 1 in panel else None
    rows.append(dict(
        year=y, establishments=len(a),
        corridor18=int(a.corridor18.sum()),
        spanish_name_share=round(a.spanish_name.mean() * 100, 1),
        spanish_name_share_18th=round(a[a.corridor18].spanish_name.mean() * 100, 1),
        entries=(len(set(a.index) - set(prev.index)) if prev is not None else np.nan),
        exits=(len(set(prev.index) - set(a.index)) if prev is not None else np.nan),
    ))
annual = pd.DataFrame(rows)
annual.to_csv(TAB / "biz_annual_panel.csv", index=False)

sect = pd.DataFrame({y: loc[panel[y]].sector.value_counts() for y in YEARS}).fillna(0).astype(int)
sect.to_csv(TAB / "biz_sector_by_year.csv")
sect18 = pd.DataFrame({y: loc[panel[y] & loc.corridor18].sector.value_counts() for y in YEARS}).fillna(0).astype(int)
sect18.to_csv(TAB / "biz_sector_by_year_18th.csv")

# cohort survival: share of locations opened in year Y still active Y+5
surv = []
for y in range(2007, 2022):
    born = loc[loc.first_year == y]
    if len(born):
        surv.append(dict(cohort=y, opened=len(born),
                         alive_3y=round(panel.loc[born.index, y + 3].mean() * 100, 1) if y + 3 <= 2026 else np.nan,
                         alive_5y=round(panel.loc[born.index, y + 5].mean() * 100, 1) if y + 5 <= 2026 else np.nan))
surv = pd.DataFrame(surv); surv.to_csv(TAB / "biz_cohort_survival.csv", index=False)

# fate of 2016 establishments (plan baseline year) by 2026
b16 = loc[loc.active_2016]
fate = pd.DataFrame({
    "activos_2016": b16.groupby("sector").size(),
    "siguen_2026": b16[b16.active_2026].groupby("sector").size(),
}).fillna(0).astype(int)
fate["supervivencia_%"] = (fate.siguen_2026 / fate.activos_2016 * 100).round(1)
fate.loc["TOTAL"] = [len(b16), int(b16.active_2026.sum()), round(b16.active_2026.mean() * 100, 1)]
fate.to_csv(TAB / "biz_fate_2016_to_2026.csv")

# ------------------------------------------------------------------ Appendix B (2016 walking survey) match
TXT = ROOT / "data/raw/qol2017/plan2017_part2.txt"  # pdftotext -layout of the 2017 plan, Part 2
CATS = ["Cafés & Take Out", "Health & Personal", "Apparel & Accessories", "Full Service Restaurants",
        "Home Goods & Hardware", "Personal Services", "Food Stores", "Books, Music & Hobbies",
        "Professional & Financial", "Automotive", "Other"]
NONBIZ = re.compile(r"^(Residence|Empty Lot|Vacant|Parking Lot|CTA Station|Offices$)", re.I)
ADDR = re.compile(r"^\d[\d-]*\s+[WS]\.?\s+\S+.*(St|Ave|Island)\.?$", re.I)
inv = []
if TXT.exists():
    lines = TXT.read_text().splitlines()
    s = next(i for i, l in enumerate(lines) if l.startswith("Appendix B"))
    e = next(i for i, l in enumerate(lines) if l.startswith("Appendix C"))
    for l in lines[s:e]:
        toks = [t.strip() for t in re.split(r"\s{2,}", l.strip()) if t.strip()]
        i = 0
        while i < len(toks):
            if ADDR.match(toks[i]) and i + 1 < len(toks):
                rec = {"address": toks[i], "name": toks[i + 1], "category": ""}
                i += 2
                if i < len(toks) and toks[i] in CATS:
                    rec["category"] = toks[i]; i += 1
                inv.append(rec)
            else:
                i += 1
inv = pd.DataFrame(inv).drop_duplicates()
inv.to_csv(PROC / "appendixB_18th_inventory_2016.csv", index=False)

def norm_addr(a):
    a = a.upper().replace(".", "")
    m = re.match(r"(\d+)(?:-\d+)?\s+([WS])\s+(\S+)", a)
    return (int(m.group(1)), m.group(2), m.group(3)) if m else None

def norm_name(n):
    n = re.sub(r"[^A-Z0-9 ]", " ", n.upper())
    n = re.sub(r"\b(INC|LLC|CORP|CO|THE|CHICAGO|PILSEN|RESTAURANT|RESTAURANTE)\b", " ", n)
    return " ".join(n.split())

loc["_a"] = loc.address.map(norm_addr)
biz = inv[~inv.name.str.match(NONBIZ)].copy()
out = []
for r in biz.itertuples():
    a = norm_addr(r.address)
    cand = loc[loc._a.apply(lambda x: x is not None and a is not None and x[1:] == a[1:] and abs(x[0] - a[0]) <= 4)]
    nm = norm_name(r.name)
    def sim(c):
        best_ = 0
        for other in (norm_name(c.dba), norm_name(c.legal)):
            if not other:
                continue
            sc = difflib.SequenceMatcher(None, nm, other).ratio()
            if len(nm) >= 5 and (nm in other or other in nm):
                sc = max(sc, 0.9)
            best_ = max(best_, sc)
        return best_
    scores = pd.Series({c.Index: sim(c) for c in cand.itertuples()}, dtype=float)
    matched = cand.loc[scores[scores >= 0.6].index] if len(scores) else cand.iloc[0:0]
    best = matched.loc[scores[matched.index].idxmax()] if len(matched) else None
    score = scores.max() if len(scores) else 0
    now = cand[cand.active_2026]
    moved = pd.DataFrame()
    if best is not None and not matched.active_2026.any() and len(nm) >= 5:
        pool = loc[loc.active_2026 & ~loc.index.isin(cand.index)]
        moved = pool[[max(difflib.SequenceMatcher(None, nm, norm_name(x)).ratio(), 0.9 if (nm in norm_name(x) and norm_name(x)) else 0) >= 0.8 for x in pool.dba]]
    status = ("Sigue activo en la misma dirección" if best is not None and matched.active_2026.any()
              else "Se mudó (activo en otra dirección de Pilsen)" if len(moved)
              else "Cerró o dejó de renovar licencia" if best is not None
              else "Sin licencia municipal identificable")
    out.append(dict(address=r.address, name_2016=r.name, category_2016=r.category,
                    match_dba=(best.dba if best is not None else ""), moved_to=("; ".join(moved.address.unique()) if len(moved) else ""),
                    match_score=round(score, 2), status=status,
                    active_at_address_2026="; ".join(sorted(set(now.dba)))[:200]))
biz_out = pd.DataFrame(out)
biz_out.to_csv(TAB / "biz_appendixB_followup.csv", index=False)

# ------------------------------------------------------------------ summary json
summary = dict(
    records=len(d), fixed_records=len(lic), locations=len(loc),
    annual=annual.set_index("year").to_dict(orient="index"),
    fate_total=fate.loc["TOTAL"].to_dict(),
    appendixB_rows=len(inv), appendixB_businesses=len(biz),
    appendixB_status=biz_out.status.value_counts().to_dict() if len(biz_out) else {},
)
(TAB / "biz_summary.json").write_text(json.dumps(summary, indent=1, default=str, ensure_ascii=False))
print(annual.to_string(index=False))
print(sect[[2006, 2011, 2016, 2021, 2026]].to_string())
print(fate.to_string())
print(surv.to_string(index=False))
print(len(inv), len(biz), biz_out.status.value_counts().to_dict(), biz_out.category_2016.value_counts().to_dict())
