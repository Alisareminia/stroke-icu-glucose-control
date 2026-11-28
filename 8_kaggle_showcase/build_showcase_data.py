#!/usr/bin/env python3
"""Showcase figure tables: AGGREGATES ONLY, built locally from the private extracts (local_only/), pilot patients excluded.
No patient rows leave this script. Cells describing fewer than 10 patients are dropped (or written '<10').
Outputs to 8_kaggle_showcase/data/. Run from 'biomarker project Stroke/':
  python3 glucose_control_study/8_kaggle_showcase/build_showcase_data.py ."""
import os, sys, re, json
import numpy as np, pandas as pd

PRJ = sys.argv[1]; OUT = os.path.join(PRJ, "glucose_control_study/8_kaggle_showcase/data"); os.makedirs(OUT, exist_ok=True)
S = os.path.join(PRJ, "scripts")
# reuse the frozen analysis functions (definitions only; nothing is executed from the analysis bodies)
sys.argv = [sys.argv[0], PRJ, "main"]
gx = {"__file__": f"{S}/g1x_s2_analysis.py"}; exec(open(f"{S}/g1x_s2_analysis.py").read().split('for db in ("MIMIC", "eICU"):')[0], gx)
LO = os.path.join(PRJ, "local_only"); CAP, W = 6.0, 72.0

def durations(x, e):
    h = x.h.to_numpy(); v = x.v.to_numpy()
    return v, np.clip(np.minimum(np.append(h[1:], e) - h, CAP), 0, None)

