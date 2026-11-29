#!/usr/bin/env python3
"""G1-X POST HOC X6 (requested by the user: "anywhere comparison happened P value and statistical significance must be shown").
Two-sided p-values for every comparison drawn in the figure set that needs patient-level data. Main cohort (pilot excluded).
Reuses the frozen G1-X functions unchanged (exec of g1x_s2_analysis.py up to its main loop, as in X4/X5).
Outputs aggregates only: estimates, p-values, Holm-adjusted p-values within each figure-panel family, group sizes (<10 suppressed).
Usage: python3 g1x_s6_posthoc_pvalues.py <project_dir> [--capture] [--medcov]"""
import os, sys
import numpy as np, pandas as pd
from scipy import stats
FLAGS = sys.argv[2:]
sys.argv = [sys.argv[0], sys.argv[1], "main"]
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "g1x_s2_analysis.py")).read().split('for db in ("MIMIC", "eICU"):')[0]
exec(src)
RNG = np.random.RandomState(SEED); BB = 2000
OUTROWS = []

def pboot(d):
    d = d[np.isfinite(d)]
    if np.all(d == 0): return 1.0                       # identical by construction (definition cannot change this outcome)
    return min(1.0, max(2 * min((d <= 0).mean(), (d >= 0).mean()), 1 / len(d)))
def csum(df, cols, cl):
    return df.assign(_c=cl).groupby("_c")[cols].sum().to_numpy()
def boot_rows(M):
    return M[RNG.randint(0, len(M), (BB, len(M)))].sum(1)
def add(fig, panel, comp, db, typ, grp, test, a, b, na, nb, p, bin_=""):
    if (na == na and na < 10) or (nb == nb and nb < 10): a = b = np.nan   # suppress estimates from groups under 10 patients
    OUTROWS.append({"figure": fig, "panel": panel, "comparison": comp, "db": db, "type": typ, "group": grp, "bin": bin_, "test": test,
                    "estimate_a": a, "estimate_b": b, "n_a": sc(na) if na == na else "", "n_b": sc(nb) if nb == nb else "", "p": p})

