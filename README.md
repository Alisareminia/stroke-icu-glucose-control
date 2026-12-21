# Hyperglycaemia, not glucose below the INTERACT3 target, and in-hospital death after stroke in US ICUs (MIMIC-IV, eICU-CRD)

Analysis code, frozen protocols, aggregate results, figures and manuscript source for:

> Saremi A. *Hyperglycemia, Not Glucose Below the INTERACT3 Target, and In-Hospital Death After Stroke in United States
> Intensive Care Units: A Two-Database Cohort Study.* Manuscript in preparation.

**Main message:** under usual US ICU care before the INTERACT3 bundle, time above 180 mg/dL in the first 72 h was associated
with later in-hospital death (adjusted OR per 10 percentage points 1.15 in MIMIC-IV, 1.11 in eICU-CRD; stable in every
sensitivity analysis), whereas time in the INTERACT3 target was not, and normal glucose below the target was associated
with lower mortality in ICH without diabetes.

The study measures, in two US ICU databases recorded before the INTERACT3 trial results (2023):
- **G1:** in intracerebral haemorrhage (ICH), how much of the first 72 h was spent in the INTERACT3 glucose target
  (110–140 mg/dL without diabetes, 140–180 mg/dL with diabetes), and how much hospitals differed;
- **G1-X:** in ischaemic stroke, ICH and subarachnoid haemorrhage (SAH), hyperglycaemia and hypoglycaemia against the
  ADA 2026 hospital standard.

**Data:** MIMIC-IV v3.1 (one Boston hospital, 2008–2022) and eICU-CRD v2.0 (160 US hospitals, 2014–2015), both from
PhysioNet under a credentialed data use agreement. **No patient-level data are in this repository**: every table is an
aggregate, and counts under 10 are shown as "<10".

## Main findings
- ICH without diabetes: mean time in the INTERACT3 target was 38.6% (MIMIC-IV) and 40.9% (eICU-CRD). Time below 110 mg/dL
  exceeded time above the target in MIMIC-IV (32.6% vs 26.9%, p=0.001) but not in eICU-CRD (29.3% vs 29.2%, p=0.97); about 5%
  of time was above 180 mg/dL.
- With diabetes, 32–42% of observed time was above 180 mg/dL and 51–67% of patients had persistent hyperglycaemia, in
  every stroke type and both databases.
- Glucose below 70 mg/dL occurred in 2.6–6.9% of patients, but in 0.7–1.9% when only laboratory values are counted.
- Hospital variation in ICH was modest (adjusted median odds ratio 1.22).
- **Outcome (post hoc, 72-h landmark):** each 10 percentage points of time above 180 mg/dL was associated with higher odds of
  later in-hospital death (adjusted OR 1.15 in MIMIC-IV, 1.11 in eICU-CRD). Time in the INTERACT3 target was not associated
  with death, and in ICH without diabetes time below the target (mostly normal glucose) was associated with lower odds.
- **Withdrawn after validity checks:** insulin treatment responses (a "treatment gap") and insulin-linked hypoglycaemia.
  Insulin was incompletely recorded in both databases (MIMIC-IV ICU input chart vs pharmacy orders; 39 eICU-CRD
  hospitals without medication records).

## Repository layout
| Folder | Contents |
|---|---|
| `1_protocol/` | Design decisions, the two protocols with their SHA-256 hash files (frozen before any result), and the dated amendment logs. Amendments marked POST HOC came after results |
| `2_scripts/` | All analysis scripts, in run order below |
| `3_feasibility_and_pilot/` | Feasibility counts, the 10% pilot outputs, console logs and the SHA-256 hash of each script as run |
| `4_results_G1_ICH/` | G1 results: `G1_MAIN_RESULTS.md` (section 8 is the correction) and aggregate CSV tables |
| `5_results_G1X_all_strokes/` | G1-X results: `G1X_MAIN_RESULTS.md` (section 8 has the withdrawals), aggregate CSV tables and the post hoc p-value table `g1x_posthoc_pvalues.csv` |
| `6_idea_and_options_notes/` | Why the question was chosen (novelty searches) and the upgrade designs that were tested and rejected |
| `7_kaggle_figures/` – `10_journal_edition_figures/` | Successive figure notebooks built from aggregate tables only (`8_kaggle_showcase/data/` holds the aggregate tables they read); each has a `CHANGELOG.md` |
| `paper/` | Manuscript: `glucose_stroke_icu.tex` (+ `.pdf`, `.docx`; Figures 1–5 and Tables 1–2 placed after their first mention) and supplement `glucose_stroke_icu_supplement.tex` (+ `.pdf`, `.docx`; Supplementary Figures S1–S6 and Tables S1–S2 in order of citation), `references.bib` (generated from PubMed metadata by `tools/pubmed_tool.py`), `make_paper_figures.py` (paper figures, re-cut from the journal-edition code; the build stops if any text overlaps or runs off the 180-mm canvas, report in `figures/collision_report.txt`), `figures/`, `build.sh`, and the logged literature searches `lit_search_log.jsonl` |

