#!/usr/bin/env python3
"""Writes the SHOWCASE figure notebook (figures only, aggregate tables only) to kaggle_kernel/glucose_showcase.ipynb.
--run-local executes the code cells here (PNGs to local_check/) for visual QC. Run from 8_kaggle_showcase/."""
import json, os, sys
CELLS = []
md = lambda s: CELLS.append(("markdown", s.strip("\n")))
code = lambda s: CELLS.append(("code", s.strip("\n")))

md(r"""
# From idea engine to evidence: glucose control in US stroke ICUs
### A visual summary of the whole project (figures only; no analysis runs here)
This notebook tells the full story:
1. The search for a new, high-impact biomarker question across 8 rounds of a gated idea engine.
2. The study chosen: glucose control in about 9,500 stroke ICU patients in two US databases (MIMIC-IV and eICU-CRD).
3. How the study was protected: frozen protocols, a held-out pilot, built-in known-result checks and sensitivity analyses.
4. What was found.
5. What we caught and withdrew.

**Data:** aggregate tables only. There are no patient-level data, and cells describing fewer than 10 patients are suppressed.
""")

code(r"""
import os, glob, textwrap
import numpy as np, pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, Wedge
from matplotlib.lines import Line2D

hits = glob.glob('/kaggle/input/**/scorecard.csv', recursive=True) + glob.glob('data/scorecard.csv')
DATA = os.path.dirname(hits[0]); OUT = os.environ.get('FIG_OUT', '.'); os.makedirs(OUT, exist_ok=True)
rd = lambda f: pd.read_csv(f'{DATA}/{f}')
print('data:', DATA)

# ---- design tokens (reference palette) ----
SURF, INK, INK2, MUTED, GRID = '#fcfcfb', '#0b0b0b', '#52514e', '#8a8984', '#e7e6e2'
CAT = ['#2a78d6', '#eb6834', '#1baf7a', '#eda100', '#e87ba4', '#008300', '#6250d6', '#e34948']
DB = {'MIMIC': CAT[0], 'eICU': CAT[1]}
BLUE = ['#cde2fb', '#86b6ef', '#3987e5', '#1c5cab']; RED = ['#f9d3d1', '#ef8f8c', '#e34948', '#a52b2a']; MID = '#e4e2dc'
STATUS = {'stands': ('#0ca30c', '✔'), 'caveat': ('#fab219', '!'), 'withdrawn': ('#d03b3b', '✖'), 'not feasible': ('#8a8984', '–')}
plt.rcParams.update({'figure.facecolor': SURF, 'axes.facecolor': SURF, 'savefig.facecolor': SURF, 'font.family': 'DejaVu Sans',
    'axes.edgecolor': GRID, 'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK2, 'text.color': INK,
    'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.8, 'axes.axisbelow': True, 'font.size': 10,
    'axes.spines.top': False, 'axes.spines.right': False, 'axes.spines.left': False, 'legend.frameon': False,
    'xtick.major.size': 0, 'ytick.major.size': 0})
TYPES = {'IS': 'Ischaemic stroke', 'ICH': 'Intracerebral haemorrhage', 'SAH': 'Subarachnoid haemorrhage'}

def header(fig, title, sub, y=1.0):
    fig.text(0.01, y + 0.075, title, fontsize=15, fontweight='bold', ha='left', va='bottom', color=INK)
    fig.text(0.01, y + 0.025, sub, fontsize=10.5, ha='left', va='bottom', color=INK2)
def save(fig, name):
    fig.savefig(os.path.join(OUT, name + '.png'), dpi=200, bbox_inches='tight', pad_inches=0.25); plt.show()
""")

