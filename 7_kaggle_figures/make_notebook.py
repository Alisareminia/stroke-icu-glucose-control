#!/usr/bin/env python3
"""Writes glucose_figures.ipynb (figures only, no analysis) and, with --run-local, executes its code cells here
for visual QC (outputs go to 7_kaggle_figures/local_check/). Run from glucose_control_study/."""
import json, sys, os

CELLS = []
md = lambda s: CELLS.append(("markdown", s.strip("\n")))
code = lambda s: CELLS.append(("code", s.strip("\n")))

md(r"""
# Glucose control in US stroke ICUs: figures
**Figures only. No analysis runs in this notebook.**
- **Input:** the study's aggregate result tables. There are no patient-level data; counts under 10 were suppressed upstream.
- **Data sources:** MIMIC-IV v3.1 (one Boston hospital, 2008–2022) and the eICU Collaborative Research Database (about 160 US hospitals, 2014–2015).
- **Study parts:**
  - **G1:** brain bleeds (ICH), measured against the INTERACT3 glucose target (110–140 mg/dL without diabetes; 140–180 with diabetes).
  - **G1-X:** all stroke types, measured against the ADA 2026 hospital standard (insulin for persistent glucose ≥180 mg/dL; hypoglycaemia <70 and <54 mg/dL).
- **Design:** protocols were frozen before results, a 10% pilot was set aside, and both databases were analysed separately.
- **Withdrawn findings:** the "treatment gap" and the insulin-linked hypoglycaemia results were withdrawn after data-quality checks. Figure 8 shows why.
""")

code(r"""
import os, glob
import pandas as pd, numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

# locate the data folder (Kaggle input or local)
cands = glob.glob('/kaggle/input/**/fig1_cohorts.csv', recursive=True) + glob.glob('data/fig1_cohorts.csv') + glob.glob('7_kaggle_figures/data/fig1_cohorts.csv')
if not cands:
    for root, dirs, files in os.walk('/kaggle/input'): print(root, files[:5])
    raise FileNotFoundError('figure tables not found')
DATA = os.path.dirname(cands[0]); OUT = os.environ.get('FIG_OUT', '.'); os.makedirs(OUT, exist_ok=True)
print('data folder:', DATA)

# style: reference palette (slots 1-2), recessive grid, thin marks
SURF, INK, INK2, GRID = '#fcfcfb', '#0b0b0b', '#52514e', '#e4e3df'
COL = {'MIMIC': '#2a78d6', 'eICU': '#eb6834'}
plt.rcParams.update({'figure.facecolor': SURF, 'axes.facecolor': SURF, 'savefig.facecolor': SURF,
    'axes.edgecolor': GRID, 'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK2, 'text.color': INK,
    'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.8, 'axes.axisbelow': True,
    'axes.spines.top': False, 'axes.spines.right': False, 'font.size': 10, 'axes.titlesize': 11, 'axes.titleweight': 'bold',
    'legend.frameon': False})
TYPES = {'IS': 'Ischaemic stroke', 'ICH': 'ICH', 'SAH': 'SAH'}
def save(fig, name):
    fig.savefig(os.path.join(OUT, name + '.png'), dpi=200, bbox_inches='tight'); plt.show()
def top_legend(fig, handles=None, ax=None, ncol=2):
    h, l = (ax.get_legend_handles_labels() if ax is not None else (handles, [x.get_label() for x in handles]))
    fig.legend(h, l, loc='lower right', bbox_to_anchor=(1.0, 1.0), ncol=ncol, frameon=False)
DB_HANDLES = [Line2D([0], [0], marker='o', ls='', color=c, markersize=8, label=d) for d, c in {'MIMIC': '#2a78d6', 'eICU': '#eb6834'}.items()]
def db_legend(ax, loc='upper right'):
    ax.legend(handles=[Line2D([0], [0], marker='o', ls='', color=COL[d], markersize=8, label=d) for d in COL], loc=loc)

coh = pd.read_csv(f'{DATA}/fig1_cohorts.csv')
g1 = pd.read_csv(f'{DATA}/fig2_g1_attainment_and_sensitivity.csv')
gx = pd.read_csv(f'{DATA}/fig5_g1x_exposure_and_hypoglycaemia.csv')
cap = pd.read_csv(f'{DATA}/fig8_insulin_capture_check.csv')
""")

