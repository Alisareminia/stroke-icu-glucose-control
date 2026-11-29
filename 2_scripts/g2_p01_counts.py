#!/usr/bin/env python3
"""G2 feasibility p01 — COUNTS ONLY for a target trial emulation of glucose-treatment strategies in ICH
(strategy A: start insulin within 6 h of first glucose >140 mg/dL [no diabetes] / >180 [diabetes, bundle range 140-180];
 strategy B: no insulin unless glucose >180 [no diabetes]). NO outcome is compared between strategies or by any marker.
Counts: patients entering the informative band (first 72 h), insulin initiation timing relative to band entry, deaths and
home discharges in each band (event counts only), and hospital-level spread of the glucose at first insulin (eICU, for an
instrumental-variable design). Counts under 10 suppressed. Usage: python3 g2_p01_counts.py <project_dir>"""
import os, sys, traceback
import numpy as np
import pandas as pd

def _h(t, v, tb):
    print("ERROR", t.__name__, "at line", traceback.extract_tb(tb)[-1].lineno)
sys.excepthook = _h
PRJ = sys.argv[1]; LO = os.path.join(PRJ, "local_only"); DL = os.path.expanduser("~/Downloads"); MIM = os.path.join(DL, "MIMIC-IV")
sc = lambda x: "<10" if int(x) < 10 else int(x)
W = 72.0; GRACE = 6.0

def clean(g):
    g = g[(g.v >= 10) & (g.v <= 1500)].sort_values(["id", "h"])
    lab = g[g.src == "lab"][["id", "h"]].rename(columns={"h": "hl"}).sort_values("hl")
    poc = g[g.src == "poc"].sort_values("h")
    mm = pd.merge_asof(poc, lab, left_on="h", right_on="hl", by="id", direction="nearest", tolerance=5 / 60)
    return pd.concat([g[g.src == "lab"], mm[mm.hl.isna()].drop(columns="hl")]).sort_values(["id", "h"])

def bands(db, g, coh, first_ins, death, home):
    """coh: DataFrame id, dm, end_h. first_ins: Series id -> first insulin hour (any time)."""
    g = g.merge(coh[["id", "end_h"]], on="id"); g = g[(g.h >= 0) & (g.h <= np.minimum(W, g.end_h))]
    out = {}
    for grp, thr_lo, thr_hi in (("no diabetes", 140, 180), ("diabetes", 180, 250)):
        ids = set(coh[coh.dm == (grp == "diabetes")].id); x = g[g.id.isin(ids)]
        t_lo = x[x.v > thr_lo].groupby("id").h.min(); t_hi = x[x.v > thr_hi].groupby("id").h.min()
        ins_before = {i for i in t_lo.index if i in first_ins.index and first_ins[i] < t_lo[i] - 0.01}
        band = [i for i in t_lo.index if i not in ins_before]                       # eligible at band entry, insulin-naive
        fi = first_ins.reindex(band); tl = t_lo.reindex(band); th = t_hi.reindex(band)
        startA = (fi >= tl) & (fi <= tl + GRACE)                                     # follows A (insulin within grace)
        never_hi = th.isna()
        noins_until_hi = fi.isna() | (th.notna() & (fi >= th)) | (th.isna() & fi.isna())
        r = {"db": db, "group": grp, "patients": len(ids), "with_glucose": int(x.id.nunique()),
             f"cross_{thr_lo}": int(t_lo.size), "insulin_before_crossing": len(ins_before), "eligible_at_crossing": len(band),
             f"never_cross_{thr_hi}_after": int(never_hi.sum()),
             "insulin_within_6h_of_crossing (follow A)": int(startA.sum()),
             f"no_insulin_until_{thr_hi} (follow B)": int(noins_until_hi.sum()),
             "deaths_in_eligible": int(pd.Series(band).map(death).sum()), "home_discharges_in_eligible": int(pd.Series(band).map(home).sum()),
             "crossing_hour_median": round(float(tl.median()), 1)}
        out[grp] = r
        print("  ", db, grp, {k: (sc(v) if isinstance(v, (int, np.integer)) and not isinstance(v, bool) else v) for k, v in r.items() if k not in ("db", "group")})
    return out

