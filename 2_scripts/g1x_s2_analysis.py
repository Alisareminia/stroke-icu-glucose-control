#!/usr/bin/env python3
"""G1-X analysis (protocol G1X v1, hash 1666dfe2…). Mode 'pilot': only the seeded 10% pilot patients (IS, SAH new pilots;
ICH = G1 pilot) -> data quality + PC1 + PC3. Mode 'main': pilot patients EXCLUDED -> all prespecified measures,
sensitivity analyses and eICU IS hospital variation. Aggregates only; counts under 10 suppressed.
Usage: python3 g1x_s2_analysis.py <project_dir> pilot|main"""
import os, sys, math, traceback
import numpy as np
import pandas as pd
from scipy import stats
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glmm_ri

def _h(t, v, tb):
    print("ERROR", t.__name__, "at line", traceback.extract_tb(tb)[-1].lineno)
sys.excepthook = _h
PRJ, MODE = sys.argv[1], sys.argv[2]; LO = os.path.join(PRJ, "local_only"); OUT = os.path.join(PRJ, "results_g1x"); os.makedirs(OUT, exist_ok=True)
DL = os.path.expanduser("~/Downloads"); SEED = 20261127; B = 2000
sc = lambda x: "<10" if int(x) < 10 else int(x)
fmt = lambda d: {k: (sc(v) if isinstance(v, (int, np.integer)) and not isinstance(v, bool) else v) for k, v in d.items()}
ROWS, SENS, VAR = [], [], []

def wilson(k, n):
    if n == 0: return (np.nan, np.nan)
    p = k / n; z = 1.96; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(100 * (c - h), 1), round(100 * (c + h), 1))

def pois(k, t):
    if t <= 0: return (np.nan, np.nan)
    lo = stats.chi2.ppf(0.025, 2 * k) / 2 if k > 0 else 0.0; hi = stats.chi2.ppf(0.975, 2 * k + 2) / 2
    return (round(100 * lo / t, 2), round(100 * hi / t, 2))

def boot_ratio(num, den, cl):
    """Bootstrap CI for sum(num)/sum(den), resampling clusters (patients or hospitals)."""
    df = pd.DataFrame({"n": num, "d": den, "c": cl}).groupby("c")[["n", "d"]].sum().to_numpy()
    rng = np.random.RandomState(SEED); idx = rng.randint(0, len(df), (B, len(df)))
    bs = df[idx, 0].sum(1) / df[idx, 1].sum(1)
    return (round(100 * np.percentile(bs, 2.5), 1), round(100 * np.percentile(bs, 97.5), 1))

def clean(g, lab_only=False):
    g = g[(g.v >= 10) & (g.v <= 1500)].sort_values(["id", "h"])
    if lab_only: return g[g.src == "lab"]
    lab = g[g.src == "lab"][["id", "h"]].rename(columns={"h": "hl"}).sort_values("hl")
    poc = g[g.src == "poc"].sort_values("h")
    mm = pd.merge_asof(poc, lab, left_on="h", right_on="hl", by="id", direction="nearest", tolerance=5 / 60)
    return pd.concat([g[g.src == "lab"], mm[mm.hl.isna()].drop(columns="hl")]).sort_values(["id", "h"])

