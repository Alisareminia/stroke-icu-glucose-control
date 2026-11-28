#!/usr/bin/env python3
"""Publication-style figure notebook (glucose study only): 3 main figures + 1 extended-data figure, journal layout.
Writes kaggle_kernel/glucose_publication_figures.ipynb; --run-local renders here into local_check/ (PNG 600 dpi + PDF).
Reads the aggregate tables of the showcase dataset (no patient-level data). Run from 9_publication_figures/."""
import json, os, sys
CELLS = []
md = lambda s: CELLS.append(("markdown", s.strip("\n")))
code = lambda s: CELLS.append(("code", s.strip("\n")))

md(r"""
# Glucose control after stroke in US intensive care units: publication figures
- **Content:** three main figures and one extended-data figure, drawn from aggregate result tables only.
- **Sources:** MIMIC-IV v3.1 (single centre, 2008–2022) and eICU-CRD (multicentre, 2014–2015). There are no patient-level data, and cells with fewer than 10 patients are suppressed.
- **Design:** protocols were frozen before analysis and a 10% pilot was held out. Pilot patients are excluded from every figure.
""")

code(r"""
import os, glob
import numpy as np, pandas as pd
import matplotlib as mpl, matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

hits = glob.glob('/kaggle/input/**/scorecard.csv', recursive=True) + glob.glob('../8_kaggle_showcase/data/scorecard.csv')
DATA = os.path.dirname(hits[0]); OUT = os.environ.get('FIG_OUT', '.'); os.makedirs(OUT, exist_ok=True)
rd = lambda f: pd.read_csv(os.path.join(DATA, f))

MM = 1 / 25.4                      # millimetres -> inches; journal double column = 180 mm
MIMIC, EICU = '#0072B2', '#D55E00' # Okabe–Ito blue / vermilion (colour-blind safe)
DBC = {'MIMIC': MIMIC, 'eICU': EICU}; DBN = {'MIMIC': 'MIMIC-IV', 'eICU': 'eICU-CRD'}
INK, GREY, LIGHT = '#222222', '#6E6E6E', '#BDBDBD'
# one glucose scale for every figure: blue = below target, grey = in range, red = above
G_LOW2, G_LOW1, G_MID, G_HIGH1, G_HIGH2 = '#2166AC', '#92C5DE', '#CFCFCF', '#F4A582', '#B2182B'
G_LINE = {'below': '#4393C3', 'in': '#7A7A7A', 'above': '#D6604D'}
mpl.rcParams.update({
    'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Helvetica', 'Liberation Sans', 'Nimbus Sans', 'DejaVu Sans'],
    'font.size': 7, 'axes.labelsize': 7, 'axes.titlesize': 7, 'xtick.labelsize': 6.5, 'ytick.labelsize': 6.5, 'legend.fontsize': 6.5,
    'axes.linewidth': 0.6, 'xtick.major.width': 0.6, 'ytick.major.width': 0.6, 'xtick.major.size': 2.5, 'ytick.major.size': 2.5,
    'xtick.direction': 'out', 'ytick.direction': 'out', 'axes.spines.top': False, 'axes.spines.right': False,
    'axes.edgecolor': INK, 'axes.labelcolor': INK, 'xtick.color': INK, 'ytick.color': INK, 'text.color': INK,
    'axes.grid': False, 'legend.frameon': False, 'figure.dpi': 150, 'savefig.dpi': 600, 'pdf.fonttype': 42, 'ps.fonttype': 42,
    'lines.solid_capstyle': 'round', 'figure.facecolor': 'white', 'axes.facecolor': 'white'})
TYPES = {'IS': 'Ischaemic stroke', 'ICH': 'Intracerebral haemorrhage', 'SAH': 'Subarachnoid haemorrhage'}

def letter(ax, s, x=-0.16, y=1.04):
    ax.text(x, y, s, transform=ax.transAxes, fontsize=9, fontweight='bold', va='bottom', ha='left')
def save(fig, name):
    for ext in ('pdf', 'png'): fig.savefig(os.path.join(OUT, f'{name}.{ext}'), bbox_inches='tight', pad_inches=0.02)
    plt.show()

fan = rd('glucose_over_time.csv'); bud = rd('ada_time_budget.csv'); comp = rd('g1_time_composition.csv')
tq = rd('g1_tir_percentiles.csv'); g1 = rd('fig2_g1_attainment_and_sensitivity.csv'); fu = rd('g1_eicu_hospital_funnel.csv')
gx = rd('fig5_g1x_exposure_and_hypoglycaemia.csv'); cap = rd('fig8_insulin_capture_check.csv'); em = rd('g2_emulation_counts.csv')
print('tables loaded from', DATA)
""")

