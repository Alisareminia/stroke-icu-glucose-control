#!/usr/bin/env python3
"""G1 step 4 — POST HOC (amendment 8): insulin-timing check for positive control PC2.
Time-varying exposure: insulin-exposed time = within 12 h after insulin (see amendment 8). Main cohort (pilot excluded),
first 72 h. Aggregates only; counts under 10 suppressed. Usage: python3 g1_s4_posthoc_timing.py <project_dir>"""
import os, sys, traceback
import numpy as np
import pandas as pd

def _h(t, v, tb):
    print("ERROR", t.__name__, "at line", traceback.extract_tb(tb)[-1].lineno)
sys.excepthook = _h
PRJ = sys.argv[1]; LO = os.path.join(PRJ, "local_only"); OUT = os.path.join(PRJ, "results_g1")
DL = os.path.expanduser("~/Downloads"); SEED = 20261127; B = 2000; W = 72.0; LAG = 12.0
sc = lambda x: "<10" if int(x) < 10 else int(x)
res = []

def clean(g):
    g = g[(g.v >= 10) & (g.v <= 1500)].sort_values(["id", "h"])
    lab = g[g.src == "lab"][["id", "h"]].rename(columns={"h": "hl"}).sort_values("hl")
    poc = g[g.src == "poc"].sort_values("h")
    mm = pd.merge_asof(poc, lab, left_on="h", right_on="hl", by="id", direction="nearest", tolerance=5 / 60)
    return pd.concat([g[g.src == "lab"], mm[mm.hl.isna()].drop(columns="hl")]).sort_values(["id", "h"])

def union_len(iv, lo, hi):
    iv = sorted((max(a, lo), min(b, hi)) for a, b in iv if b > lo and a < hi); tot, cur = 0.0, None
    for a, b in iv:
        if cur is None or a > cur[1]: tot += 0 if cur is None else cur[1] - cur[0]; cur = [a, b]
        else: cur[1] = max(cur[1], b)
    return tot + (cur[1] - cur[0] if cur else 0.0)

def inside(t, iv): return any(a <= t <= b for a, b in iv)

def per_patient(g, end, expo):
    out = []
    for i, x in g.groupby("id"):
        e = min(end[i], W); x = x[(x.h >= 0) & (x.h <= e)]
        if not len(x): continue
        iv = expo.get(i, []); exp_h = union_len(iv, 0, e); r = {"id": i, "exp_h": exp_h, "unexp_h": e - exp_h}
        for lvl, thr in (("l1", 70), ("l2", 54)):
            starts, inep, last = [], False, None
            for hh, vv in zip(x.h.to_numpy(), x.v.to_numpy()):
                if vv < thr:
                    if not inep or (last is not None and hh - last >= 2): starts.append(hh)
                    inep, last = True, hh
                else: inep = False
            r[lvl + "_exp"] = sum(1 for t in starts if inside(t, iv)); r[lvl + "_unexp"] = len(starts) - r[lvl + "_exp"]
        out.append(r)
    return pd.DataFrame(out)

def rr(P):
    a, ta = P.l_exp.sum(), P.exp_h.sum(); b, tb = P.l_unexp.sum(), P.unexp_h.sum()
    return (a / ta) / (b / tb) if a > 0 and b > 0 and ta > 0 and tb > 0 else np.nan

def report(db, P, clusters):
    rng = np.random.RandomState(SEED)
    for lvl in ("l1", "l2"):
        Q = P.rename(columns={lvl + "_exp": "l_exp", lvl + "_unexp": "l_unexp"})
        est = rr(Q); cl = Q.id.map(clusters).to_numpy() if clusters is not None else Q.id.to_numpy()
        u = np.unique(cl); grp = {c: np.where(cl == c)[0] for c in u}; bs = []
        for _ in range(B):
            pick = rng.randint(0, len(u), len(u)); bs.append(rr(Q.iloc[np.concatenate([grp[u[j]] for j in pick])]))
        lo, hi = np.nanpercentile(bs, [2.5, 97.5])
        r = {"analysis": "POST HOC insulin timing (12 h)", "db": db, "level": "<70" if lvl == "l1" else "<54", "patients": len(P),
             "patients_any_exposed_time": int((P.exp_h > 0).sum()), "exposed_patient_days": round(P.exp_h.sum() / 24, 1),
             "unexposed_patient_days": round(P.unexp_h.sum() / 24, 1), "episodes_exposed": int(Q.l_exp.sum()), "episodes_unexposed": int(Q.l_unexp.sum()),
             "rate_exposed_per100d": round(100 * Q.l_exp.sum() / (P.exp_h.sum() / 24), 2), "rate_unexposed_per100d": round(100 * Q.l_unexp.sum() / (P.unexp_h.sum() / 24), 2),
             "rate_ratio": round(est, 2), "rr_ci": (round(lo, 2), round(hi, 2))}
        res.append(r); print("  ", {k: (sc(v) if isinstance(v, (int, np.integer)) and not isinstance(v, bool) else v) for k, v in r.items()})