md("## Figure 1. Patients analysed (pilot patients excluded)")
code(r"""
d = coh[coh.study == 'G1-X']
types = ['Ischaemic stroke', 'ICH', 'SAH']; x = np.arange(len(types)); w = 0.38
fig, ax = plt.subplots(figsize=(7, 3.6))
for k, db in enumerate(['MIMIC', 'eICU']):
    v = [int(d[(d.database == db) & (d.stroke_type == t)].patients_analysed.iloc[0]) for t in types]
    b = ax.bar(x + (k - .5) * w, v, w * 0.94, color=COL[db], label=db)
    for xi, vi in zip(x + (k - .5) * w, v): ax.text(xi, vi + 60, f'{vi:,}', ha='center', va='bottom', fontsize=9, color=INK)
ax.set_xticks(x, types); ax.set_ylabel('Patients with glucose data'); ax.grid(axis='x', visible=False)
ax.set_title('G1-X cohorts: 9,500 stroke ICU patients in two US databases', loc='left')
ax.legend(loc='upper right')
save(fig, 'fig1_cohorts')
""")

md(r"""
## Figure 2. ICH: time spent in the INTERACT3 glucose target, first 72 h (G1)
Means with 95% CIs. eICU CIs use a hospital-cluster bootstrap; MIMIC CIs use a patient bootstrap.
""")
code(r"""
m = g1[g1.analysis == 'main']; groups = ['no diabetes', 'diabetes']
fig, axs = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
for ax, (col, lo, hi, lab) in zip(axs, [('tir_mean', 'tir_lo', 'tir_hi', 'Mean % of time in target'),
                                         ('pct_tir_ge50', 'pct_lo', 'pct_hi', '% of patients in target ≥50% of the time')]):
    for j, grp in enumerate(groups):
        for k, db in enumerate(['MIMIC', 'eICU']):
            r = m[(m.group == grp) & (m.database == db)].iloc[0]; y = j + (k - .5) * 0.28
            ax.errorbar(r[col], y, xerr=[[r[col] - r[lo]], [r[hi] - r[col]]], fmt='o', color=COL[db], ms=8, lw=2, capsize=0)
            ax.text(r[hi] + 1.2, y, f'{r[col]:.0f}%', va='center', fontsize=9, color=INK2)
    ax.set_yticks(range(len(groups)), ['Without diabetes', 'With diabetes']); ax.set_xlim(0, 60); ax.set_xlabel(lab)
    ax.grid(axis='y', visible=False); ax.set_ylim(-0.6, 1.6)
axs[0].invert_yaxis()   # shared y-axis: invert once only
axs[0].set_title('INTERACT3 target attainment in ICH', loc='left'); top_legend(fig, DB_HANDLES)
save(fig, 'fig2_g1_attainment')
""")

md(r"""
## Figure 3. ICH: where out-of-target time goes (G1)
Medians of the per-patient share of time below, inside and above the target. Medians do not add up to 100%.

**Key message:** without diabetes, most of the "miss" is glucose *below* 110 mg/dL, which is normal sugar. True hyperglycaemia is uncommon.
""")
code(r"""
fig, axs = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
parts = [('below_median', 'Below target'), ('tir_median', 'In target'), ('above_median', 'Above target')]
for ax, grp, ttl in zip(axs, ['no diabetes', 'diabetes'], ['Without diabetes (target 110–140)', 'With diabetes (target 140–180)']):
    x = np.arange(3); w = 0.38
    for k, db in enumerate(['MIMIC', 'eICU']):
        r = m[(m.group == grp) & (m.database == db)].iloc[0]; v = [r[p] for p, _ in parts]
        ax.bar(x + (k - .5) * w, v, w * 0.94, color=COL[db], label=db)
        for xi, vi in zip(x + (k - .5) * w, v): ax.text(xi, vi + 0.8, f'{vi:.0f}', ha='center', fontsize=9, color=INK2)
    ax.set_xticks(x, [l for _, l in parts]); ax.set_title(ttl, loc='left', fontsize=10); ax.grid(axis='x', visible=False)
axs[0].set_ylabel('Median % of observed time'); axs[0].set_ylim(0, 45); top_legend(fig, ax=axs[0])
save(fig, 'fig3_g1_time_components')
""")

