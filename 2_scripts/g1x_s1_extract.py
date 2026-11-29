#!/usr/bin/env python3
"""G1-X step 1 (G1X protocol v1; all stroke types IS/ICH/SAH): build the ICH cohorts and save row-level extracts LOCALLY ONLY
(local_only/, never shared). Prints counts only (counts under 10 suppressed). No glucose summary, attainment or
hypoglycaemia is computed here. Usage: python3 g1_s1_extract.py <project_dir>"""
import os, re, sys, traceback
import numpy as np
import pandas as pd

def _h(t, v, tb):
    print("ERROR", t.__name__, "at line", traceback.extract_tb(tb)[-1].lineno)
sys.excepthook = _h
PRJ = sys.argv[1]; LO = os.path.join(PRJ, "local_only"); os.makedirs(LO, exist_ok=True)
DL = os.path.expanduser("~/Downloads"); MIM = os.path.join(DL, "MIMIC-IV"); EIC = os.path.join(DL, "eICU")
CH = 5_000_000; SEED = 20261127
sc = lambda x: "<10" if int(x) < 10 else int(x)
NONINS = r"metformin|glipizide|glyburide|glimepiride|sitagliptin|saxagliptin|linagliptin|alogliptin|empagliflozin|dapagliflozin|canagliflozin|ertugliflozin|liraglutide|semaglutide|dulaglutide|exenatide|tirzepatide|pioglitazone|rosiglitazone"

def pilot_split(ids, label):
    ids = np.array(sorted(ids)); rng = np.random.RandomState(SEED); perm = rng.permutation(len(ids))
    k = int(round(0.10 * len(ids))); pil = set(ids[perm[:k]].tolist())
    pd.Series(sorted(pil)).to_csv(os.path.join(LO, f"pilot_ids_{label}.csv"), index=False, header=["id"])
    print(f"   {label}: pilot {len(pil)} of {len(ids)} (seed {SEED})")
    return pil

# ---------------- MIMIC ----------------
dx = pd.read_csv(os.path.join(MIM, "diagnoses_icd.csv"), usecols=["hadm_id", "seq_num", "icd_code", "icd_version"], dtype={"icd_code": str, "icd_version": str})
dx["seq_num"] = pd.to_numeric(dx.seq_num, errors="coerce")
def icd_type(code, ver):
    c_ = str(code).replace(".", "").strip().upper(); v_ = str(ver).strip()
    if v_ == "10":
        return "IS" if c_.startswith("I63") else "ICH" if c_.startswith("I61") else "SAH" if c_.startswith("I60") else None
    if c_.startswith(("434", "436")) or re.match(r"^433\d1", c_): return "IS"
    return "ICH" if c_.startswith("431") else "SAH" if c_.startswith("430") else None
d1 = dx[(dx.seq_num == 1) & dx.icd_code.str.match(r"^(I6[013]|43[0146])", na=False)].copy()
d1["g"] = [icd_type(a, b) for a, b in zip(d1.icd_code, d1.icd_version)]
prin = d1[d1.g.notna()].drop_duplicates("hadm_id").set_index("hadm_id").g
ich = set(prin.index)
dm_icd = set(dx[((dx.icd_version == "10") & dx.icd_code.str.match(r"^E1[013]", na=False)) | ((dx.icd_version == "9") & dx.icd_code.str.startswith("250", na=False))].hadm_id)
st = pd.read_csv(os.path.join(MIM, "icustays.csv"), parse_dates=["intime", "outtime"])
ad = pd.read_csv(os.path.join(MIM, "admissions.csv"), usecols=["hadm_id", "hospital_expire_flag", "deathtime"], parse_dates=["deathtime"])
pt = pd.read_csv(os.path.join(MIM, "patients.csv"), usecols=["subject_id", "anchor_age", "anchor_year_group", "gender"])
m = st[st.hadm_id.isin(ich)].sort_values("intime").groupby("subject_id").head(1).merge(ad, on="hadm_id").merge(pt, on="subject_id")
n0 = len(m); m = m[(m.anchor_age >= 18) & m.hospital_expire_flag.notna()]
m["los_h"] = (m.outtime - m.intime).dt.total_seconds() / 3600
n1 = len(m); m = m[m.los_h >= 24].copy()
m["dm_icd"] = m.hadm_id.isin(dm_icd); m["g"] = m.hadm_id.map(prin)
print("MIMIC stroke first ICU stays", n0, "| adults with known status", n1, "| ICU >=24 h", len(m))
H = set(m.hadm_id.astype("int64")); S = set(m.stay_id.astype("int64"))
parts = []
for ch in pd.read_csv(os.path.join(MIM, "labevents.csv"), usecols=["hadm_id", "itemid", "charttime", "valuenum"], chunksize=CH, dtype={"hadm_id": "float64"}):
    ch = ch[ch.itemid.isin([50931, 50809, 50852]) & ch.hadm_id.isin(H) & ch.valuenum.notna()]
    if len(ch): parts.append(ch)
