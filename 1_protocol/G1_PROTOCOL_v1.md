# G1 protocol v1: INTERACT3 glucose-target attainment and hypoglycaemia in US ICUs after intracerebral haemorrhage

- **Status:** written 2026-11-27 after the user approved all 8 design decisions (`G1_DECISIONS_v0.md`). It is frozen by hashing (`G1_PROTOCOL_v1.sha256`) **before any attainment, time-in-range or hypoglycaemia value is computed**. Any later change is an amendment: dated, with its reason, and labelled post hoc if made after results were seen.
- **Design:** retrospective, descriptive, two independent databases.
- **Reporting:** RECORD / STROBE.
- **Data rules:** PhysioNet rows stay on this machine. Scripts print aggregates only, counts under 10 are suppressed, and stderr is discarded. Each script is hashed before it runs.

## 1. Question
In adults with spontaneous ICH treated in US ICUs before the INTERACT3 bundle was published, how much of the early ICU period was glucose inside the INTERACT3 / ESO 2025 target? What did tighter control cost in hypoglycaemia, and how much did hospitals differ?

## 2. Data
| Database | Role | Years | Local files (+ downloads, read as .gz) |
|---|---|---|---|
| eICU-CRD v2.0 | Multicentre analysis and hospital variation | 2014–2015, 174 hospitals | patient, lab, apachePatientResult, apacheApsVar + `diagnosis`, `pastHistory`, `infusionDrug`, `medication` |
| MIMIC-IV v3.1 | Single-centre analysis, era trend, check of the diabetes definition | 2008–2022 | admissions, patients, icustays, diagnoses_icd, labevents, chartevents, d_items, d_labitems + `icu/inputevents` (`hosp/prescriptions` optional) |

NWICU is not used: it has no medication tables, and death flags are unusable (inv01).

## 3. Population (decision 1)
- Adults (≥18 y) with spontaneous ICH as the principal diagnosis:
  - MIMIC: ICD-10 I61* or ICD-9 431, at sequence 1;
  - eICU: APACHE admission diagnosis matching `^Hemorrhage/hematoma[,-] ?intracranial`.
- First ICU stay per patient. Known in-hospital vital status.
- **ICU stay ≥24 h.**
- At least one glucose value in the analysis window. Patients with none are reported as a count; they are not imputed.

## 4. Window (decision 2)
- **Primary:** ICU admission to the earliest of 72 h, ICU discharge or death.
- **Secondary:** the same, to 168 h (day 7).

## 5. Glucose measurements
- **MIMIC:**
  - lab glucose, labevents itemids 50931 (chemistry) and 50809 (blood gas);
  - point-of-care / bedside glucose, chartevents 225664 (finger stick), 220621 (serum), 226537 (whole blood).
- **eICU:** lab `glucose` and `bedside glucose`.
- **Cleaning:**
  - values <10 or >1,500 mg/dL are excluded as implausible;
  - lab and bedside values within 5 minutes of each other: the lab value is kept.

## 6. Diabetes status (decision 4)
- **MIMIC:** diabetes is any of:
  - ICD-10 E10, E11, E13 or ICD-9 250 during the admission;
  - HbA1c (labevents 50852) ≥6.5% during the admission;
  - if `prescriptions` is downloaded, a non-insulin glucose-lowering drug ordered during the admission (metformin, sulfonylurea, DPP-4 inhibitor, SGLT2 inhibitor, GLP-1 receptor agonist, thiazolidinedione).
  - **Clarification of decision 4:** MIMIC has no pre-admission medication list. In-hospital insulin is not used, because it is also given for stress hyperglycaemia.
- **eICU:** diabetes is any of:
  - a `diagnosis` string containing "diabetes";
  - a `pastHistory` path containing "Diabetes" (insulin-dependent, non-insulin-dependent or medication-dependent).
- **Agreement check (MIMIC):** codes vs HbA1c ≥6.5%, reported as kappa.

## 7. Target (decision 3)
- Without diabetes: 110–140 mg/dL inclusive.
- With diabetes: 140–180 mg/dL inclusive.
- Also reported for everyone: time above target, time below target, and time >180 mg/dL.

