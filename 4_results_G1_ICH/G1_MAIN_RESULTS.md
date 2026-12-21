# G1 main results (2026-11-27)
- **Protocol:** v1, frozen (4dfa70f2…), with amendments 1–7, all logged before the main run (amendment 5 after the pilot, approved by the user).
- **Scripts:** `g1_s3_main.py` and `glmm_ri.py` (hashes in `feasibility/g1_s3.sha256`).
- **Patients:** pilot patients excluded. MIMIC 1,358 (1,336 with glucose in 72 h); eICU 1,620 in 90 hospitals (1,585 with glucose).

## 1. Attainment of the INTERACT3 target, first 72 h (primary)
| | MIMIC, no diabetes (n = 987) | eICU, no diabetes (n = 1,245) | MIMIC, diabetes (n = 349) | eICU, diabetes (n = 340) |
|---|---|---|---|---|
| Time in target, mean (95% CI) | **38.6% (36.9–40.3)** | **40.9% (38.9–42.8)** | 29.0% (26.5–31.4) | 29.2% (26.7–31.7) |
| Time in target, median (IQR) | 37.1% (16.7–58.0) | 39.5% (11.0–63.7) | 25.6% (12.6–42.8) | 28.6% (8.3–46.7) |
| Patients in target ≥50% of the time | **35.4% (32.4–38.4)** | **42.3% (39.6–45.1)** | 18.6% (14.9–23.0) | 22.1% (18.0–26.8) |
| Time **above** target, median | 14.8% | 11.2% | 34.9% | 22.3% |
| Time **below** target, median | 29.4% | 23.5% | 22.6% | 32.5% |
| Time >180 mg/dL, mean | 5.1% | 5.5% | 38.8% | 31.4% |

eICU CIs use a hospital-cluster bootstrap; MIMIC CIs use a patient bootstrap (2,000 resamples).

**Key point for interpretation:**
- In patients without diabetes, most out-of-target time is **below 110 mg/dL**, which is mostly normal glucose. Real hyperglycaemia is uncommon (about 5% of time >180).
- In patients with diabetes, the gap is mainly **hyperglycaemia** (31–39% of time >180).
- A reviewer will say time below 110 is not a failure of care. The paper must therefore report time above target, time in target and time below 70 separately, rather than leading with "TIR 39%".

## 2. Sensitivity analyses (patients without diabetes)
Time in target stays at 37–42% in every analysis:
- lab-only values;
- patients with ≥6 values;
- carry-forward cap of 4 h or 8 h;
- the 7-day window;
- patients observed ≥12 h.

**MIMIC era:**
- 2008–2013: 40.9%, with more time above target (median 23.7%).
- 2014–2022: 37.2%, with more time below target (median 39.9%).
- Practice moved toward lower glucose over time.

## 3. Hypoglycaemia (safety; amendment 5)
| | MIMIC | eICU |
|---|---|---|
| Patients with <70 mg/dL | 4.9% (3.8–6.2) | 3.8% (3.0–4.9) |
| Patients with <54 mg/dL | 1.0% (0.6–1.8) | 1.1% (0.7–1.7) |
| <70 episodes per 100 patient-days: any-insulin days vs other days | 2.64 vs 2.88 | 2.61 vs 1.72 |
| <54 episodes per 100 patient-days: any-insulin days vs other days | 1.01 vs 0.49 | 0.87 vs 0.32 |

## 4. Positive controls
- **PC1 passes in both databases:** mean glucose with vs without diabetes was 175.6 vs 124.6 in MIMIC and 165.1 vs 125.5 in eICU.
- **PC2 (more hypoglycaemia on insulin days) only partly passes:**

  | Level | MIMIC rate ratio (95% CI) | eICU rate ratio (95% CI) |
  |---|---|---|
  | <70 mg/dL | **0.92 (0.57–1.49), fails** | 1.52 (0.95–2.44), right direction but not significant |
  | <54 mg/dL | 2.07 (0.86–5.0) | 2.76 (1.10–6.96) |

- **Likely reason, not yet tested:** the exposure is the calendar ICU day. Insulin given late on one day and hypoglycaemia early the next are split across days, and insulin is often stopped on the day hypoglycaemia occurs.
- **Implication:** the any-insulin safety contrast is not validated. Only the overall hypoglycaemia rates should be reported as confirmatory.