def per_patient(g, end, dm, ins_times, W=72.0, CAP=6.0, PW=12.0):
    out = []
    for i, x in g.groupby("id"):
        e = min(end.get(i, 0), W); x = x[(x.h >= 0) & (x.h <= e)]
        if not len(x): continue
        h = x.h.to_numpy(); v = x.v.to_numpy()
        dur = np.clip(np.minimum(np.append(h[1:], e) - h, CAP), 0, None); obs = dur.sum()
        it = np.sort(np.asarray(ins_times.get(i, []), float))
        r = {"id": i, "dm": bool(dm[i]), "n": len(v), "mean": v.mean(), "obs_h": obs, "days": e / 24,
             "t180": dur[v > 180].sum(), "t70_180": dur[(v >= 70) & (v <= 180)].sum(), "any180": bool((v > 180).any())}
        t0 = np.nan
        for k in range(1, len(h)):
            if v[k] >= 180 and np.any((v[:k] >= 180) & (h[:k] >= h[k] - PW)): t0 = h[k]; break
        r["persist"] = not np.isnan(t0)
        r["ins_before"] = bool(r["persist"] and np.any(it < t0))
        r["ins6"] = bool(r["persist"] and np.any((it >= t0) & (it <= t0 + 6)))
        r["ins24"] = bool(r["persist"] and np.any((it >= t0) & (it <= t0 + 24)))
        fi = it[it >= 0][0] if np.any(it >= 0) else np.nan
        if not np.isnan(fi):
            m_ = h >= fi; r["post_obs"] = dur[m_].sum(); r["post_goal"] = dur[m_ & (v >= 140) & (v <= 180)].sum()
        else: r["post_obs"] = 0.0; r["post_goal"] = 0.0
        for lvl, thr in (("l1", 70), ("l2", 54)):
            starts, inep, last = 0, False, None
            for hh, vv in zip(h, v):
                if vv < thr:
                    if not inep or (last is not None and hh - last >= 2): starts += 1
                    inep, last = True, hh
                else: inep = False
            r[lvl] = starts
        out.append(r)
    return pd.DataFrame(out)

def summarise(db, typ, P, clmap, label, store):
    for grp, Q in (("all", P), ("no diabetes", P[~P.dm]), ("diabetes", P[P.dm])):
        if not len(Q): continue
        cl = Q.id.map(clmap).to_numpy() if clmap is not None else Q.id.to_numpy()
        n = len(Q); pe = Q[Q.persist & ~Q.ins_before]; npst = int(Q.persist.sum())
        r = {"analysis": label, "db": db, "type": typ, "group": grp, "n": n, "values_median": float(Q.n.median()),
             "pct_time_gt180": round(100 * Q.t180.sum() / Q.obs_h.sum(), 1), "pct_time_gt180_ci": boot_ratio(Q.t180, Q.obs_h, cl),
             "pct_time_70_180": round(100 * Q.t70_180.sum() / Q.obs_h.sum(), 1),
             "pct_patients_any_gt180": round(100 * Q.any180.mean(), 1), "pct_patients_any_gt180_ci": wilson(int(Q.any180.sum()), n),
             "persistent_hyper_n": npst, "pct_persistent": round(100 * npst / n, 1), "pct_persistent_ci": wilson(npst, n),
             "persistent_insulin_naive_n": len(pe),
             "pct_insulin_6h": round(100 * pe.ins6.mean(), 1) if len(pe) else np.nan, "pct_insulin_6h_ci": wilson(int(pe.ins6.sum()), len(pe)),
             "pct_insulin_24h": round(100 * pe.ins24.mean(), 1) if len(pe) else np.nan, "pct_insulin_24h_ci": wilson(int(pe.ins24.sum()), len(pe)),
             "post_insulin_pct_time_140_180": round(100 * Q.post_goal.sum() / Q.post_obs.sum(), 1) if Q.post_obs.sum() > 0 else np.nan,
             "hypo70_patients": int((Q.l1 > 0).sum()), "pct_hypo70": round(100 * (Q.l1 > 0).mean(), 1), "pct_hypo70_ci": wilson(int((Q.l1 > 0).sum()), n),
             "hypo54_patients": int((Q.l2 > 0).sum()), "pct_hypo54": round(100 * (Q.l2 > 0).mean(), 1), "pct_hypo54_ci": wilson(int((Q.l2 > 0).sum()), n),
             "hypo70_per100d": round(100 * Q.l1.sum() / Q.days.sum(), 2), "hypo70_per100d_ci": pois(int(Q.l1.sum()), Q.days.sum()),
             "mean_glucose": round(float(Q["mean"].mean()), 1)}
        store.append(r)
        if store is ROWS: print("  ", db, typ, grp, fmt({k: v for k, v in r.items() if k not in ("analysis", "db", "type", "group")}))