# ---------------- 1. Journey ----------------
md(r"""
## 1. The search: 8 rounds, about 110 ideas, no idea passing every gate
Every idea had to pass 8 "musts": novelty, guideline change, clinical insight, impact, data access, sample size, external validation, and no-null risk. The engine allowed zero survivors, and it never relaxed a gate to rescue an idea. The right panel shows which gate killed each idea in the last three rounds.
""")
code(r"""
cum = rd('engine_cumulative.csv'); k = rd('engine_kills_by_gate.csv')
fig = plt.figure(figsize=(13, 4.6)); gs = fig.add_gridspec(1, 2, width_ratios=[1, 1.35], wspace=0.28)
ax = fig.add_subplot(gs[0])
x = np.arange(len(cum)); y = cum.cumulative_ideas_about.values
ax.fill_between(x, 0, y, color=CAT[0], alpha=0.10, step='mid'); ax.plot(x, y, color=CAT[0], lw=2.5, marker='o', ms=9, mfc=SURF, mew=2.5)
for xi, yi in zip(x, y): ax.text(xi, yi + 5, f'{yi}', ha='center', fontsize=10, fontweight='bold', color=INK)
ax.plot(x, cum.strict_survivors.values, color=STATUS['withdrawn'][0], lw=2, marker='s', ms=7)
ax.text(x[-1] + 0.15, 4, 'strict survivors: 0', color=STATUS['withdrawn'][0], fontsize=9.5, va='bottom', ha='right', fontweight='bold')
ax.set_xticks(x, cum['round']); ax.set_ylim(0, 128); ax.set_ylabel('Ideas tested (cumulative)'); ax.grid(axis='x', visible=False)
ax.set_title('Ideas tested, round by round', loc='left', fontsize=11, fontweight='bold')
ax = fig.add_subplot(gs[1])
order = ['A1', 'A2', 'A3', 'A4', 'A5', 'D2', 'D3', 'merged']
names = {'A1': 'A1 biomarker not central', 'A2': 'A2 not novel', 'A3': 'A3 no guideline change', 'A4': 'A4 insight overreach',
         'A5': 'A5 impact', 'D2': 'D2 sample size', 'D3': 'D3 no external data', 'merged': 'merged / other'}
cols = dict(zip(order, CAT[:7] + ['#c9c8c2']))
rounds = ['Round 6', 'Round 7', 'Round 8']
for i, r in enumerate(rounds):
    left = 0
    for g in order:
        v = k[(k['round'] == r) & (k.killing_gate == g)].ideas.sum()
        if v == 0: continue
        ax.barh(i, v, left=left, color=cols[g], height=0.62, edgecolor=SURF, linewidth=2)
        if v >= 2: ax.text(left + v / 2, i, str(v), ha='center', va='center', color='white' if g not in ('A4', 'merged') else INK, fontsize=9.5, fontweight='bold')
        left += v
ax.set_yticks(range(3), rounds); ax.invert_yaxis(); ax.set_xlabel('Ideas killed'); ax.grid(axis='y', visible=False)
ax.set_title('Which gate killed them (rounds 6–8)', loc='left', fontsize=11, fontweight='bold')
ax.legend(handles=[mpatches.Patch(color=cols[g], label=names[g]) for g in order], ncol=2, fontsize=8.5, loc='upper center', bbox_to_anchor=(0.5, -0.2))
header(fig, 'The idea engine: strict on purpose', 'Novelty (A2) and "would a guideline sentence change?" (A3) killed most ideas; zero survivors was an allowed, honest output')
save(fig, 's01_idea_engine')
""")

# ---------------- 2. Near miss ----------------
md(r"""
## 2. The closest new idea: the osmolar gap during mannitol (round 8)
The 2020 Neurocritical Care Society edema guideline says there is "insufficient evidence to recommend a cutoff" for the osmolar gap. That was a genuine gap. It still died on sample size: in real ICU data the gap rarely reaches the thresholds used in practice.
""")
code(r"""
og = rd('nearmiss_osmolar_gap.csv')
fig, ax = plt.subplots(figsize=(11, 3.8))
for i, r in og.iterrows():
    c = [CAT[0], CAT[1], CAT[2]][i]
    ax.plot([r.p10, r.p90], [i, i], color=c, lw=2, solid_capstyle='round', alpha=0.55)
    ax.add_patch(FancyBboxPatch((r.p25, i - 0.18), r.p75 - r.p25, 0.36, boxstyle='round,pad=0,rounding_size=0.12', fc=c, ec='none', alpha=0.9))
    ax.plot([r.p50, r.p50], [i - 0.18, i + 0.18], color=SURF, lw=2.5)
    n20 = r.patients_gap_ge20
    ax.text(62, i, f'{r.patients_with_gap:,} patients  ·  gap ≥20: {n20}  ·  gap ≥55: {r.patients_gap_ge55}', va='center', fontsize=9.5, color=INK2)
for t, lab in ((20, 'gap of 20\n"used in practice"'), (55, 'gap of 55\nlinked to mannitol\nlevels')):
    ax.axvline(t, color=STATUS['withdrawn'][0], lw=1.6, ls=(0, (4, 3))); ax.text(t + 0.8, -0.95, lab, fontsize=8.5, color=STATUS['withdrawn'][0], va='top')
ax.set_yticks(range(len(og)), og.database); ax.set_ylim(-1.0, 2.5); ax.set_xlim(-12, 120); ax.invert_yaxis(); ax.grid(axis='y', visible=False)
ax.set_xlabel('Osmolar gap (mOsm/kg): box = middle 50% of values, whiskers = 10th–90th percentile, white line = median')
header(fig, 'A novel question that failed on numbers', 'Values cluster near zero, so too few patients ever reach the guideline-relevant thresholds to estimate a cutoff')
save(fig, 's02_nearmiss_osmolar_gap')
""")

