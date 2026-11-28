# G1-X main results: glucose control against the ADA 2026 hospital standard, all stroke types (2026-11-27)
- **Protocol:** G1X v1 (1666dfe2…), frozen before analysis.
- **Amendments:** X1 (cohort counting) before analysis; X2 (PC3) after the pilot, before the main run.
- **Patients:** pilot patients excluded.
  - MIMIC: IS 1,882; ICH 1,323; SAH 710.
  - eICU: IS 3,599; ICH 1,567; SAH 419.
- **Scripts:** `g1x_s2_analysis.py` (hash in `feasibility/g1x_s2_main.sha256`).
- **Uncertainty:** 95% CIs by patient bootstrap (MIMIC) or hospital-cluster bootstrap (eICU) for time fractions; Wilson for proportions; exact Poisson for rates.

## Positive controls
- **PC1** (higher glucose with diabetes) passes in all 6 database × stroke-type groups.
- **PC3 (X2)** (more insulin with diabetes) passes in all 6: 48–58% vs 12–29%.

## 1. Hyperglycaemia exposure, first 72 h (all patients)
| | IS | ICH | SAH |
|---|---|---|---|
| MIMIC: % of time >180 mg/dL | 16.4 (15.1–17.8) | 15.5 (13.9–17.0) | 12.6 (10.8–14.5) |
| eICU: % of time >180 mg/dL | 16.7 (14.9–18.6) | 14.4 (12.1–16.6) | 13.3 (10.0–16.9) |
| MIMIC / eICU: % of patients with persistent hyperglycaemia (2 values ≥180 within 12 h) | 23.1 / 20.3 | 24.2 / 19.5 | 18.9 / 18.4 |

- **Without diabetes:** 4–7.5% of time >180.
- **With diabetes:** 32–42% of time >180, and 51–67% of patients had persistent hyperglycaemia.

## 2. Treatment response to persistent hyperglycaemia (ADA 16.4a: insulin "should be initiated … at a threshold of ≥180 mg/dL")
**Insulin-naive patients with persistent hyperglycaemia who received insulin**, % (95% CI):

| Database, stroke type | Within 6 h | Within 24 h |
|---|---|---|
| MIMIC IS (n = 290) | 25.5 (20.8–30.8) | **36.2 (30.9–41.9)** |
| MIMIC ICH (n = 187) | 39.6 (32.8–46.7) | **48.7 (41.6–55.8)** |
| MIMIC SAH (n = 91) | 39.6 (30.1–49.8) | **60.4 (50.2–69.9)** |
| eICU IS (n = 398) | 17.1 (13.7–21.1) | **26.4 (22.3–30.9)** |
| eICU ICH (n = 164) | 17.1 (12.1–23.6) | **28.0 (21.7–35.4)** |
| eICU SAH (n = 45) | 28.9 (17.7–43.4) | **44.4 (30.9–58.8)** |

- 32–46% of patients with persistent hyperglycaemia were already on insulin before time zero, so they are excluded above by design.
- **Diabetic ischaemic stroke in eICU:** only 24.3% (19.7–29.6) received insulin within 24 h.
- **MIMIC era**, % with insulin within 6 h, 2008–2013 vs 2014–2022:
  - IS: 42 vs 19;
  - ICH: 58 vs 30;
  - SAH: 45 vs 37.
- Treatment of persistent hyperglycaemia became **less** frequent after 2014.
- **Caveats:**
  - eICU uses insulin **order** start times, so its numbers are an upper bound for insulin given.
  - MIMIC captures ICU administrations only.
  - Clinicians may deliberately tolerate 180–200 mg/dL. A threshold sensitivity analysis (≥200 or ≥250) was **not prespecified**; if added, it must be labelled post hoc.

## 3. Hypoglycaemia, first 72 h
| | IS | ICH | SAH |
|---|---|---|---|
| MIMIC <70 / <54, % of patients | 6.9 / 1.3 | 4.8 / 1.1 | 3.8 / 1.1 |
| eICU <70 / <54, % of patients | 5.1 / 1.3 | 3.8 / 1.1 | 2.6 / 0.5 |

