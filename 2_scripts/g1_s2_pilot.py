#!/usr/bin/env python3
"""G1 step 2: the 10% PILOT (protocol v1 §12 + amendments). Uses ONLY pilot patients (local_only/pilot_ids_*.csv),
who are permanently excluded from the main analysis. Prints aggregates only; counts under 10 suppressed.
Outputs: data quality, diabetes definition, insulin capture, positive controls PC1/PC2, rough time in range.
Usage: python3 g1_s2_pilot.py <project_dir>"""
import os, sys, traceback
import numpy as np
import pandas as pd

def _h(t, v, tb):
    print("ERROR", t.__name__, "at line", traceback.extract_tb(tb)[-1].lineno)
sys.excepthook = _h
PRJ = sys.argv[1]; LO = os.path.join(PRJ, "local_only"); OUT = os.path.join(PRJ, "feasibility")
W, CAP = 72.0, 6.0
sc = lambda x: "<10" if int(x) < 10 else int(x)
pct = lambda a, b: round(100 * a / b, 1) if b else float("nan")
rows = []

def clean(g):
    """g: id, h, v, src. Implausible values out; bedside value within 5 min of a lab value dropped."""
    g = g[(g.v >= 10) & (g.v <= 1500)].sort_values(["id", "h"])
    lab = g[g.src == "lab"][["id", "h"]].rename(columns={"h": "hl"}).sort_values("hl")
    poc = g[g.src == "poc"].sort_values("h")
    if len(poc) and len(lab):
        mm = pd.merge_asof(poc, lab, left_on="h", right_on="hl", by="id", direction="nearest", tolerance=5 / 60)
        poc = mm[mm.hl.isna()].drop(columns="hl")
    return pd.concat([g[g.src == "lab"], poc]).sort_values(["id", "h"])