# ---------------- 3. Design ----------------
md(r"""
## 3. How the chosen study was protected
Each box is a step that actually happened, in order. Protocols were hashed (frozen) before any result existed. Every change after that is logged and labelled.
""")
code(r"""
fig, ax = plt.subplots(figsize=(13, 5.2)); ax.axis('off'); ax.set_xlim(0, 13); ax.set_ylim(0, 5.2)
def box(x, y, w, h, title, body, fc, ec):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.02,rounding_size=0.18', fc=fc, ec=ec, lw=1.6))
    ax.text(x + 0.15, y + h - 0.2, title, fontsize=10, fontweight='bold', va='top', color=INK)
    ax.text(x + 0.15, y + h - 0.55, textwrap.fill(body, int(w * 9.2)), fontsize=8.4, va='top', color=INK2, linespacing=1.35)
def arrow(x1, y1, x2, y2):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle='-|>', color=MUTED, lw=1.6, mutation_scale=14))
L = '#eef4fc'; O = '#fdf0ea'; G = '#eef7ee'; R = '#fbeeee'
box(0.1, 3.0, 2.4, 1.9, 'Two US databases', 'MIMIC-IV (1 hospital, 2008–22) and eICU (≈160 hospitals, 2014–15). Data stay local; scripts print aggregates only', L, CAT[0])
box(2.8, 3.0, 2.4, 1.9, 'Protocol frozen', 'Decisions approved one by one, then hashed (G1 07:16; G1-X 09:28) before any glucose result', L, CAT[0])
box(5.5, 3.0, 2.4, 1.9, '10% pilot, held out', 'Data-quality and known-result checks; pilot patients never re-used', L, CAT[0])
box(8.2, 3.0, 2.4, 1.9, 'Main analysis', '≈9,500 patients, 3 stroke types; cluster-bootstrap CIs; mixed model checked on simulated data', L, CAT[0])
box(10.9, 3.0, 2.0, 1.9, 'Sensitivity', '6–10 pre-specified variants per study', L, CAT[0])
box(2.8, 0.3, 3.2, 2.0, 'Logged amendments', '13 changes (8 + 5), each dated with its reason; post hoc ones labelled as such (e.g., diabetes insipidus excluded from "diabetes")', O, CAT[1])
box(6.3, 0.3, 3.2, 2.0, 'Too-good-to-be-true checks', 'A striking "treatment gap" was tested against pharmacy orders and medication-data coverage', O, CAT[1])
box(9.8, 0.3, 3.1, 2.0, 'Outcome', 'Robust findings kept; the treatment gap and the insulin-linked findings were withdrawn', G, STATUS['stands'][0])
for a, b in ((2.5, 2.8), (5.2, 5.5), (7.9, 8.2), (10.6, 10.9)): arrow(a, 3.95, b, 3.95)
arrow(9.4, 3.0, 7.9, 2.32); arrow(9.5, 1.3, 9.8, 1.3); arrow(4.0, 3.0, 4.2, 2.32)
header(fig, 'Study design: built to resist wishful thinking', 'Frozen plans, a held-out pilot, built-in checks, and a log of every change', y=0.93)
save(fig, 's03_study_design')
""")

# ---------------- 4. Waffle ----------------
md("## 4. Who was studied")
code(r"""
coh = rd('fig1_cohorts.csv'); coh = coh[coh.study == 'G1-X']
tcol = {'Ischaemic stroke': CAT[2], 'ICH': CAT[4], 'SAH': CAT[6]}
fig, axs = plt.subplots(1, 2, figsize=(13, 3.4))
for ax, db in zip(axs, ['MIMIC', 'eICU']):
    d = coh[coh.database == db]; cells = []
    for t in ['Ischaemic stroke', 'ICH', 'SAH']: cells += [t] * int(round(d[d.stroke_type == t].patients_analysed.iloc[0] / 50))
    cols_ = 20
    for i, t in enumerate(cells):
        ax.add_patch(mpatches.FancyBboxPatch((i % cols_, -(i // cols_)), 0.82, 0.82, boxstyle='round,pad=0,rounding_size=0.18', fc=tcol[t], ec='none'))
    rows = (len(cells) - 1) // cols_ + 1
    ax.set_xlim(-0.3, cols_ + 0.3); ax.set_ylim(-6.3, 1.0); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title(f'{db}: {int(d.patients_analysed.sum()):,} patients', loc='left', fontsize=12, fontweight='bold', color=DB[db])
fig.legend(handles=[mpatches.Patch(color=tcol[t], label=f'{t} ({int(coh[coh.stroke_type == t].patients_analysed.sum()):,})') for t in tcol],
           loc='lower center', ncol=3, bbox_to_anchor=(0.5, -0.04), fontsize=10)
header(fig, '9,500 stroke patients in US intensive care units', 'Each square = 50 patients with glucose data in the first 72 h (pilot patients excluded)', y=0.92)
save(fig, 's04_cohort_waffle')
""")

