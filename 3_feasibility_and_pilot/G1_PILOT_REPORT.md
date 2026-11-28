# G1 10% pilot report (2026-11-27)
Scripts: `scripts/g1_s1_extract.py` and `scripts/g1_s2_pilot.py` (hashes in `feasibility/g1_s1.sha256` and `g1_s2.sha256`). Protocol v1 is frozen (4dfa70f2…). The pilot patients (MIMIC 151, eICU 180; seed 20261127) are permanently excluded from the main analysis.

## Cohorts (protocol §3)
- **MIMIC:** 1,509 ICH patients with an ICU stay ≥24 h. Diabetes 394 (26%): ICD 374, HbA1c ≥6.5% 152, non-insulin drug 44.
- **eICU:** 1,800 patients in 92 hospitals. Diabetes 381 (21%): diagnosis 140, past history 351.
- Any insulin: MIMIC 574 (38%); eICU 594 medication orders. **Insulin infusion: MIMIC 54 (3.6%), eICU 87 (4.8%).**

## Pilot checks
| Check | MIMIC | eICU | Verdict |
|---|---|---|---|
| Glucose values per patient, 72 h, median (IQR) | 11 (7–14) | 7 (3–13) | OK |
| Patients with ≥6 values | 78% | 56% | eICU sparser |
| Median gap between values | 5.7 h | 5.8 h | Close to the 6-h cap; the 4-h and 8-h sensitivity analyses matter |
| Median observed hours (of up to 72) | 51 | 29 | eICU: much unobserved time |
| Diabetes code vs HbA1c, kappa (MIMIC, n = 81) | 0.52 | — | Moderate; the misclassification sensitivity matters |
| **PC1:** mean glucose with vs without diabetes | 175 vs 125 | 159 vs 124 | **Pass** |
| **PC2:** hypoglycaemia on infusion days vs other days | 1 infusion patient-day | 11 infusion patient-days | **Not testable**: too few infusion days (0 episodes) |
| Hypoglycaemia <70 / <54, % of patients | 3.3 / 0.7 | 4.0 / 1.2 | Rare (counts <10 in the pilot) |
| Rough TIR, non-diabetic, median (IQR) | 44.5% (25–63) | 39.9% (9–63) | Direction check only |
| Non-diabetic patients with TIR ≥50% | 41% | 41% | Consistent across databases |

## Pilot verdict (N1c)
- **The attainment aim works.** There are enough values and both databases agree: about 40% of non-diabetic ICH patients spend at least half of the first 72 h in the INTERACT3 range. This matches the prior that the target is hard to reach (INTERACT3 process evaluation), and it is an informative result (N1d).
- **The safety aim, as written, fails.** Insulin infusions are too rare for an infusion-day analysis. Amendment 5 (any-insulin days) is proposed.
- Hypoglycaemia is rare: about 3–4% of patients, so about 45 MIMIC and 65 eICU patients expected in the main cohorts. That is enough for a prevalence estimate (CI about ±1%), not for a detailed safety model.
