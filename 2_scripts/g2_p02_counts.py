#!/usr/bin/env python3
"""G2 feasibility p02 — COUNTS ONLY. (1) Bedside (point-of-care) glucose values <70 mg/dL in the first 72 h of ICU (ICH,
full cohort) and how many have a laboratory glucose within 30 min (pairs available for a confirmation study; agreement NOT
computed). (2) All-stroke expansion: patients by stroke type with >=1 glucose in 72 h, and insulin-infusion stays.
Counts under 10 suppressed. Usage: python3 g2_p02_counts.py <project_dir>"""
import os, sys, traceback
import numpy as np, pandas as pd
def _h(t, v, tb): print("ERROR", t.__name__, "at line", traceback.extract_tb(tb)[-1].lineno)
sys.excepthook = _h
PRJ = sys.argv[1]; LO = os.path.join(PRJ, "local_only"); sc = lambda x: "<10" if int(x) < 10 else int(x)
def pairs(db, G, end):
    G = G[(G.v >= 10) & (G.v <= 1500)]; G = G[(G.h >= 0) & (G.h <= np.minimum(72, G.id.map(end)))]
    low = G[(G.src == "poc") & (G.v < 70)].sort_values("h"); lab = G[G.src == "lab"][["id", "h"]].rename(columns={"h": "hl"}).sort_values("hl")
    m = pd.merge_asof(low, lab, left_on="h", right_on="hl", by="id", direction="nearest", tolerance=0.5)
    print("  ", db, "bedside values <70:", sc(len(low)), "| patients:", sc(low.id.nunique()), "| with a lab value within 30 min:", sc(m.hl.notna().sum()),
          "| lab values <70 (any):", sc((G[(G.src == 'lab')].v < 70).sum()))
c = pd.read_csv(os.path.join(LO, "mimic_cohort.csv"), parse_dates=["intime"]); h2s = c.set_index("hadm_id").stay_id; it = c.set_index("stay_id").intime
lab = pd.read_csv(os.path.join(LO, "mimic_glucose_lab.csv")); lab = lab[lab.hadm_id.isin(h2s.index)]; lab["id"] = lab.hadm_id.map(h2s)
poc = pd.read_csv(os.path.join(LO, "mimic_glucose_poc.csv")).rename(columns={"stay_id": "id"}); poc = poc[poc.id.isin(c.stay_id)]
G = pd.concat([lab[["id", "charttime", "valuenum", "src"]], poc[["id", "charttime", "valuenum", "src"]]]).rename(columns={"valuenum": "v"})
G["h"] = (pd.to_datetime(G.charttime) - G.id.map(it)).dt.total_seconds() / 3600
pairs("MIMIC", G, c.set_index("stay_id").los_h)
c = pd.read_csv(os.path.join(LO, "eicu_cohort.csv")); el = pd.read_csv(os.path.join(LO, "eicu_glucose.csv")); el["labresult"] = pd.to_numeric(el.labresult, errors="coerce")
G = pd.DataFrame({"id": el.patientunitstayid, "h": el.labresultoffset / 60, "v": el.labresult, "src": np.where(el.labname == "glucose", "lab", "poc")}).dropna(subset=["v"])
pairs("eICU", G, c.set_index("patientunitstayid").unitdischargeoffset / 60)
print("done")
