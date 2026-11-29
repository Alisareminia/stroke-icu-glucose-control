#!/usr/bin/env python3
"""G1-X POST HOC X7, step 2: glucose exposure in hours 0-72 and in-hospital death after a 72-h landmark.
Plan fixed in 1_protocol/G1X_AMENDMENTS.md (X7) before any outcome was computed. Reuses the frozen G1-X functions
(exec of g1x_s2_analysis.py up to its main loop). Main cohorts, pilot excluded. Logistic regression per database with
robust (sandwich) SEs, clustered on hospital in eICU-CRD. Aggregates only; counts under 10 suppressed.
Usage: python3 g1x_s7_outcomes.py <project_dir>   (needs local_only/x_mimic_gcs.csv from g1x_s7a_extract_gcs.py)"""
import os, sys
import numpy as np, pandas as pd
from scipy import stats
sys.argv = [sys.argv[0], sys.argv[1], "main"]
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "g1x_s2_analysis.py")).read().split('for db in ("MIMIC", "eICU"):')[0]
exec(src)
LAND = 72.0
RES, CRUDE = [], []

def logit(y, X, cl):
    """Newton-Raphson logistic regression; cluster-robust sandwich covariance (cluster = patient gives HC0)."""
    b = np.zeros(X.shape[1])
    for _ in range(50):
        p = 1 / (1 + np.exp(-X @ b)); W = p * (1 - p)
        H = X.T @ (X * W[:, None]); g = X.T @ (y - p)
        step = np.linalg.solve(H, g); b += step
        if np.max(np.abs(step)) < 1e-8: break
    p = 1 / (1 + np.exp(-X @ b)); Hi = np.linalg.inv(X.T @ (X * (p * (1 - p))[:, None]))
    sc = pd.DataFrame(X * (y - p)[:, None]).groupby(np.asarray(cl)).sum().to_numpy()
    G = len(sc); V = Hi @ (sc.T @ sc) @ Hi * (G / (G - 1))
    return b, np.sqrt(np.diag(V))

def fit(db, model, D, expo_cols, adj_cols, cl_col, label_map=None):
    D = D.dropna(subset=expo_cols + adj_cols + ["death"])
    X = np.column_stack([np.ones(len(D))] + [D[c].astype(float).to_numpy() for c in expo_cols + adj_cols])
    keep = X.std(0) > 0; keep[0] = True
    X = X[:, keep]; names = ["const"] + [c for c, k in zip(expo_cols + adj_cols, keep[1:]) if k]
    b, se = logit(D.death.astype(float).to_numpy(), X, D[cl_col].to_numpy())
    for c in expo_cols:
        if c not in names: continue
        i = names.index(c); z = b[i] / se[i]
        xc = D[c].astype(float).to_numpy(); yv = D.death.astype(float).to_numpy()
        if set(np.unique(xc)) <= {0.0, 1.0} and yv[xc == 1].sum() in (0, (xc == 1).sum()):   # complete separation guard
            RES.append({"db": db, "model": model, "term": (label_map or {}).get(c, c), "n": sc(len(D)), "deaths": sc(int(D.death.sum())),
                        "OR": np.nan, "lo": np.nan, "hi": np.nan, "p": np.nan}); continue
        RES.append({"db": db, "model": model, "term": (label_map or {}).get(c, c), "n": sc(len(D)), "deaths": sc(int(D.death.sum())),
                    "OR": round(float(np.exp(b[i])), 3), "lo": round(float(np.exp(b[i] - 1.96 * se[i])), 3), "hi": round(float(np.exp(b[i] + 1.96 * se[i])), 3),
                    "p": float(2 * stats.norm.sf(abs(z)))})

def crude(db, expo, D, col, order):
    for lv in order:
        q = D[D[col] == lv]; k = int(q.death.sum())
        CRUDE.append({"db": db, "exposure": expo, "level": lv, "patients": sc(len(q)), "deaths": sc(k), "pct_death": round(100 * k / len(q), 1) if len(q) >= 10 and k >= 10 else ""})