lab = pd.concat(parts)
a1c = lab[lab.itemid == 50852].groupby("hadm_id").valuenum.max()
m["a1c_max"] = m.hadm_id.map(a1c)
lab[lab.itemid != 50852].assign(src="lab").to_csv(os.path.join(LO, "x_mimic_glucose_lab.csv"), index=False)
print("   lab glucose rows", int((lab.itemid != 50852).sum()), "| patients with HbA1c", sc(a1c.size))
parts = []
for ch in pd.read_csv(os.path.join(MIM, "chartevents.csv"), usecols=["stay_id", "itemid", "charttime", "valuenum"], chunksize=CH, dtype={"stay_id": "float64"}):
    ch = ch[ch.itemid.isin([225664, 220621, 226537]) & ch.stay_id.isin(S) & ch.valuenum.notna()]
    if len(ch): parts.append(ch)
poc = pd.concat(parts); poc.assign(src="poc").to_csv(os.path.join(LO, "x_mimic_glucose_poc.csv"), index=False)
print("   bedside glucose rows", len(poc))
INS = [223257, 223258, 223259, 223260, 223261, 223262, 229299, 229619]
parts = []
for ch in pd.read_csv(os.path.join(DL, "MIMIC-IV", "inputevents.csv"), usecols=["stay_id", "itemid", "starttime", "endtime", "amount", "rate", "ordercategoryname"], chunksize=CH, dtype={"stay_id": "float64"}):
    ch = ch[ch.itemid.isin(INS) & ch.stay_id.isin(S)]
    if len(ch): parts.append(ch)
ins = pd.concat(parts); ins.to_csv(os.path.join(LO, "x_mimic_insulin.csv"), index=False)
print("   insulin rows", len(ins), "| stays with any insulin", sc(ins.stay_id.nunique()),
      "| stays with regular insulin at a rate", sc(ins[(ins.itemid == 223258) & ins.rate.notna()].stay_id.nunique()))
parts = []
for ch in pd.read_csv(os.path.join(DL, "MIMIC-IV", "prescriptions.csv"), usecols=["hadm_id", "drug"], chunksize=CH, dtype={"hadm_id": "float64", "drug": str}):
    ch = ch[ch.hadm_id.isin(H) & ch.drug.str.contains(NONINS, case=False, na=False)]
    if len(ch): parts.append(ch)
rx = set(pd.concat(parts).hadm_id) if parts else set()
m["dm_rx"] = m.hadm_id.isin(rx); m["dm_a1c"] = m.a1c_max >= 6.5
m["dm"] = m.dm_icd | m.dm_rx | m.dm_a1c
print("   diabetes: ICD", sc(m.dm_icd.sum()), "| HbA1c>=6.5", sc(m.dm_a1c.sum()), "| non-insulin drug", sc(m.dm_rx.sum()), "| any", sc(m.dm.sum()), "of", len(m))
m[["g", "subject_id", "hadm_id", "stay_id", "intime", "outtime", "deathtime", "hospital_expire_flag", "anchor_age", "gender", "anchor_year_group", "los_h", "a1c_max", "dm_icd", "dm_a1c", "dm_rx", "dm"]].to_csv(os.path.join(LO, "x_mimic_cohort.csv"), index=False)
for g_ in ["IS", "SAH"]: pilot_split(m[m.g == g_].stay_id.astype("int64"), "MIMIC_" + g_)
print("   by type", {k: int(v) for k, v in m.g.value_counts().items()})