fan, budget, tirq, comp, funnel = [], [], [], [], []
for db in ("MIMIC", "eICU"):
    coh, G, insT = gx["load"](db); Gc = gx["clean"](G)
    end = coh.set_index("id").end.to_dict(); dm = coh.set_index("id").dm.to_dict(); hosp = coh.set_index("id").hosp.to_dict()
    for typ in ("IS", "ICH", "SAH"):
        ids = gx["select"](db, coh, typ); g = Gc[Gc.id.isin(ids)].copy()
        g["e"] = g.id.map(end).clip(upper=W); g = g[(g.h >= 0) & (g.h <= g.e)]
        g["dm"] = g.id.map(dm).astype(bool)
        # A. glucose over time (4-h bins)
        g["bin"] = (g.h // 4).clip(upper=17).astype(int)
        for (d_, b), x in g.groupby(["dm", "bin"]):
            if x.id.nunique() < 10: continue
            q = np.percentile(x.v, [10, 25, 50, 75, 90])
            fan.append({"database": db, "stroke_type": typ, "diabetes": bool(d_), "hour_mid": 4 * b + 2, "patients": int(x.id.nunique()),
                        "p10": q[0], "p25": q[1], "p50": q[2], "p75": q[3], "p90": q[4]})
        # B. ADA time budget (ratio of summed time)
        for d_ in (False, True):
            tot = np.zeros(4); n = 0
            for i, x in g[g.dm == d_].groupby("id"):
                v, du = durations(x, end[i] if end[i] < W else W); n += 1
                tot += [du[v < 70].sum(), du[(v >= 70) & (v < 140)].sum(), du[(v >= 140) & (v <= 180)].sum(), du[v > 180].sum()]
            if n >= 10:
                p = 100 * tot / tot.sum()
                budget.append({"database": db, "stroke_type": typ, "diabetes": d_, "patients": n,
                               "pct_lt70": p[0], "pct_70_139": p[1], "pct_140_180": p[2], "pct_gt180": p[3]})

# C/D. G1 (ICH, INTERACT3 targets; G1 cohort and G1 pilot exclusion)
g1 = {"__file__": f"{S}/g1_s3_main.py"}; exec(open(f"{S}/g1_s3_main.py").read().split("# ======================= MIMIC")[0].replace("import glmm_ri", ""), g1)
for db in ("MIMIC", "eICU"):
    if db == "MIMIC":
        pil = set(pd.read_csv(f"{LO}/pilot_ids_MIMIC.csv").id)
        c = pd.read_csv(f"{LO}/mimic_cohort.csv", parse_dates=["intime"]); c = c[~c.stay_id.isin(pil)]
        h2s = c.set_index("hadm_id").stay_id; it = c.set_index("stay_id").intime
        lab = pd.read_csv(f"{LO}/mimic_glucose_lab.csv"); lab = lab[lab.hadm_id.isin(h2s.index)]; lab["id"] = lab.hadm_id.map(h2s)
        poc = pd.read_csv(f"{LO}/mimic_glucose_poc.csv").rename(columns={"stay_id": "id"}); poc = poc[poc.id.isin(c.stay_id)]
        G = pd.concat([lab[["id", "charttime", "valuenum", "src"]], poc[["id", "charttime", "valuenum", "src"]]]).rename(columns={"valuenum": "v"})
        G["h"] = (pd.to_datetime(G.charttime) - G.id.map(it)).dt.total_seconds() / 3600
        end = c.set_index("stay_id").los_h.to_dict(); dmap = c.set_index("stay_id").dm.to_dict(); hmap = None
    else:
        pil = set(pd.read_csv(f"{LO}/pilot_ids_eICU.csv").id)
        c = pd.read_csv(f"{LO}/eicu_cohort.csv"); c = c[~c.patientunitstayid.isin(pil)]
        el = pd.read_csv(f"{LO}/eicu_glucose.csv"); el = el[el.patientunitstayid.isin(c.patientunitstayid)]
        el["labresult"] = pd.to_numeric(el.labresult, errors="coerce")
        G = pd.DataFrame({"id": el.patientunitstayid, "h": el.labresultoffset / 60, "v": el.labresult,
                          "src": np.where(el.labname == "glucose", "lab", "poc")}).dropna(subset=["v"])
        end = (c.set_index("patientunitstayid").unitdischargeoffset / 60).to_dict(); dmap = c.set_index("patientunitstayid").dm.to_dict()
        hmap = c.set_index("patientunitstayid").hospitalid.to_dict()
    P = g1["per_patient"](g1["clean"](G), end, dmap, {}, {})
    for d_, Q in ((False, P[~P.dm]), (True, P[P.dm])):
        qs = np.percentile(100 * Q.tir, np.arange(0, 101, 5))
        tirq += [{"database": db, "diabetes": d_, "percentile": int(k), "tir_pct": round(float(v), 2), "patients": len(Q)} for k, v in zip(np.arange(0, 101, 5), qs)]
        w = Q.obs_h
        comp.append({"database": db, "diabetes": d_, "patients": len(Q),
                     "pct_below": 100 * (Q.below * w).sum() / w.sum(), "pct_in": 100 * (Q.tir * w).sum() / w.sum(), "pct_above": 100 * (Q.above * w).sum() / w.sum()})
    if hmap is not None:
        P["hosp"] = P.id.map(hmap); hs = P.groupby("hosp").agg(n=("tir", "size"), k=("tir", lambda s: int((s >= .5).sum())))
        hs = hs[hs.n >= 20].sort_values("n").reset_index(drop=True)   # anonymised: hospital ids dropped
        funnel += [{"hospital": f"H{i + 1:02d}", "patients": int(r.n), "in_target_ge50": int(r.k)} for i, r in hs.iterrows()]

pd.DataFrame(fan).round(1).to_csv(f"{OUT}/glucose_over_time.csv", index=False)
pd.DataFrame(budget).round(1).to_csv(f"{OUT}/ada_time_budget.csv", index=False)
pd.DataFrame(tirq).to_csv(f"{OUT}/g1_tir_percentiles.csv", index=False)
pd.DataFrame(comp).round(1).to_csv(f"{OUT}/g1_time_composition.csv", index=False)
fu = pd.DataFrame(funnel); fu["in_target_ge50"] = fu.in_target_ge50.map(lambda x: x if x >= 10 else "<10"); fu.to_csv(f"{OUT}/g1_eicu_hospital_funnel.csv", index=False)
print({f: len(pd.read_csv(f"{OUT}/{f}")) for f in sorted(os.listdir(OUT))})
print("min patients per fan bin:", pd.DataFrame(fan).patients.min(), "| hospitals in funnel:", len(fu))