def target_times(Gi, end, dm, ids, W=72.0, CAP=6.0):
    """Time in / below the INTERACT3 target (110-140 without diabetes, 140-180 with diabetes) as % of observed time."""
    out = []
    for i, x in Gi[Gi.id.isin(ids)].groupby("id"):
        e = min(end.get(i, 0), W); x = x[(x.h >= 0) & (x.h <= e)]
        if not len(x): continue
        h = x.h.to_numpy(); v = x.v.to_numpy(); dur = np.clip(np.minimum(np.append(h[1:], e) - h, CAP), 0, None); obs = dur.sum()
        if obs <= 0: continue
        lo, hi = (140, 180) if dm[i] else (110, 140)
        out.append({"id": i, "tir": 100 * dur[(v >= lo) & (v <= hi)].sum() / obs, "below": 100 * dur[v < lo].sum() / obs})
    return pd.DataFrame(out)

for db in ("MIMIC", "eICU"):
    coh, G, insT = load(db); Gc = clean(G)
    end = coh.set_index("id").end.to_dict(); dm = coh.set_index("id").dm.to_dict()
    # outcome and landmark
    if db == "MIMIC":
        c = pd.read_csv(os.path.join(LO, "x_mimic_cohort.csv"), parse_dates=["intime", "deathtime"])
        dh = (c.deathtime - c.intime).dt.total_seconds() / 3600
        O = pd.DataFrame({"id": c.stay_id, "death": c.hospital_expire_flag.astype(int), "death_h": dh,
                          "age10": c.anchor_age / 10, "female": (c.gender == "F").astype(float), "cl": c.stay_id})
        gcs = pd.read_csv(os.path.join(LO, "x_mimic_gcs.csv")).set_index("stay_id").gcs
        O["gcs"] = O.id.map(gcs); O["apache10"] = np.nan
        miss_dt = int(((O.death == 1) & O.death_h.isna()).sum())
        O["alive72"] = (O.death == 0) | (O.death_h > LAND)
    else:
        c = pd.read_csv(os.path.join(LO, "x_eicu_cohort.csv"))
        hd = pd.read_csv(os.path.join(DL, "eICU", "patient.csv"), usecols=["patientunitstayid", "hospitaldischargeoffset"]).set_index("patientunitstayid").hospitaldischargeoffset
        aps = pd.read_csv(os.path.join(DL, "eICU", "apacheApsVar.csv"), usecols=["patientunitstayid", "eyes", "motor", "verbal"]).drop_duplicates("patientunitstayid").set_index("patientunitstayid")
        gcs = (aps.eyes + aps.motor + aps.verbal)[(aps[["eyes", "motor", "verbal"]] >= 1).all(axis=1)]
        O = pd.DataFrame({"id": c.patientunitstayid, "death": (c.hospitaldischargestatus == "Expired").astype(int),
                          "age10": c.age_n / 10, "female": (c.gender == "Female").astype(float), "cl": c.hospitalid, "apache10": c.apache / 10})
        O["death_h"] = O.id.map(hd) / 60; O["gcs"] = O.id.map(gcs); miss_dt = 0
        O["alive72"] = (O.death == 0) | (O.death_h > LAND)
    rows = []
    for typ in ("IS", "ICH", "SAH"):
        ids = select(db, coh, typ)
        P = per_patient(Gc[Gc.id.isin(ids)], end, dm, insT)
        PL = per_patient(clean(G[G.id.isin(ids)], lab_only=True), end, dm, insT)[["id", "l1"]].rename(columns={"l1": "l1_lab"})
        P = P.merge(PL, on="id", how="left").fillna({"l1_lab": 0}); P["type"] = typ
        if typ == "ICH":
            P = P.merge(target_times(Gc, end, dm, ids), on="id", how="left")
        rows.append(P)
    A = pd.concat(rows, ignore_index=True).merge(O, on="id", how="left")
    n_all = len(A); A = A[A.alive72].copy()
    print(f"== {db}: main-cohort patients with glucose {n_all}; alive in hospital at 72 h {len(A)}; in-hospital deaths after 72 h {int(A.death.sum())}"
          + (f"; deaths without a death time (excluded) {sc(miss_dt)}" if db == "MIMIC" else ""))
    A["dm_f"] = A.dm.astype(float); A["ich"] = (A.type == "ICH").astype(float); A["sah"] = (A.type == "SAH").astype(float)
    A["t180pct10"] = (100 * A.t180 / A.obs_h) / 10
    t = 100 * A.t180 / A.obs_h
    A["t180cat"] = np.select([t == 0, t <= 10, t <= 30], ["0", ">0-10", ">10-30"], ">30")
    for lv in (">0-10", ">10-30", ">30"): A["c_" + lv] = (A.t180cat == lv).astype(float)
    A["hypo"] = np.select([A.l1_lab > 0, A.l1 > 0], ["lab-confirmed", "bedside-only"], "none")
    A["h_bed"] = (A.hypo == "bedside-only").astype(float); A["h_lab"] = (A.hypo == "lab-confirmed").astype(float)
    print(f"   complete cases for the main model: {int(A[['age10', 'female', 'gcs']].notna().all(axis=1).sum())} of {len(A)} (missing GCS {int(A.gcs.isna().sum())})")
    ADJ = ["age10", "female", "dm_f", "ich", "sah", "gcs"]
    fit(db, "E1 time >180 per 10 points", A, ["t180pct10"], ADJ, "cl", {"t180pct10": "per 10 percentage points"})
    fit(db, "E1 time >180 categories (ref 0%)", A, ["c_>0-10", "c_>10-30", "c_>30"], ADJ, "cl", {"c_>0-10": ">0-10%", "c_>10-30": ">10-30%", "c_>30": ">30%"})
    for grp, f in (("no diabetes", 0.0), ("diabetes", 1.0)):
        fit(db, f"E1 time >180 per 10 points, {grp}", A[A.dm_f == f], ["t180pct10"], [a for a in ADJ if a != "dm_f"], "cl", {"t180pct10": "per 10 percentage points"})
    for typ in ("IS", "ICH", "SAH"):
        fit(db, f"E1 time >180 per 10 points, {typ}", A[A.type == typ], ["t180pct10"], ["age10", "female", "dm_f", "gcs"], "cl", {"t180pct10": "per 10 percentage points"})
    fit(db, "E2 hypoglycaemia <70 (ref none)", A, ["h_bed", "h_lab"], ADJ, "cl", {"h_bed": "bedside-only", "h_lab": "laboratory-confirmed"})
    I = A[A.type == "ICH"].copy(); I["tir10"] = I.tir / 10; I["below10"] = I.below / 10
    fit(db, "E3 ICH time in INTERACT3 target per 10 points", I, ["tir10"], ["age10", "female", "dm_f", "gcs"], "cl", {"tir10": "per 10 percentage points"})
    fit(db, "E3 ICH no diabetes, time below target per 10 points", I[I.dm_f == 0], ["below10"], ["age10", "female", "gcs"], "cl", {"below10": "per 10 percentage points"})
    if db == "eICU":
        ADJ2 = ADJ + ["apache10"]
        fit(db, "SENS E1 time >180 per 10 points + APACHE IVa", A, ["t180pct10"], ADJ2, "cl", {"t180pct10": "per 10 percentage points"})
        fit(db, "SENS E2 hypoglycaemia + APACHE IVa", A, ["h_bed", "h_lab"], ADJ2, "cl", {"h_bed": "bedside-only", "h_lab": "laboratory-confirmed"})
        fit(db, "SENS E3 ICH TIR + APACHE IVa", I, ["tir10"], ["age10", "female", "dm_f", "gcs", "apache10"], "cl", {"tir10": "per 10 percentage points"})
    crude(db, "time >180", A, "t180cat", ["0", ">0-10", ">10-30", ">30"])
    crude(db, "hypoglycaemia <70", A, "hypo", ["none", "bedside-only", "lab-confirmed"])
    I["tircat"] = np.select([I.tir < 25, I.tir < 50, I.tir < 75], ["<25", "25-49", "50-74"], ">=75")
    crude(db, "ICH time in INTERACT3 target", I, "tircat", ["<25", "25-49", "50-74", ">=75"])

R = pd.DataFrame(RES); C = pd.DataFrame(CRUDE)
R.to_csv(os.path.join(OUT, "g1x_posthoc_outcomes.csv"), index=False); C.to_csv(os.path.join(OUT, "g1x_posthoc_outcomes_crude.csv"), index=False)
pd.set_option("display.width", 220); pd.set_option("display.max_rows", 200)
print(R.assign(p=R.p.map(lambda x: f"{x:.3g}")).to_string(index=False)); print(C.to_string(index=False)); print("saved g1x_posthoc_outcomes.csv and _crude.csv")