# ---------------- 5. Fan charts ----------------
md(r"""
## 5. Glucose over the first 72 hours
Line = median; band = middle 50% of readings; 4-hour bins. The shaded zone is the ADA ICU goal (140–180 mg/dL). The dashed lines mark the insulin threshold (180) and hypoglycaemia (70).
""")
code(r"""
f = rd('glucose_over_time.csv')
fig, axs = plt.subplots(2, 3, figsize=(13.5, 7.2), sharex=True, sharey=True)
for j, t in enumerate(['IS', 'ICH', 'SAH']):
    for i, dm in enumerate([False, True]):
        ax = axs[i, j]; ax.axhspan(140, 180, color='#0ca30c', alpha=0.07, lw=0)
        ax.axhline(180, color=RED[2], lw=1, ls=(0, (4, 3))); ax.axhline(70, color=BLUE[2], lw=1, ls=(0, (4, 3)))
        for db in ['MIMIC', 'eICU']:
            d = f[(f.database == db) & (f.stroke_type == t) & (f.diabetes == dm)].sort_values('hour_mid')
            ax.fill_between(d.hour_mid, d.p25, d.p75, color=DB[db], alpha=0.16, lw=0)
            ax.plot(d.hour_mid, d.p50, color=DB[db], lw=2.4)
        ax.set_ylim(60, 280); ax.set_xlim(0, 72); ax.set_xticks([0, 12, 24, 36, 48, 60, 72]); ax.grid(axis='x', visible=False)
        if i == 0: ax.set_title(TYPES[t], loc='left', fontsize=11, fontweight='bold')
        if j == 0: ax.set_ylabel(('With diabetes' if dm else 'Without diabetes') + '\nglucose (mg/dL)')
        if i == 1: ax.set_xlabel('Hours after ICU admission')
axs[0, 2].text(71, 183, 'insulin threshold 180', ha='right', va='bottom', fontsize=8, color=RED[2])
axs[0, 2].text(71, 72, 'hypoglycaemia 70', ha='right', va='bottom', fontsize=8, color=BLUE[2])
axs[0, 2].text(71, 160, 'ADA ICU goal', ha='right', va='center', fontsize=8, color='#0a7a0a')
fig.legend(handles=[Line2D([0], [0], color=DB[d], lw=3, label=d) for d in DB], loc='lower right', bbox_to_anchor=(1.0, 1.0), ncol=2, fontsize=10)
header(fig, 'Patients without diabetes sit near normal glucose; patients with diabetes run high', 'Line = median, band = middle 50% of readings. Diabetic glucose starts high and settles within about 12 h, still close to the 180 line', y=0.95)
save(fig, 's05_glucose_fan_charts')
""")

# ---------------- 6. Time budget ----------------
md(r"""
## 6. The 72-hour glucose "time budget" (ADA 2026 bands)
The share of all observed patient-time spent in each glucose band.
""")
code(r"""
b = rd('ada_time_budget.csv')
bands = [('pct_lt70', '<70 hypoglycaemia', BLUE[3]), ('pct_70_139', '70–139', BLUE[0]), ('pct_140_180', '140–180 ADA goal', MID), ('pct_gt180', '>180 above insulin threshold', RED[2])]
fig, ax = plt.subplots(figsize=(13, 6.2)); labels = []; yy = 0; ticks = []
for t in ['IS', 'ICH', 'SAH']:
    for dm in [False, True]:
        for db in ['MIMIC', 'eICU']:
            r = b[(b.stroke_type == t) & (b.diabetes == dm) & (b.database == db)].iloc[0]; left = 0
            for col, lab, c in bands:
                ax.barh(yy, r[col], left=left, color=c, height=0.78, edgecolor=SURF, linewidth=2)
                if r[col] >= 6: ax.text(left + r[col] / 2, yy, f'{r[col]:.0f}%', ha='center', va='center', fontsize=8.5, color='white' if c in (BLUE[3], RED[2]) else INK)
                left += r[col]
            ticks.append((yy, f"{'Diabetes' if dm else 'No diabetes'} · {db}")); yy += 1
        yy += 0.25
    yy += 0.6
for y_, l_ in ticks: ax.text(-1, y_, l_, ha='right', va='center', fontsize=9, color=INK2)
ystarts = [0, 4.85, 9.7]
for ys, t in zip(ystarts, ['IS', 'ICH', 'SAH']): ax.text(-27, ys + 1.6, TYPES[t].replace(' ', '\n', 1), fontsize=10, fontweight='bold', va='center', ha='left')
ax.set_yticks([]); ax.set_xlim(0, 100); ax.invert_yaxis(); ax.set_xlabel('% of observed patient-time, first 72 h'); ax.grid(axis='y', visible=False)
ax.legend(handles=[mpatches.Patch(color=c, label=l) for _, l, c in bands], ncol=4, loc='lower center', bbox_to_anchor=(0.45, 1.0), fontsize=9.5)
header(fig, 'A third of diabetic patients’ time is above 180 mg/dL; true lows are rare', 'Diverging colours: blue = low, gray = goal band, red = high', y=1.03)
save(fig, 's06_time_budget')
""")

