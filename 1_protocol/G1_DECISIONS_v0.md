# G1 protocol, step 1: key design decisions (proposed, not frozen) — 2026-11-27

The user confirmed G1 ("Yes, keep G1"). These are the choices that shape every number. They are confirmed one by one, then written into the full protocol, which is frozen and hashed before any attainment is computed.

| # | Decision | Proposal | Why |
|---|---|---|---|
| 1 | Population | Adults with spontaneous ICH as the principal diagnosis (MIMIC: ICD I61 / 431; eICU: APACHE "Hemorrhage/hematoma, intracranial"), first ICU stay, ICU stay ≥24 h | Same cohort as p07; under 24 h there is too little glucose data |
| 2 | Time window | **Primary: the first 72 h in ICU.** Secondary: days 0–7 | Data are densest in the first 72 h (median 13 values in MIMIC, 5 in eICU), and it is the acute phase the bundle targets |
| 3 | Target ranges | Without diabetes: 110–140 mg/dL (6.1–7.8 mmol/L). With diabetes: 140–180 mg/dL (7.8–10.0 mmol/L) | The INTERACT3 / ESO 2025 bundle targets |
| 4 | Diabetes status | MIMIC: ICD code **or** HbA1c ≥6.5% **or** insulin/oral agent before admission. eICU: `diagnosis` + `pastHistory` | Codes alone miss undiagnosed diabetes; MIMIC HbA1c lets us check agreement |
| 5 | Main measure | Per patient: **time-weighted % of time in target** (values carried forward up to 6 h; longer gaps excluded). Also: % of patients with ≥50% of time in target | Robust to sicker patients being tested more often (red-team objection 2) |
| 6 | Safety measure | Hypoglycaemia <70 mg/dL (level 1) and <54 mg/dL (level 2): % of patients, and episodes per 100 patient-days **on insulin infusion** | The cost of tight control falls on insulin-treated patients |
| 7 | Hospital variation | eICU hospitals with ≥20 ICH patients (33 hospitals, 1,899 patients); mixed model; median odds ratio | Shows how much of the difference is due to the hospital |
| 8 | What we will not claim | No link between attainment and death or outcome as an effect of the bundle | Descriptive aim only; I-CATCHER answers the effect question |

Sensitivity analyses: lab-only glucose vs including point-of-care; patients with ≥6 checks; apply both targets to everyone; years 2008–13 vs 2014–22 in MIMIC.
Positive controls: patients with diabetes have higher glucose; hypoglycaemia is more frequent on insulin infusion than without.
Pilot: a seeded 10% of patients, counts and data quality only, permanently excluded from the main analysis.
