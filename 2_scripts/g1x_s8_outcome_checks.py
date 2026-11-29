#!/usr/bin/env python3
"""G1-X POST HOC X8: validation and sensitivity analyses for the X7 outcome analysis.
Plan fixed in 1_protocol/G1X_AMENDMENTS.md (X8) before any of these results was computed.
Reuses g1x_s7_outcomes.py unchanged (its source is executed up to the point where it saves, with one line added to keep
the per-database analysis tables in memory). Aggregates only; counts under 10 suppressed.
Usage: python3 g1x_s8_outcome_checks.py <project_dir>"""
import os, sys, hashlib, subprocess, json
import numpy as np, pandas as pd
from scipy import stats, optimize
HERE = os.path.dirname(os.path.abspath(__file__)); PRJ_ARG = sys.argv[1]
S7 = os.path.join(HERE, "g1x_s7_outcomes.py")

# ---------------------------------------------------------------- V3 reproducibility: rerun X7 from scratch
out_csv = os.path.join(PRJ_ARG, "results_g1x", "g1x_posthoc_outcomes.csv")
h_before = hashlib.sha256(open(out_csv, "rb").read()).hexdigest()
subprocess.run([sys.executable, S7, PRJ_ARG], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
h_after = hashlib.sha256(open(out_csv, "rb").read()).hexdigest()
V = {"V3_reproducible_byte_identical": h_before == h_after}
print("V3 reproducibility (X7 rerun, result file byte-identical):", V["V3_reproducible_byte_identical"])

# ---------------------------------------------------------------- load the X7 analysis tables
src = open(S7).read()
src = src.replace('    crude(db, "time >180", A, "t180cat"', '    DATA[db] = dict(A=A.copy(), I=I.copy(), G=G, end=end, dm=dm, insT=insT, coh=coh)\n    crude(db, "time >180", A, "t180cat"', 1)
src = src.split("R = pd.DataFrame(RES)")[0]
g = {"__file__": S7, "__name__": "x7", "DATA": {}}
sys.argv = [S7, PRJ_ARG]
import contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    exec(compile(src, S7, "exec"), g)
DATA = g["DATA"]; logit = g["logit"]; sc = g["sc"]; per_patient = g["per_patient"]; clean = g["clean"]; select = g["select"]; OUT = g["OUT"]
sys.path.insert(0, HERE); import glmm_ri
ROWS = []; SEPARATION = []

def fitm(db, analysis, D, expo, adj, label, model="logit"):
    D = D.dropna(subset=expo + adj + ["death"])
    cols = expo + adj
    X = np.column_stack([np.ones(len(D))] + [D[c].astype(float).to_numpy() for c in cols])
    keep = X.std(0) > 0; keep[0] = True; X = X[:, keep]; names = ["const"] + [c for c, k in zip(cols, keep[1:]) if k]
    y = D.death.astype(float).to_numpy(); ev = int(y.sum())
    if model == "logit": b, se = logit(y, X, D["cl"].to_numpy())
    else:
        f = glmm_ri.fit(y, X, D["cl"].to_numpy()); b, se = np.asarray(f["beta"]), np.asarray(f["se_beta"])
    for c in expo:
        if c not in names: continue
        i = names.index(c)
        xc = D[c].astype(float).to_numpy()
        if set(np.unique(xc)) <= {0.0, 1.0}:           # binary exposure: guard against complete separation
            k1 = int(y[xc == 1].sum()); n1 = int((xc == 1).sum())
            if k1 == 0 or k1 == n1:
                ROWS.append({"db": db, "analysis": analysis, "term": label.get(c, c), "n": sc(len(D)), "deaths": sc(ev),
                             "events_per_parameter": round(min(ev, len(y) - ev) / (X.shape[1] - 1), 1),
                             "OR": np.nan, "lo": np.nan, "hi": np.nan, "p": np.nan,
                             "note": f"not estimable: {'no' if k1 == 0 else 'only'} deaths in the exposed group (n {sc(n1)})"})
                SEPARATION.append((db, analysis, c)); continue
        ROWS.append({"db": db, "analysis": analysis, "term": label.get(c, c), "n": sc(len(D)), "deaths": sc(ev),
                     "events_per_parameter": round(min(ev, len(y) - ev) / (X.shape[1] - 1), 1),
                     "OR": round(float(np.exp(b[i])), 3), "lo": round(float(np.exp(b[i] - 1.96 * se[i])), 3),
                     "hi": round(float(np.exp(b[i] + 1.96 * se[i])), 3), "p": float(2 * stats.norm.sf(abs(b[i] / se[i])))})
    return X, y, b

LBL = {"t180pct10": "time >180, per 10 points", "h_bed": "bedside-only low", "h_lab": "laboratory-confirmed low",
       "tir10": "ICH time in target, per 10 points", "below10": "ICH no diabetes, time below target, per 10 points", "int": "interaction: diabetes x time >180"}
ADJ = ["age10", "female", "dm_f", "ich", "sah", "gcs"]
def main_set(db, analysis, A, extra=None, model="logit", gcs_col="gcs"):
    adj = [a if a != "gcs" else gcs_col for a in ADJ] + (extra or [])
    fitm(db, analysis, A, ["t180pct10"], adj, LBL, model)
    fitm(db, analysis, A, ["h_bed", "h_lab"], adj, LBL, model)
    I = A[A.type == "ICH"]; adjI = [a for a in adj if a not in ("ich", "sah")]
    fitm(db, analysis, I, ["tir10"], adjI, LBL, model)
    fitm(db, analysis, I[I.dm_f == 0], ["below10"], [a for a in adjI if a != "dm_f"], LBL, model)

V2 = {}
for db, d in DATA.items():
    A = d["A"].copy()
    I = d["I"][["id", "tir10", "below10"]]; A = A.merge(I, on="id", how="left")
    A["log_nvals"] = np.log(A.n.astype(float))
    # main (reproduces X7) and V2 independent optimizer check on the main model
    X, y, b = fitm(db, "main (X7)", A, ["t180pct10"], ADJ, LBL)
    nll = lambda bb: -np.sum(y * (X @ bb) - np.logaddexp(0, X @ bb))
    bb = optimize.minimize(nll, np.zeros(X.shape[1]), method="BFGS", options={"gtol": 1e-8, "maxiter": 5000}).x
    V2[db] = float(np.max(np.abs(bb - b)))
    fitm(db, "main (X7)", A, ["h_bed", "h_lab"], ADJ, LBL)
    # S-a measurement intensity
    main_set(db, "S-a + number of glucose values", A, extra=["log_nvals"])
    # S-b observed >= 24 h
    main_set(db, "S-b observed glucose time >=24 h", A[A.obs_h >= 24])
    # S-c missing-indicator for GCS
    A["gcs_f"] = A.gcs.fillna(A.gcs.median()); A["gcs_miss"] = A.gcs.isna().astype(float)
    main_set(db, "S-c missing GCS as indicator", A, extra=["gcs_miss"], gcs_col="gcs_f")
    # S-d landmark at 96 h
    main_set(db, "S-d landmark 96 h", A[(A.death == 0) | (A.death_h > 96)])
    # S-e exposure from laboratory glucose only
    coh, G, end, dm, insT = d["coh"], d["G"], d["end"], d["dm"], d["insT"]
    lab = []
    for typ in ("IS", "ICH", "SAH"):
        ids = select(db, coh, typ)
        lab.append(per_patient(clean(G[G.id.isin(ids)], lab_only=True), end, dm, insT)[["id", "t180", "obs_h"]])
    lab = pd.concat(lab).rename(columns={"t180": "t180_lab", "obs_h": "obs_lab"})
    B = A.merge(lab, on="id", how="inner"); B["t180pct10"] = (100 * B.t180_lab / B.obs_lab) / 10
    fitm(db, "S-e laboratory glucose only", B[B.obs_lab > 0], ["t180pct10"], ADJ, LBL)
    # S-f hospital random intercept (eICU)
    if db == "eICU":
        main_set(db, "S-f hospital random-intercept model", A, model="glmm")
    # S-g era (MIMIC)
    if db == "MIMIC":
        yr = coh.set_index("id").yr; A["early"] = A.id.map(yr).isin(["2008 - 2010", "2011 - 2013"])
        fitm(db, "S-g years 2008-2013", A[A.early], ["t180pct10"], ADJ, LBL)
        fitm(db, "S-g years 2014-2022", A[~A.early], ["t180pct10"], ADJ, LBL)
    # effect modification by diabetes
    A["int"] = A.t180pct10 * A.dm_f
    fitm(db, "effect modification", A, ["t180pct10", "int"], ADJ, LBL)
print("V2 independent optimizer, max |coefficient difference|:", {k: f"{v:.1e}" for k, v in V2.items()})
V["V2_max_abs_coef_diff"] = max(V2.values())

# ---------------------------------------------------------------- V1 simulation self-test of the regression code
rng = np.random.RandomState(20261129); reps, cover, est = 200, 0, []
bx = np.log(1.15)
for _ in range(reps):
    n, k = 3000, 100; cl = rng.randint(0, k, n); cshift = rng.normal(0, 1, k)[cl]
    x = np.clip(rng.gamma(1.2, 1.4, n) + 0.5 * cshift, 0, None); z = rng.normal(0, 1, n)
    eta = -2.6 + bx * x + 0.4 * z; yy = (rng.uniform(size=n) < 1 / (1 + np.exp(-eta))).astype(float)
    Xs = np.column_stack([np.ones(n), x, z]); b_, se_ = logit(yy, Xs, cl)
    est.append(b_[1]); cover += (b_[1] - 1.96 * se_[1] <= bx <= b_[1] + 1.96 * se_[1])
V["V1_true_OR"] = 1.15; V["V1_mean_estimated_OR"] = round(float(np.exp(np.mean(est))), 4); V["V1_CI_coverage"] = cover / reps
print(f"V1 simulation ({reps} cohorts): true OR 1.15, mean estimate {V['V1_mean_estimated_OR']}, 95% CI coverage {V['V1_CI_coverage']:.2f}")

# ---------------------------------------------------------------- E-values and V4/V5
R = pd.DataFrame(ROWS)
main = pd.read_csv(out_csv)
EV = []
for _, r in main[main.model == "E1 time >180 per 10 points"].iterrows():
    e = lambda rr: rr + np.sqrt(rr * (rr - 1)) if rr > 1 else 1.0
    EV.append({"db": r.db, "OR": r.OR, "E_value_point": round(e(r.OR), 2), "E_value_CI": round(e(r.lo), 2)})
EV = pd.DataFrame(EV); print("E-values (time >180 per 10 points):"); print(EV.to_string(index=False))
num = pd.to_numeric(pd.concat([R.n, R.deaths]), errors="coerce")
V["V4_min_events_per_parameter"] = float(R.events_per_parameter.min())
V["V5_no_count_below_10"] = bool((num.dropna() >= 10).all())
V["separation_flagged"] = [" / ".join(x) for x in SEPARATION]
if "note" not in R: R["note"] = ""
R["note"] = R.note.fillna("")
print("V4 minimum events per model parameter:", V["V4_min_events_per_parameter"], "| V5 no count below 10 shown:", V["V5_no_count_below_10"], "| separation flagged:", V["separation_flagged"])
R.to_csv(os.path.join(OUT, "g1x_posthoc_outcome_sensitivity.csv"), index=False)
EV.to_csv(os.path.join(OUT, "g1x_posthoc_outcome_evalues.csv"), index=False)
json.dump(V, open(os.path.join(OUT, "g1x_posthoc_outcome_validation.json"), "w"), indent=1)
pd.set_option("display.width", 220); pd.set_option("display.max_rows", 300)
print(R.assign(p=R.p.map(lambda x: f"{x:.3g}")).to_string(index=False))
print("saved g1x_posthoc_outcome_sensitivity.csv, _evalues.csv, _validation.json")