# ---------------- 7. Donuts ----------------
md(r"""
## 7. Intracerebral haemorrhage and the INTERACT3 target (G1)
INTERACT3 target: 110–140 mg/dL without diabetes and 140–180 with diabetes. Each slice is a share of all observed patient-time.
""")
code(r"""
cmp_ = rd('g1_time_composition.csv')
fig, axs = plt.subplots(1, 4, figsize=(13.5, 4.0))
seg = [('pct_below', 'below target', BLUE[1]), ('pct_in', 'in target', '#0ca30c'), ('pct_above', 'above target', RED[2])]
for ax, (db, dm) in zip(axs, [('MIMIC', False), ('eICU', False), ('MIMIC', True), ('eICU', True)]):
    r = cmp_[(cmp_.database == db) & (cmp_.diabetes == dm)].iloc[0]; start = 90
    for col, lab, c in seg:
        ang = 360 * r[col] / 100; ax.add_patch(Wedge((0, 0), 1, start - ang, start, width=0.32, fc=c, ec=SURF, lw=2.5))
        mid = np.deg2rad(start - ang / 2); ax.text(1.22 * np.cos(mid), 1.22 * np.sin(mid), f'{r[col]:.0f}%', ha='center', va='center', fontsize=9.5, color=INK2)
        start -= ang
    ax.text(0, 0.08, f"{r.pct_in:.0f}%", ha='center', va='center', fontsize=20, fontweight='bold', color='#0a7a0a')
    ax.text(0, -0.25, 'in target', ha='center', va='center', fontsize=9, color=INK2)
    ax.set_xlim(-1.45, 1.45); ax.set_ylim(-1.45, 1.45); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title(f"{db} · {'diabetes' if dm else 'no diabetes'}\n(n = {int(r.patients):,})", fontsize=10, color=DB[db], fontweight='bold')
fig.legend(handles=[mpatches.Patch(color=c, label=l) for _, l, c in seg], loc='lower center', ncol=3, bbox_to_anchor=(0.5, -0.06), fontsize=10)
header(fig, 'About 40% of time in the INTERACT3 range without diabetes, about 30% with diabetes', 'Without diabetes the "miss" splits evenly between normal-low and high glucose; true hyperglycaemia >180 is about 5% of time', y=0.95)
save(fig, 's07_interact3_donuts')
""")

# ---------------- 8. ECDF ----------------
md("## 8. How patients are spread: per-patient time in the INTERACT3 target (ICH)")
code(r"""
q = rd('g1_tir_percentiles.csv'); g1x = rd('fig2_g1_attainment_and_sensitivity.csv')
fig, ax = plt.subplots(figsize=(11, 4.6))
for db in ['MIMIC', 'eICU']:
    for dm, ls in ((False, '-'), (True, (0, (5, 3)))):
        d = q[(q.database == db) & (q.diabetes == dm)].sort_values('percentile')
        ax.plot(d.tir_pct, 100 - d.percentile, color=DB[db], lw=2.6, ls=ls)
        y50 = g1x[(g1x.analysis == 'main') & (g1x.database == db) & (g1x.group == ('diabetes' if dm else 'no diabetes'))].pct_tir_ge50.iloc[0]
        ax.plot(50, y50, 'o', color=DB[db], ms=8, mec=SURF, mew=2)
        ax.text(51.5 if db == 'eICU' else 48.5, y50 + 1.2, f"{y50:.0f}%", fontsize=9, color=DB[db], fontweight='bold', ha='left' if db == 'eICU' else 'right')
ax.axvline(50, color=MUTED, lw=1, ls=(0, (2, 3)))
ax.set_xlabel('Per-patient % of time in INTERACT3 target'); ax.set_ylabel('% of patients reaching at least this level'); ax.set_xlim(0, 100); ax.set_ylim(0, 102)
ax.legend(handles=[Line2D([0], [0], color=DB['MIMIC'], lw=2.6, label='MIMIC'), Line2D([0], [0], color=DB['eICU'], lw=2.6, label='eICU'),
                   Line2D([0], [0], color=INK2, lw=2.2, label='no diabetes'), Line2D([0], [0], color=INK2, lw=2.2, ls=(0, (5, 3)), label='diabetes')], loc='upper right', ncol=2)
header(fig, 'Only about 1 in 3 to 2 in 5 non-diabetic patients spend at least half the time in target', 'Curves from percentiles of the per-patient distribution; dots = exact share of patients with ≥50% of time in target', y=0.93)
save(fig, 's08_tir_distribution')
""")