# MIMIC
pil = set(pd.read_csv(os.path.join(LO, "pilot_ids_MIMIC.csv")).id)
c = pd.read_csv(os.path.join(LO, "mimic_cohort.csv"), parse_dates=["intime"]); c = c[~c.stay_id.isin(pil)]
h2s = c.set_index("hadm_id").stay_id; it = c.set_index("stay_id").intime
lab = pd.read_csv(os.path.join(LO, "mimic_glucose_lab.csv")); lab = lab[lab.hadm_id.isin(h2s.index)]; lab["id"] = lab.hadm_id.map(h2s)
poc = pd.read_csv(os.path.join(LO, "mimic_glucose_poc.csv")); poc = poc[poc.stay_id.isin(c.stay_id)].rename(columns={"stay_id": "id"})
G = pd.concat([lab[["id", "charttime", "valuenum", "src"]], poc[["id", "charttime", "valuenum", "src"]]]).rename(columns={"valuenum": "v"})
G["h"] = (pd.to_datetime(G.charttime) - G.id.map(it)).dt.total_seconds() / 3600
ins = pd.read_csv(os.path.join(LO, "mimic_insulin.csv")); ins = ins[ins.stay_id.isin(c.stay_id)].copy()
ins["a"] = (pd.to_datetime(ins.starttime) - ins.stay_id.map(it)).dt.total_seconds() / 3600
ins["b"] = (pd.to_datetime(ins.endtime) - ins.stay_id.map(it)).dt.total_seconds() / 3600
expo = {}
for i, a, b in zip(ins.stay_id, ins.a, ins.b): expo.setdefault(i, []).append((a, max(a, b) + LAG))
print("== MIMIC (POST HOC)")
report("MIMIC", per_patient(clean(G), c.set_index("stay_id").los_h.to_dict(), expo), None)

# eICU
pil = set(pd.read_csv(os.path.join(LO, "pilot_ids_eICU.csv")).id)
c = pd.read_csv(os.path.join(LO, "eicu_cohort.csv")); c = c[~c.patientunitstayid.isin(pil)]
el = pd.read_csv(os.path.join(LO, "eicu_glucose.csv")); el = el[el.patientunitstayid.isin(c.patientunitstayid)]
el["labresult"] = pd.to_numeric(el.labresult, errors="coerce")
G = pd.DataFrame({"id": el.patientunitstayid, "h": el.labresultoffset / 60, "v": el.labresult, "src": np.where(el.labname == "glucose", "lab", "poc")}).dropna(subset=["v"])
inf = pd.read_csv(os.path.join(LO, "eicu_insulin_infusion.csv")); inf = inf[inf.patientunitstayid.isin(c.patientunitstayid) & inf.pos]
med = pd.read_csv(os.path.join(DL, "eICU", "medication.csv"), usecols=["patientunitstayid", "drugstartoffset", "drugstopoffset", "drugname", "drugordercancelled"], low_memory=False)
med = med[med.patientunitstayid.isin(c.patientunitstayid) & med.drugname.str.contains("insulin", case=False, na=False) & (med.drugordercancelled.fillna("No") != "Yes")]
expo = {}
for i, a in zip(inf.patientunitstayid, inf.infusionoffset / 60): expo.setdefault(i, []).append((a, a + LAG))
for i, a, s in zip(med.patientunitstayid, med.drugstartoffset / 60, med.drugstopoffset / 60):
    expo.setdefault(i, []).append((a, s if pd.notna(s) and s > a else a + LAG))
print("== eICU (POST HOC)")
report("eICU", per_patient(clean(G), (c.set_index("patientunitstayid").unitdischargeoffset / 60).to_dict(), expo), c.set_index("patientunitstayid").hospitalid.to_dict())
pd.DataFrame([{k: (sc(v) if isinstance(v, (int, np.integer)) and not isinstance(v, bool) else v) for k, v in r.items()} for r in res]).to_csv(os.path.join(OUT, "g1_posthoc_insulin_timing.csv"), index=False)
print("saved post hoc results")