# ======================= FIGURE 1 =======================
code(r"""
from matplotlib.colors import LinearSegmentedColormap, Normalize
nodes = [(80, G_LOW2), (112, G_LOW1), (150, '#EDEDED'), (185, G_HIGH1), (230, G_HIGH2)]
gmap = LinearSegmentedColormap.from_list('glucose', [((v - 80) / 150, c) for v, c in nodes]); gnorm = Normalize(80, 230)
rows, ypos, heads, y = [], [], [], 0.0
for t in ('IS', 'ICH', 'SAH'):
    heads.append((y - 0.75, TYPES[t]))
    for dm in (False, True):
        for db in ('MIMIC', 'eICU'):
            rows.append((t, dm, db)); ypos.append(y); y += 1
        y += 0.3
    y += 0.9
fig = plt.figure(figsize=(180 * MM, 104 * MM))
gs = fig.add_gridspec(1, 3, width_ratios=[3.1, 1.35, 0.95], wspace=0.07, left=0.175, right=0.985, top=0.95, bottom=0.2)
axa, axb, axc = (fig.add_subplot(gs[0, k]) for k in range(3))
edges = np.arange(0, 76, 4)
for (t, dm, db), yy in zip(rows, ypos):
    d = fan[(fan.database == db) & (fan.stroke_type == t) & (fan.diabetes == dm)].set_index('hour_mid').reindex(edges[:-1] + 2)
    axa.pcolormesh(edges, [yy - 0.44, yy + 0.44], d.p50.values[None, :], cmap=gmap, norm=gnorm, edgecolor='white', linewidth=0.35)
    first, last = d.p50.iloc[0], d.p50.iloc[-1]
    axb.plot([first, last], [yy, yy], color=DBC[db], lw=0.9, alpha=0.75)
    axb.plot(first, yy, 'o', ms=3.3, mfc='white', mec=DBC[db], mew=0.8); axb.plot(last, yy, 'o', ms=3.3, color=DBC[db], mec='white', mew=0.4)
    iqr = float((d.p75 - d.p25).mean())
    axc.barh(yy, iqr, height=0.7, color=DBC[db], alpha=0.85); axc.text(iqr + 2, yy, f'{iqr:.0f}', va='center', fontsize=5.8)
labs = [f"{'Diabetes' if dm else 'No diabetes'} · {DBN[db]}" for t, dm, db in rows]
for ax in (axa, axb, axc):
    ax.set_ylim(ypos[-1] + 0.7, -1.3); ax.tick_params(axis='y', length=0); ax.spines['left'].set_visible(False)
axa.set_yticks(ypos, labs, fontsize=6); axb.set_yticks([]); axc.set_yticks([])
for yh, txt in heads: axa.text(-0.015, yh, txt, transform=axa.get_yaxis_transform(), ha='right', va='center', fontsize=6.6, fontweight='bold')
axa.set_xlim(0, 72); axa.set_xticks([0, 12, 24, 36, 48, 60, 72]); axa.set_xlabel('Hours from ICU admission'); axa.spines['bottom'].set_visible(False)
for xv in (24, 48): axa.axvline(xv, color='white', lw=1.2)
for xv, lab in ((140, ''), (180, '180')): axb.axvline(xv, color=GREY, lw=0.5, ls=(0, (3, 2)))
axb.axvspan(140, 180, color='#F2F2F2', lw=0, zorder=0)
axb.set_xlim(95, 235); axb.set_xticks([100, 140, 180, 220]); axb.set_xlabel('Median glucose (mg/dL)')
axb.text(0.1, 1.0, '○ first 4 h   ● hour 68–72', transform=axb.transAxes, fontsize=5.8, color=GREY, va='bottom')
axc.set_xlim(0, 125); axc.set_xticks([0, 50, 100]); axc.set_xlabel('Spread, IQR (mg/dL)')
axc.text(0.12, 1.0, 'MIMIC-IV', transform=axc.transAxes, color=MIMIC, fontsize=5.8, fontweight='bold', va='bottom')
axc.text(0.62, 1.0, 'eICU-CRD', transform=axc.transAxes, color=EICU, fontsize=5.8, fontweight='bold', va='bottom')
letter(axa, 'a', x=-0.33, y=1.0); letter(axb, 'b', x=-0.06, y=0.995); letter(axc, 'c', x=-0.1, y=0.995)
cax = fig.add_axes([0.175 + 0.16, 0.055, 0.32, 0.022])
cb = fig.colorbar(mpl.cm.ScalarMappable(norm=gnorm, cmap=gmap), cax=cax, orientation='horizontal')
cb.set_ticks([80, 110, 140, 180, 230]); cb.outline.set_linewidth(0.4); cb.ax.tick_params(labelsize=6, length=2)
cax.text(-0.02, 0.5, 'Median glucose (mg/dL)', transform=cax.transAxes, ha='right', va='center', fontsize=6.3)
save(fig, 'Figure1_glucose_landscape')
""")
md(r"""
**Figure 1 | Glucose landscape over the first 72 hours in the ICU, by stroke type, diabetes status and database.**
Each row is one group, and the three panels share the rows, so each row can be read across.

**a.** Median glucose of all readings (laboratory and bedside) in 4-hour bins.
- The colour scale runs 80–230 mg/dL: blue tones are below about 110 mg/dL, grey is in range, and red tones are above 180 mg/dL. This glucose scale is used in every figure.
- White lines mark 24 and 48 hours.

**b.** Median glucose in the first 4 hours (open circles) and at hours 68–72 (filled circles).
- The shaded band is the ADA ICU goal of 140–180 mg/dL.

**c.** Within-bin glucose spread: the interquartile range, averaged over the 18 bins.

**Notes:**
- MIMIC-IV is shown in blue and eICU-CRD in vermilion.
- Patients analysed: MIMIC-IV n = 1,882 / 1,323 / 710 and eICU-CRD n = 3,599 / 1,567 / 419 for ischaemic stroke / ICH / SAH. Every bin contains at least 25 patients.
""")

