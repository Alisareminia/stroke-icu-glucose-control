# G1-X protocol v1: glucose control against guideline standards across all stroke types in US ICUs (extension of G1)
- **Status:** written 2026-11-27 after the user's decision "Extend to all strokes". It is frozen by hash (`G1X_PROTOCOL_v1.sha256`) **before any ischaemic-stroke or SAH glucose value is analysed**.
- **What carries over from G1:** ICH results stay as already computed under G1 protocol v1 (4dfa70f2…, amendments 1–8). G1 methods are reused unchanged unless stated: glucose sources, cleaning, carry-forward (6 h cap), hypoglycaemia episode rule, insulin extraction, data rules.
- **Reporting:** RECORD / STROBE. Aggregates only; counts under 10 suppressed.

## 1. Question
In US ICU patients with ischaemic stroke (IS), ICH or SAH before 2023:
- How often was glucose above the guideline insulin threshold?
- How often was persistent hyperglycaemia treated with insulin?
- How often did hypoglycaemia occur?
- How do the three stroke types differ?

## 2. Standards (verified sources only)
| Standard | Source (verified full text) | Used for |
|---|---|---|
| Insulin "should be initiated or intensified for treatment of persistent hyperglycemia starting at a threshold of ≥180 mg/dL"; for critically ill individuals, "a glycemic goal of 140–180 mg/dL" once therapy starts | ADA Standards of Care 2026, section 16, recommendations 16.4a and 16.5a (Diabetes Care, PMID 41358892, PMC12690180) | All stroke types |
| Hypoglycaemia <70 mg/dL; level 2 <54 mg/dL | ADA 2026 section 16 | All stroke types |
| INTERACT3 bundle target (110–140 / 140–180) | ESO/EANS 2025 ICH guideline (PMC12098356), as in G1 | ICH only (already reported) |

- **AIS:** the AHA guideline's "140–180 mg/dL" sentence (2019 and 2026) could not be read automatically because ahajournals.org shows a bot check. It is cited in the discussion only after the user confirms the wording from the page.
- **SAH:** the AHA 2023 aSAH guideline is likewise not verified. SAH is analysed against the ADA standard only.

## 3. Population
- Adults with principal-diagnosis IS, ICH or SAH; first ICU stay; ICU stay ≥24 h; known in-hospital vital status. Definitions are as in p06/inv01:
  - MIMIC ICD: I63 / 433x1, 434, 436; I61 / 431; I60 / 430;
  - eICU APACHE groups: "CVA, cerebrovascular accident/stroke"; "Hemorrhage/hematoma, intracranial"; "Subarachnoid hemorrhage/intracranial aneurysm".
- **Pilot:** a new seeded 10% (seed 20261127) is drawn separately for IS and SAH in each database and permanently excluded. ICH uses the G1 pilot exclusion.
- **Diabetes:** as in G1 §6 with amendment 1. ICD codes, HbA1c and non-insulin drugs in MIMIC; diagnosis and past history in eICU, excluding "insipidus".

## 4. Window
- **Primary:** the first 72 h of ICU.
- **Secondary:** 7 days.

## 5. Measures
**Primary 1: hyperglycaemia exposure.** Time-weighted % of observed time with glucose >180 mg/dL, per patient. Summaries:
- mean, with bootstrap CI (patients in MIMIC, hospitals in eICU);
- % of patients with any time >180.

**Primary 2: persistent hyperglycaemia and the insulin response (ADA 16.4a).**
- *Persistent hyperglycaemia:* two glucose values ≥180 mg/dL within 12 h. Time zero is the second value.
- *Reported:*
  - % of patients with persistent hyperglycaemia;
  - among those patients who had no insulin before time zero, % who received insulin within 6 h, and within 24 h.
- *Insulin:* any insulin as in G1 amendment 5/6.
  - eICU uses order start times, so its numbers are an upper bound for insulin given.

**Primary 3: hypoglycaemia.** % of patients <70 and <54, and episodes per 100 patient-days (G1 episode rule).

**Secondary:**
- time-weighted % of time in 70–180 mg/dL;
- time in the ADA ICU goal of 140–180 among patients after insulin starts;
- all measures by diabetes status;
- in eICU, IS hospital variation in the insulin response (hospitals with ≥20 eligible patients; mixed model; MOR), using the validated `glmm_ri.py`.

**Comparisons across stroke types:** descriptive, with CIs. No significance testing is used to rank types.

## 6. Positive controls (in the pilot, then the main analysis)
- **PC1:** mean glucose is higher with diabetes than without, in every stroke type.
- **PC3 (new, replaces the failed PC2):** among patients with persistent hyperglycaemia, insulin within 24 h is more common in patients with diabetes than without.
  - This is a well-known practice pattern, and it checks that the insulin data link correctly to glucose times.

If PC1 or PC3 fails in the pilot, the pipeline is checked first. The fix is logged.

## 7. Sensitivity analyses
1. Lab-only glucose.
2. Patients with ≥6 glucose values.
3. Carry-forward cap of 4 h and 8 h.
4. 7-day window.
5. Persistent hyperglycaemia defined as two values ≥180 within 24 h.
6. MIMIC era: 2008–2013 vs 2014–2022.

## 8. Precision (counts already known from inv01, before exclusions)
- **IS:** MIMIC 2,384 and eICU 5,577 patients.
- **SAH:** MIMIC 850 and eICU 661 patients.
- The ICU ≥24 h rule reduces these.
- Proportions will have 95% CI half-widths of about ±2–4% (IS) and ±4–5% (SAH).

## 9. Interpretation rules, written now
- **Results by stroke type:** describe US practice against the ADA standard. Low insulin response to persistent hyperglycaemia would identify a treatment gap. Frequent hypoglycaemia without insulin would identify a non-insulin safety signal.
- **Causation:** none claimed. There is no outcome association and no claim that meeting the standard improves outcomes.

## 10. Not in scope
- Outcome associations.
- Causal claims.
- Pooled estimates across databases.
