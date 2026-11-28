#!/usr/bin/env python3
"""G1-X POST HOC (amendment X3): treatment response to persistent hyperglycaemia at thresholds 200 and 250 mg/dL.
Main cohort (pilot excluded). Aggregates only; counts under 10 suppressed. Usage: python3 g1x_s3_posthoc_threshold.py <project_dir>"""
import os, sys
import numpy as np, pandas as pd
sys.argv = [sys.argv[0], sys.argv[1], "main"]
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "g1x_s2_analysis.py")).read().split('for db in ("MIMIC", "eICU"):')[0]
exec(src)   # functions only (load, clean, select, wilson, ...); no analysis is run
rows = []
for db in ("MIMIC", "eICU"):
    coh, G, insT = load(db); Gc = clean(G); end = coh.set_index("id").end.to_dict(); dm = coh.set_index("id").dm.to_dict()
    for typ in ("IS", "ICH", "SAH"):
        ids = select(db, coh, typ); g = Gc[Gc.id.isin(ids)]
        for thr in (180, 200, 250):
            res = []
            for i, x in g.groupby("id"):
                e = min(end.get(i, 0), 72.0); x = x[(x.h >= 0) & (x.h <= e)]
                if not len(x): continue
                h = x.h.to_numpy(); v = x.v.to_numpy(); it = np.asarray(insT.get(i, []), float); t0 = np.nan
                for k in range(1, len(h)):
                    if v[k] >= thr and np.any((v[:k] >= thr) & (h[:k] >= h[k] - 12)): t0 = h[k]; break
                if np.isnan(t0) or np.any(it < t0): res.append((i, not np.isnan(t0), None, None)); continue
                res.append((i, True, bool(np.any((it >= t0) & (it <= t0 + 6))), bool(np.any((it >= t0) & (it <= t0 + 24)))))
            R = pd.DataFrame(res, columns=["id", "persist", "i6", "i24"]); E = R[R.i6.notna()]
            for grp, Q in (("all", E), ("diabetes", E[E.id.map(dm)]), ("no diabetes", E[~E.id.map(dm).astype(bool)])):
                n = len(Q); k6 = int(Q.i6.sum()); k24 = int(Q.i24.sum())
                r = {"analysis": "POST HOC threshold (X3)", "db": db, "type": typ, "threshold": thr, "group": grp,
                     "patients_with_glucose": len(R), "pct_persistent": round(100 * R.persist.mean(), 1), "insulin_naive_persistent": n,
                     "pct_insulin_6h": round(100 * k6 / n, 1) if n else np.nan, "ci6": wilson(k6, n),
                     "pct_insulin_24h": round(100 * k24 / n, 1) if n else np.nan, "ci24": wilson(k24, n)}
                rows.append(r)
                if grp == "all": print(fmt(r))
pd.DataFrame([fmt(r) for r in rows]).to_csv(os.path.join(OUT, "g1x_posthoc_threshold.csv"), index=False)
print("saved post hoc")