def per_patient(g, end, dm, infdays):
    """Returns DataFrame per id: n, mean, tir, observed hours, hypo episodes (l1,l2) by infusion-day status."""
    out = []
    for i, x in g.groupby("id"):
        e = end[i]; x = x[(x.h >= 0) & (x.h <= e)]
        if not len(x): continue
        h = x.h.to_numpy(); v = x.v.to_numpy()
        nxt = np.append(h[1:], e); dur = np.minimum(nxt - h, CAP); dur = np.clip(dur, 0, None)
        lo, hi = (140, 180) if dm[i] else (110, 140)
        obs = dur.sum(); tin = dur[(v >= lo) & (v <= hi)].sum()
        ep = {}
        for lvl, thr in (("l1", 70), ("l2", 54)):
            starts, inep, last = [], False, None
            for hh, vv in zip(h, v):
                if vv < thr:
                    if not inep or (last is not None and hh - last >= 2): starts.append(hh)
                    inep, last = True, hh
                else: inep = False
            ep[lvl] = starts
        days = infdays.get(i, set())
        hrs = {k: max(0.0, min(24 * (k + 1), e) - 24 * k) for k in range(3)}
        r = {"id": i, "n": len(v), "mean": v.mean(), "obs_h": obs, "tir": tin / obs if obs > 0 else np.nan, "dm": dm[i],
             "gap_med": np.median(np.diff(h)) if len(h) > 1 else np.nan,
             "inf_h": sum(hrs[k] for k in hrs if k in days), "noinf_h": sum(hrs[k] for k in hrs if k not in days)}
        for lvl in ("l1", "l2"):
            r[lvl + "_any"] = len(ep[lvl]) > 0
            r[lvl + "_inf"] = sum(1 for t in ep[lvl] if int(t // 24) in days)
            r[lvl + "_noinf"] = sum(1 for t in ep[lvl] if int(t // 24) not in days)
        out.append(r)
    return pd.DataFrame(out)

def report(db, P, cohort_n, ins_any, ins_inf, extra):
    n = len(P); nd = P[~P.dm]; dd = P[P.dm]
    r = {"db": db, "pilot_patients": cohort_n, "with_glucose_in_72h": n,
         "values_per_pt_median": float(P.n.median()), "values_per_pt_p25": float(P.n.quantile(.25)), "values_per_pt_p75": float(P.n.quantile(.75)),
         "pct_ge6_values": pct((P.n >= 6).sum(), n), "gap_h_median": round(float(P.gap_med.median()), 2),
         "observed_h_median": round(float(P.obs_h.median()), 1), "pct_obs_lt12h": pct((P.obs_h < 12).sum(), n),
         "diabetes_n": int(P.dm.sum()), "diabetes_pct": pct(P.dm.sum(), n),
         "any_insulin_pct": pct(ins_any, cohort_n), "insulin_infusion_pct": pct(ins_inf, cohort_n),
         # PC1: mean glucose by diabetes status
         "PC1_mean_gluc_dm": round(float(dd["mean"].mean()), 1) if len(dd) else np.nan,
         "PC1_mean_gluc_nodm": round(float(nd["mean"].mean()), 1) if len(nd) else np.nan,
         # PC2: hypoglycaemia episodes per 100 patient-days, infusion vs other days
         "PC2_l1_per100d_infusion": round(100 * P.l1_inf.sum() / (P.inf_h.sum() / 24), 1) if P.inf_h.sum() > 0 else np.nan,
         "PC2_l1_per100d_other": round(100 * P.l1_noinf.sum() / (P.noinf_h.sum() / 24), 1) if P.noinf_h.sum() > 0 else np.nan,
         "infusion_patient_days": round(float(P.inf_h.sum() / 24), 1),
         "hypo_l1_pct_patients": pct(P.l1_any.sum(), n), "hypo_l2_pct_patients": pct(P.l2_any.sum(), n),
         "hypo_l1_patients": int(P.l1_any.sum()), "hypo_l2_patients": int(P.l2_any.sum()),
         # rough TIR (direction / size check only)
         "nodm_n": len(nd), "TIR_nodm_median": round(float(nd.tir.median()) * 100, 1) if len(nd) else np.nan,
         "TIR_nodm_p25": round(float(nd.tir.quantile(.25)) * 100, 1) if len(nd) else np.nan,
         "TIR_nodm_p75": round(float(nd.tir.quantile(.75)) * 100, 1) if len(nd) else np.nan,
         "pct_nodm_TIR_ge50": pct((nd.tir >= .5).sum(), len(nd)),
         "TIR_dm_median": round(float(dd.tir.median()) * 100, 1) if len(dd) else np.nan, **extra}
    shown = {k: (sc(v) if isinstance(v, (int, np.integer)) and not isinstance(v, bool) else v) for k, v in r.items() if k != "db"}
    print(db, "PILOT"); [print("  ", k, ":", v) for k, v in shown.items()]
    rows.append(r)

# ---------------- MIMIC ----------------
pil = set(pd.read_csv(os.path.join(LO, "pilot_ids_MIMIC.csv")).id)
c = pd.read_csv(os.path.join(LO, "mimic_cohort.csv"), parse_dates=["intime", "outtime"])
c = c[c.stay_id.isin(pil)].copy()
c["end"] = np.minimum(W, c.los_h)
h2s = c.set_index("hadm_id").stay_id; it = c.set_index("stay_id").intime
lab = pd.read_csv(os.path.join(LO, "mimic_glucose_lab.csv")); lab = lab[lab.hadm_id.isin(h2s.index)]
lab["id"] = lab.hadm_id.map(h2s)
poc = pd.read_csv(os.path.join(LO, "mimic_glucose_poc.csv")); poc = poc[poc.stay_id.isin(pil)].rename(columns={"stay_id": "id"})
g = pd.concat([lab[["id", "charttime", "valuenum", "src"]], poc[["id", "charttime", "valuenum", "src"]]]).rename(columns={"valuenum": "v"})
g["h"] = (pd.to_datetime(g.charttime) - g.id.map(it)).dt.total_seconds() / 3600
g = clean(g)
ins = pd.read_csv(os.path.join(LO, "mimic_insulin.csv")); ins = ins[ins.stay_id.isin(pil)]
infr = ins[(ins.itemid == 223258) & ins.rate.notna()].copy()
infr["a"] = (pd.to_datetime(infr.starttime) - infr.stay_id.map(it)).dt.total_seconds() / 3600
infr["b"] = (pd.to_datetime(infr.endtime) - infr.stay_id.map(it)).dt.total_seconds() / 3600
infdays = {}
for _, r in infr.iterrows():
    for k in range(3):
        if r.a < 24 * (k + 1) and r.b > 24 * k: infdays.setdefault(r.stay_id, set()).add(k)
P = per_patient(g, c.set_index("stay_id").end.to_dict(), c.set_index("stay_id").dm.to_dict(), infdays)
k = c[c.a1c_max.notna()]
a = k.dm_icd.astype(int); b = (k.a1c_max >= 6.5).astype(int); po = (a == b).mean(); pe = a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
extra = {"hba1c_measured_n": len(k), "kappa_icd_vs_hba1c": round((po - pe) / (1 - pe), 2) if len(k) and pe < 1 else np.nan,
         "dm_by_hba1c_only_n": int((c.dm_a1c & ~c.dm_icd & ~c.dm_rx).sum()), "lab_share_of_values_pct": pct((g.src == "lab").sum(), len(g))}
report("MIMIC", P, len(c), ins.stay_id.nunique(), infr.stay_id.nunique(), extra)

# ---------------- eICU ----------------
pil = set(pd.read_csv(os.path.join(LO, "pilot_ids_eICU.csv")).id)
c = pd.read_csv(os.path.join(LO, "eicu_cohort.csv")); c = c[c.patientunitstayid.isin(pil)].copy()
c["end"] = np.minimum(W, c.unitdischargeoffset / 60)
el = pd.read_csv(os.path.join(LO, "eicu_glucose.csv")); el = el[el.patientunitstayid.isin(pil)]
el["labresult"] = pd.to_numeric(el.labresult, errors="coerce")
g = pd.DataFrame({"id": el.patientunitstayid, "h": el.labresultoffset / 60, "v": el.labresult,
                  "src": np.where(el.labname == "glucose", "lab", "poc")}).dropna(subset=["v"])
g = clean(g)
inf = pd.read_csv(os.path.join(LO, "eicu_insulin_infusion.csv")); inf = inf[inf.patientunitstayid.isin(pil) & inf.pos]
med = pd.read_csv(os.path.join(LO, "eicu_insulin_med.csv")); med = med[med.patientunitstayid.isin(pil)]
infdays = {}
for _, r in inf.iterrows():
    kk = int((r.infusionoffset / 60) // 24)
    if 0 <= kk <= 2: infdays.setdefault(r.patientunitstayid, set()).add(kk)
P = per_patient(g, c.set_index("patientunitstayid").end.to_dict(), c.set_index("patientunitstayid").dm.to_dict(), infdays)
anyins = len(set(inf.patientunitstayid) | set(med.patientunitstayid))
hosp = c.groupby("hospitalid").size()
extra = {"hospitals_in_pilot": int(hosp.size), "apache_available_pct": pct(c.apache.notna().sum(), len(c)),
         "lab_share_of_values_pct": pct((g.src == "lab").sum(), len(g))}
report("eICU", P, len(c), anyins, inf.patientunitstayid.nunique(), extra)
safe = [{k: (sc(v) if isinstance(v, (int, np.integer)) and not isinstance(v, bool) else v) for k, v in r.items()} for r in rows]
pd.DataFrame(safe).to_csv(os.path.join(OUT, "g1_pilot_summary.csv"), index=False)
print("saved pilot summary")