# ---------------- 9. Robustness ----------------
md("## 9. Is it robust? Ten pre-specified ways to recompute the main result (ICH, no diabetes)")
code(r"""
g1 = rd('fig2_g1_attainment_and_sensitivity.csv')
lab = {'main': 'Main analysis', 'S1 lab only': 'Lab glucose only', 'S2 >=6 values': '≥6 glucose values', 'S3a no-diabetes target for all': 'Non-diabetic target for all',
       'S4a cap 4 h': 'Carry-forward 4 h', 'S4b cap 8 h': 'Carry-forward 8 h', 'S5 7-day window': '7-day window', 'S7 observed >=12 h': 'Observed ≥12 h',
       'S6a era 2008-2013': 'MIMIC 2008–2013', 'S6b era 2014-2022': 'MIMIC 2014–2022'}
s = g1[(g1.group == 'no diabetes') & g1.analysis.isin(lab)]
fig, ax = plt.subplots(figsize=(11, 5.4))
for k_, db in enumerate(['MIMIC', 'eICU']):
    r0 = s[(s.analysis == 'main') & (s.database == db)].iloc[0]
    ax.axvspan(r0.tir_lo, r0.tir_hi, color=DB[db], alpha=0.09, lw=0)
    for i, a in enumerate(lab):
        r = s[(s.analysis == a) & (s.database == db)]
        if not len(r): continue
        r = r.iloc[0]; y = i + (k_ - .5) * 0.32
        ax.plot([r.tir_lo, r.tir_hi], [y, y], color=DB[db], lw=3, solid_capstyle='round', alpha=0.55)
        ax.plot(r.tir_mean, y, 'o', color=DB[db], ms=9, mec=SURF, mew=2)
ax.set_yticks(range(len(lab)), list(lab.values())); ax.invert_yaxis(); ax.set_xlim(30, 48); ax.grid(axis='y', visible=False)
ax.set_xlabel('Mean % of time in INTERACT3 target (95% CI)')
ax.legend(handles=[Line2D([0], [0], marker='o', ls='', color=DB[d], ms=9, label=d) for d in DB], loc='lower right')
header(fig, 'The answer barely moves: 37–42% in every variant', 'Shaded bands: 95% CI of each database’s main estimate', y=0.93)
save(fig, 's09_robustness')
""")

# ---------------- 10. Funnel ----------------
md(r"""
## 10. Do hospitals differ? A funnel plot of 24 eICU hospitals (ICH)
Each dot is a hospital, anonymised, with at least 20 ICH patients. The lines are the 95% and 99.8% limits expected from chance alone around the overall rate.
""")
code(r"""
fu = rd('g1_eicu_hospital_funnel.csv')
num = fu[fu.in_target_ge50 != '<10'].copy(); num['k'] = num.in_target_ge50.astype(int); num['p'] = 100 * num.k / num.patients
p0 = num.k.sum() / num.patients.sum(); n = np.linspace(15, fu.patients.max() * 1.08, 200)
fig, ax = plt.subplots(figsize=(11, 4.8))
for z, a in ((1.96, 0.16), (3.09, 0.08)):
    se = np.sqrt(p0 * (1 - p0) / n); ax.fill_between(n, 100 * (p0 - z * se), 100 * (p0 + z * se), color=CAT[1], alpha=a, lw=0)
ax.axhline(100 * p0, color=CAT[1], lw=1.5)
ax.scatter(num.patients, num.p, s=70, color=CAT[1], edgecolor=SURF, linewidth=1.5, zorder=3)
sup = fu[fu.in_target_ge50 == '<10']
for _, r in sup.iterrows():
    ax.plot([r.patients, r.patients], [0, 100 * 9 / r.patients], color=MUTED, lw=2.5, solid_capstyle='round', zorder=2)
ax.text(sup.patients.max() + 2, 8, f'gray bars: {len(sup)} hospitals with <10 patients in target\n(suppressed; shown as the possible range)', fontsize=8.5, color=MUTED, va='bottom')
ax.text(n[-1], 100 * p0 + 1, f'pooled rate, shown hospitals {100 * p0:.0f}%', ha='right', va='bottom', fontsize=9, color=CAT[1], fontweight='bold')
ax.set_xlabel('ICH patients in the hospital'); ax.set_ylabel('% of patients ≥50% of time in target'); ax.set_ylim(0, 85); ax.set_xlim(15, n[-1])
header(fig, 'Most hospitals sit inside the chance limits', 'Adjusted median odds ratio 1.22 (95% CI 1.06–2.04): modest variation once case mix is accounted for', y=0.93)
save(fig, 's10_hospital_funnel')
""")

