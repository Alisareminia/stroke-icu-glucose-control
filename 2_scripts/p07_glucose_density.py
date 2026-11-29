#!/usr/bin/env python3
"""p07 (round 7, idea R7-1: INTERACT3 glucose target in US ICUs). COUNTS ONLY.
Does NOT compute target attainment, hypoglycaemia rates or any outcome association (those are the study results).
ICH (principal diagnosis), first ICU stay, adults: MIMIC-IV and eICU (same cohort definitions as p06).
Counts: patients; diabetes known from ICD codes (MIMIC only, local files); glucose measurement density in the
first 72 h and 7 days (lab glucose plus point-of-care values); hospitals with >=20 ICH patients (eICU).
Counts under 10 are written '<10'. Usage: python3 p07_glucose_density.py <out_dir>"""
import os, re, sys, traceback
import pandas as pd

def _h(t, v, tb):
    print("ERROR", t.__name__, "at line", traceback.extract_tb(tb)[-1].lineno)
sys.excepthook = _h
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
DL = os.path.expanduser("~/Downloads"); MIM = os.path.join(DL, "MIMIC-IV"); EIC = os.path.join(DL, "eICU")
CH = 5_000_000
sc = lambda x: "<10" if int(x) < 10 else int(x)
rows = []

def icd_type(code, ver):
    c = str(code).replace(".", "").strip().upper(); v = str(ver).strip()
    if v == "10":
        return "IS" if c.startswith("I63") else "ICH" if c.startswith("I61") else "SAH" if c.startswith("I60") else None
    if c.startswith(("434", "436")) or re.match(r"^433\d1", c): return "IS"
    return "ICH" if c.startswith("431") else "SAH" if c.startswith("430") else None

def density(df, idcol, hcol, ids, label, db):
    out = {}
    for w, (a, b) in {"72h": (0, 72), "7d": (0, 168)}.items():
        x = df[df[hcol].between(a, b) & df[idcol].isin(ids)].groupby(idcol).size().reindex(list(ids), fill_value=0)
        out.update({f"{w}_any": int((x >= 1).sum()), f"{w}_ge3": int((x >= 3).sum()), f"{w}_ge6": int((x >= 6).sum()),
                    f"{w}_median_per_patient": float(x.median())})
    r = {"db": db, "group": label, "patients": len(ids), **out}
    print("  ", db, label, {k: (sc(v) if isinstance(v, int) else v) for k, v in r.items() if k not in ("db", "group")})
    return r

# ---------------- MIMIC ----------------
dx = pd.read_csv(os.path.join(MIM, "diagnoses_icd.csv"), usecols=["hadm_id", "seq_num", "icd_code", "icd_version"], dtype={"icd_code": str, "icd_version": str})
dm = set(dx[((dx.icd_version == "10") & dx.icd_code.str.match(r"^E1[01345]", na=False)) | ((dx.icd_version == "9") & dx.icd_code.str.match(r"^250", na=False))].hadm_id)
d1 = dx[(pd.to_numeric(dx.seq_num, errors="coerce") == 1) & dx.icd_code.str.match(r"^(I61|431)", na=False)].copy()
d1["g"] = [icd_type(c, v) for c, v in zip(d1.icd_code, d1.icd_version)]
prin = d1[d1.g == "ICH"].drop_duplicates("hadm_id").set_index("hadm_id").g
st = pd.read_csv(os.path.join(MIM, "icustays.csv"), parse_dates=["intime"])
ad = pd.read_csv(os.path.join(MIM, "admissions.csv"), usecols=["hadm_id", "hospital_expire_flag", "admittime"], parse_dates=["admittime"])
pt = pd.read_csv(os.path.join(MIM, "patients.csv"), usecols=["subject_id", "anchor_age", "anchor_year_group"])
m = st[st.hadm_id.isin(prin.index)].sort_values("intime").groupby("subject_id").head(1).merge(ad, on="hadm_id").merge(pt, on="subject_id")
m = m[(m.anchor_age >= 18) & m.hospital_expire_flag.notna()].copy(); m["dm"] = m.hadm_id.isin(dm)
print("MIMIC ICH cohort", len(m), "| diabetes code", sc(m.dm.sum()), "| no diabetes code", sc((~m.dm).sum()))
print("   by anchor year group:", {k: sc(v) for k, v in m.anchor_year_group.value_counts().sort_index().items()})
H = set(m.hadm_id.astype("int64")); S = set(m.stay_id.astype("int64"))
it_h = m.set_index("hadm_id").intime; it_s = m.set_index("stay_id").intime
parts = []
for ch in pd.read_csv(os.path.join(MIM, "labevents.csv"), usecols=["hadm_id", "itemid", "charttime"], chunksize=CH, dtype={"hadm_id": "float64"}):
    ch = ch[ch.itemid.isin([50931, 50809]) & ch.hadm_id.isin(H)]
    if len(ch): parts.append(ch)
