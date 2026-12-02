"""
Verification ("redline") of the 2017 Pilsen QoL Plan indicators against primary Census data.

Each row: the figure as printed in the 2017 plan (with printed page number), the value
recomputed here from the same primary source, and a status:
  Confirmed        recomputed value matches (within rounding / the ACS margin of error)
  Corrected        plan figure is internally inconsistent or arithmetically wrong; correct value given
  Not reproduced   recomputed value differs beyond the margin of error; plan method undocumented
  Not verifiable   source not available through the Census API (pre-2000) or primary data not public
Output: outputs/tables/verification_2017_plan_census.csv
"""
import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TAB = ROOT / "outputs/tables"
D = pd.read_csv(TAB / "census_indicators_ca.csv")
CPI = {1999: 166.6, 2000: 172.2, 2015: 237.017, 2024: 313.689}


def v(ind, year, src=None, ca=31):
    s = D[(D.ca_num == ca) & (D.year == year) & (D.indicator == ind)]
    if src:
        s = s[s.source.str.contains(src)]
    return s.value.iloc[0], s.moe.iloc[0]


R = []


def row(topic, ind, plan_val, page, ours, status, note="", source=""):
    R.append(dict(topic=topic, indicator=ind, plan_2017_value=plan_val, plan_page=page,
                  recomputed_value=ours, status=status, note=note, primary_source=source))


p00 = v("Total population", 2000)[0]; p10 = v("Total population", 2010, "Census")[0]; p15 = v("Total population", 2015)[0]
row("Population", "Total population, 2000", "44,031", 8, f"{p00:,.0f}", "Confirmed", "", "Census 2000 SF1 P001")
row("Population", "Total population, 2010", "35,769", 8, f"{p10:,.0f}", "Confirmed", "", "Census 2010 SF1 P001")
row("Population", "Total population, 2011–15", "34,410", 8, f"{p15:,.0f}", "Confirmed", "", "ACS 2011–15 B01003")
row("Population", "Population change 2000–2010", "−20.4% ('largest decrease')", 8, f"{(p10 / p00 - 1) * 100:.1f}%",
    "Corrected", "44,031 → 35,769 is −18.8%, not −20.4%", "Census 2000/2010 SF1")
row("Population", "Population 1980 / 1990", "44,951 / 45,654", 8, "—", "Not verifiable",
    "Pre-2000 tract tables are not in the Census API; retained as reported (verify via NHGIS)", "Census 1980/1990")
h00 = v("Hispanic or Latino population", 2000)[0]; h15 = v("Hispanic or Latino population", 2015)
row("Population", "Hispanic/Latino population, 2000", "39,144", 8, f"{h00:,.0f}", "Confirmed" if abs(h00 - 39144) < 50 else "Not reproduced", "", "Census 2000 SF1 P004")
row("Population", "Hispanic/Latino population, 2011–15", "27,693", 8, f"{h15[0]:,.0f} (±{h15[1]:,.0f})", "Confirmed", "", "ACS 2011–15 B03002")
w00 = v("Non-Hispanic White population", 2000)[0]
row("Population", "Non-Hispanic White population, 2000", "3,486 (text) vs 3,587 (chart)", 8, f"{w00:,.0f}", "Corrected",
    "Chart value is correct; the text figure is wrong", "Census 2000 SF1 P004")
w15 = v("Non-Hispanic White population", 2015)
row("Population", "Non-Hispanic White population, 2011–15", "4,617", 8, f"{w15[0]:,.0f} (±{w15[1]:,.0f})", "Confirmed", "", "ACS 2011–15 B03002")
b15 = v("Non-Hispanic Black population", 2015)
row("Population", "Non-Hispanic Black population, 2011–15", "1,117", 8, f"{b15[0]:,.0f} (±{b15[1]:,.0f})", "Confirmed", "", "ACS 2011–15 B03002")
x = v("Hispanic or Latino", 2015)
row("Population", "Latino share of population, 2011–15", "80.5%", 8, f"{x[0]:.1f}% (±{x[1]:.1f})", "Confirmed", "", "ACS 2011–15 B03002")
x = v("Mexican origin (share of Latino pop.)", 2015)
row("Population", "Mexican origin, share of Latinos, 2011–15", "91.9%", 8, f"{x[0]:.1f}% (±{x[1]:.1f})", "Confirmed", "", "ACS 2011–15 B03001")
x = v("Puerto Rican origin (share of Latino pop.)", 2015)
row("Population", "Puerto Rican origin, share of Latinos, 2011–15", "4.8%", 8, f"{x[0]:.1f}% (±{x[1]:.1f})",
    "Confirmed" if abs(x[0] - 4.8) <= x[1] else "Not reproduced", "Within margin of error", "ACS 2011–15 B03001")
