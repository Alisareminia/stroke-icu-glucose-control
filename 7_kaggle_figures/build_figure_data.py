#!/usr/bin/env python3
"""Build tidy, aggregate-only figure tables for the Kaggle figure notebook (no analysis, no patient rows).
Reads the study's aggregate result CSVs; writes 7_kaggle_figures/data/*.csv. Counts under 10 stay '<10'.
Run from glucose_control_study/: python3 7_kaggle_figures/build_figure_data.py"""
import os, re
import pandas as pd

OUT = "7_kaggle_figures/data"; os.makedirs(OUT, exist_ok=True)
num = re.compile(r"-?\d+(?:\.\d+)?")

def ci2(s):
    # strip 'np.float64(' wrappers before extracting numbers
    s = str(s).replace("np.float64(", "(")
    v = [float(x) for x in num.findall(s)]
    return (v[0], v[1]) if len(v) >= 2 else (float("nan"), float("nan"))

# Figure 1: cohorts (counts from the run logs; all >= 10)
pd.DataFrame([
    ("G1-X", "MIMIC", "Ischaemic stroke", 1882), ("G1-X", "MIMIC", "ICH", 1323), ("G1-X", "MIMIC", "SAH", 710),
    ("G1-X", "eICU", "Ischaemic stroke", 3599), ("G1-X", "eICU", "ICH", 1567), ("G1-X", "eICU", "SAH", 419),
    ("G1", "MIMIC", "ICH", 1336), ("G1", "eICU", "ICH", 1585)],
    columns=["study", "database", "stroke_type", "patients_analysed"]).to_csv(f"{OUT}/fig1_cohorts.csv", index=False)

# Figure 2-4: G1 attainment + sensitivity
a = pd.read_csv("4_results_G1_ICH/g1_main_attainment.csv")
s = pd.read_csv("4_results_G1_ICH/g1_sensitivity.csv")
g = pd.concat([a, s])
rows = []
for _, r in g.iterrows():
    lo, hi = ci2(r.TIR_mean_ci); plo, phi = ci2(r.pct_TIR_ge50_ci)
    rows.append({"analysis": r.analysis, "database": r.db, "group": r.group, "n": r.n,
                 "tir_mean": r.TIR_mean, "tir_lo": lo, "tir_hi": hi, "tir_median": r.TIR_median,
                 "pct_tir_ge50": r.pct_TIR_ge50, "pct_lo": plo, "pct_hi": phi,
                 "above_median": r.above_median, "below_median": r.below_median, "time_gt180_mean": r.time_gt180_mean})
pd.DataFrame(rows).to_csv(f"{OUT}/fig2_g1_attainment_and_sensitivity.csv", index=False)

# Figure 5-7: G1-X main + lab-only sensitivity
m = pd.read_csv("5_results_G1X_all_strokes/g1x_main.csv")
xs = pd.read_csv("5_results_G1X_all_strokes/g1x_sensitivity.csv")
rows = []
for _, r in pd.concat([m, xs]).iterrows():
    t = ci2(r.pct_time_gt180_ci); p = ci2(r.pct_persistent_ci); h = ci2(r.pct_hypo70_ci); h2 = ci2(r.pct_hypo54_ci)
    rows.append({"analysis": r.analysis, "database": r.db, "stroke_type": r.type, "group": r.group, "n": r.n,
                 "pct_time_gt180": r.pct_time_gt180, "gt180_lo": t[0], "gt180_hi": t[1],
                 "pct_persistent": r.pct_persistent, "pers_lo": p[0], "pers_hi": p[1],
                 "pct_hypo70": r.pct_hypo70, "hypo70_lo": h[0], "hypo70_hi": h[1],
                 "pct_hypo54": r.pct_hypo54, "hypo54_lo": h2[0], "hypo54_hi": h2[1]})
pd.DataFrame(rows).to_csv(f"{OUT}/fig5_g1x_exposure_and_hypoglycaemia.csv", index=False)

# Figure 8: data-quality check (why the treatment-gap finding was withdrawn)
c = pd.read_csv("5_results_G1X_all_strokes/g1x_posthoc_insulin_capture.csv")
c = c[c.era == "all years"]
rows = [{"database": "MIMIC", "stroke_type": r.type, "insulin_source": r.insulin_source,
         "pct_insulin_24h": r.pct_24h, "lo": ci2(r.ci24)[0], "hi": ci2(r.ci24)[1]} for _, r in c.iterrows()]
# eICU X5 values, copied from the X5 run log (scripts/g1x_s5_eicu_med_completeness.py output, 2026-11-27)
for t, a1, b1, a2, b2 in (("IS", (26.4, 22.3, 30.9), None, (37.8, 32.1, 44.0), None), ("ICH", (28.0, 21.7, 35.4), None, (39.8, 30.7, 49.7), None),
                          ("SAH", (44.4, 30.9, 58.8), None, (54.1, 38.4, 69.0), None)):
    rows.append({"database": "eICU", "stroke_type": t, "insulin_source": "all hospitals (main)", "pct_insulin_24h": a1[0], "lo": a1[1], "hi": a1[2]})
    rows.append({"database": "eICU", "stroke_type": t, "insulin_source": "hospitals with >=80% medication data", "pct_insulin_24h": a2[0], "lo": a2[1], "hi": a2[2]})
pd.DataFrame(rows).to_csv(f"{OUT}/fig8_insulin_capture_check.csv", index=False)

# Privacy check: any numeric count column below 10?
bad = []
for f in os.listdir(OUT):
    d = pd.read_csv(f"{OUT}/{f}")
    for col in [c_ for c_ in d.columns if c_ in ("n", "patients_analysed")]:
        v = pd.to_numeric(d[col], errors="coerce")
        if (v < 10).any(): bad.append((f, col))
print("tables:", sorted(os.listdir(OUT)), "| small-count cells:", bad or "none")
