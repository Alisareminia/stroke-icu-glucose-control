#!/usr/bin/env python3
"""G1 step 3: MAIN ANALYSIS (protocol v1, hash 4dfa70f2…, + amendments 1-7). Pilot patients are EXCLUDED.
Prints and saves aggregates only; counts under 10 suppressed. Usage: python3 g1_s3_main.py <project_dir>"""
import os, sys, traceback, math
import numpy as np
import pandas as pd
from scipy import stats
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glmm_ri

def _h(t, v, tb):
    print("ERROR", t.__name__, "at line", traceback.extract_tb(tb)[-1].lineno)
sys.excepthook = _h
PRJ = sys.argv[1]; LO = os.path.join(PRJ, "local_only"); OUT = os.path.join(PRJ, "results_g1"); os.makedirs(OUT, exist_ok=True)
DL = os.path.expanduser("~/Downloads"); SEED = 20261127; B = 2000
sc = lambda x: "<10" if int(x) < 10 else int(x)
INS_ALL = [223257, 223258, 223259, 223260, 223261, 223262, 229299, 229619]
summ, hypo, sens = [], [], []

def wilson(k, n):
    if n == 0: return (np.nan, np.nan)
    p = k / n; z = 1.96; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(100 * (c - h), 1), round(100 * (c + h), 1))

def pois_ci(k, t):
    lo = stats.chi2.ppf(0.025, 2 * k) / 2 if k > 0 else 0.0; hi = stats.chi2.ppf(0.975, 2 * k + 2) / 2
    return (round(100 * lo / t, 2), round(100 * hi / t, 2)) if t > 0 else (np.nan, np.nan)

def clean(g, lab_only=False):
    g = g[(g.v >= 10) & (g.v <= 1500)].sort_values(["id", "h"])
    if lab_only: return g[g.src == "lab"]
    lab = g[g.src == "lab"][["id", "h"]].rename(columns={"h": "hl"}).sort_values("hl")
    poc = g[g.src == "poc"].sort_values("h")
    if len(poc) and len(lab):
        mm = pd.merge_asof(poc, lab, left_on="h", right_on="hl", by="id", direction="nearest", tolerance=5 / 60)
        poc = mm[mm.hl.isna()].drop(columns="hl")
    return pd.concat([g[g.src == "lab"], poc]).sort_values(["id", "h"])

