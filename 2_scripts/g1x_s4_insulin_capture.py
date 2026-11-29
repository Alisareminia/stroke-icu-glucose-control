#!/usr/bin/env python3
"""G1-X POST HOC X4: MIMIC insulin-capture validity check. Primary 2 with insulin = inputevents starts (as main) vs
inputevents + prescriptions order starts; by era. Main cohort (pilot excluded). Aggregates only.
Usage: python3 g1x_s4_insulin_capture.py <project_dir>"""
import os, sys
import numpy as np, pandas as pd
sys.argv = [sys.argv[0], sys.argv[1], "main"]
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "g1x_s2_analysis.py")).read().split('for db in ("MIMIC", "eICU"):')[0]
exec(src)
coh, G, insT = load("MIMIC"); Gc = clean(G); end = coh.set_index("id").end.to_dict(); dm = coh.set_index("id").dm.to_dict(); yr = coh.set_index("id").yr.to_dict()
c = pd.read_csv(os.path.join(LO, "x_mimic_cohort.csv"), parse_dates=["intime"]); h2s = c.set_index("hadm_id").stay_id; it = c.set_index("stay_id").intime
parts = []
for ch in pd.read_csv(os.path.join(DL, "MIMIC-IV", "prescriptions.csv"), usecols=["hadm_id", "starttime", "drug"], chunksize=5_000_000, dtype={"hadm_id": "float64", "drug": str}):
    ch = ch[ch.hadm_id.isin(h2s.index) & ch.drug.str.contains("insulin", case=False, na=False)]
    if len(ch): parts.append(ch)
rx = pd.concat(parts); rx["id"] = rx.hadm_id.map(h2s); rx["h"] = (pd.to_datetime(rx.starttime) - rx.id.map(it)).dt.total_seconds() / 3600
print("insulin prescription rows for cohort:", len(rx), "| stays with any insulin order:", rx.id.nunique())
rxT = rx.groupby("id").h.apply(list).to_dict()
both = {i: list(insT.get(i, [])) + list(rxT.get(i, [])) for i in set(insT) | set(rxT)}
rows = []
for typ in ("IS", "ICH", "SAH"):
    ids = select("MIMIC", coh, typ)
    for lab_, T in (("inputevents only (main)", insT), ("inputevents + prescription orders", both)):
        P = per_patient(Gc[Gc.id.isin(ids)], end, dm, T)
        for era, Q in (("all years", P), ("2008-2013", P[P.id.map(yr).isin(["2008 - 2010", "2011 - 2013"])]), ("2014-2022", P[~P.id.map(yr).isin(["2008 - 2010", "2011 - 2013"])])):
            E = Q[Q.persist & ~Q.ins_before]; n = len(E)
            r = {"type": typ, "insulin_source": lab_, "era": era, "persistent": int(Q.persist.sum()), "already_on_insulin_pct": round(100 * Q[Q.persist].ins_before.mean(), 1),
                 "insulin_naive_persistent": n, "pct_6h": round(100 * E.ins6.mean(), 1) if n else np.nan, "ci6": wilson(int(E.ins6.sum()), n),
                 "pct_24h": round(100 * E.ins24.mean(), 1) if n else np.nan, "ci24": wilson(int(E.ins24.sum()), n)}
            rows.append(r); print(fmt(r))
        if lab_.startswith("inputevents only"):
            E = P[P.persist & ~P.ins_before & ~P.ins24]
            anyrx = E.id.map(lambda i: i in rxT and any(0 <= t <= 96 for t in rxT[i]))
            print("   ", typ, "'untreated' persistent patients (no inputevents insulin in 24 h) with any insulin ORDER in days 0-4: %.1f%% of %s" % (100 * anyrx.mean() if len(E) else np.nan, sc(len(E))))
pd.DataFrame([fmt(r) for r in rows]).to_csv(os.path.join(OUT, "g1x_posthoc_insulin_capture.csv"), index=False)
print("saved")