## 8. Primary measure (decision 5)
**Time-weighted time in range (TIR) for each patient:**
- Each value holds until the next value, for at most 6 h. Time beyond 6 h without a value is "unobserved" and excluded from the denominator.
- TIR = observed time in target ÷ observed time.
- Patients with less than 12 h of observed time are reported separately (sensitivity).

**Summaries:**
- median (IQR) TIR;
- mean TIR with 95% CI, by patient bootstrap (MIMIC) or hospital-cluster bootstrap (eICU), 2,000 resamples, seed 20261127;
- % of patients with TIR ≥50%, with Wilson CI.

Every summary is reported by database and by diabetes status (non-diabetic is the headline group). There is no pooled estimate across databases.

## 9. Safety (decision 6)
- **Hypoglycaemia:** level 1 is <70 mg/dL; level 2 is <54 mg/dL.
- **Episode:** consecutive low values belong to one episode until a value ≥70 mg/dL or a gap ≥2 h.
- **Reported:**
  - % of patients with ≥1 episode;
  - episodes per 100 patient-days, overall and on insulin-infusion days vs other days.
- **Insulin infusion:**
  - MIMIC: inputevents itemid 223258 (Insulin – Regular) given as a continuous rate (non-null rate);
  - eICU: `infusionDrug` drugname containing "insulin" (case-insensitive) with a rate >0.
- **Any insulin:** the infusion definitions above, plus MIMIC inputevents 223257, 223259–223262, 229299, 229619 (subcutaneous/bolus), plus eICU `medication` drugname containing "insulin".
- A patient-day is "on insulin infusion" if an infusion runs during any part of that 24-h ICU day.

## 10. Hospital variation (decision 7)
- **Population:** eICU hospitals with ≥20 eligible ICH patients.
- **Model:** mixed logistic model for TIR ≥50%, with a random hospital intercept. Fixed effects: age, sex, diabetes, APACHE IVa score (apachePatientResult), first-day GCS from apacheApsVar.
- **Reported:** median odds ratio with 95% CI, and a caterpillar plot of hospital estimates (unlabelled).
- **Sensitivity:** threshold of ≥10 patients per hospital.

## 11. Positive controls (run first, in the pilot and the main analysis)
- **PC1:** mean glucose is higher in patients with diabetes than without, in both databases.
- **PC2:** the hypoglycaemia rate per 100 patient-days is higher on insulin-infusion days than on other days.

If either fails in the pilot, the pipeline is checked before anything else. The failure and its fix are logged.

## 12. Pilot (N1c)
- A seeded 10% of eligible patients per database (seed 20261127, by patient id), **permanently excluded** from the main analysis.
- **Pilot outputs:**
  - counts;
  - glucose values per patient;
  - the gap distribution;
  - insulin capture rate;
  - diabetes prevalence and the code–HbA1c agreement;
  - PC1 and PC2;
  - the rough TIR in non-diabetic patients, as a direction and size check only.
- The pilot is reported to the user before the main run.

## 13. Sensitivity analyses
1. Lab-only glucose (no point-of-care).
2. Patients with ≥6 glucose values in 72 h.
3. Both targets applied to everyone (diabetes misclassification).
4. Carry-forward cap of 4 h and 8 h.
5. The 7-day window.
6. MIMIC era: 2008–2013 vs 2014–2022 (the MIMIC anchor year groups 2008–10 and 2011–13 vs later).

## 14. Precision (D2)
- **Non-diabetic ICH:** MIMIC 1,379; eICU about 1,700 (2,275 × the MIMIC non-diabetic share of 0.76; to be counted in the pilot).
- A proportion near 50% has a 95% CI half-width of about ±2.7% in MIMIC and ±2.4% in eICU.
- Hospital variation uses 33 hospitals (1,899 patients).

## 15. Interpretation rules, written now (N1d)
- **High TIR with low hypoglycaemia:** US usual care was already close to the target; adopting the bundle is a small step.
- **Low TIR, or high hypoglycaemia on insulin:** the gap and its safety cost should inform how the bundle is introduced (monitoring intensity, protocol).
- **Either way**, no claim is made that reaching the target changes survival or function.

## 16. Not in scope
- No outcome association: no death or discharge by attainment.
- No causal claims.
- No pooled cross-database estimate.
- No data outside the listed files.