- Diabetic patients have more hypoglycaemia (eICU IS 9.2%; MIMIC SAH 10.5%).
- **Lab-only sensitivity:** the <70 rate falls to 0.7–1.9% of patients. **Most recorded lows are bedside values without a matching lab low.** Together with G1's finding (most lows happen without recent insulin), this points to meter artefact or unconfirmed lows. It is exploratory.

## 4. After insulin starts
Time in the ADA ICU goal (140–180 mg/dL) after the first insulin: 24–43% across groups.

## 5. Hospital variation (eICU IS, insulin within 6 h)
- Only **10 hospitals** have ≥10 eligible patients (172 patients); fewer than 5 hospitals have ≥20.
- Adjusted MOR 22.3, 95% CI 5.6–276; raw hospital range 0–67%.
- **Too few clusters for a reliable estimate.** Report as "suggests wide variation; underpowered", not as a finding.

## 6. Sensitivity analyses (all patients)
- **Stable:** time >180 (12–20%) and the insulin response are stable across:
  - carry-forward caps;
  - the 7-day window;
  - the 24-h persistence definition.
- **Depends on measurement density:** persistent hyperglycaemia is 4–9% with lab values only and 23–36% with ≥6 values. Persistence is detected through frequent bedside checks.

## 7. Interpretation (protocol §9)
- **Consistent across 3 stroke types and 2 databases:**
  - about 1 in 5 stroke ICU patients had persistent hyperglycaemia ≥180 mg/dL;
  - **most of them did not start insulin within 24 h** (26–60%, lowest in eICU ischaemic stroke and ICH);
  - treatment became less frequent after 2014 in MIMIC.
- **This is a guideline-anchored treatment gap**, measured against ADA 16.4a.
- Hypoglycaemia was uncommon, and was mostly bedside-only and not insulin-related.
- **No outcome claims.**

## 8. POST HOC checks X3–X5: the "treatment gap" does NOT hold (insulin exposure was under-captured)
**X3, threshold.** At ≥200 and ≥250 mg/dL the 24-h insulin response barely changed (MIMIC IS 33% and 31%; eICU IS 27% and 32%). That is implausible for real practice, and it prompted the capture checks below.

**X4, MIMIC capture.**
- 93% of "untreated" patients (IS, ICH and SAH alike) had an insulin **order** (`prescriptions`) in days 0–4.
- With orders added:
  - **70–87%** of persistent-hyperglycaemia patients were already on insulin orders before time zero;
  - among the rest, **77–95%** had an order within 24 h (IS 86%, ICH 80%, SAH 95%);
  - the 2008–13 vs 2014–22 "decline" disappears (IS 91 vs 84%; ICH 84 vs 77%; SAH 93 vs 96%).
- **ICU `inputevents` misses most subcutaneous / sliding-scale insulin.**

**X5, eICU completeness.**
- 39 of 160 hospitals have **no** `medication` rows for stroke stays (overall coverage 82% of stays).
- Restricted to the 115 hospitals with ≥80% coverage, the 24-h response rises to IS 37.8%, ICH 39.8% and SAH 54.1%.
- The rest of the gap may still be incomplete order capture.

**Verdict:**
- **Primary 2 (insulin response) is not valid** in either database because insulin exposure is misclassified. The treatment-gap headline is **withdrawn**.
- The same limitation affects every insulin-based G1 analysis in MIMIC:
  - PC2;
  - hypoglycaemia on vs off insulin;
  - "most lows without recent insulin".
- Those must be withdrawn or rerun with complete administration data (MIMIC `hosp/emar`, not downloaded).

**What still stands:**
- glucose exposure (time >180, time in range, persistent hyperglycaemia prevalence) in both databases and all stroke types;
- hypoglycaemia prevalence, with the bedside-vs-lab caveat;
- G1's INTERACT3 time-in-range results.