FR, BINS, LAB, SENSF = {}, [], {}, {}
for db in ("MIMIC", "eICU"):
    coh, G, insT = load(db); Gc = clean(G)
    end = coh.set_index("id").end.to_dict(); dm = coh.set_index("id").dm.to_dict()
    clmap = coh.set_index("id").hosp.to_dict() if db == "eICU" else None
    yr = coh.set_index("id").yr.to_dict()
    for typ in ("IS", "ICH", "SAH"):
        ids = select(db, coh, typ); Gi = Gc[Gc.id.isin(ids)]
        P = per_patient(Gi, end, dm, insT); P["cl"] = P.id.map(clmap) if clmap else P.id; P["yr"] = P.id.map(yr)
        FR[(db, typ)] = P
        # per-patient 4-h bin medians within the 72-h window
        g = Gi.copy(); g["e"] = g.id.map(lambda i: min(end.get(i, 0), 72.0)); g = g[(g.h >= 0) & (g.h <= g.e) & (g.h < 72)]
        g["bin"] = (g.h // 4).astype(int); bm = g.groupby(["id", "bin"]).v.median().reset_index(); bm["dm"] = bm.id.map(dm); bm["db"] = db; bm["type"] = typ
        BINS.append(bm)
        PL = per_patient(clean(G[G.id.isin(ids)], lab_only=True), end, dm, insT); LAB[(db, typ)] = PL
        for lab_, kw in (("S1 lab only", None), ("S3a cap 4 h", dict(CAP=4.0)), ("S3b cap 8 h", dict(CAP=8.0)),
                         ("S4 7-day window", dict(W=168.0)), ("S5 persistent = 2 values within 24 h", dict(PW=24.0))):
            SENSF[(db, typ, lab_)] = PL if kw is None else per_patient(Gi, end, dm, insT, **kw)
        print("loaded", db, typ, len(P))
BINS = pd.concat(BINS)
G2 = {"no diabetes": False, "diabetes": True}

# ---- Fig 2d / 4a: database difference in % time >180, by stroke type x diabetes (independent cluster bootstrap)
for typ in ("IS", "ICH", "SAH"):
    for grp, flag in G2.items():
        A, B_ = FR[("MIMIC", typ)], FR[("eICU", typ)]; A, B_ = A[A.dm == flag], B_[B_.dm == flag]
        ra = boot_rows(csum(A, ["t180", "obs_h"], A.cl)); rb = boot_rows(csum(B_, ["t180", "obs_h"], B_.cl))
        add("Fig2/Fig4", "2d,4a", "eICU-CRD vs MIMIC-IV, % time >180", "", typ, grp, "cluster bootstrap",
            round(100 * A.t180.sum() / A.obs_h.sum(), 1), round(100 * B_.t180.sum() / B_.obs_h.sum(), 1), len(A), len(B_), pboot(rb[:, 0] / rb[:, 1] - ra[:, 0] / ra[:, 1]))
        # Fig 2e: per-patient mean glucose, Mann-Whitney
        add("Fig2", "2e", "eICU-CRD vs MIMIC-IV, per-patient mean glucose", "", typ, grp, "Mann-Whitney U",
            round(A["mean"].median(), 1), round(B_["mean"].median(), 1), len(A), len(B_), stats.mannwhitneyu(A["mean"], B_["mean"]).pvalue)
        # Fig 2c: first 4 h vs hours 68-72, paired Wilcoxon within database
        for db in ("MIMIC", "eICU"):
            bm = BINS[(BINS.db == db) & (BINS.type == typ) & (BINS.dm == flag)]
            w = bm.pivot(index="id", columns="bin", values="v")
            if 0 in w and 17 in w:
                pr = w[[0, 17]].dropna()
                p = stats.wilcoxon(pr[0], pr[17]).pvalue if len(pr) >= 10 else np.nan
                add("Fig2", "2c", "first 4 h vs hours 68-72, per-patient bin median", db, typ, grp, "Wilcoxon signed-rank",
                    round(pr[0].median(), 1), round(pr[17].median(), 1), len(pr), len(pr), p)
        # Fig 2f: per bin, per-patient bin medians, Mann-Whitney
        for k in range(18):
            a_ = BINS[(BINS.db == "MIMIC") & (BINS.type == typ) & (BINS.dm == flag) & (BINS.bin == k)].v
            b_ = BINS[(BINS.db == "eICU") & (BINS.type == typ) & (BINS.dm == flag) & (BINS.bin == k)].v
            if len(a_) >= 10 and len(b_) >= 10:
                add("Fig2", "2f", "eICU-CRD vs MIMIC-IV, per-patient bin median", "", typ, grp, "Mann-Whitney U",
                    round(a_.median(), 1), round(b_.median(), 1), len(a_), len(b_), stats.mannwhitneyu(a_, b_).pvalue, bin_=k)

# ---- Fig 4b-d: database difference in patient proportions (all), cluster bootstrap
for typ in ("IS", "ICH", "SAH"):
    A, B_ = FR[("MIMIC", typ)].copy(), FR[("eICU", typ)].copy()
    for col, nm in (("persist", "persistent hyperglycaemia"), ("l1", "any glucose <70"), ("l2", "any glucose <54")):
        for X in (A, B_): X["_y"] = (X[col] > 0).astype(float); X["_one"] = 1.0
        ra = boot_rows(csum(A, ["_y", "_one"], A.cl)); rb = boot_rows(csum(B_, ["_y", "_one"], B_.cl))
        add("Fig4", {"persist": "4b", "l1": "4c", "l2": "4d"}[col], f"eICU-CRD vs MIMIC-IV, {nm}", "", typ, "all", "cluster bootstrap",
            round(100 * A._y.mean(), 1), round(100 * B_._y.mean(), 1), len(A), len(B_), pboot(rb[:, 0] / rb[:, 1] - ra[:, 0] / ra[:, 1]))
    # Fig 4c: all readings vs laboratory only, same patients, exact McNemar
    for db in ("MIMIC", "eICU"):
        M = FR[(db, typ)][["id", "l1"]].merge(LAB[(db, typ)][["id", "l1"]], on="id", how="left", suffixes=("", "_lab")).fillna({"l1_lab": 0})
        a1, b1 = (M.l1 > 0), (M.l1_lab > 0); d10, d01 = int((a1 & ~b1).sum()), int((~a1 & b1).sum())
        p = stats.binomtest(d10, d10 + d01, 0.5).pvalue if d10 + d01 else 1.0
        add("Fig4", "4c paired", "all readings vs laboratory only, any glucose <70", db, typ, "all", "exact McNemar",
            round(100 * b1.mean(), 1), round(100 * a1.mean(), 1), len(M), len(M), p)
# ---- Fig 4f: diabetes vs no diabetes within database x type (joint cluster bootstrap)
for db in ("MIMIC", "eICU"):
    for typ in ("IS", "ICH", "SAH"):
        P = FR[(db, typ)].copy(); P["_dm"] = P.dm.astype(float)
        for col, nm in (("t180", "% time >180"), ("persist", "persistent hyperglycaemia")):
            if col == "t180": num, den = P.t180, P.obs_h
            else: num, den = P.persist.astype(float), pd.Series(1.0, index=P.index)
            T = pd.DataFrame({"n1": num * P._dm, "d1": den * P._dm, "n0": num * (1 - P._dm), "d0": den * (1 - P._dm)})
            r = boot_rows(csum(T, ["n1", "d1", "n0", "d0"], P.cl))
            add("Fig4", "4f", f"diabetes vs no diabetes, {nm}", db, typ, "", "cluster bootstrap",
                round(100 * T.n0.sum() / T.d0.sum(), 1), round(100 * T.n1.sum() / T.d1.sum(), 1), int((~P.dm).sum()), int(P.dm.sum()), pboot(r[:, 0] / r[:, 1] - r[:, 2] / r[:, 3]))
# ---- Fig 4g: sensitivity vs primary, same patients, paired cluster bootstrap (pooled over stroke types)
MET = (("t180", "time >180"), ("persist", "persistent hyperglycaemia"), ("l1", "any glucose <70"), ("l2", "any glucose <54"))
for db in ("MIMIC", "eICU"):
    for lab_ in ("S1 lab only", "S3a cap 4 h", "S3b cap 8 h", "S4 7-day window", "S5 persistent = 2 values within 24 h"):
        M = pd.concat([FR[(db, t)].merge(SENSF[(db, t, lab_)], on="id", suffixes=("", "_s")) for t in ("IS", "ICH", "SAH")])
        for col, nm in MET:
            if col == "t180": T = pd.DataFrame({"a": M.t180, "ad": M.obs_h, "b": M.t180_s, "bd": M.obs_h_s})
            else: T = pd.DataFrame({"a": (M[col] > 0).astype(float), "ad": 1.0, "b": (M[col + "_s"] > 0).astype(float), "bd": 1.0})
            r = boot_rows(csum(T, ["a", "ad", "b", "bd"], M.cl.to_numpy()))
            add("Fig4", "4g", f"{lab_} vs primary, {nm}", db, "pooled", "matched patients", "paired cluster bootstrap",
                round(100 * T.a.sum() / T.ad.sum(), 2), round(100 * T.b.sum() / T.bd.sum(), 2), len(M), len(M), pboot(r[:, 2] / r[:, 3] - r[:, 0] / r[:, 1]))
    if db == "MIMIC":   # era comparison (independent patients), pooled over types
        M = pd.concat([FR[(db, t)] for t in ("IS", "ICH", "SAH")]); early = M.yr.isin(["2008 - 2010", "2011 - 2013"])
        for col, nm in MET:
            if col == "t180": T = pd.DataFrame({"n": M.t180, "d": M.obs_h})
            else: T = pd.DataFrame({"n": (M[col] > 0).astype(float), "d": 1.0})
            ra = boot_rows(csum(T[early], ["n", "d"], M.cl[early])); rb = boot_rows(csum(T[~early], ["n", "d"], M.cl[~early]))
            add("Fig4", "4g era", f"2014-2022 vs 2008-2013, {nm}", db, "pooled", "", "bootstrap",
                round(100 * T[early].n.sum() / T[early].d.sum(), 2), round(100 * T[~early].n.sum() / T[~early].d.sum(), 2), int(early.sum()), int((~early).sum()), pboot(rb[:, 0] / rb[:, 1] - ra[:, 0] / ra[:, 1]))

# ---- Extended Data 2a: insulin within 24 h, ICU chart vs chart + pharmacy orders, same insulin-naive patients (exact McNemar)
if "--capture" in FLAGS:
    coh, G, insT = load("MIMIC"); Gc = clean(G); end = coh.set_index("id").end.to_dict(); dm = coh.set_index("id").dm.to_dict()
    c = pd.read_csv(os.path.join(LO, "x_mimic_cohort.csv"), parse_dates=["intime"]); h2s = c.set_index("hadm_id").stay_id; it = c.set_index("stay_id").intime
    parts = []
    for ch in pd.read_csv(os.path.join(DL, "MIMIC-IV", "prescriptions.csv"), usecols=["hadm_id", "starttime", "drug"], chunksize=5_000_000, dtype={"hadm_id": "float64", "drug": str}):
        ch = ch[ch.hadm_id.isin(h2s.index) & ch.drug.str.contains("insulin", case=False, na=False)]
        if len(ch): parts.append(ch)
    rx = pd.concat(parts); rx["id"] = rx.hadm_id.map(h2s); rx["h"] = (pd.to_datetime(rx.starttime) - rx.id.map(it)).dt.total_seconds() / 3600
    rxT = rx.groupby("id").h.apply(list).to_dict()
    for typ in ("IS", "ICH", "SAH"):
        P = per_patient(Gc[Gc.id.isin(select("MIMIC", coh, typ))], end, dm, insT); E = P[P.persist & ~P.ins_before]
        # t0 per patient is needed: recompute the first persistent time as in per_patient
        both = {i: list(insT.get(i, [])) + list(rxT.get(i, [])) for i in E.id}
        P2 = per_patient(Gc[Gc.id.isin(set(E.id))], end, dm, both).set_index("id")
        a1 = E.set_index("id").ins24.astype(bool); b1 = P2.ins24.reindex(a1.index).fillna(False).astype(bool)
        d10, d01 = int((~a1 & b1).sum()), int((a1 & ~b1).sum())
        p = stats.binomtest(d10, d10 + d01, 0.5).pvalue if d10 + d01 else 1.0
        add("ED2", "ED2a", "ICU chart vs chart + pharmacy orders, insulin within 24 h (chart-defined insulin-naive patients)", "MIMIC", typ, "", "exact McNemar",
            round(100 * a1.mean(), 1), round(100 * b1.mean(), 1), len(a1), len(a1), p)
# ---- Extended Data 2b: hospitals with >=80% medication coverage vs the rest (independent hospital clusters)
if "--medcov" in FLAGS:
    coh, G, insT = load("eICU"); Gc = clean(G); end = coh.set_index("id").end.to_dict(); dm = coh.set_index("id").dm.to_dict()
    U = set(coh.id); has = set()
    for ch in pd.read_csv(os.path.join(DL, "eICU", "medication.csv"), usecols=["patientunitstayid"], chunksize=5_000_000):
        has |= set(ch.patientunitstayid[ch.patientunitstayid.isin(U)])
    coh["med"] = coh.id.isin(has); good = set(coh.groupby("hosp").med.mean().loc[lambda s: s >= .8].index); hmap = coh.set_index("id").hosp.to_dict()
    for typ in ("IS", "ICH", "SAH"):
        P = per_patient(Gc[Gc.id.isin(select("eICU", coh, typ))], end, dm, insT); E = P[P.persist & ~P.ins_before].copy()
        E["cl"] = E.id.map(hmap); E["good"] = E.cl.isin(good); E["_y"] = E.ins24.astype(float); E["_one"] = 1.0
        A, B_ = E[~E.good], E[E.good]
        ra = boot_rows(csum(A, ["_y", "_one"], A.cl)); rb = boot_rows(csum(B_, ["_y", "_one"], B_.cl))
        add("ED2", "ED2b", "hospitals with >=80% medication data vs other hospitals, insulin within 24 h", "eICU", typ, "", "cluster bootstrap",
            round(100 * A._y.mean(), 1), round(100 * B_._y.mean(), 1), len(A), len(B_), pboot(rb[:, 0] / rb[:, 1] - ra[:, 0] / ra[:, 1]))

R = pd.DataFrame(OUTROWS)
def holm(p):
    p = np.asarray(p, float); o = np.argsort(p); m = len(p); adj = np.empty(m); run = 0.0
    for r, i in enumerate(o): run = max(run, min(1.0, (m - r) * p[i])); adj[i] = run
    return adj
R["p_holm_panel"] = np.nan
for key, idx in R.groupby(["figure", "panel"]).groups.items():
    ok = R.loc[idx, "p"].notna(); R.loc[idx[ok], "p_holm_panel"] = holm(R.loc[idx[ok], "p"])
R.to_csv(os.path.join(OUT, "g1x_posthoc_pvalues.csv"), index=False)
print(R.groupby(["figure", "panel"]).agg(tests=("p", "size"), p_lt_05=("p", lambda s: int((s < .05).sum())), holm_lt_05=("p_holm_panel", lambda s: int((s < .05).sum()))))
print("saved g1x_posthoc_pvalues.csv rows:", len(R))
