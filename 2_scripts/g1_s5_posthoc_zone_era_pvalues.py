#!/usr/bin/env python3
"""G1 POST HOC amendment 10: p-values for two comparisons the paper interprets in ICH.
(1) time below vs above the INTERACT3 target, same patients; (2) MIMIC-IV 2008-2013 vs 2014-2022, no diabetes.
Reuses the frozen G1 main-analysis code (g1_s3_main.py) up to the per-patient tables. Aggregates only.
Usage: python3 g1_s5_posthoc_zone_era_pvalues.py <project_dir> <output_csv>"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); OUTCSV = sys.argv[2]
src = open(os.path.join(HERE, "g1_s3_main.py")).read().split("# ---------------- hospital variation (eICU)")[0]
a = src.index("# MIMIC sensitivity analyses"); b = src.index("# ======================= eICU")
src = src[:a] + "yr = c.set_index('stay_id').anchor_year_group.to_dict()\n" + src[b:]
src = src[:src.index("for lab_, PP in")]
src = src.replace("# ======================= MIMIC", "def summarise(*a, **k): pass\ndef safety(*a, **k): pass\n# ======================= MIMIC", 1)
exec(compile(src, "g1_main_frozen", "exec"))
rows = []
def pboot(d): return min(1.0, max(2 * min((d <= 0).mean(), (d >= 0).mean()), 1 / len(d)))
for db, T, cl in (("MIMIC", PM, None), ("eICU", P, hosp)):
    for grp, Q in (("no diabetes", T[~T.dm]), ("diabetes", T[T.dm])):
        Q = Q[Q.obs_h > 0]; c_ = Q.id if cl is None else Q.id.map(cl)
        M = pd.DataFrame({"b": Q.below * Q.obs_h, "a": Q.above * Q.obs_h, "o": Q.obs_h, "c": c_.to_numpy()}).groupby("c")[["b", "a", "o"]].sum().to_numpy()
        rng = np.random.RandomState(SEED); r = np.array([M[rng.randint(0, len(M), len(M))].sum(0) for _ in range(B)])
        d = 100 * (r[:, 0] - r[:, 1]) / r[:, 2]; s = M.sum(0)
        rows.append({"comparison": "time below vs above target, same patients", "db": db, "group": grp, "n_a": len(Q), "n_b": len(Q), "measure": "share of patient-time",
                     "estimate_a": 100 * s[0] / s[2], "estimate_b": 100 * s[1] / s[2], "difference": 100 * (s[0] - s[1]) / s[2],
                     "lo": np.percentile(d, 2.5), "hi": np.percentile(d, 97.5), "test": "paired cluster bootstrap" if cl else "paired bootstrap", "p": pboot(d)})
        rows.append({"comparison": "time below vs above target, same patients", "db": db, "group": grp, "n_a": len(Q), "n_b": len(Q), "measure": "per-patient share",
                     "estimate_a": 100 * Q.below.median(), "estimate_b": 100 * Q.above.median(), "difference": 100 * (Q.below - Q.above).median(),
                     "lo": np.nan, "hi": np.nan, "test": "Wilcoxon signed-rank", "p": stats.wilcoxon(Q.below, Q.above).pvalue})
Q = PM[~PM.dm & (PM.obs_h > 0)]; early = Q.id.map(yr).isin(["2008 - 2010", "2011 - 2013"])
for col, nm in (("below", "below target"), ("tir", "in target"), ("above", "above target")):
    x, y = Q[early][col], Q[~early][col]
    rows.append({"comparison": "2008-2013 vs 2014-2022, " + nm, "db": "MIMIC", "group": "no diabetes", "n_a": len(x), "n_b": len(y), "measure": "per-patient share",
                 "estimate_a": 100 * x.median(), "estimate_b": 100 * y.median(), "difference": 100 * (y.median() - x.median()), "lo": np.nan, "hi": np.nan,
                 "test": "Mann-Whitney U", "p": stats.mannwhitneyu(x, y).pvalue})
R = pd.DataFrame(rows); num = ["estimate_a", "estimate_b", "difference", "lo", "hi"]; R[num] = R[num].round(1)
R.to_csv(OUTCSV, index=False); print(R.to_string())