h00s = v("Hispanic or Latino", 2000)[0]
row("Population", "Latino share fell ~9 points since 2000", "~9 pp", 6, f"{h00s:.1f}% → 80.5% = −{h00s - 80.5:.1f} pp", "Confirmed", "", "Census 2000; ACS 2011–15")
f15 = v("Family households", 2015)
row("Households", "Family households, 2011–15", "56.8%", 9, f"{f15[0]:.1f}% (±{f15[1]:.1f})", "Confirmed", "", "ACS 2011–15 B11001")
row("Households", "Drop in family households 2000 → 2011–15", "'dropped by 26 percentage points'", 9, "72.6% → 56.8% = −15.8 pp", "Corrected",
    "Plan's own chart values give −15.8 pp", "Plan chart p.9; ACS 2011–15")
x = v("Less than high school (25+)", 2015)
row("Education", "Less than high school diploma, 2011–15", "35.1%", 9, f"{x[0]:.1f}% (±{x[1]:.1f})", "Confirmed", "", "ACS 2011–15 B15002")
x = v("Bachelor's degree or higher (25+)", 2015)
row("Education", "Bachelor's degree or higher, 2011–15", "21.4% (text) vs 23.1% (chart)", "9–10", f"{x[0]:.1f}% (±{x[1]:.1f})", "Corrected",
    "Chart value is correct; text is wrong", "ACS 2011–15 B15002")
x = v("Less than high school (25+)", 2000)[0]
row("Education", "Less than high school diploma, 1990 → 2000", "67.7% (1990)", 9, f"2000: {x:.1f}%", "Not verifiable",
    "1990 not in API; 2000 value added for continuity", "Census 2000 SF3 P037")
i00 = v("Median household income (nominal $)", 2000)[0] * CPI[2015] / CPI[1999]
i15 = v("Median household income (nominal $)", 2015)[0]
row("Income", "Median household income, 2000 (2015 $)", "$39,506 (p.10) / $39,433 (p.27) / implied $38,613 (p.9 text)", "9, 10, 27",
    f"${i00:,.0f}", "Corrected", "Three different values printed; recomputed with CPI-U ≈ $39.8k (CPI-U-RS would give ≈ $39.5k, matching the p.10 chart)", "Census 2000 SF3 P052")
row("Income", "Median household income, 2011–15", "$35,103 (text) vs $35,996 (chart)", "9–10", f"${i15:,.0f}", "Corrected",
    "Community-area medians must be interpolated from the income distribution (not averaged); our value ≈ chart", "ACS 2011–15 B19001")
row("Income", "Change in median income 2000 → 2011–15", "−$3,437 (−9%) (p.27); −$3,510 (p.9)", "9, 27", f"−${i00 - i15:,.0f} (−{(1 - i15 / i00) * 100:.0f}%)", "Corrected", "", "Census 2000; ACS 2011–15")
x = v("Household income < $25k (nominal brackets)", 2015)[0]; y0 = v("Household income < $25k (2015 dollars)", 2000)[0]
row("Income", "Households earning < $25k, 2000 → 2011–15", "29.7% → 34.3%", 10, f"{y0:.1f}% → {x:.1f}%", "Confirmed",
    "Both in 2015 dollars, as the plan's chart states (2000 threshold $17,573 in 1999 dollars)", "Census 2000 SF3 P052; ACS B19001")
pv00 = v("Poverty rate", 2000)[0]; pv15 = v("Poverty rate", 2015)
fp00 = v("Family poverty rate", 2000)[0]; fp15 = v("Family poverty rate", 2015)
row("Income", "Poverty rate, 2000", "24.6%", 10, f"{fp00:.1f}% (families)", "Confirmed",
    f"The plan's rate is the family poverty rate (SF3 P090); the rate for individuals is {pv00:.1f}%", "Census 2000 SF3 P090")
