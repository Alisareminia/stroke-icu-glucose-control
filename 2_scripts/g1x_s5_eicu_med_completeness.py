#!/usr/bin/env python3
"""G1-X POST HOC X5: eICU medication-table completeness by hospital, and Primary 2 restricted to hospitals with >=80% of
stroke stays having any medication row. Main cohort (pilot excluded). Aggregates only. Usage: python3 g1x_s5_eicu_med_completeness.py <project_dir>"""
import os, sys
import numpy as np, pandas as pd
sys.argv = [sys.argv[0], sys.argv[1], "main"]
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "g1x_s2_analysis.py")).read().split('for db in ("MIMIC", "eICU"):')[0]
exec(src)
coh, G, insT = load("eICU"); Gc = clean(G); end = coh.set_index("id").end.to_dict(); dm = coh.set_index("id").dm.to_dict()
U = set(coh.id); has = set()
for ch in pd.read_csv(os.path.join(DL, "eICU", "medication.csv"), usecols=["patientunitstayid"], chunksize=5_000_000):
    has |= set(ch.patientunitstayid[ch.patientunitstayid.isin(U)])
coh["med"] = coh.id.isin(has)
hs = coh.groupby("hosp").med.mean()
print("stroke stays with any medication row: %.1f%% | hospitals: %d | with >=80%% coverage: %d | with 0%%: %d" % (100 * coh.med.mean(), hs.size, (hs >= .8).sum(), (hs == 0).sum()))
good = set(hs[hs >= .8].index)
for typ in ("IS", "ICH", "SAH"):
    ids = select("eICU", coh, typ)
    for lab_, sel in (("all hospitals (main)", ids), ("hospitals with >=80% medication data", {i for i in ids if coh.set_index("id").hosp[i] in good})):
        P = per_patient(Gc[Gc.id.isin(sel)], end, dm, insT); E = P[P.persist & ~P.ins_before]; n = len(E)
        print(fmt({"type": typ, "subset": lab_, "patients": len(P), "already_on_insulin_pct": round(100 * P[P.persist].ins_before.mean(), 1) if P.persist.any() else np.nan,
                   "insulin_naive_persistent": n, "pct_24h": round(100 * E.ins24.mean(), 1) if n else np.nan, "ci24": wilson(int(E.ins24.sum()), n)}))