# ---------------- MIMIC ----------------
c = pd.read_csv(os.path.join(LO, "mimic_cohort.csv"), parse_dates=["intime"])
ad = pd.read_csv(os.path.join(MIM, "admissions.csv"), usecols=["hadm_id", "discharge_location"])
c = c.merge(ad, on="hadm_id", how="left")
h2s = c.set_index("hadm_id").stay_id; it = c.set_index("stay_id").intime
lab = pd.read_csv(os.path.join(LO, "mimic_glucose_lab.csv")); lab = lab[lab.hadm_id.isin(h2s.index)]; lab["id"] = lab.hadm_id.map(h2s)
poc = pd.read_csv(os.path.join(LO, "mimic_glucose_poc.csv")).rename(columns={"stay_id": "id"})
G = pd.concat([lab[["id", "charttime", "valuenum", "src"]], poc[["id", "charttime", "valuenum", "src"]]]).rename(columns={"valuenum": "v"})
G = G[G.id.isin(c.stay_id)]; G["h"] = (pd.to_datetime(G.charttime) - G.id.map(it)).dt.total_seconds() / 3600
ins = pd.read_csv(os.path.join(LO, "mimic_insulin.csv")); ins = ins[ins.stay_id.isin(c.stay_id)]
fi = ((pd.to_datetime(ins.starttime) - ins.stay_id.map(it)).dt.total_seconds() / 3600).groupby(ins.stay_id).min()
coh = pd.DataFrame({"id": c.stay_id, "dm": c.dm, "end_h": c.los_h})
death = dict(zip(c.stay_id, c.hospital_expire_flag == 1)); home = dict(zip(c.stay_id, c.discharge_location.fillna("").str.contains("HOME", case=False)))
print("== MIMIC (1,509 ICH, ICU >=24 h; full cohort, counts only)")
bands("MIMIC", clean(G), coh, fi, death, home)
print("   MIMIC deaths total", int(c.hospital_expire_flag.sum()), "| home discharges", sum(home.values()))

# ---------------- eICU ----------------
c = pd.read_csv(os.path.join(LO, "eicu_cohort.csv"))
p = pd.read_csv(os.path.join(DL, "eICU", "patient.csv"), usecols=["patientunitstayid", "hospitaldischargelocation"], low_memory=False)
c = c.merge(p, on="patientunitstayid", how="left")
el = pd.read_csv(os.path.join(LO, "eicu_glucose.csv")); el = el[el.patientunitstayid.isin(c.patientunitstayid)]
el["labresult"] = pd.to_numeric(el.labresult, errors="coerce")
G = pd.DataFrame({"id": el.patientunitstayid, "h": el.labresultoffset / 60, "v": el.labresult, "src": np.where(el.labname == "glucose", "lab", "poc")}).dropna(subset=["v"])
inf = pd.read_csv(os.path.join(LO, "eicu_insulin_infusion.csv")); inf = inf[inf.pos]
med = pd.read_csv(os.path.join(LO, "eicu_insulin_med.csv")); med = med[med.drugordercancelled.fillna("No") != "Yes"]
fi = pd.concat([(inf.infusionoffset / 60).groupby(inf.patientunitstayid).min(), (med.drugstartoffset / 60).groupby(med.patientunitstayid).min()]).groupby(level=0).min()
coh = pd.DataFrame({"id": c.patientunitstayid, "dm": c.dm, "end_h": c.unitdischargeoffset / 60})
death = dict(zip(c.patientunitstayid, c.hospitaldischargestatus == "Expired")); home = dict(zip(c.patientunitstayid, c.hospitaldischargelocation.fillna("") == "Home"))
print("== eICU (1,800 ICH, ICU >=24 h; full cohort, counts only)")
bands("eICU", clean(G), coh, fi, death, home)
print("   eICU deaths total", int(sum(death.values())), "| home discharges", sum(home.values()))
# IV feasibility: glucose at first insulin, by hospital (exposure-practice spread, no outcome)
Gc = clean(G); Gc = Gc[Gc.id.isin(fi.index)]
Gc = Gc.merge(fi.rename("fi"), left_on="id", right_index=True); Gc = Gc[(Gc.h <= Gc.fi) & (Gc.h >= Gc.fi - 6)]
gfi = Gc.sort_values("h").groupby("id").v.last()
hh = c.set_index("patientunitstayid").hospitalid.reindex(gfi.index)
hs = pd.DataFrame({"g": gfi, "hosp": hh}).groupby("hosp").g.agg(["size", "median"])
hs10 = hs[hs["size"] >= 10]
print("   IV feasibility: insulin-treated stays with a glucose in the 6 h before first insulin", sc(gfi.size),
      "| hospitals with >=10 such stays", sc(len(hs10)), "| hospital medians of glucose at first insulin: p10/p50/p90",
      [round(x) for x in np.nanpercentile(hs10["median"], [10, 50, 90])] if len(hs10) else "n/a")
print("done")
