# G2: can G1 be upgraded to a *Critical Care* (JIF 11.4) paper? (2026-11-27)
User: "Do all you want you can run as many as test analysis as possible and brainstorm and checking them".
Rule kept: counts and kill searches only. No outcome was related to any strategy or marker (that needs a frozen protocol first). Searches G2-k1 to k7 are in `R8_search_log.jsonl`; counts are in `feasibility/g2_p01_console.txt` and `g2_p02_console.txt`.

**Why it would need a new design:** *Critical Care* publishes target trial emulations from ICU databases:
- oxygenation thresholds, two cohorts (2023, PMID 36814287);
- immediate invasive ventilation (2024, PMID 38730306);
- early vasopressin (2025, PMID 40355911);
- liberal vs restrictive transfusion (2025, PMID 40826421).

No emulation of the INTERACT3 glucose component or bundle in ICH exists (G2-k1), and no SHINE benchmark emulation exists (G2-k7).

| # | Design | Novelty | Killing evidence (counts) | Verdict |
|---|---|---|---|---|
| G2-1 | **Target trial emulation:** insulin when glucose >140 (INTERACT3) vs only above 180, in non-diabetic ICH; in-hospital death and home discharge | 2 (no emulation found) | Insulin-naive patients crossing 140: MIMIC 694, eICU 632. Those who actually got insulin within 6 h (strategy A arm): **MIMIC 106, eICU 51**. Deaths among all eligible: 170 + 147. The A arm would hold about 35 deaths; the CI on a hazard ratio would be about 0.5–1.5. INTERACT3's whole-bundle effect is OR 0.86, and the glucose part is smaller | **Killed: D2 / N1a (underpowered, null uninformative)** |
| G2-1b | Same, diabetic patients (target 140–180) | 2 | Eligible MIMIC 261, eICU 167; strategy A arm 108 + 50 | **Killed: D2** |
| G2-2 | **Instrumental variable:** hospital preference for an insulin-start threshold (eICU) | 2 | Only **12 hospitals** with ≥10 insulin-treated patients that have a pre-insulin glucose. The hospital median glucose at first insulin spreads well (p10 / p50 / p90 = 134 / 159 / 216), but 12 clusters give a weak instrument | **Killed: D2** |
| G2-3 | Emulate the full INTERACT3 bundle (SBP <140, glucose, temperature, INR) | 2 | Needs eICU blood pressure (`vitalAperiodic`, not downloaded). eICU temperature is thin without the nursing tables the user excluded. In-hospital death with about 3,300 ICH patients can't detect the bundle-sized effect (OR 0.86 on function). BP, not a blood biomarker, would be central (A1) | **Killed: N1a / D3** |
| G2-4 | SHINE benchmark (ischaemic stroke) then extend to ICH | 2 (1 hit, the trial design paper) | SHINE's intensive arm used IV insulin; infusions are 3–5% of stays here, so the intensive strategy can't be emulated | **Killed: D2** |
| G2-5 | Is the INTERACT3 **floor** (110 mg/dL) justified? Low-normal glucose and outcome | 1 (U-shaped glucose–mortality MIMIC papers are crowded; microdialysis literature) | An observational U-curve can't support a target (R6-11 lesson) | **Killed: A2 / A4** |
| G2-6 | Are bedside "lows" real? Lab confirmation of point-of-care hypoglycaemia | 1 (ICU meter-accuracy literature, e.g. J Diabetes Sci Technol 2020, PMID 31282177) | Bedside values <70 with a lab value within 30 min: **MIMIC 29, eICU <10** | **Killed: D2** |

## Verdict
**No credible upgrade to *Critical Care* exists with these data.**
- The designs that journal wants (causal emulations) need many patients who actually received the strategy being studied.
- In US ICH care before the bundle, insulin was started early in only about 50–100 patients per database, and drips were rare.
- Any "upgrade" would be either underpowered (an uninformative null) or a fishing exercise. The second would be easy to produce and would not survive review.

**What G1 can honestly become (IF about 5–6):**
1. Keep the frozen G1 analysis as the core.
2. Optionally pre-register a descriptive extension to **all three stroke types** with each one's own guideline target:
   - ischaemic stroke: AHA 140–180 mg/dL, with SHINE as context;
   - SAH: its guideline glucose statement;
   - eICU has 5,577 ischaemic stroke and 661 SAH patients.

   This broadens the paper to "glucose control vs stroke guideline targets in US ICUs", which suits *Int J Stroke* or *Eur Stroke J*.
3. Present the non-insulin hypoglycaemia finding as exploratory.