md(r"""
## Figure 4. ICH: the main result is robust (G1 sensitivity analyses, patients without diabetes)
Mean time in target (95% CI) under each pre-specified sensitivity analysis. The shaded band is the main estimate's CI.
""")
code(r"""
lab = {'main': 'Main analysis', 'S1 lab only': 'Lab glucose only', 'S2 >=6 values': '≥6 glucose values',
       'S3a no-diabetes target for all': 'Non-diabetic target for all', 'S4a cap 4 h': 'Carry-forward 4 h', 'S4b cap 8 h': 'Carry-forward 8 h',
       'S5 7-day window': '7-day window', 'S7 observed >=12 h': 'Observed ≥12 h', 'S6a era 2008-2013': 'MIMIC 2008–2013', 'S6b era 2014-2022': 'MIMIC 2014–2022'}
s = g1[(g1.group == 'no diabetes') & g1.analysis.isin(lab)]
order = list(lab)
fig, ax = plt.subplots(figsize=(8, 4.6))
main_ = s[s.analysis == 'main']
for k, db in enumerate(['MIMIC', 'eICU']):
    r0 = main_[main_.database == db].iloc[0]; ax.axvspan(r0.tir_lo, r0.tir_hi, color=COL[db], alpha=0.10, lw=0)
    for i, a in enumerate(order):
        r = s[(s.analysis == a) & (s.database == db)]
        if not len(r): continue
        r = r.iloc[0]; y = i + (k - .5) * 0.3
        ax.errorbar(r.tir_mean, y, xerr=[[r.tir_mean - r.tir_lo], [r.tir_hi - r.tir_mean]], fmt='o', color=COL[db], ms=7, lw=2)
ax.set_yticks(range(len(order)), [lab[a] for a in order]); ax.invert_yaxis(); ax.set_xlim(25, 50)
ax.set_xlabel('Mean % of time in INTERACT3 target (no diabetes)'); ax.grid(axis='y', visible=False)
ax.set_title('Time in target stays at 37–42% in every analysis', loc='left'); db_legend(ax, 'lower right')
save(fig, 'fig4_g1_sensitivity')
""")

md(r"""
## Figure 5. All stroke types: time with glucose above 180 mg/dL, first 72 h (G1-X)
The ADA insulin threshold is 180 mg/dL. Means with 95% CIs.
""")
code(r"""
mm = gx[gx.analysis == 'main']; types = ['IS', 'ICH', 'SAH']
fig, axs = plt.subplots(1, 3, figsize=(11, 3.3), sharey=True)
for ax, grp, ttl in zip(axs, ['all', 'no diabetes', 'diabetes'], ['All patients', 'Without diabetes', 'With diabetes']):
    x = np.arange(3); w = 0.38
    for k, db in enumerate(['MIMIC', 'eICU']):
        rr = [mm[(mm.database == db) & (mm.stroke_type == t) & (mm.group == grp)].iloc[0] for t in types]
        v = np.array([r.pct_time_gt180 for r in rr]); lo = np.array([r.gt180_lo for r in rr]); hi = np.array([r.gt180_hi for r in rr])
        ax.bar(x + (k - .5) * w, v, w * 0.94, color=COL[db], label=db)
        ax.errorbar(x + (k - .5) * w, v, yerr=[v - lo, hi - v], fmt='none', ecolor=INK2, lw=1.2)
    ax.set_xticks(x, [TYPES[t] for t in types], fontsize=9); ax.set_title(ttl, loc='left', fontsize=10); ax.grid(axis='x', visible=False)
axs[0].set_ylabel('% of observed time >180 mg/dL'); top_legend(fig, ax=axs[0])
fig.suptitle('High sugar is mainly a problem of patients with diabetes, in every stroke type', x=0.01, y=1.10, ha='left', fontweight='bold')
save(fig, 'fig5_g1x_time_above_180')
""")