## 5. Hospital variation (eICU)
| Hospitals included | Hospitals | Patients | Adjusted MOR (95% CI) | Unadjusted MOR |
|---|---|---|---|---|
| ≥20 patients | 24 | 1,117 | **1.22 (1.06–2.04)** | 1.10 |
| ≥10 patients | 35 | 1,282 | 1.22 (1.06–1.99) | 1.08 |

- Hospitals' raw share of patients in target ≥50% of the time ranged from 17% to 59%.
- The model adjusts for age, sex, diabetes, APACHE IVa and first-day GCS.
- **Hospitals differ only modestly** once case mix is considered.
- The protocol expected 33 hospitals; after excluding the pilot and stays under 24 h, 24 remain.
- The unadjusted CI is unusable: the variance is near zero, so the Wald interval on log σ breaks down.
- Covariate odds ratios for being in target ≥50% of the time:
  - diabetes 0.35, as expected from its narrower target;
  - APACHE per 10 points 0.89;
  - GCS per point 0.94.

## 6. Pre-written interpretation (protocol §15), applied honestly
- **Patients without diabetes:** usual US care before the bundle already avoided hyperglycaemia most of the time; only about 5% of time was above 180. The main "miss" is glucose running **below** the 110 floor. Adopting the bundle in US ICUs would mean little extra glucose lowering for these patients. Hypoglycaemia under usual care was about 4–5% of patients (about 1% <54 mg/dL).
- **Patients with diabetes:** the bigger gap is hyperglycaemia, about a third of time >180 mg/dL.
- **Hospitals:** they differ only modestly once case mix is accounted for.
- **No claim** is made about outcomes.

## 7. POST HOC insulin-timing check (amendment 8; exploratory)
Exposure: time within 12 h after any insulin, instead of calendar days.

| | MIMIC (n = 1,336) | eICU (n = 1,585) |
|---|---|---|
| Patients with any insulin-exposed time | 429 | 456 |
| <70 mg/dL episodes per 100 patient-days, exposed vs unexposed | 2.99 vs 2.80 | 2.71 vs 1.73 |
| Rate ratio (<70), bootstrap 95% CI | 1.07 (0.55–1.81) | 1.56 (0.79–2.68) |
| Rate ratio (<54), bootstrap 95% CI | 1.59 (0.35–4.74) | 2.15 (0.50–5.55) |
| <70 episodes with no insulin in the prior 12 h | 81 of 98 (83%) | 52 of 76 (68%) |

**Verdict:**
- The timing fix moves every estimate into the expected direction (≥1), but none is significant.
- **PC2 stays unconfirmed.** The data cannot support a claim that insulin raised hypoglycaemia under usual care, in either direction.
- **Exploratory observation:** most low-glucose episodes in these ICH patients happened **without insulin in the previous 12 h** (83% and 68%). Under usual care, hypoglycaemia was mostly not insulin-driven.
- This is hypothesis-generating only. It may reflect nutrition, illness severity or bedside-meter error, and must be labelled post hoc in any paper.

## 8. Correction (2026-11-27, from G1-X check X4)
MIMIC insulin was taken from ICU `inputevents`, which misses most subcutaneous / sliding-scale insulin. About 93% of apparently "untreated" patients had insulin orders in `prescriptions`. Therefore the following are **withdrawn**:
- the any-insulin-day hypoglycaemia contrast (§3);
- PC2 (§4, §7);
- the "83% of lows without insulin" observation.

They are not reportable without administration data (`hosp/emar`). The attainment results (§1, §2, §5) do not use insulin and stand.

## Post hoc tests of the drawn comparisons (amendment 10, 2026-12-21)
Source: `g1_posthoc_zone_era_pvalues.csv`. Two-sided, not adjusted for multiple comparisons.
- Time below vs above target, share of patient-time (paired bootstrap): MIMIC-IV no diabetes 32.6% vs 26.9% (p=0.001), diabetes 31.2% vs 39.3% (p=0.02); eICU-CRD no diabetes 29.3% vs 29.2% (p=0.97), diabetes 37.2% vs 32.0% (p=0.29).
- The Wilcoxon test on per-patient shares gave p<0.05 in all four groups, but it ignores hospital clustering, and the median difference in eICU-CRD without diabetes was 0. The paper sentence "most time out of target was below the floor" was therefore corrected.
- MIMIC-IV, ICH without diabetes, 2008-2013 vs 2014-2022 (Mann-Whitney): below target p<0.001, in target p=0.02, above target p<0.001.
