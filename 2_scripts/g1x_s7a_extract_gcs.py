#!/usr/bin/env python3
"""G1-X POST HOC X7, step 1: lowest first-day Glasgow Coma Scale for the MIMIC-IV stroke cohort.
Scans chartevents once for the three GCS components (220739 eye, 223900 verbal, 223901 motor) in the first 24 h of the
ICU stay, takes the lowest value of each component, and sums them. Writes a PRIVATE row-level file to
<project>/local_only/x_mimic_gcs.csv (never shared) and prints only aggregate counts.
Usage: python3 g1x_s7a_extract_gcs.py <project_dir>"""
import os, sys
import pandas as pd
PRJ = sys.argv[1]; LO = os.path.join(PRJ, "local_only"); MIM = os.path.join(os.path.expanduser("~/Downloads"), "MIMIC-IV")
c = pd.read_csv(os.path.join(LO, "x_mimic_cohort.csv"), parse_dates=["intime"])
it = c.set_index("stay_id").intime; ids = set(c.stay_id)
ITEMS = {220739: "eye", 223900: "verbal", 223901: "motor"}
parts = []
for ch in pd.read_csv(os.path.join(MIM, "chartevents.csv"), usecols=["stay_id", "itemid", "charttime", "valuenum"], chunksize=5_000_000, dtype={"stay_id": "float64"}):
    ch = ch[ch.itemid.isin(ITEMS) & ch.stay_id.isin(ids)]
    if len(ch): parts.append(ch)
g = pd.concat(parts); g["h"] = (pd.to_datetime(g.charttime) - g.stay_id.map(it)).dt.total_seconds() / 3600
g = g[(g.h >= -6) & (g.h <= 24) & g.valuenum.notna()]
w = g.assign(comp=g.itemid.map(ITEMS)).groupby(["stay_id", "comp"]).valuenum.min().unstack()
w = w.dropna(subset=["eye", "verbal", "motor"]); w["gcs"] = w.eye + w.verbal + w.motor
w[["gcs"]].reset_index().to_csv(os.path.join(LO, "x_mimic_gcs.csv"), index=False)
print("MIMIC stroke stays:", len(ids), "| with all three GCS components in the first 24 h:", len(w))
print("GCS distribution (aggregate):", w.gcs.describe()[["mean", "25%", "50%", "75%"]].round(1).to_dict())