# ======================= FIGURE 2 =======================
code(r"""
fig = plt.figure(figsize=(180 * MM, 118 * MM))
gs = fig.add_gridspec(2, 2, wspace=0.42, hspace=0.5, left=0.13, right=0.98, top=0.95, bottom=0.09)
# a  time composition (share of observed patient-time)
ax = fig.add_subplot(gs[0, 0]); rows = [('MIMIC', False), ('eICU', False), ('MIMIC', True), ('eICU', True)]
segs = [('pct_below', 'Below', G_LOW1), ('pct_in', 'In target', G_MID), ('pct_above', 'Above', G_HIGH1)]
for i, (db, dm) in enumerate(rows):
    r = comp[(comp.database == db) & (comp.diabetes == dm)].iloc[0]; left = 0
    for col, lab, c in segs:
        ax.barh(i, r[col], left=left, color=c, height=0.66, edgecolor='white', linewidth=0.8)
        ax.text(left + r[col] / 2, i, f'{r[col]:.0f}', ha='center', va='center', fontsize=6.3, color=INK, fontweight='bold' if col == 'pct_in' else 'normal')
        left += r[col]
ax.set_yticks(range(4), [f"{DBN[db]}" for db, _ in rows]); ax.invert_yaxis(); ax.set_xlim(0, 100); ax.set_xticks([0, 25, 50, 75, 100])
for k, lab in ((0.5, 'No diabetes'), (2.5, 'Diabetes')): ax.text(-0.42, k, lab, transform=ax.get_yaxis_transform(), rotation=90, ha='center', va='center', fontsize=6.5, color=GREY)
ax.set_xlabel('Share of observed patient-time (%)'); ax.tick_params(axis='y', length=0); ax.spines['left'].set_visible(False)
for x0, (col, lab, c), lc in zip((16, 50, 85), segs, (G_LINE['below'], G_LINE['in'], G_LINE['above'])): ax.text(x0, -0.75, lab, ha='center', va='bottom', fontsize=6.3, color=lc, fontweight='bold')
letter(ax, 'a', x=-0.48)
# b  per-patient distribution (exceedance)
ax = fig.add_subplot(gs[0, 1])
for db in ('MIMIC', 'eICU'):
    for dm, ls in ((False, '-'), (True, (0, (3, 1.5)))):
        d = tq[(tq.database == db) & (tq.diabetes == dm)].sort_values('percentile')
        ax.plot(d.tir_pct, 100 - d.percentile, color=DBC[db], lw=1.1, ls=ls)
        y50 = g1[(g1.analysis == 'main') & (g1.database == db) & (g1.group == ('diabetes' if dm else 'no diabetes'))].pct_tir_ge50.iloc[0]
        ax.plot(50, y50, 'o', ms=3.2, color=DBC[db], mec='white', mew=0.6, zorder=4)
ax.axvline(50, color=GREY, lw=0.5, ls=(0, (1, 1.5)))
ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.set_xticks([0, 25, 50, 75, 100])
ax.set_xlabel('Time in INTERACT3 target per patient (%)'); ax.set_ylabel('Patients at or above level (%)')
ax.plot([52, 60], [70, 70], color=GREY, lw=1.1); ax.text(62, 70, 'No diabetes', va='center', fontsize=6.3, color=GREY)
ax.plot([52, 60], [62, 62], color=GREY, lw=1.1, ls=(0, (3, 1.5))); ax.text(62, 62, 'Diabetes', va='center', fontsize=6.3, color=GREY)
ax.text(52, 90, 'MIMIC-IV', color=MIMIC, fontsize=6.5, fontweight='bold'); ax.text(52, 81, 'eICU-CRD', color=EICU, fontsize=6.5, fontweight='bold')
letter(ax, 'b')
# c  robustness
ax = fig.add_subplot(gs[1, 0])
lab = {'main': 'Primary analysis', 'S1 lab only': 'Laboratory glucose only', 'S2 >=6 values': '≥6 glucose values',
       'S3a no-diabetes target for all': 'Non-diabetic target for all', 'S4a cap 4 h': 'Carry-forward 4 h', 'S4b cap 8 h': 'Carry-forward 8 h',
       'S5 7-day window': '7-day window', 'S7 observed >=12 h': 'Observed ≥12 h', 'S6a era 2008-2013': 'Years 2008–2013', 'S6b era 2014-2022': 'Years 2014–2022'}
s = g1[(g1.group == 'no diabetes') & g1.analysis.isin(lab)]
for k, db in enumerate(('MIMIC', 'eICU')):
    r0 = s[(s.analysis == 'main') & (s.database == db)].iloc[0]; ax.axvspan(r0.tir_lo, r0.tir_hi, color=DBC[db], alpha=0.08, lw=0)
    for i, a_ in enumerate(lab):
        r = s[(s.analysis == a_) & (s.database == db)]
        if not len(r): continue
        r = r.iloc[0]; y = i + (k - .5) * 0.34
        ax.plot([r.tir_lo, r.tir_hi], [y, y], color=DBC[db], lw=0.9)
        ax.plot(r.tir_mean, y, 's' if a_ == 'main' else 'o', ms=3.4 if a_ == 'main' else 2.8, color=DBC[db], mec='white', mew=0.4)
ax.set_yticks(range(len(lab)), list(lab.values())); ax.invert_yaxis(); ax.set_xlim(32, 46); ax.tick_params(axis='y', length=0)
ax.spines['left'].set_visible(False); ax.set_xlabel('Mean time in target, no diabetes (%, 95% CI)')
letter(ax, 'c', x=-0.48)
# d  hospital funnel (eICU)
ax = fig.add_subplot(gs[1, 1])
num = fu[fu.in_target_ge50 != '<10'].copy(); num['k'] = num.in_target_ge50.astype(int); num['p'] = 100 * num.k / num.patients
p0 = num.k.sum() / num.patients.sum(); n = np.linspace(18, fu.patients.max() * 1.05, 200)
for z, ls in ((1.96, (0, (3, 2))), (3.09, (0, (1, 1.5)))):
    se = np.sqrt(p0 * (1 - p0) / n)
    for sgn in (-1, 1): ax.plot(n, 100 * (p0 + sgn * z * se), color=GREY, lw=0.6, ls=ls)
ax.axhline(100 * p0, color=INK, lw=0.6)
for _, r in fu[fu.in_target_ge50 == '<10'].iterrows(): ax.plot([r.patients] * 2, [0, 100 * 9 / r.patients], color=LIGHT, lw=1.4)
ax.scatter(num.patients, num.p, s=11, color=EICU, edgecolor='white', linewidth=0.4, zorder=3)
ax.set_xlim(15, n[-1]); ax.set_ylim(0, 80); ax.set_xlabel('ICH patients per hospital'); ax.set_ylabel('Patients ≥50% of time in target (%)')
ax.text(n[-1], 100 * p0 + 4.5, '95% limits', ha='right', fontsize=6, color=GREY); ax.text(n[-1], 100 * (p0 + 3.09 * np.sqrt(p0 * (1 - p0) / n[-1])) + 1.5, '99.8% limits', ha='right', fontsize=6, color=GREY)
ax.text(0.98, 0.04, 'Adjusted MOR 1.22 (1.06–2.04)', transform=ax.transAxes, ha='right', fontsize=6.3)
letter(ax, 'd')
save(fig, 'Figure2_INTERACT3_attainment_ICH')
""")
md(r"""
**Figure 2 | Attainment of the INTERACT3 glucose target in intracerebral haemorrhage.**
Target: 110–140 mg/dL without diabetes and 140–180 mg/dL with diabetes, over the first 72 hours.

**a.** Share of observed patient-time below, within and above the target.
- Without diabetes: MIMIC-IV n = 987 and eICU-CRD n = 1,245.
- With diabetes: n = 349 and n = 340.

**b.** Distribution of per-patient time in target.
- Curves show the share of patients reaching at least each level; dashed lines are patients with diabetes.
- Dots are the observed shares with ≥50% of time in target.

**c.** Mean time in target (95% CI) without diabetes, across pre-specified sensitivity analyses.
- CIs come from a patient bootstrap (MIMIC-IV) or a hospital-cluster bootstrap (eICU-CRD).
- Shaded bands show the primary analysis CI.

**d.** Funnel plot of eICU-CRD hospitals with at least 20 ICH patients (n = 24).
- The solid line is the pooled proportion; dashed and dotted lines are 95% and 99.8% binomial limits.
- Grey bars mark hospitals with fewer than 10 patients in target, suppressed and shown as their possible range.
- MOR is the median odds ratio from a random-intercept model adjusted for age, sex, diabetes, APACHE IVa and first-day GCS.
""")

