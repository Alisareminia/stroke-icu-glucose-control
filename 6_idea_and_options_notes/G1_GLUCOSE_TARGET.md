# Idea G1 / R7-1: is the INTERACT3 glucose target reachable, and safe, in US ICUs? (opened 2026-11-27)

**User decision (2026-11-27):** A5 is relaxed to "realistically fits *Stroke*" (IF about 8, as stated by the user). The other 7 musts stay strict.

**User decision (2026-11-27, after round 8):** G1 is accepted as a **descriptive "pre-bundle baseline" paper**.
- **A3 = 1 is accepted knowingly:** I-CATCHER, not this study, will decide whether high-income hospitals adopt the bundle.
- **A5 is relaxed to journals with IF ≥5** ("JAMA Network or Stroke like 5+ ones are fine").
- **Realistic targets, in order:**
  1. *Critical Care* (JIF 11.4, 2025; publishes MIMIC/eICU threshold designs);
  2. *JAMA Netw Open* (11.7; it has published few MIMIC/eICU papers, e.g. PMID 37097632, so it is a stretch);
  3. *Int J Stroke*, which published the I-CATCHER protocol (PMID 40356012);
  4. *Eur Stroke J*.
- *Stroke* itself is unlikely: it has about 0 MIMIC/eICU papers.
- The population stays stroke-only (ICH).

## Question
- **Population:** adults with spontaneous ICH in US ICUs, across 174 eICU hospitals (2014–2015) and MIMIC-IV (one hospital, 2008–2022).
- **Questions:**
  1. Under usual care, how much of the first 7 days is glucose inside the INTERACT3 target? The target is 110–140 mg/dL (6.1–7.8 mmol/L) without diabetes and 140–180 mg/dL (7.8–10.0) with diabetes.
  2. What does reaching it cost in hypoglycaemia (<70 and <54 mg/dL), especially among insulin-treated patients?
  3. How much do hospitals differ?

The target comes from INTERACT3 (Lancet 2023, PMID 37245517). ESO/EANS 2025 recommends it only as part of a care bundle.

## Gate sheet (obsessive mode; provisional until counts, pilot and freeze)
| Gate | Score | Evidence |
|---|---|---|
| A1 biomarker central | 2 | Blood glucose is the measured biomarker, and the target is defined on it |
| A2 novel / gap | 2, provisional | No US or multicentre ICU study of attainment or hypoglycaemia cost found (R7-1, R7-2, R7-1k). Closest: a Latin-America practice survey (J Stroke Cerebrovasc Dis 2025, PMID 40803586); within-range variability in 9 German units, n = 281 (J Clin Med 2026, PMID 41976974); the INTERACT3 process evaluation in 7 LMICs + 1 HIC, which reported "difficulties … reaching the SBP and glycemic targets" (PLOS Glob Public Health 2024, PMID 39700102). A second kill search with synonyms is still required |
| A3 groundbreaking | 2, provisional | ESO/EANS 2025 (PMC12098356): "we suggest not intensively controlling blood glucose as a single measure … unless it is used as part of a care bundle". Bundle target 110–141 mg/dL. Proposed change: a US/high-income safety qualifier on the glucose component (a monitoring intensity, or a target range for non-diabetic patients) if hypoglycaemia is common or the target is rarely reached |
| A4 clinical insight | 2, provisional | "In US ICU patients with ICH, reaching the INTERACT3 glucose target for non-diabetic patients happens in X% of patient-days and costs Y hypoglycaemia episodes per 100 insulin-treated patients, so [keep / modify] the target when adopting the bundle." This is descriptive and safety-focused, with no effect claim |
| A5 impact (relaxed) | 2 | *Stroke* publishes US practice and target-attainment designs in ICH: antithrombotic and statin prescribing after ICH in GWTG-Stroke (2023, PMID 37942641); depression and BP control after ICH (2023, PMID 36444719); quality of care over 20 years (2024, PMID 39429153). The IF of about 8 is the user's figure; ahajournals blocks automated checks |
| D1 access | 2 | PhysioNet credentialed; the user holds access |
| D2 N fits the claim | **2** | p07 (counts only; no attainment computed). **MIMIC:** 1,824 ICH patients (1,379 without a diabetes code, 445 with one), a median of 13 glucose values in the first 72 h, and 1,453 with at least 6. **eICU:** 2,275 ICH patients in 101 hospitals, a median of 5 values in 72 h, 1,103 with at least 6; 33 hospitals have at least 20 ICH patients (1,899 patients), enough for a hospital-variation model. Proportions are precise to about ±2% |
| D3 external | 2 after downloads | Two independent databases (eICU, multicentre; MIMIC, one hospital). Diabetes: MIMIC ICD + HbA1c (local); eICU `diagnosis` / `pastHistory` (download). Insulin: MIMIC `inputevents`; eICU `infusionDrug` / `medication` (download) |
| M1 ML | — | Not needed (non-ML core is allowed) |
| N1a prior / precision | 2, provisional | Primary estimates are proportions. With about 2,000 or more ICH patients, the 95% CI half-width is about ±2%. The INTERACT3 process evaluation already reports difficulty reaching the target |
| N1b positive control | planned | Glucose higher in patients with diabetes; more hypoglycaemia under insulin infusion than without (both known) |
| N1c pilot | after freeze | A seeded 10% held out |
| N1d both outcomes informative | 2 | High attainment with low hypoglycaemia supports adopting the bundle in US ICUs. Low attainment or high hypoglycaemia argues for modifying the target. Both answer a live question from the 2025 guidelines |