def load(db):
    if db == "MIMIC":
        c = pd.read_csv(os.path.join(LO, "x_mimic_cohort.csv"), parse_dates=["intime"])
        h2s = c.set_index("hadm_id").stay_id; it = c.set_index("stay_id").intime
        lab = pd.read_csv(os.path.join(LO, "x_mimic_glucose_lab.csv")); lab = lab[lab.hadm_id.isin(h2s.index)]; lab["id"] = lab.hadm_id.map(h2s)
        poc = pd.read_csv(os.path.join(LO, "x_mimic_glucose_poc.csv")).rename(columns={"stay_id": "id"})
        G = pd.concat([lab[["id", "charttime", "valuenum", "src"]], poc[["id", "charttime", "valuenum", "src"]]]).rename(columns={"valuenum": "v"})
        G = G[G.id.isin(c.stay_id)]; G["h"] = (pd.to_datetime(G.charttime) - G.id.map(it)).dt.total_seconds() / 3600
        ins = pd.read_csv(os.path.join(LO, "x_mimic_insulin.csv")); ins = ins[ins.stay_id.isin(c.stay_id)]
        t = (pd.to_datetime(ins.starttime) - ins.stay_id.map(it)).dt.total_seconds() / 3600
        insT = t.groupby(ins.stay_id).apply(list).to_dict()
        coh = pd.DataFrame({"id": c.stay_id, "g": c.g, "dm": c.dm, "end": c.los_h, "yr": c.anchor_year_group, "hosp": 0})
        return coh, G, insT
    c = pd.read_csv(os.path.join(LO, "x_eicu_cohort.csv"))
    el = pd.read_csv(os.path.join(LO, "x_eicu_glucose.csv")); el["labresult"] = pd.to_numeric(el.labresult, errors="coerce")
    G = pd.DataFrame({"id": el.patientunitstayid, "h": el.labresultoffset / 60, "v": el.labresult, "src": np.where(el.labname == "glucose", "lab", "poc")}).dropna(subset=["v"])
    inf = pd.read_csv(os.path.join(LO, "x_eicu_insulin_infusion.csv")); inf = inf[inf.pos]
    med = pd.read_csv(os.path.join(LO, "x_eicu_insulin_med.csv")); med = med[med.drugordercancelled.fillna("No") != "Yes"]
    t = pd.concat([pd.Series((inf.infusionoffset / 60).values, index=inf.patientunitstayid.values), pd.Series((med.drugstartoffset / 60).values, index=med.patientunitstayid.values)])
    insT = t.groupby(level=0).apply(list).to_dict()
    coh = pd.DataFrame({"id": c.patientunitstayid, "g": c.g, "dm": c.dm, "end": c.unitdischargeoffset / 60, "yr": "", "hosp": c.hospitalid,
                        "age": c.age_n, "female": (c.gender == "Female").astype(float), "apache": c.apache})
    return coh, G, insT

def select(db, coh, typ):
    if typ == "ICH": f = os.path.join(LO, f"pilot_ids_{db}.csv")
    else: f = os.path.join(LO, f"pilot_ids_{db}_{typ}.csv")
    pil = set(pd.read_csv(f).id); ids = set(coh[coh.g == typ].id)
    return ids & pil if MODE == "pilot" else ids - pil