# ---------------- 11. Era ----------------
md("## 11. Practice changed over 15 years (MIMIC, ICH without diabetes)")
code(r"""
e = g1[(g1.database == 'MIMIC') & (g1.group == 'no diabetes') & g1.analysis.isin(['S6a era 2008-2013', 'S6b era 2014-2022'])].set_index('analysis')
fig, ax = plt.subplots(figsize=(8, 4.6)); xs = [0, 1]
for col, lab_, c in (('below_median', 'time below 110 (normal-low)', BLUE[2]), ('above_median', 'time above 140', RED[2]), ('tir_median', 'time in target', '#0ca30c')):
    v = [e.loc['S6a era 2008-2013', col], e.loc['S6b era 2014-2022', col]]
    ax.plot(xs, v, color=c, lw=3, marker='o', ms=11, mec=SURF, mew=2.5)
    ax.text(-0.06, v[0], f'{v[0]:.0f}%', ha='right', va='center', fontsize=10, color=c, fontweight='bold')
    ax.text(1.06, v[1], f'{v[1]:.0f}%  {lab_}', ha='left', va='center', fontsize=10, color=c, fontweight='bold')
ax.set_xticks(xs, ['2008–2013', '2014–2022']); ax.set_xlim(-0.35, 1.9); ax.set_ylim(0, 48); ax.set_ylabel('Median % of observed time'); ax.grid(axis='x', visible=False)
header(fig, 'Less high glucose, more time in normal-low range', 'Consistent with the post-2009 move away from tight glucose control', y=0.93)
save(fig, 's11_era_change')
""")

# ---------------- 12. Hypo dumbbell ----------------
md("## 12. Hypoglycaemia: how much is real? Bedside readings vs lab-confirmed")
code(r"""
gx = rd('fig5_g1x_exposure_and_hypoglycaemia.csv')
fig, ax = plt.subplots(figsize=(11, 4.4)); yt = []; i = 0
for t in ['IS', 'ICH', 'SAH']:
    for db in ['MIMIC', 'eICU']:
        a = gx[(gx.analysis == 'main') & (gx.group == 'all') & (gx.database == db) & (gx.stroke_type == t)].iloc[0].pct_hypo70
        b_ = gx[(gx.analysis == 'S1 lab only') & (gx.group == 'all') & (gx.database == db) & (gx.stroke_type == t)].iloc[0].pct_hypo70
        ax.plot([b_, a], [i, i], color=GRID, lw=6, solid_capstyle='round', zorder=1)
        ax.plot(b_, i, 'o', ms=11, color=SURF, mec=DB[db], mew=2.5, zorder=2); ax.plot(a, i, 'o', ms=11, color=DB[db], mec=SURF, mew=2, zorder=3)
        ax.text(a + 0.18, i, f'{a:.1f}%', va='center', fontsize=9, color=INK2); ax.text(b_ - 0.18, i, f'{b_:.1f}%', va='center', ha='right', fontsize=9, color=MUTED)
        yt.append(f'{TYPES[t]} · {db}'); i += 1
    i += 0.5
ax.set_yticks([0, 1, 2.5, 3.5, 5, 6], yt); ax.invert_yaxis(); ax.set_xlim(-0.5, 8.5); ax.grid(axis='y', visible=False)
ax.set_xlabel('% of patients with any glucose <70 mg/dL in 72 h')
ax.legend(handles=[Line2D([0], [0], marker='o', ls='', ms=10, color=INK2, label='all readings (bedside + lab)'),
                   Line2D([0], [0], marker='o', ls='', ms=10, color=SURF, mec=INK2, mew=2, label='lab values only')], loc='lower right')
header(fig, 'Most recorded lows are bedside readings with no lab confirmation', 'Lab-only rates are 2–4 times lower; treated as a measurement caveat', y=0.93)
save(fig, 's12_hypo_bedside_vs_lab')
""")

# ---------------- 13. What we caught ----------------
md(r"""
## 13. What we caught: the "treatment gap" that was not real
At first it looked as if most patients with persistent high glucose never received insulin within 24 h. Checking against pharmacy orders (MIMIC) and medication-data coverage (eICU) showed that this was missing data.
""")
code(r"""
cap = rd('fig8_insulin_capture_check.csv')
pairs = {'MIMIC': ('inputevents only (main)', 'inputevents + prescription orders', 'ICU chart only', '+ pharmacy orders'),
         'eICU': ('all hospitals (main)', 'hospitals with >=80% medication data', 'all hospitals', 'hospitals with good\nmedication data')}
fig, axs = plt.subplots(1, 2, figsize=(12.5, 4.8), sharey=True)
for ax, db in zip(axs, ['MIMIC', 'eICU']):
    a0, a1, l0, l1 = pairs[db]
    for t, c in zip(['IS', 'ICH', 'SAH'], [CAT[2], CAT[4], CAT[6]]):
        v0 = cap[(cap.database == db) & (cap.stroke_type == t) & (cap.insulin_source == a0)].pct_insulin_24h.iloc[0]
        v1 = cap[(cap.database == db) & (cap.stroke_type == t) & (cap.insulin_source == a1)].pct_insulin_24h.iloc[0]
        ax.annotate('', xy=(1, v1), xytext=(0, v0), arrowprops=dict(arrowstyle='-|>', color=c, lw=2.6, mutation_scale=16))
        ax.plot(0, v0, 'o', ms=10, color=SURF, mec=c, mew=2.5); ax.plot(1, v1, 'o', ms=10, color=c)
        off = {('eICU', 'ICH'): 2.2, ('eICU', 'IS'): -2.2}.get((db, t), 0)
        ax.text(1.06, v1 + off, f'{v1:.0f}%  {TYPES[t].split()[0]}', va='center', fontsize=9.5, color=c, fontweight='bold')
        ax.text(-0.06, v0 + off, f'{v0:.0f}%', va='center', ha='right', fontsize=9.5, color=c)
    ax.set_xticks([0, 1], [l0, l1]); ax.set_xlim(-0.35, 1.75); ax.set_ylim(0, 105); ax.grid(axis='x', visible=False)
    ax.set_title(db, loc='left', fontsize=12, fontweight='bold', color=DB[db])
axs[0].set_ylabel('% given insulin within 24 h of persistent hyperglycaemia')
header(fig, 'A striking finding, withdrawn after checking the data source', 'Once insulin is captured more completely, the apparent gap largely disappears; the "treatment gap" result was withdrawn', y=0.93)
save(fig, 's13_what_we_caught')
""")