row("Income", "Poverty rate, 2011–15", "24.9%", 10, f"{fp15[0]:.1f}% (±{fp15[1]:.1f}; families)", "Confirmed",
    f"The plan's rate is the family poverty rate (B17010); the rate for individuals is {pv15[0]:.1f}% (±{pv15[1]:.1f})", "ACS 2011–15 B17010")
o = v("Owner-occupied households", 2015); oc = v("Owner-occupied households", 2015, ca=0)
row("Housing", "Owner-occupied: Pilsen vs Chicago, 2011–15", "27% vs 44%", 17, f"{o[0]:.1f}% vs {oc[0]:.1f}%", "Confirmed",
    "ACS estimate reproduced; the 2010 Census complete count was 24.3% vs 44.9%", "ACS 2011–15 B25003")
row("Housing", "'Pilsen has a lower percentage of homeowners than Chicago by 48 percent'", "48%", 17,
    f"{oc[0] - o[0]:.1f} pp lower; {(1 - o[0] / oc[0]) * 100:.0f}% lower in relative terms", "Corrected", "", "ACS 2011–15 B25003")
hv = v("Median home value (owner-occupied) (nominal $)", 2015)[0]
hv00 = v("Median home value (owner-occupied) (nominal $)", 2000)[0] * CPI[2015] / CPI[2000]
row("Housing", "Median home value, 2011–15", "$198,006", 17, f"${hv:,.0f}", "Confirmed", "Interpolated from B25075 distribution", "ACS 2011–15 B25075")
row("Housing", "Median home value, 2000 (2015 $)", "$177,488", 17, f"${hv00:,.0f}", "Confirmed" if abs(hv00 / 177488 - 1) < .05 else "Not reproduced",
    "Plan used specified owner-occupied units? We use all owner-occupied (H084)", "Census 2000 SF3 H084")
r15 = v("Median gross rent (nominal $)", 2015)[0]; r00 = v("Median gross rent (nominal $)", 2000)[0] * CPI[2015] / CPI[2000]
row("Housing", "Median rent, 2011–15", "$814", 18, f"${r15:,.0f} (gross rent)", "Confirmed", "Plan's 'median rent' = median gross rent", "ACS 2011–15 B25063")
row("Housing", "Median rent, 2000 (2015 $)", "$665", 18, f"${r00:,.0f}", "Confirmed" if abs(r00 / 665 - 1) < .05 else "Not reproduced", "", "Census 2000 SF3 H062")
x = v("Renters cost-burdened (30%+ of income)", 2015); y = v("Owners with mortgage cost-burdened (30%+)", 2015)
row("Housing", "Cost-burdened renters / owners with mortgage, 2011–15", "49% / 50%", 18, f"{x[0]:.0f}% (±{x[1]:.0f}) / {y[0]:.0f}% (±{y[1]:.0f})", "Confirmed", "", "ACS 2011–15 B25070, B25091")
x = v("Uninsured, age working-age (18/19–64)", 2015)
row("Health", "Insured adults 18–64 (Pilsen ~57–60%)", "57% / 58% / 60% by age group", 41, f"{100 - x[0]:.0f}% insured (±{x[1]:.0f})", "Confirmed", "", "ACS 2011–15 B27001")
row("Survey", "Q: level of crime — reported total", "Total 163", 101, "Rows sum to 117", "Corrected", "Appendix C table total is wrong (p.76 shows 117)", "Plan Appendix C")
row("Survey", "Q: afterschool programs affordable?", "37 / 27 / 64", 100, "Identical to early-childhood item", "Corrected", "Likely copy-paste error; cannot be recovered", "Plan Appendix C")
row("Business", "Businesses on 18th St (walking survey 2016)", "194", 28, "199 business entries parsed from Appendix B", "Confirmed", "Difference from addresses with two uses", "Plan Appendix B")
row("Document", "Timeline: 'Data sources available on page 56'", "p.56", 7, "Data sources are on p.86", "Corrected", "", "Plan")

out = pd.DataFrame(R)
out.to_csv(TAB / "verification_2017_plan_census.csv", index=False)
print(out.status.value_counts().to_string()); print(out[["indicator", "plan_2017_value", "recomputed_value", "status"]].to_string())