# ======================= FIGURE 3 =======================
code(r"""
fig = plt.figure(figsize=(180 * MM, 112 * MM))
gs = fig.add_gridspec(2, 3, width_ratios=[1.55, 1, 1], wspace=0.55, hspace=0.6, left=0.15, right=0.985, top=0.95, bottom=0.1)
# a  ADA time budget
ax = fig.add_subplot(gs[:, 0])
bands = [('pct_lt70', '<70', G_LOW2), ('pct_70_139', '70–139', G_LOW1), ('pct_140_180', '140–180', G_MID), ('pct_gt180', '>180', G_HIGH2)]
yy, labels, ypos = 0.6, [], []
for t in ('IS', 'ICH', 'SAH'):
    for dm in (False, True):
        for db in ('MIMIC', 'eICU'):
            r = bud[(bud.stroke_type == t) & (bud.diabetes == dm) & (bud.database == db)].iloc[0]; left = 0
            for col, lab, c in bands:
                ax.barh(yy, r[col], left=left, color=c, height=0.78, edgecolor='white', linewidth=0.5); left += r[col]
            ax.text(100.8, yy, f'{r.pct_gt180:.0f}', va='center', fontsize=6, color=G_HIGH2)
            labels.append(f"{'DM' if dm else 'No DM'} · {DBN[db]}"); ypos.append(yy); yy += 1
        yy += 0.25
    ax.text(-0.02, yy - 5.15, TYPES[t], transform=ax.get_yaxis_transform(), fontsize=6.6, fontweight='bold', va='center', ha='right')
    yy += 1.0
ax.set_yticks(ypos, labels, fontsize=6); ax.invert_yaxis(); ax.set_xlim(0, 100); ax.tick_params(axis='y', length=0); ax.spines['left'].set_visible(False)
ax.set_xlabel('Share of observed patient-time (%)')
for k, (col, lab, c) in enumerate(bands):
    ax.add_patch(Rectangle((k * 23 + 4, -2.6), 4, 0.7, color=c, clip_on=False, ec=c, lw=0.4))
    ax.text(k * 23 + 9, -2.25, lab + (' mg/dL' if k == 3 else ''), va='center', fontsize=6)
ax.text(101, -0.55, '% >180', fontsize=5.8, color=G_HIGH2, ha='left', va='center')
letter(ax, 'a', x=-0.62, y=1.115)
def dotci(ax, col, lo, hi, xl, lim):
    for i, t in enumerate(('IS', 'ICH', 'SAH')):
        for k, db in enumerate(('MIMIC', 'eICU')):
            r = gx[(gx.analysis == 'main') & (gx.group == 'all') & (gx.database == db) & (gx.stroke_type == t)].iloc[0]; y = i + (k - .5) * 0.32
            ax.plot([r[lo], r[hi]], [y, y], color=DBC[db], lw=0.9); ax.plot(r[col], y, 'o', ms=3.2, color=DBC[db], mec='white', mew=0.4)
    ax.set_yticks(range(3), ['Ischaemic', 'ICH', 'SAH']); ax.invert_yaxis(); ax.set_xlim(*lim); ax.set_xlabel(xl)
    ax.tick_params(axis='y', length=0); ax.spines['left'].set_visible(False)
# b  persistent hyperglycaemia
ax = fig.add_subplot(gs[0, 1]); dotci(ax, 'pct_persistent', 'pers_lo', 'pers_hi', 'Persistent hyperglycaemia (%)', (10, 30)); letter(ax, 'b', x=-0.42)
ax.text(0.0, 1.04, 'MIMIC-IV', color=MIMIC, fontsize=6.2, fontweight='bold', transform=ax.transAxes); ax.text(0.42, 1.04, 'eICU-CRD', color=EICU, fontsize=6.2, fontweight='bold', transform=ax.transAxes)
# c  severe hypoglycaemia
ax = fig.add_subplot(gs[0, 2]); dotci(ax, 'pct_hypo54', 'hypo54_lo', 'hypo54_hi', 'Glucose <54 mg/dL (%)', (0, 3)); letter(ax, 'c', x=-0.42)
# d  bedside vs laboratory lows
ax = fig.add_subplot(gs[1, 1])
for i, t in enumerate(('IS', 'ICH', 'SAH')):
    for k, db in enumerate(('MIMIC', 'eICU')):
        a_ = gx[(gx.analysis == 'main') & (gx.group == 'all') & (gx.database == db) & (gx.stroke_type == t)].iloc[0].pct_hypo70
        b_ = gx[(gx.analysis == 'S1 lab only') & (gx.group == 'all') & (gx.database == db) & (gx.stroke_type == t)].iloc[0].pct_hypo70
        y = i + (k - .5) * 0.32
        ax.plot([b_, a_], [y, y], color=DBC[db], lw=0.7, alpha=0.6)
        ax.plot(a_, y, 'o', ms=3.2, color=DBC[db], mec='white', mew=0.4); ax.plot(b_, y, 'o', ms=3.2, mfc='white', mec=DBC[db], mew=0.8)
ax.set_yticks(range(3), ['Ischaemic', 'ICH', 'SAH']); ax.invert_yaxis(); ax.set_xlim(0, 8); ax.tick_params(axis='y', length=0); ax.spines['left'].set_visible(False)
ax.set_xlabel('Glucose <70 mg/dL (%)'); ax.text(1.0, 1.04, '○ laboratory only   ● all readings', transform=ax.transAxes, ha='right', fontsize=5.8, color=GREY)
letter(ax, 'd', x=-0.42)
# e  era change (MIMIC, ICH without diabetes)
ax = fig.add_subplot(gs[1, 2])
e = g1[(g1.database == 'MIMIC') & (g1.group == 'no diabetes') & g1.analysis.isin(['S6a era 2008-2013', 'S6b era 2014-2022'])].set_index('analysis')
for col, lab, c in (('below_median', 'Below', G_LINE['below']), ('tir_median', 'In target', G_LINE['in']), ('above_median', 'Above', G_LINE['above'])):
    v = [e.loc['S6a era 2008-2013', col], e.loc['S6b era 2014-2022', col]]
    ax.plot([0, 1], v, color=c, lw=1.1, marker='o', ms=3.2, mec='white', mew=0.4); ax.text(1.08, v[1], lab, va='center', fontsize=6.2, color=c)
ax.set_xticks([0, 1], ['2008–13', '2014–22']); ax.set_xlim(-0.2, 1.55); ax.set_ylim(0, 45); ax.set_ylabel('Median time (%)')
letter(ax, 'e', x=-0.42)
save(fig, 'Figure3_ADA_standard_all_strokes')
""")
md(r"""
**Figure 3 | Glucose control against the ADA 2026 hospital standard across stroke types.**

**a.** Share of observed patient-time in each glucose band over the first 72 hours.
- Shown by stroke type, diabetes status (DM) and database.
- Numbers on the right give the % of time above 180 mg/dL.

**b, c.** Percentage of patients (95% Wilson CI) with:
- **b**, persistent hyperglycaemia (two values ≥180 mg/dL within 12 h);
- **c**, any glucose below 54 mg/dL.

**d.** Patients with any glucose below 70 mg/dL, counting all readings (filled) vs laboratory values only (open). Most recorded lows are bedside readings without a laboratory low.

**e.** MIMIC-IV, ICH without diabetes: median share of time below, within and above the INTERACT3 target, 2008–2013 (n = 383) vs 2014–2022 (n = 604).

All panels exclude pilot patients.
""")