## Second kill search (G1-k2 to k4, 2026-11-27): A3 attacked and failed
- **I-CATCHER** (Int J Stroke 2025, PMID 40356012): an international cluster-randomised trial of the same care bundle **in high-income countries** (110 hospitals, 3,500 patients). Primary outcome: UW-mRS at 6 months. It also measures implementation outcomes (fidelity, adoption) and safety. It is ongoing.
- Real-world bundle components in one Italian centre, n = 273, 2022–2024 (Neurol Sci 2025, PMID 40407993): reaching the glucose target within 60 min was associated with lower mortality.
- Prognostic glycaemic-variability papers using MIMIC exist (e.g. 41413354, 41204353, preprint PPR1142179), but none asks about attainment of the INTERACT3 target.

**Effect on the gates:**
- **A2 stays 2**: no US multicentre study of attainment or hypoglycaemia was found.
- **A3 falls to 1.** The question "does the bundle apply in high-income countries?" is being answered by an RCT. An observational usual-care study would not change the ESO sentence; it would only inform how the bundle is implemented.
- **Under obsessive mode, any drop below 2 kills.** G1 is killed at A3 unless the user explicitly accepts A3 = 1, which would make it a descriptive *Stroke*-tier paper framed as the "pre-bundle baseline in US ICUs".

## Red team (the hostile reviewer's first 3 objections) and design answers
1. **"Usual care before 2023 says nothing about what happens when the bundle is applied."** The primary aim is descriptive: the gap between usual US care and the target, plus the safety signal among patients who already received insulin. No claim is made about the effect of the bundle. The key safety analysis restricts to insulin-infusion patient-days, where hypoglycaemia is the relevant cost.
2. **"Sicker patients get more glucose checks, so naive proportions are biased."** Use time-weighted time in range (carry-forward with a maximum gap) and patient-level summaries. Run sensitivity analyses on lab-only vs point-of-care values and on patients with at least 6 checks in 72 h.
3. **"Diabetes is misclassified in eICU, so the wrong target is applied."** Validate the code-based definition against HbA1c ≥6.5% in MIMIC (agreement reported). Sensitivity: apply both targets to everyone, or exclude patients with uncertain status.

Also planned: hospital variation (multilevel model, median odds ratio) limited to hospitals with at least 20 ICH patients; reporting under STROBE/RECORD; a protocol frozen and hashed before any attainment value is computed.

## Downloads needed (the user downloads; files stay .gz)
| Source | File | Why | Approx. size (from memory, not verified; the list needs login) |
|---|---|---|---|
| eICU-CRD v2.0 | `diagnosis.csv.gz` | Diabetes diagnosis | about 20–30 MB |
| eICU-CRD v2.0 | `pastHistory.csv.gz` | Diabetes history | about 10–20 MB |
| eICU-CRD v2.0 | `infusionDrug.csv.gz` | Insulin infusions | about 50–80 MB |
| eICU-CRD v2.0 | `medication.csv.gz` | Insulin orders (subcutaneous / sliding scale) | about 100–150 MB |
| MIMIC-IV v3.1 | `icu/inputevents.csv.gz` | Insulin infusions and boluses | about 300–500 MB |
| MIMIC-IV v3.1 | `hosp/prescriptions.csv.gz` (optional) | Subcutaneous insulin orders | about 500–700 MB |
| **Total** | | | **about 0.5 GB without prescriptions; about 1.2 GB with it** |

## Pre-flight novelty check (k5–k7, 2026-11-27, logged in R8_search_log.jsonl)
- **I-CATCHER** has no results yet (k6: only the protocol, PMID 40356012).
- **New close studies found** (real-world bundle attainment, Europe):
  - L'Aquila population registry, 460 ICH patients, 2018–2022 (Neurol Sci 2025, PMID 40163165): yearly control of SBP, glucose, temperature and reversal; "suboptimal management".
  - Erlangen UKER-ICH, 1,322 patients (Front Neurol 2024, PMID 39161870): "bundled care" attainment over 72 h with a **looser glucose range of 80–180 mg/dL**, linked to 12-month mRS.
  - Real-world bundle components in one Italian centre, 273 patients (Neurol Sci 2025, PMID 40407993).
- **What stays new:**
  - the INTERACT3 **tight** target (110–140 mg/dL without diabetes);
  - US care, across many hospitals (eICU, 101 hospitals);
  - the **hypoglycaemia cost** under insulin;
  - between-hospital variation.
- **What is not new:** the concept of measuring bundle attainment in real-world ICH care. Europe has already done it.
- **A2 re-scored: 2 for setting + target + safety, but borderline.** A hostile reviewer could call it "the US version of the European audits". It is not "completely novel" in the round-8 sense. The paper must frame its contribution as the tight target, its hypoglycaemia cost, and US hospital variation.