md(r"""
## Figure 6. All stroke types: persistent hyperglycaemia and hypoglycaemia (G1-X)
- *Persistent hyperglycaemia* means 2 values ≥180 mg/dL within 12 h.
- % of patients with Wilson 95% CIs.
""")
code(r"""
fig, axs = plt.subplots(1, 3, figsize=(11, 3.3))
for ax, (col, lo, hi, ttl) in zip(axs, [('pct_persistent', 'pers_lo', 'pers_hi', 'Persistent hyperglycaemia'),
                                         ('pct_hypo70', 'hypo70_lo', 'hypo70_hi', 'Any glucose <70 mg/dL'),
                                         ('pct_hypo54', 'hypo54_lo', 'hypo54_hi', 'Any glucose <54 mg/dL')]):
    x = np.arange(3); w = 0.38
    for k, db in enumerate(['MIMIC', 'eICU']):
        rr = [mm[(mm.database == db) & (mm.stroke_type == t) & (mm.group == 'all')].iloc[0] for t in types]
        v = np.array([r[col] for r in rr]); l = np.array([r[lo] for r in rr]); h = np.array([r[hi] for r in rr])
        ax.bar(x + (k - .5) * w, v, w * 0.94, color=COL[db], label=db)
        ax.errorbar(x + (k - .5) * w, v, yerr=[v - l, h - v], fmt='none', ecolor=INK2, lw=1.2)
    ax.set_xticks(x, [TYPES[t] for t in types], fontsize=9); ax.set_title(ttl, loc='left', fontsize=10); ax.grid(axis='x', visible=False)
axs[0].set_ylabel('% of patients, first 72 h'); top_legend(fig, ax=axs[0])
save(fig, 'fig6_g1x_persistent_and_hypo')
""")

md(r"""
## Figure 7. Most recorded lows are bedside readings without a lab low (G1-X)
Patients with any glucose <70 mg/dL: all values (bedside and lab) vs lab values only. This is a measurement caveat, not a finding about care.
""")
code(r"""
lab_ = gx[(gx.analysis == 'S1 lab only') & (gx.group == 'all')]
fig, axs = plt.subplots(1, 2, figsize=(9, 3.3), sharey=True)
for ax, db in zip(axs, ['MIMIC', 'eICU']):
    x = np.arange(3); w = 0.38
    a = [mm[(mm.database == db) & (mm.stroke_type == t) & (mm.group == 'all')].iloc[0].pct_hypo70 for t in types]
    b = [lab_[(lab_.database == db) & (lab_.stroke_type == t)].iloc[0].pct_hypo70 for t in types]
    ax.bar(x - w / 2, a, w * 0.94, color=COL[db], label='All values (bedside + lab)')
    ax.bar(x + w / 2, b, w * 0.94, color=COL[db], alpha=0.35, hatch='///', edgecolor=COL[db], lw=0, label='Lab values only')
    for xi, vi in zip(x - w / 2, a): ax.text(xi, vi + 0.15, f'{vi:.1f}', ha='center', fontsize=9, color=INK2)
    for xi, vi in zip(x + w / 2, b): ax.text(xi, vi + 0.15, f'{vi:.1f}', ha='center', fontsize=9, color=INK2)
    ax.set_xticks(x, [TYPES[t] for t in types], fontsize=9); ax.set_title(db, loc='left', fontsize=10); ax.grid(axis='x', visible=False)
    ax.legend(loc='upper right', fontsize=8)
axs[0].set_ylabel('% of patients with glucose <70 mg/dL')
save(fig, 'fig7_hypo_bedside_vs_lab')
""")

md(r"""
## Figure 8. Data-quality check: why the "treatment gap" finding was withdrawn
Insulin started within 24 h among insulin-naive patients with persistent hyperglycaemia, by insulin data source.
- **MIMIC:** ICU input chart only vs adding pharmacy insulin orders.
- **eICU:** all hospitals vs only hospitals where ≥80% of stroke stays have medication records.

When insulin is captured more completely, the apparent gap largely disappears. The result was therefore withdrawn.
""")
code(r"""
fig, axs = plt.subplots(1, 2, figsize=(10, 3.5), sharey=True)
for ax, db, (s1, s2), (l1, l2) in [(axs[0], 'MIMIC', ('inputevents only (main)', 'inputevents + prescription orders'), ('ICU input chart only', '+ pharmacy insulin orders')),
                                   (axs[1], 'eICU', ('all hospitals (main)', 'hospitals with >=80% medication data'), ('All hospitals', 'Hospitals with ≥80% medication data'))]:
    x = np.arange(3); w = 0.38
    for k, (src, lab2) in enumerate([(s1, l1), (s2, l2)]):
        rr = [cap[(cap.database == db) & (cap.stroke_type == t) & (cap.insulin_source == src)].iloc[0] for t in types]
        v = np.array([r.pct_insulin_24h for r in rr]); lo = np.array([r.lo for r in rr]); hi = np.array([r.hi for r in rr])
        kw = dict(color=COL[db]) if k else dict(color=COL[db], alpha=0.35, hatch='///', edgecolor=COL[db], lw=0)
        ax.bar(x + (k - .5) * w, v, w * 0.94, label=lab2, **kw)
        ax.errorbar(x + (k - .5) * w, v, yerr=[v - lo, hi - v], fmt='none', ecolor=INK2, lw=1.2)
    ax.set_xticks(x, [TYPES[t] for t in types], fontsize=9); ax.set_title(db, loc='left', fontsize=10); ax.set_ylim(0, 130); ax.set_yticks(range(0, 101, 20))
    ax.grid(axis='x', visible=False); ax.legend(loc='upper left', fontsize=8)
axs[0].set_ylabel('% with insulin within 24 h')
save(fig, 'fig8_insulin_capture_check')
""")