# ======================= EXTENDED DATA FIGURE 1 =======================
code(r"""
fig = plt.figure(figsize=(180 * MM, 62 * MM))
gs = fig.add_gridspec(1, 3, width_ratios=[1, 1, 1.35], wspace=0.5, left=0.07, right=0.98, top=0.88, bottom=0.2)
pairs = {'MIMIC': ('inputevents only (main)', 'inputevents + prescription orders', ['ICU chart', '+ pharmacy\norders']),
         'eICU': ('all hospitals (main)', 'hospitals with >=80% medication data', ['All\nhospitals', 'Complete\nmedication data'])}
for j, db in enumerate(('MIMIC', 'eICU')):
    ax = fig.add_subplot(gs[0, j]); a0, a1, xl = pairs[db]
    for t, mk in zip(('IS', 'ICH', 'SAH'), ('o', 's', '^')):
        v0 = cap[(cap.database == db) & (cap.stroke_type == t) & (cap.insulin_source == a0)].iloc[0]
        v1 = cap[(cap.database == db) & (cap.stroke_type == t) & (cap.insulin_source == a1)].iloc[0]
        ax.plot([0, 1], [v0.pct_insulin_24h, v1.pct_insulin_24h], color=DBC[db], lw=0.9, marker=mk, ms=3.4, mec='white', mew=0.4)
        off = {('eICU', 'ICH'): 3.5, ('eICU', 'IS'): -3.5}.get((db, t), 0)
        ax.text(1.08, v1.pct_insulin_24h + off, {'IS': 'Ischaemic', 'ICH': 'ICH', 'SAH': 'SAH'}[t], va='center', fontsize=6, color=GREY)
    ax.set_xticks([0, 1], xl); ax.set_xlim(-0.25, 1.6); ax.set_ylim(0, 100); ax.set_yticks([0, 25, 50, 75, 100])
    if j == 0: ax.set_ylabel('Insulin within 24 h of\npersistent hyperglycaemia (%)')
    ax.set_title(DBN[db], loc='left', color=DBC[db], fontweight='bold', pad=3); letter(ax, 'ab'[j], x=-0.3 if j == 0 else -0.22, y=1.1)
ax = fig.add_subplot(gs[0, 2])
lab = [f"{DBN[r.database]} · {'DM' if r.group == 'diabetes' else 'no DM'}" for _, r in em.iterrows()]
for i, (_, r) in enumerate(em.iterrows()):
    ax.barh(i, r.eligible_crossing_threshold, color='#E3E3E3', height=0.6)
    ax.barh(i, r.started_insulin_within_6h, color=DBC[r.database], height=0.6)
    ax.text(r.eligible_crossing_threshold + 12, i, f'{r.started_insulin_within_6h}/{r.eligible_crossing_threshold}', va='center', fontsize=6)
ax.set_yticks(range(len(em)), lab); ax.invert_yaxis(); ax.set_xlim(0, 820); ax.tick_params(axis='y', length=0); ax.spines['left'].set_visible(False)
ax.set_xlabel('Insulin-naive patients crossing start threshold'); letter(ax, 'c', x=-0.5, y=1.1)
save(fig, 'ExtendedData1_data_quality_checks')
""")
md(r"""
**Extended Data Figure 1 | Data-quality checks behind two withdrawn or rejected analyses.**

**a, b.** Insulin started within 24 hours of persistent hyperglycaemia in insulin-naive patients (circle, ischaemic stroke; square, ICH; triangle, SAH).
- **a (MIMIC-IV):** ICU input-chart insulin alone, then with pharmacy insulin orders added.
- **b (eICU-CRD):** all hospitals, then only hospitals where ≥80% of stroke stays have medication records.
- The apparent treatment gap largely reflects incomplete insulin capture, so that result was withdrawn.

**c.** Feasibility of a target-trial emulation of the INTERACT3 insulin strategy.
- Grey bars are insulin-naive patients whose glucose crossed the start threshold (140 mg/dL without diabetes; 180 mg/dL with diabetes).
- Coloured bars are those who started insulin within 6 hours.
- The strategy arm was too small for a causal analysis.
""")

nb = {"cells": [], "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 5}
for i, (t, s) in enumerate(CELLS):
    c = {"cell_type": t, "metadata": {}, "source": s.splitlines(keepends=True), "id": f"p{i:02d}"}
    if t == "code": c.update({"execution_count": None, "outputs": []})
    nb["cells"].append(c)
os.makedirs("kaggle_kernel", exist_ok=True)
json.dump(nb, open("kaggle_kernel/glucose_publication_figures.ipynb", "w"), indent=1)
print("notebook written")
if "--run-local" in sys.argv:
    import matplotlib; matplotlib.use("Agg"); os.environ["FIG_OUT"] = "local_check"; g = {}
    for t, s in CELLS:
        if t == "code": exec(s, g)
    print("local run ok")