def per_patient(g, end, dm, insdays, infdays, W=72.0, CAP=6.0, target=None):
    out = []; nd = int(math.ceil(W / 24))
    for i, x in g.groupby("id"):
        e = min(end[i], W); x = x[(x.h >= 0) & (x.h <= e)]
        if not len(x): continue
        h = x.h.to_numpy(); v = x.v.to_numpy()
        dur = np.clip(np.minimum(np.append(h[1:], e) - h, CAP), 0, None); obs = dur.sum()
        lo, hi = target if target else ((140, 180) if dm[i] else (110, 140))
        r = {"id": i, "dm": bool(dm[i]), "n": len(v), "mean": v.mean(), "obs_h": obs,
             "tir": dur[(v >= lo) & (v <= hi)].sum() / obs if obs > 0 else np.nan,
             "above": dur[v > hi].sum() / obs if obs > 0 else np.nan, "below": dur[v < lo].sum() / obs if obs > 0 else np.nan,
             "gt180": dur[v > 180].sum() / obs if obs > 0 else np.nan}
        hrs = {k: max(0.0, min(24 * (k + 1), e) - 24 * k) for k in range(nd)}
        di, df = insdays.get(i, set()), infdays.get(i, set())
        r["ins_h"] = sum(hrs[k] for k in hrs if k in di); r["noins_h"] = sum(hrs[k] for k in hrs if k not in di); r["inf_h"] = sum(hrs[k] for k in hrs if k in df)
        for lvl, thr in (("l1", 70), ("l2", 54)):
            starts, inep, last = [], False, None
            for hh, vv in zip(h, v):
                if vv < thr:
                    if not inep or (last is not None and hh - last >= 2): starts.append(hh)
                    inep, last = True, hh
                else: inep = False
            r[lvl + "_any"] = len(starts) > 0; r[lvl + "_n"] = len(starts)
            r[lvl + "_ins"] = sum(1 for t in starts if int(t // 24) in di); r[lvl + "_noins"] = sum(1 for t in starts if int(t // 24) not in di)
            r[lvl + "_inf"] = sum(1 for t in starts if int(t // 24) in df)
        out.append(r)
    return pd.DataFrame(out)

def boot_mean(vals, clusters, stat=np.nanmean):
    rng = np.random.RandomState(SEED); vals = np.asarray(vals, float)
    if clusters is None:
        idx = rng.randint(0, len(vals), (B, len(vals))); bs = np.array([stat(vals[i]) for i in idx])
    else:
        cl = np.asarray(clusters); u = np.unique(cl); grp = [np.where(cl == c)[0] for c in u]; bs = []
        for _ in range(B):
            pick = rng.randint(0, len(u), len(u)); bs.append(stat(vals[np.concatenate([grp[j] for j in pick])]))
        bs = np.array(bs)
    return (round(100 * np.nanpercentile(bs, 2.5), 1), round(100 * np.nanpercentile(bs, 97.5), 1))

def summarise(db, P, clusters, label="main"):
    for grp, Q in (("no diabetes", P[~P.dm]), ("diabetes", P[P.dm]), ("all", P)):
        cl = None if clusters is None else Q.id.map(clusters).to_numpy()
        k = int((Q.tir >= .5).sum()); n = len(Q)
        r = {"analysis": label, "db": db, "group": grp, "n": n,
             "TIR_median": round(100 * Q.tir.median(), 1), "TIR_p25": round(100 * Q.tir.quantile(.25), 1), "TIR_p75": round(100 * Q.tir.quantile(.75), 1),
             "TIR_mean": round(100 * Q.tir.mean(), 1), "TIR_mean_ci": boot_mean(Q.tir.to_numpy(), cl),
             "pct_TIR_ge50": round(100 * k / n, 1) if n else np.nan, "pct_TIR_ge50_ci": wilson(k, n),
             "above_median": round(100 * Q.above.median(), 1), "below_median": round(100 * Q.below.median(), 1),
             "time_gt180_mean": round(100 * Q.gt180.mean(), 1), "values_median": float(Q.n.median()), "obs_h_median": round(float(Q.obs_h.median()), 1)}
        summ.append(r) if label == "main" else sens.append(r)
        if label == "main": print("  ", db, grp, {k_: (sc(v) if isinstance(v, (int, np.integer)) and not isinstance(v, bool) else v) for k_, v in r.items() if k_ not in ("analysis", "db", "group")})

def safety(db, P):
    n = len(P); rec = {"db": db, "n": n}
    for lvl in ("l1", "l2"):
        k = int(P[lvl + "_any"].sum()); rec[f"{lvl}_patients"] = k; rec[f"{lvl}_pct"] = round(100 * k / n, 1); rec[f"{lvl}_pct_ci"] = wilson(k, n)
        days_all = (P.ins_h.sum() + P.noins_h.sum()) / 24
        for nm, ev, t in (("all_days", P[lvl + "_n"].sum(), days_all), ("insulin_days", P[lvl + "_ins"].sum(), P.ins_h.sum() / 24),
                          ("other_days", P[lvl + "_noins"].sum(), P.noins_h.sum() / 24), ("infusion_days_descriptive", P[lvl + "_inf"].sum(), P.inf_h.sum() / 24)):
            rec[f"{lvl}_{nm}_episodes"] = int(ev); rec[f"{lvl}_{nm}_patientdays"] = round(float(t), 1)
            rec[f"{lvl}_{nm}_per100d"] = round(100 * ev / t, 2) if t > 0 else np.nan; rec[f"{lvl}_{nm}_ci"] = pois_ci(int(ev), t)
        a, ta, b_, tb_ = P[lvl + "_ins"].sum(), P.ins_h.sum() / 24, P[lvl + "_noins"].sum(), P.noins_h.sum() / 24
        rec[f"{lvl}_PC2_rate_ratio_insulin_vs_other"] = round((a / ta) / (b_ / tb_), 2) if a > 0 and b_ > 0 else np.nan
        if a > 0 and b_ > 0:
            se = math.sqrt(1 / a + 1 / b_); rr = (a / ta) / (b_ / tb_); rec[f"{lvl}_PC2_rr_ci"] = (round(rr * math.exp(-1.96 * se), 2), round(rr * math.exp(1.96 * se), 2))
    hypo.append(rec)
    print("  ", db, "safety", {k: (sc(v) if isinstance(v, (int, np.integer)) and not isinstance(v, bool) else v) for k, v in rec.items() if k != "db"})

def days_from_intervals(df, idcol, a, b, nd=7):
    d = {}
    for i, x, y in zip(df[idcol], df[a], df[b]):
        for k in range(nd):
            if x < 24 * (k + 1) and y >= 24 * k: d.setdefault(i, set()).add(k)
    return d

# ======================= MIMIC =======================
print("== MIMIC")
pil = set(pd.read_csv(os.path.join(LO, "pilot_ids_MIMIC.csv")).id)
c = pd.read_csv(os.path.join(LO, "mimic_cohort.csv"), parse_dates=["intime", "outtime"]); c = c[~c.stay_id.isin(pil)].copy()
print("   main cohort (pilot excluded)", len(c))
h2s = c.set_index("hadm_id").stay_id; it = c.set_index("stay_id").intime
lab = pd.read_csv(os.path.join(LO, "mimic_glucose_lab.csv")); lab = lab[lab.hadm_id.isin(h2s.index)]; lab["id"] = lab.hadm_id.map(h2s)
poc = pd.read_csv(os.path.join(LO, "mimic_glucose_poc.csv")); poc = poc[poc.stay_id.isin(c.stay_id)].rename(columns={"stay_id": "id"})
G = pd.concat([lab[["id", "charttime", "valuenum", "src"]], poc[["id", "charttime", "valuenum", "src"]]]).rename(columns={"valuenum": "v"})
G["h"] = (pd.to_datetime(G.charttime) - G.id.map(it)).dt.total_seconds() / 3600
ins = pd.read_csv(os.path.join(LO, "mimic_insulin.csv")); ins = ins[ins.stay_id.isin(c.stay_id)].copy()
ins["a"] = (pd.to_datetime(ins.starttime) - ins.stay_id.map(it)).dt.total_seconds() / 3600
ins["b"] = (pd.to_datetime(ins.endtime) - ins.stay_id.map(it)).dt.total_seconds() / 3600
insdays = days_from_intervals(ins, "stay_id", "a", "b"); infdays = days_from_intervals(ins[(ins.itemid == 223258) & ins.rate.notna()], "stay_id", "a", "b")
end = c.set_index("stay_id").los_h.to_dict(); dm = c.set_index("stay_id").dm.to_dict()
Gc = clean(G); P = per_patient(Gc, end, dm, insdays, infdays)
print("   patients with >=1 glucose in 72 h", len(P), "| without", sc(len(c) - len(P)))
print("   PC1 mean glucose diabetes vs not:", round(P[P.dm]["mean"].mean(), 1), "vs", round(P[~P.dm]["mean"].mean(), 1))
summarise("MIMIC", P, None); safety("MIMIC", P)
PM = P

# MIMIC sensitivity analyses (no-diabetes group summaries in sens table)
yr = c.set_index("stay_id").anchor_year_group.to_dict()
for lab_, PP in [("S1 lab only", per_patient(clean(G, lab_only=True), end, dm, insdays, infdays)),
                 ("S2 >=6 values", P[P.n >= 6]),
                 ("S3a no-diabetes target for all", per_patient(Gc, end, dm, insdays, infdays, target=(110, 140))),
                 ("S3b diabetes target for all", per_patient(Gc, end, dm, insdays, infdays, target=(140, 180))),
                 ("S4a cap 4 h", per_patient(Gc, end, dm, insdays, infdays, CAP=4.0)),
                 ("S4b cap 8 h", per_patient(Gc, end, dm, insdays, infdays, CAP=8.0)),
                 ("S5 7-day window", per_patient(Gc, end, dm, insdays, infdays, W=168.0)),
                 ("S6a era 2008-2013", P[P.id.map(yr).isin(["2008 - 2010", "2011 - 2013"])]),
                 ("S6b era 2014-2022", P[~P.id.map(yr).isin(["2008 - 2010", "2011 - 2013"])]),
                 ("S7 observed >=12 h", P[P.obs_h >= 12])]:
    summarise("MIMIC", PP, None, label=lab_)

# ======================= eICU =======================
print("== eICU")
pil = set(pd.read_csv(os.path.join(LO, "pilot_ids_eICU.csv")).id)
c = pd.read_csv(os.path.join(LO, "eicu_cohort.csv")); c = c[~c.patientunitstayid.isin(pil)].copy()
print("   main cohort (pilot excluded)", len(c), "| hospitals", c.hospitalid.nunique())
el = pd.read_csv(os.path.join(LO, "eicu_glucose.csv")); el = el[el.patientunitstayid.isin(c.patientunitstayid)]
el["labresult"] = pd.to_numeric(el.labresult, errors="coerce")
G = pd.DataFrame({"id": el.patientunitstayid, "h": el.labresultoffset / 60, "v": el.labresult, "src": np.where(el.labname == "glucose", "lab", "poc")}).dropna(subset=["v"])
inf = pd.read_csv(os.path.join(LO, "eicu_insulin_infusion.csv")); inf = inf[inf.patientunitstayid.isin(c.patientunitstayid) & inf.pos].copy()
inf["a"] = inf.infusionoffset / 60; inf["b"] = inf.a
med = pd.read_csv(os.path.join(DL, "eICU", "medication.csv"), usecols=["patientunitstayid", "drugstartoffset", "drugstopoffset", "drugname", "drugordercancelled"], low_memory=False)
med = med[med.patientunitstayid.isin(c.patientunitstayid) & med.drugname.str.contains("insulin", case=False, na=False) & (med.drugordercancelled.fillna("No") != "Yes")].copy()
med["a"] = med.drugstartoffset / 60; med["b"] = np.where(med.drugstopoffset.notna() & (med.drugstopoffset > med.drugstartoffset), med.drugstopoffset / 60, med.a)
insdays = days_from_intervals(pd.concat([inf[["patientunitstayid", "a", "b"]], med[["patientunitstayid", "a", "b"]]]), "patientunitstayid", "a", "b")
infdays = days_from_intervals(inf, "patientunitstayid", "a", "b")
end = (c.set_index("patientunitstayid").unitdischargeoffset / 60).to_dict(); dm = c.set_index("patientunitstayid").dm.to_dict()
hosp = c.set_index("patientunitstayid").hospitalid.to_dict()
Gc = clean(G); P = per_patient(Gc, end, dm, insdays, infdays)
print("   patients with >=1 glucose in 72 h", len(P), "| without", sc(len(c) - len(P)))
print("   PC1 mean glucose diabetes vs not:", round(P[P.dm]["mean"].mean(), 1), "vs", round(P[~P.dm]["mean"].mean(), 1))
summarise("eICU", P, hosp); safety("eICU", P)
for lab_, PP in [("S1 lab only", per_patient(clean(G, lab_only=True), end, dm, insdays, infdays)),
                 ("S2 >=6 values", P[P.n >= 6]),
                 ("S3a no-diabetes target for all", per_patient(Gc, end, dm, insdays, infdays, target=(110, 140))),
                 ("S3b diabetes target for all", per_patient(Gc, end, dm, insdays, infdays, target=(140, 180))),
                 ("S4a cap 4 h", per_patient(Gc, end, dm, insdays, infdays, CAP=4.0)),
                 ("S4b cap 8 h", per_patient(Gc, end, dm, insdays, infdays, CAP=8.0)),
                 ("S5 7-day window", per_patient(Gc, end, dm, insdays, infdays, W=168.0)),
                 ("S7 observed >=12 h", P[P.obs_h >= 12])]:
    summarise("eICU", PP, hosp, label=lab_)

# ---------------- hospital variation (eICU) ----------------
aps = pd.read_csv(os.path.join(DL, "eICU", "apacheApsVar.csv"), usecols=["patientunitstayid", "eyes", "motor", "verbal"])
aps = aps[aps.patientunitstayid.isin(c.patientunitstayid)].drop_duplicates("patientunitstayid").set_index("patientunitstayid")
ok = (aps[["eyes", "motor", "verbal"]] >= 1).all(axis=1); gcs = (aps.eyes + aps.motor + aps.verbal)[ok]
D = P[["id", "tir", "dm"]].copy(); cc = c.set_index("patientunitstayid")
D["hosp"] = D.id.map(cc.hospitalid); D["age10"] = D.id.map(cc.age_n) / 10; D["female"] = (D.id.map(cc.gender) == "Female").astype(float)
D["apache10"] = D.id.map(cc.apache) / 10; D["gcs"] = D.id.map(gcs); D["y"] = (D.tir >= .5).astype(float); D["dmf"] = D.dm.astype(float)
var = []
for minn in (20, 10):
    E = D.dropna(subset=["age10", "apache10", "gcs"]); hs = E.groupby("hosp").size(); E = E[E.hosp.isin(hs[hs >= minn].index)]
    X = np.column_stack([np.ones(len(E)), E.age10, E.female, E.dmf, E.apache10, E.gcs])
    f = glmm_ri.fit(E.y.to_numpy(), X, E.hosp.to_numpy())
    f0 = glmm_ri.fit(E.y.to_numpy(), X[:, :1], E.hosp.to_numpy())
    r = {"min_patients_per_hospital": minn, "hospitals": int(E.hosp.nunique()), "patients": len(E), "pct_TIR_ge50": round(100 * E.y.mean(), 1),
         "MOR_adjusted": round(f["mor"], 2), "MOR_adjusted_ci": tuple(round(x, 2) for x in f["mor_ci"]), "sigma": round(f["sigma"], 3),
         "MOR_unadjusted": round(f0["mor"], 2), "MOR_unadjusted_ci": tuple(round(x, 2) for x in f0["mor_ci"]), "converged": f["converged"] and f0["converged"],
         "hospital_pct_TIR_ge50_range": (round(100 * E.groupby("hosp").y.mean().min(), 1), round(100 * E.groupby("hosp").y.mean().max(), 1)),
         "beta_names": "intercept, age10, female, diabetes, apache10, gcs", "beta": tuple(round(x, 3) for x in f["beta"]), "se": tuple(round(x, 3) for x in f["se_beta"])}
    var.append(r); print("   hospital variation", {k: (sc(v) if isinstance(v, (int, np.integer)) and not isinstance(v, bool) else v) for k, v in r.items()})

def safe(rows):
    return pd.DataFrame([{k: (sc(v) if isinstance(v, (int, np.integer)) and not isinstance(v, bool) else v) for k, v in r.items()} for r in rows])
safe(summ).to_csv(os.path.join(OUT, "g1_main_attainment.csv"), index=False)
safe(hypo).to_csv(os.path.join(OUT, "g1_main_hypoglycaemia.csv"), index=False)
safe(sens).to_csv(os.path.join(OUT, "g1_sensitivity.csv"), index=False)
safe(var).to_csv(os.path.join(OUT, "g1_hospital_variation.csv"), index=False)
print("saved results")
