#!/usr/bin/env python3
"""G1-X pilot pipeline check (PILOT patients only): is the PC3 failure a pipeline (linkage) error or a selection artefact?
(a) any insulin in the first 72 h, diabetes vs no diabetes; (b) among persistent hyperglycaemia, share excluded because
insulin came before time zero, by diabetes. Aggregates only. Usage: python3 g1x_s2b_pilotcheck.py <project_dir>"""
import os, sys, importlib.util
import numpy as np, pandas as pd
sys.argv = [sys.argv[0], sys.argv[1], "pilot"]
spec = importlib.util.spec_from_file_location("a", os.path.join(os.path.dirname(os.path.abspath(__file__)), "g1x_s2_analysis.py"))
src = open(spec.origin).read().split("for db in (\"MIMIC\", \"eICU\"):")[0]   # functions only, no analysis run
exec(src)
for db in ("MIMIC", "eICU"):
    coh, G, insT = load(db); Gc = clean(G); end = coh.set_index("id").end.to_dict(); dm = coh.set_index("id").dm.to_dict()
    for typ in ("IS", "ICH", "SAH"):
        ids = select(db, coh, typ); P = per_patient(Gc[Gc.id.isin(ids)], end, dm, insT)
        anyins = P.id.map(lambda i: any(0 <= t <= 72 for t in insT.get(i, [])))
        ps = P[P.persist]
        print(db, typ, "| any insulin 0-72 h: dm %.0f%% vs no dm %.0f%%" % (100 * anyins[P.dm].mean(), 100 * anyins[~P.dm].mean()),
              "| persistent with insulin BEFORE time zero: dm %.0f%% vs no dm %.0f%%" % (100 * ps[ps.dm].ins_before.mean() if ps.dm.any() else np.nan, 100 * ps[~ps.dm].ins_before.mean() if (~ps.dm).any() else np.nan),
              "| persistent n (dm/no dm):", sc(int(ps.dm.sum())), "/", sc(int((~ps.dm).sum())))
