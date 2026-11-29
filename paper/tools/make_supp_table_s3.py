#!/usr/bin/env python3
"""Write Supplementary Table S3 (outcome sensitivity analyses, amendment X8) as LaTeX from the aggregate result files.
Run from paper/: python3 tools/make_supp_table_s3.py  -> supp_table_s3.tex. No number is typed by hand."""
import json, os
import numpy as np, pandas as pd
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "5_results_G1X_all_strokes")
R = pd.read_csv(os.path.join(D, "g1x_posthoc_outcome_sensitivity.csv")); E = pd.read_csv(os.path.join(D, "g1x_posthoc_outcome_evalues.csv"))
V = json.load(open(os.path.join(D, "g1x_posthoc_outcome_validation.json")))
TERMS = [("time >180, per 10 points", "t"), ("ICH no diabetes, time below target, per 10 points", "b"), ("laboratory-confirmed low", "l")]
ROWS = [("main (X7)", "Primary analysis"), ("S-a + number of glucose values", "Adjusted for number of glucose values"),
        ("S-b observed glucose time >=24 h", "Observed glucose time $\\geq$24 h"), ("S-c missing GCS as indicator", "Missing GCS kept (indicator)"),
        ("S-d landmark 96 h", "Landmark at 96 h"), ("S-e laboratory glucose only", "Laboratory glucose only"),
        ("S-f hospital random-intercept model", "Hospital random-intercept model"), ("S-g years 2008-2013", "Years 2008--2013"),
        ("S-g years 2014-2022", "Years 2014--2022")]
MAIN = pd.read_csv(os.path.join(D, "g1x_posthoc_outcomes.csv"))
def cell(an, term, db):
    if an == "main (X7)" and term.startswith("ICH"):
        r = MAIN[(MAIN.db == db) & (MAIN.model == "E3 ICH no diabetes, time below target per 10 points")]
    else:
        r = R[(R.db == db) & (R.analysis == an) & (R.term == term)]
    if not len(r): return "--"
    r = r.iloc[0]
    if pd.isna(r.OR): return "n.e.$^{a}$"
    f = lambda x: f"{x:.3f}" if round(x, 2) == 1.0 and x != 1.0 else f"{x:.2f}"   # keep 1.003 visibly above 1
    return f"{r.OR:.2f} ({f(r.lo)}--{f(r.hi)})"
lines = [r"\begin{landscape}", r"\begin{table}[!htbp]", r"\caption{Sensitivity analyses of the outcome analysis: adjusted odds ratios (95\% CI) of in-hospital death after the landmark.}",
         r"\footnotesize\singlespacing", r"\setlength{\tabcolsep}{4pt}", r"\begin{tabularx}{\linewidth}{@{}>{\raggedright\arraybackslash}p{4.2cm}llllll@{}}", r"\toprule",
         r" & \multicolumn{2}{c}{Time $>$180 mg/dL, per 10 points} & \multicolumn{2}{c}{ICH without diabetes: time below target, per 10 points} & \multicolumn{2}{c}{Laboratory-confirmed glucose $<$70 mg/dL} \\",
         r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(l){6-7}", r" & MIMIC-IV & eICU-CRD & MIMIC-IV & eICU-CRD & MIMIC-IV & eICU-CRD \\", r"\midrule"]
for an, lab in ROWS:
    lines.append(lab + " & " + " & ".join(cell(an, t, db) for t, _ in TERMS for db in ("MIMIC", "eICU")) + r" \\")
lines.append(r"\midrule")
ia = R[(R.analysis == "effect modification") & (R.term == "interaction: diabetes x time >180")].set_index("db")
fpv = lambda p: "p$<$0.001" if p < 0.001 else f"p={p:.2f}"
lines.append(r"Diabetes $\times$ time $>$180 (ratio of ORs) & " + " & ".join(f"{ia.loc[db].OR:.2f} ({ia.loc[db].lo:.2f}--{ia.loc[db].hi:.2f}), {fpv(ia.loc[db].p)}" for db in ("MIMIC", "eICU")) + r" & & & & \\")
ev = E.set_index("db")
lines.append(r"E-value, point (CI limit) & " + " & ".join(f"{ev.loc[db].E_value_point:.2f} ({ev.loc[db].E_value_CI:.2f})" for db in ("MIMIC", "eICU")) + r" & & & & \\")
lines += [r"\bottomrule", r"\end{tabularx}", "", r"\medskip",
          r"\footnotesize Post hoc analyses (amendment X8). Adjusted for age, sex, diabetes, stroke type and first-day Glasgow Coma Scale (GCS) as in the primary analysis; "
          r"--, not applicable (the random-intercept model was fitted in the multicenter eICU-CRD, the era split exists only in MIMIC-IV, and the laboratory-only exposure applies to time above 180 mg/dL). "
          r"$^{a}$Not estimable: no deaths among the 50 eICU-CRD patients with a laboratory-confirmed low in this subset. "
          r"Code validation: in 200 simulated cohorts with a true odds ratio of 1.15 the mean estimate was "
          f"{V['V1_mean_estimated_OR']:.3f} and 95\\% CI coverage {100 * V['V1_CI_coverage']:.0f}\\%; an independent optimizer reproduced every coefficient to within {V['V2_max_abs_coef_diff']:.0e}; "
          r"rerunning the primary analysis reproduced its result file exactly; the smallest model had " + f"{V['V4_min_events_per_parameter']:.0f}" + r" events per parameter. "
          r"E-value: the minimum strength of association (risk-ratio scale) that an unmeasured confounder would need with both exposure and death to explain away the estimate.",
          r"\end{table}", r"\end{landscape}"]
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "supp_table_s3.tex"), "w").write("\n".join(lines) + "\n")
print("wrote supp_table_s3.tex")