## Run order (scripts)
| Step | Script | What it does |
|---|---|---|
| 0 | `p07_glucose_density.py` | Feasibility: glucose measurement counts (no outcomes) |
| 1 | `g1_s1_extract.py` | G1 cohort; local row-level extracts; seeded 10% pilot ids |
| 2 | `g1_s2_pilot.py` | G1 pilot (pilot patients only) |
| 3 | `glmm_ri.py` | Random-intercept logistic model; run on its own, it validates itself on simulated data |
| 4 | `g1_s3_main.py` | G1 main analysis (pilot excluded) |
| 5 | `g1_s4_posthoc_timing.py` | POST HOC insulin-timing check (later withdrawn) |
| 6 | `g2_p01_counts.py`, `g2_p02_counts.py` | Counts for rejected upgrade designs |
| 7 | `g1x_s1_extract.py` | G1-X cohorts, all stroke types; new pilot ids |
| 8 | `g1x_s2_analysis.py` | G1-X analysis: argument `pilot`, then `main` |
| 9 | `g1x_s2b_pilotcheck.py` | Pilot pipeline check behind amendment X2 |
| 10 | `g1x_s3_posthoc_threshold.py`, `g1x_s4_insulin_capture.py`, `g1x_s5_eicu_med_completeness.py` | POST HOC checks X3–X5 (these led to the withdrawals) |
| 11 | `g1x_s6_posthoc_pvalues.py` | POST HOC p-values (G1-X amendment X6, G1 amendment 9) |
| 12 | `g1x_s7a_extract_gcs.py`, `g1x_s7_outcomes.py` | POST HOC outcome analysis (amendment X7): first-day GCS for MIMIC-IV, then landmark logistic models of in-hospital death |
| 13 | `g1x_s8_outcome_checks.py` | POST HOC validation and sensitivity of the outcome analysis (amendment X8): simulation self-test, independent optimizer, byte-identical rerun, events per parameter, small-count check; 7 sensitivity analyses, diabetes interaction, E-values |
| 14 | `g1_s5_posthoc_zone_era_pvalues.py` | POST HOC p-values (G1 amendment 10): time below vs above the ICH target; MIMIC-IV 2008–2013 vs 2014–2022. Second argument: output CSV |

## Running
- **Analysis scripts** need credentialed access to MIMIC-IV v3.1 and eICU-CRD v2.0 from PhysioNet. Each script takes a
  project folder as its argument and writes its private row-level extracts to `<project>/local_only/` (never shared).
  The scripts expect the raw PhysioNet CSV files under `~/Downloads` (eICU-CRD and the MIMIC-IV `inputevents` and
  `prescriptions` tables) and `~/Downloads/MCMCIS` (other MIMIC-IV tables); edit the paths at the top of each script
  if yours differ. Example: `python3 2_scripts/g1_s3_main.py /path/to/project`.
- **Figures and manuscript** need only the aggregate tables in this repository:
  `cd paper && ./build.sh` (Python 3.9+, NumPy, pandas, SciPy, Matplotlib; LaTeX with `latexmk`; pandoc for Word).

## Data rules
- PhysioNet data must not be uploaded anywhere; only aggregates are shared.
- Counts under 10 are suppressed.

## License
Code: MIT (see `LICENSE`). The PhysioNet data are not covered and remain under their own data use agreements.