# ---------------- eICU ----------------
p = pd.read_csv(os.path.join(EIC, "patient.csv"), low_memory=False)
GROUPS = {"IS": "^CVA, cerebrovascular accident/stroke", "ICH": "^Hemorrhage/hematoma[,-] ?intracranial", "SAH": "^Subarachnoid hemorrhage/intracranial aneurysm"}
p["g"] = None
for k_, v_ in GROUPS.items(): p.loc[p.apacheadmissiondx.fillna("").str.contains(v_, regex=True), "g"] = k_
p = p[p.g.notna()]
s = p[p.unitvisitnumber == 1].sort_values(["uniquepid", "hospitaldischargeyear", "patienthealthsystemstayid"]).groupby("uniquepid").head(1)
n0 = len(s); s = s[s.hospitaldischargestatus.isin(["Alive", "Expired"])].copy()
s["age_n"] = pd.to_numeric(s.age.replace("> 89", "90"), errors="coerce"); s = s[s.age_n >= 18]
n1 = len(s); s = s[s.unitdischargeoffset >= 24 * 60].copy()
print("eICU stroke first unit stays", n0, "| adults with known status", n1, "| ICU >=24 h", len(s), "| hospitals", s.hospitalid.nunique())
U = set(s.patientunitstayid)
dg = pd.read_csv(os.path.join(EIC, "diagnosis.csv"), usecols=["patientunitstayid", "diagnosisstring"])
dg = dg[dg.patientunitstayid.isin(U)]
dm_dg = set(dg[dg.diagnosisstring.str.contains("diabetes", case=False, na=False) & ~dg.diagnosisstring.str.contains("insipidus", case=False, na=False)].patientunitstayid)
ph = pd.read_csv(os.path.join(EIC, "pastHistory.csv"), usecols=["patientunitstayid", "pasthistorypath"])
ph = ph[ph.patientunitstayid.isin(U)]
dm_ph = set(ph[ph.pasthistorypath.str.contains("diabetes", case=False, na=False) & ~ph.pasthistorypath.str.contains("insipidus", case=False, na=False)].patientunitstayid)
s["dm_dx"] = s.patientunitstayid.isin(dm_dg); s["dm_ph"] = s.patientunitstayid.isin(dm_ph); s["dm"] = s.dm_dx | s.dm_ph
print("   diabetes: diagnosis", sc(s.dm_dx.sum()), "| past history", sc(s.dm_ph.sum()), "| any", sc(s.dm.sum()), "of", len(s))
parts = []
for ch in pd.read_csv(os.path.join(EIC, "lab.csv"), usecols=["patientunitstayid", "labname", "labresultoffset", "labresult"], chunksize=CH):
    ch = ch[ch.labname.isin(["glucose", "bedside glucose"]) & ch.patientunitstayid.isin(U) & ch.labresult.notna()]
    if len(ch): parts.append(ch)
el = pd.concat(parts); el.to_csv(os.path.join(LO, "x_eicu_glucose.csv"), index=False)
print("   glucose rows", {k: int(v) for k, v in el.labname.value_counts().items()})
inf = pd.read_csv(os.path.join(EIC, "infusionDrug.csv"), usecols=["patientunitstayid", "infusionoffset", "drugname", "drugrate", "infusionrate"], low_memory=False)
inf = inf[inf.patientunitstayid.isin(U) & inf.drugname.str.contains("insulin", case=False, na=False)].copy()
inf["pos"] = (pd.to_numeric(inf.drugrate, errors="coerce") > 0) | (pd.to_numeric(inf.infusionrate, errors="coerce") > 0)
inf.to_csv(os.path.join(LO, "x_eicu_insulin_infusion.csv"), index=False)
med = pd.read_csv(os.path.join(EIC, "medication.csv"), usecols=["patientunitstayid", "drugstartoffset", "drugstopoffset", "drugname", "routeadmin", "drugordercancelled"], low_memory=False)
med = med[med.patientunitstayid.isin(U) & med.drugname.str.contains("insulin", case=False, na=False)]
med.to_csv(os.path.join(LO, "x_eicu_insulin_med.csv"), index=False)
print("   stays with insulin infusion (positive rate)", sc(inf[inf.pos].patientunitstayid.nunique()), "| with insulin medication orders", sc(med.patientunitstayid.nunique()))
ar = pd.read_csv(os.path.join(EIC, "apachePatientResult.csv"), usecols=["patientunitstayid", "apacheversion", "apachescore"])
ar = ar[(ar.apacheversion == "IVa") & ar.patientunitstayid.isin(U)].drop_duplicates("patientunitstayid").set_index("patientunitstayid").apachescore
s["apache"] = s.patientunitstayid.map(ar)
s[["g", "patientunitstayid", "uniquepid", "hospitalid", "age_n", "gender", "unitdischargeoffset", "hospitaldischargestatus", "dm_dx", "dm_ph", "dm", "apache"]].to_csv(os.path.join(LO, "x_eicu_cohort.csv"), index=False)
for g_ in ["IS", "SAH"]: pilot_split(s[s.g == g_].patientunitstayid, "eICU_" + g_)
print("   by type", {k: int(v) for k, v in s.g.value_counts().items()})
print("saved local extracts")