# ---------------- 14. Rejected causal design ----------------
md(r"""
## 14. Why a causal *Critical Care* paper was not possible
A target trial emulation needs enough patients who actually followed each strategy. Before INTERACT3, very few were started on insulin early.
""")
code(r"""
g2 = rd('g2_emulation_counts.csv')
fig, ax = plt.subplots(figsize=(11, 3.9)); yt = []
for i, (_, r) in enumerate(g2.iterrows()):
    ax.barh(i, r.eligible_crossing_threshold, color=MID, height=0.62)
    ax.barh(i, r.started_insulin_within_6h, color=DB[r.database], height=0.62)
    ax.text(r.eligible_crossing_threshold + 10, i, f'{r.started_insulin_within_6h} of {r.eligible_crossing_threshold} eligible got insulin within 6 h', va='center', fontsize=9.5, color=INK)
    yt.append(f"{r.database} · {r.group}")
ax.set_yticks(range(len(g2)), yt); ax.invert_yaxis(); ax.set_xlim(0, 1050); ax.grid(axis='y', visible=False)
ax.set_xlabel('Patients (insulin-naive, glucose crossed the start threshold)')
header(fig, 'Too few patients received the strategy to emulate a trial', 'About 35 deaths would sit in the key arm: far too few to detect a realistic effect', y=0.93)
save(fig, 's14_rejected_emulation')
""")

# ---------------- 15. Scorecard ----------------
md("## 15. Scorecard: what stands, and what was withdrawn")
code(r"""
sc_ = rd('scorecard.csv')
fig, ax = plt.subplots(figsize=(12.5, 5.0)); ax.axis('off'); ax.set_xlim(0, 12.5); ax.set_ylim(0, len(sc_) + 0.6)
for i, r in sc_.iterrows():
    y = len(sc_) - i - 0.4; c, icon = STATUS[r.status]
    ax.add_patch(FancyBboxPatch((0.1, y - 0.38), 12.2, 0.76, boxstyle='round,pad=0,rounding_size=0.15', fc=SURF if i % 2 else '#f5f4f1', ec='none'))
    ax.add_patch(FancyBboxPatch((0.25, y - 0.24), 1.75, 0.48, boxstyle='round,pad=0,rounding_size=0.22', fc=c, ec='none'))
    ax.text(1.125, y, f'{icon}  {r.status.upper()}', ha='center', va='center', fontsize=8.6, fontweight='bold', color='white' if r.status != 'caveat' else INK)
    ax.text(2.25, y, r.finding, va='center', fontsize=10.2, color=INK)
header(fig, 'Honest bottom line', 'Solid descriptive evidence across two databases and three stroke types; claims that failed checks were withdrawn', y=0.9)
save(fig, 's15_scorecard')
""")

md(r"""
---
**Sources and reproducibility.**
- Tables were built by `build_figure_data.py` and `build_showcase_data.py` from the study's frozen-protocol outputs.
- Protocol hashes: G1 4dfa70f2…, G1-X 1666dfe2….
- Amendments are logged with dates and reasons.
- This notebook only draws figures.
""")

nb = {"cells": [], "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 5}
for i, (t, s) in enumerate(CELLS):
    c = {"cell_type": t, "metadata": {}, "source": s.splitlines(keepends=True), "id": f"s{i:02d}"}
    if t == "code": c.update({"execution_count": None, "outputs": []})
    nb["cells"].append(c)
os.makedirs("kaggle_kernel", exist_ok=True)
json.dump(nb, open("kaggle_kernel/glucose_showcase.ipynb", "w"), indent=1)
print("showcase notebook written:", sum(1 for t, _ in CELLS if t == "code"), "code cells")
if "--run-local" in sys.argv:
    import matplotlib; matplotlib.use("Agg"); os.environ["FIG_OUT"] = "local_check"; g = {}
    for t, s in CELLS:
        if t == "code": exec(s, g)
    print("local run ok")