lab = pd.concat(parts); lab["h"] = (pd.to_datetime(lab.charttime) - lab.hadm_id.map(it_h)).dt.total_seconds() / 3600
parts = []
for ch in pd.read_csv(os.path.join(MIM, "chartevents.csv"), usecols=["stay_id", "itemid", "charttime"], chunksize=CH, dtype={"stay_id": "float64"}):
    ch = ch[ch.itemid.isin([225664, 220621, 226537]) & ch.stay_id.isin(S)]
    if len(ch): parts.append(ch)
poc = pd.concat(parts); poc["h"] = (pd.to_datetime(poc.charttime) - poc.stay_id.map(it_s)).dt.total_seconds() / 3600
poc["hadm_id"] = poc.stay_id.map(m.set_index("stay_id").hadm_id)
allg = pd.concat([lab[["hadm_id", "h"]], poc[["hadm_id", "h"]]])
print("MIMIC glucose rows: lab", len(lab), "| bedside/chart", len(poc))
for lab_, ids in [("ICH all", H), ("ICH no diabetes code", set(m[~m.dm].hadm_id)), ("ICH diabetes code", set(m[m.dm].hadm_id))]:
    rows.append(density(allg, "hadm_id", "h", ids, lab_, "MIMIC"))

# ---------------- eICU ----------------
p = pd.read_csv(os.path.join(EIC, "patient.csv"), low_memory=False)
p = p[p.apacheadmissiondx.fillna("").str.contains("^Hemorrhage/hematoma[,-] ?intracranial", regex=True)]
s = p[p.unitvisitnumber == 1].sort_values(["uniquepid", "hospitaldischargeyear", "patienthealthsystemstayid"]).groupby("uniquepid").head(1)
s = s[s.hospitaldischargestatus.isin(["Alive", "Expired"])].copy()
hosp = s.groupby("hospitalid").size()
print("eICU ICH cohort", len(s), "| hospitals", s.hospitalid.nunique(), "| hospitals with >=20 ICH patients", sc((hosp >= 20).sum()),
      "| patients in those hospitals", sc(hosp[hosp >= 20].sum()), "| hospitals with >=10", sc((hosp >= 10).sum()))
U = set(s.patientunitstayid); parts = []
for ch in pd.read_csv(os.path.join(EIC, "lab.csv"), usecols=["patientunitstayid", "labname", "labresultoffset"], chunksize=CH):
    ch = ch[ch.labname.isin(["glucose", "bedside glucose"]) & ch.patientunitstayid.isin(U)]
    if len(ch): parts.append(ch)
el = pd.concat(parts); el["h"] = el.labresultoffset / 60
print("eICU glucose rows:", {k: v for k, v in el.labname.value_counts().items()})
rows.append(density(el, "patientunitstayid", "h", U, "ICH all", "eICU"))
pd.DataFrame(rows).to_csv(os.path.join(OUT, "p07_glucose_density.csv"), index=False)
print("saved counts")