md(r"""
## Figure 9. MIMIC: practice drifted toward lower glucose over time (G1, ICH without diabetes)
Median % of time below and above the INTERACT3 target, 2008–2013 vs 2014–2022.
""")
code(r"""
e = g1[(g1.database == 'MIMIC') & (g1.group == 'no diabetes') & g1.analysis.isin(['S6a era 2008-2013', 'S6b era 2014-2022'])].set_index('analysis')
fig, ax = plt.subplots(figsize=(6.5, 3.3))
x = np.arange(2); w = 0.38; eras = ['S6a era 2008-2013', 'S6b era 2014-2022']
for k, (col, lab3, alpha) in enumerate([('below_median', 'Below target (<110)', 0.35), ('above_median', 'Above target (>140)', 1.0)]):
    v = [e.loc[a, col] for a in eras]
    ax.bar(x + (k - .5) * w, v, w * 0.94, color=COL['MIMIC'], alpha=alpha, label=lab3, **({'hatch': '///', 'edgecolor': COL['MIMIC'], 'lw': 0} if k == 0 else {}))
    for xi, vi in zip(x + (k - .5) * w, v): ax.text(xi, vi + 0.6, f'{vi:.0f}', ha='center', fontsize=9, color=INK2)
ax.set_xticks(x, ['2008–2013', '2014–2022']); ax.set_ylabel('Median % of observed time'); ax.grid(axis='x', visible=False); ax.legend(loc='upper left')
ax.set_title('Later years: less high sugar, more time below 110', loc='left')
save(fig, 'fig9_mimic_era')
""")

md(r"""
## Summary
| Finding | Status |
|---|---|
| ICH without diabetes: about 40% of time in the INTERACT3 range; most of the miss is normal glucose below 110 | Stands (both databases, all sensitivity analyses) |
| Diabetics: glucose above 180 for about a third of the time, in every stroke type | Stands |
| About 1 in 5 stroke ICU patients with persistent hyperglycaemia | Stands |
| Glucose <70 in 3–7% of patients, mostly unconfirmed bedside readings | Stands, with caveat |
| Treatment gap (persistent hyperglycaemia left untreated) | **Withdrawn**: insulin under-captured (Figure 8) |
| Insulin-linked hypoglycaemia findings | **Withdrawn**, for the same reason |
""")

nb = {"cells": [], "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
      "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
for i, (t, s) in enumerate(CELLS):
    c = {"cell_type": t, "metadata": {}, "source": s.splitlines(keepends=True), "id": f"c{i:02d}"}
    if t == "code": c.update({"execution_count": None, "outputs": []})
    nb["cells"].append(c)
os.makedirs("7_kaggle_figures/kaggle_kernel", exist_ok=True)
json.dump(nb, open("7_kaggle_figures/kaggle_kernel/glucose_figures.ipynb", "w"), indent=1)
print("notebook written:", len(CELLS), "cells")

if "--run-local" in sys.argv:
    import matplotlib; matplotlib.use("Agg")
    os.environ["FIG_OUT"] = "7_kaggle_figures/local_check"
    g = {}
    for t, s in CELLS:
        if t == "code": exec(s, g)
    print("local run ok; figures in 7_kaggle_figures/local_check")