for db in ("MIMIC", "eICU"):
    coh, G, insT = load(db); Gc = clean(G)
    end = coh.set_index("id").end.to_dict(); dm = coh.set_index("id").dm.to_dict()
    clmap = None if db == "MIMIC" else coh.set_index("id").hosp.to_dict()
    print("==", db, MODE)
    for typ in ("IS", "ICH", "SAH"):
        ids = select(db, coh, typ); P = per_patient(Gc[Gc.id.isin(ids)], end, dm, insT)
        print("  ", db, typ, "selected", len(ids), "| with glucose in 72 h", len(P))
        summarise(db, typ, P, clmap, MODE, ROWS)
        # positive controls
        pc1 = (round(P[P.dm]["mean"].mean(), 1), round(P[~P.dm]["mean"].mean(), 1))
        pe = P[P.persist & ~P.ins_before]
        anyins = P.id.map(lambda i: any(0 <= t <= 72 for t in insT.get(i, [])))   # amendment X2
        pc3 = (round(100 * anyins[P.dm].mean(), 1), round(100 * anyins[~P.dm].mean(), 1))
        pst = P[P.persist]; print("   persistent hyperglycaemia already on insulin before time zero: %.1f%%" % (100 * pst.ins_before.mean() if len(pst) else np.nan))
        print("   PC1 mean glucose dm vs no dm:", pc1, "| PASS" if pc1[0] > pc1[1] else "| FAIL",
              "|| PC3 (X2) any insulin 0-72 h, dm vs no dm (%):", pc3, "| PASS" if pc3[0] > pc3[1] else "| FAIL")
        if MODE != "main": continue
        yr = coh.set_index("id").yr.to_dict()
        for lab_, PP in [("S1 lab only", per_patient(clean(G[G.id.isin(ids)], lab_only=True), end, dm, insT)),
                         ("S2 >=6 values", P[P.n >= 6]),
                         ("S3a cap 4 h", per_patient(Gc[Gc.id.isin(ids)], end, dm, insT, CAP=4.0)),
                         ("S3b cap 8 h", per_patient(Gc[Gc.id.isin(ids)], end, dm, insT, CAP=8.0)),
                         ("S4 7-day window", per_patient(Gc[Gc.id.isin(ids)], end, dm, insT, W=168.0)),
                         ("S5 persistent = 2 values within 24 h", per_patient(Gc[Gc.id.isin(ids)], end, dm, insT, PW=24.0))] + (
                        [("S6a era 2008-2013", P[P.id.map(yr).isin(["2008 - 2010", "2011 - 2013"])]),
                         ("S6b era 2014-2022", P[~P.id.map(yr).isin(["2008 - 2010", "2011 - 2013"])])] if db == "MIMIC" else []):
            summarise(db, typ, PP, clmap, lab_, SENS)
        if db == "eICU" and typ == "IS":
            aps = pd.read_csv(os.path.join(DL, "eICU", "apacheApsVar.csv"), usecols=["patientunitstayid", "eyes", "motor", "verbal"]).drop_duplicates("patientunitstayid").set_index("patientunitstayid")
            gcs = (aps.eyes + aps.motor + aps.verbal)[(aps[["eyes", "motor", "verbal"]] >= 1).all(axis=1)]
            cc = coh.set_index("id"); E = P[P.persist & ~P.ins_before][["id", "ins6", "dm"]].copy()
            E["hosp"] = E.id.map(cc.hosp); E["age10"] = E.id.map(cc.age) / 10; E["female"] = E.id.map(cc.female)
            E["apache10"] = E.id.map(cc.apache) / 10; E["gcs"] = E.id.map(gcs); E = E.dropna()
            for minn in (20, 10):
                F = E[E.hosp.isin(E.groupby("hosp").size().loc[lambda s: s >= minn].index)]
                if F.hosp.nunique() < 5: print("   hospital variation: too few hospitals at >=", minn); continue
                X = np.column_stack([np.ones(len(F)), F.age10, F.female, F.dm.astype(float), F.apache10, F.gcs])
                f = glmm_ri.fit(F.ins6.astype(float).to_numpy(), X, F.hosp.to_numpy())
                hv = F.groupby("hosp").ins6.mean()
                r = {"type": "IS", "outcome": "insulin within 6 h of persistent hyperglycaemia", "min_per_hospital": minn, "hospitals": int(F.hosp.nunique()),
                     "patients": len(F), "pct_insulin_6h": round(100 * F.ins6.mean(), 1), "MOR_adjusted": round(f["mor"], 2),
                     "MOR_ci": tuple(round(x, 2) for x in f["mor_ci"]), "converged": f["converged"],
                     "hospital_range_pct": (round(100 * hv.min(), 1), round(100 * hv.max(), 1))}
                VAR.append(r); print("   hospital variation", fmt(r))

tag = "pilot" if MODE == "pilot" else "main"
safe = lambda rows: pd.DataFrame([fmt(r) for r in rows])
safe(ROWS).to_csv(os.path.join(OUT, f"g1x_{tag}.csv"), index=False)
if MODE == "main":
    safe(SENS).to_csv(os.path.join(OUT, "g1x_sensitivity.csv"), index=False); safe(VAR).to_csv(os.path.join(OUT, "g1x_hospital_variation.csv"), index=False)
print("saved", tag)
