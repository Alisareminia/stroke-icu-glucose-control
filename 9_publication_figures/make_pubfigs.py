#!/usr/bin/env python3
"""Publication-style figure notebook (glucose study only): 4 main figures + 2 extended-data figures, journal layout.
Writes kaggle_kernel/glucose_publication_figures.ipynb; --run-local renders here into local_check/ (PNG 600 dpi + PDF).
Reads the aggregate tables of the showcase dataset (no patient-level data). Run from 9_publication_figures/."""
import json, os, sys
CELLS = []
md = lambda s: CELLS.append(("markdown", s.strip("\n")))
code = lambda s: CELLS.append(("code", s.strip("\n")))

md(r"""
# Glucose control after stroke in US intensive care units: publication figures
- **Content:** four main figures and two extended-data figures, drawn from aggregate result tables only (Extended Data Figure 1 uses an illustrative synthetic trace).
- **Sources:** MIMIC-IV v3.1 (single centre, 2008–2022) and eICU-CRD (multicentre, 2014–2015). There are no patient-level data, and cells with fewer than 10 patients are suppressed.
- **Design:** protocols were frozen before analysis and a 10% pilot was held out. Pilot patients are excluded from every figure.
""")

code(r"""
import os, glob
import numpy as np, pandas as pd
import matplotlib as mpl, matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch, FancyArrowPatch
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

hits = glob.glob('/kaggle/input/**/scorecard.csv', recursive=True) + glob.glob('../8_kaggle_showcase/data/scorecard.csv')
DATA = os.path.dirname(hits[0]); OUT = os.environ.get('FIG_OUT', '.'); os.makedirs(OUT, exist_ok=True)
rd = lambda f: pd.read_csv(os.path.join(DATA, f))

MM = 1 / 25.4                      # millimetres -> inches; journal double column = 180 mm
MIMIC, EICU = '#2B2D42', '#2A9D8F'  # ink (MIMIC-IV) and teal (eICU-CRD): high lightness contrast, colour-blind safe
DBC = {'MIMIC': MIMIC, 'eICU': EICU}; DBN = {'MIMIC': 'MIMIC-IV', 'eICU': 'eICU-CRD'}
INK, GREY, LIGHT, RULE = '#1F1F1F', '#6B6B6B', '#C4C4C4', '#E6E4DF'
# one glucose scale for every figure: deep blue -> warm white (140 mg/dL) -> crimson
G_LOW2, G_LOW1, G_MID, G_HIGH1, G_HIGH2 = '#2C5D9A', '#A9C8E6', '#D9D6CF', '#F2B5A0', '#A8283A'
G_LINE = {'below': '#5B8BC4', 'in': '#8C8880', 'above': '#C4504F'}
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

# ======================= FIGURE 1 (pipeline) =======================
code(r"""
# Cohort counts are copied from the logged run outputs (aggregates; every count is >= 10).
FLOW = {'MIMIC': dict(src='MIMIC-IV v3.1', sub='1 academic hospital · Boston · 2008–2022', base=5039, ex1=('Under 18 y or unknown status', 0),
                      ex2=('ICU stay < 24 h', 657), cohort=4382, types=(2096, 1494, 792), pilot=438, main=3944, glucose=(1882, 1323, 710), hosp='1 hospital'),
        'eICU': dict(src='eICU-CRD v2.0', sub='160 hospitals · United States · 2014–2015', base=8594, ex1=('Under 18 y or unknown status', 106),
                     ex2=('ICU stay < 24 h', 2014), cohort=6474, types=(4210, 1781, 483), pilot=648, main=5826, glucose=(3599, 1567, 419), hosp='160 hospitals')}
fig = plt.figure(figsize=(180 * MM, 146 * MM)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 180); ax.set_ylim(4, 150); ax.axis('off')
def box(x, y, w, h, lines, fc='white', ec=LIGHT, lw=0.6, stripe=None, align='left'):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0,rounding_size=1.2', fc=fc, ec=ec, lw=lw))
    if stripe: ax.add_patch(FancyBboxPatch((x, y + h - 1.6), w, 1.6, boxstyle='round,pad=0,rounding_size=0.8', fc=stripe, ec='none'))
    yy = y + h - (3.6 if stripe else 2.6)
    for txt, kw in lines:
        ax.text(x + (2.2 if align == 'left' else w / 2), yy, txt, ha='left' if align == 'left' else 'center', va='top', **kw); yy -= kw.get('fontsize', 6.5) * 0.53
def arrow(x1, y1, x2, y2, c=GREY):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle='-|>', mutation_scale=6, lw=0.6, color=c, shrinkA=0, shrinkB=0))
B = dict(fontsize=7, fontweight='bold'); N = dict(fontsize=6.5); S = dict(fontsize=6, color=GREY)
ax.text(2, 147, 'a', fontsize=9, fontweight='bold', va='top'); ax.text(8, 146.6, 'Cohort derivation', fontsize=7, fontweight='bold', va='top', color=GREY)
for k, db in enumerate(('MIMIC', 'eICU')):
    F = FLOW[db]; x = 4 + k * 89; w = 46; c = DBC[db]; ex = x + w + 3; ew = 36
    box(x, 128, w, 11, [(F['src'], dict(fontsize=7.5, fontweight='bold', color=c)), (F['sub'], S)], stripe=c)
    arrow(x + w / 2, 128, x + w / 2, 121)
    box(x, 109, w, 12, [('Principal-diagnosis stroke, first ICU stay', N), (f"n = {F['base']:,}", B)])
    arrow(x + w / 2, 109, x + w / 2, 92)
    for (lab, n), yy in ((('Under 18 y or unknown status', F['ex1'][1]), 100.8), (('ICU stay shorter than 24 h', F['ex2'][1]), 92.8)):
        ax.plot([x + w / 2, ex], [yy + 3.6, yy + 3.6], color=LIGHT, lw=0.6)
        box(ex, yy, ew, 7.2, [(lab, dict(fontsize=5.6)), (f'excluded, n = {n:,}', dict(fontsize=5.8, fontweight='bold'))], fc='#FAFAF8')
    box(x, 78, w, 14, [('Analysed cohort', N), (f"n = {F['cohort']:,}", B), (f"Ischaemic {F['types'][0]:,} · ICH {F['types'][1]:,} · SAH {F['types'][2]:,}", S)])
    arrow(x + w / 2, 78, x + w / 2, 64)
    ax.plot([x + w / 2, ex], [71.4, 71.4], color=LIGHT, lw=0.6)
    box(ex, 67.8, ew, 7.2, [('Held-out pilot (10%, seeded)', dict(fontsize=5.6)), (f"n = {F['pilot']:,}, never re-used", dict(fontsize=5.8, fontweight='bold'))], fc='#FBF4E8', ec='#E2C892')
    box(x, 50, w, 14, [('Main analysis (≥1 glucose in 72 h)', N), (f"n = {sum(F['glucose']):,} · {F['hosp']}", B),
                       (f"Ischaemic {F['glucose'][0]:,} · ICH {F['glucose'][1]:,} · SAH {F['glucose'][2]:,}", S)], ec=c, lw=0.9)
# analysis pipeline strip
ax.text(2, 42, 'b', fontsize=9, fontweight='bold', va='top'); ax.text(8, 41.6, 'Analysis pipeline', fontsize=7, fontweight='bold', va='top', color=GREY)
steps = [('Protocol frozen', 'SHA-256 hashed before\nany glucose result'), ('Pilot checks', 'known-result controls;\n1 control redefined'),
         ('Measures', 'time in range · >180\npersistence · lows'), ('Uncertainty', 'patient / hospital-cluster\nbootstrap · mixed model'),
         ('Sensitivity', '8–10 pre-specified\nvariants per study'), ('Validity checks', 'insulin capture tested;\n2 findings withdrawn')]
w, gap, x0 = 26.5, 2.6, 4
for i, (t, d) in enumerate(steps):
    x = x0 + i * (w + gap); last = i == len(steps) - 1
    ax.add_patch(FancyBboxPatch((x, 17), w, 19, boxstyle='round,pad=0,rounding_size=1.2', fc='#F7F6F2' if not last else '#FBEDEB', ec=RULE if not last else '#E3B5B0', lw=0.6))
    ax.add_patch(plt.Circle((x + 4.2, 32.2), 2.3, color=INK if not last else G_HIGH2)); ax.text(x + 4.2, 32.2, str(i + 1), color='white', ha='center', va='center', fontsize=6.3, fontweight='bold')
    ax.text(x + 8, 32.2, t, va='center', fontsize=6.6, fontweight='bold')
    ax.text(x + 2.2, 27.6, d, va='top', fontsize=5.8, color=GREY, linespacing=1.35)
    if not last: arrow(x + w + 0.2, 26.5, x + w + gap - 0.2, 26.5, c=LIGHT)
ax.text(4, 10.5, 'Outputs', fontsize=6.3, fontweight='bold', va='center')
outs = [('INTERACT3 attainment (ICH)', INK), ('ADA standard, all strokes', INK), ('Hospital variation', INK), ('Treatment gap · withdrawn', G_HIGH2), ('Causal emulation · not feasible', GREY)]
xx = 15
for t, c in outs:
    wbox = len(t) * 0.98 + 3
    ax.add_patch(FancyBboxPatch((xx, 8), wbox, 5, boxstyle='round,pad=0,rounding_size=2.4', fc='white', ec=c, lw=0.6))
    ax.text(xx + wbox / 2, 10.5, t, ha='center', va='center', fontsize=5.6, color=c); xx += wbox + 1.8
save(fig, 'Figure1_study_pipeline')
""")
md(r"""
**Figure 1 | Study pipeline.**

**a.** Cohort derivation in each database.
- Adults with a principal diagnosis of ischaemic stroke, intracerebral haemorrhage (ICH) or subarachnoid haemorrhage (SAH), first ICU stay.
- A seeded 10% pilot (amber) was used only for data-quality and known-result checks, then permanently excluded.
- The main analysis includes patients with at least one glucose value in the first 72 hours.
- All counts come from the logged analysis runs.

**b.** Analysis pipeline.
- The protocols (main, ICH-specific; extension, all stroke types) were frozen by SHA-256 hash before any glucose result was computed.
- Every later change is logged with date and reason, and post hoc analyses are labelled.
- The final validity step tested insulin capture against pharmacy orders and medication-data coverage, which led to two findings being withdrawn (Extended Data Fig. 2).
""")

# ======================= FIGURE 2 (landscape) =======================
code(r"""
gmap = LinearSegmentedColormap.from_list('glucose', [(0, '#24497A'), (0.22, '#5B8BC4'), (0.40, '#BBD3EA'), (0.5, '#F7F5F0'), (0.62, '#F2C2AE'), (0.8, '#D46A5E'), (1, '#8E1F33')])
gnorm = TwoSlopeNorm(vmin=90, vcenter=140, vmax=230)
rows, ypos, heads, y = [], [], [], 0.0
for t in ('IS', 'ICH', 'SAH'):
    heads.append((y - 0.85, TYPES[t]))
    for dm in (False, True):
        for db in ('MIMIC', 'eICU'):
            rows.append((t, dm, db)); ypos.append(y); y += 1
        y += 0.28
    y += 1.0
fig = plt.figure(figsize=(180 * MM, 112 * MM))
gs = fig.add_gridspec(1, 3, width_ratios=[3.4, 1.25, 0.85], wspace=0.1, left=0.17, right=0.965, top=0.94, bottom=0.17)
axa, axb, axc = (fig.add_subplot(gs[0, k]) for k in range(3))
edges = np.arange(0, 76, 4)
for (t, dm, db), yy in zip(rows, ypos):
    d = fan[(fan.database == db) & (fan.stroke_type == t) & (fan.diabetes == dm)].set_index('hour_mid').reindex(edges[:-1] + 2)
    for k, v in enumerate(d.p50.values):
        axa.add_patch(FancyBboxPatch((edges[k] + 0.18, yy - 0.42), 3.64, 0.84, boxstyle='round,pad=0,rounding_size=0.35', fc=gmap(gnorm(v)), ec='none'))
        axa.text(edges[k] + 2, yy, f'{v:.0f}', ha='center', va='center', fontsize=4.6, color='white' if (v >= 195 or v <= 100) else '#3A3A3A')
    axa.add_patch(Rectangle((-1.5, yy - 0.42), 0.9, 0.84, color=DBC[db], clip_on=False))
    first, last = d.p50.iloc[0], d.p50.iloc[-1]
    axb.annotate('', xy=(last, yy), xytext=(first, yy), arrowprops=dict(arrowstyle='-|>', color=DBC[db], lw=0.8, mutation_scale=5, shrinkA=1.5, shrinkB=1.5))
    axb.plot(first, yy, 'o', ms=2.8, mfc='white', mec=DBC[db], mew=0.7)
    iqr = float((d.p75 - d.p25).mean())
    axc.plot([0, iqr], [yy, yy], color=DBC[db], lw=0.8); axc.plot(iqr, yy, 'o', ms=3, color=DBC[db]); axc.text(iqr + 4, yy, f'{iqr:.0f}', va='center', fontsize=5.6, color=GREY)
labs = [f"{'Diabetes' if dm else 'No diabetes'}" for t, dm, db in rows]
for ax in (axa, axb, axc):
    ax.set_ylim(ypos[-1] + 0.7, -1.5); ax.tick_params(axis='y', length=0); ax.spines['left'].set_visible(False)
axa.set_yticks(ypos, labs, fontsize=6); axa.tick_params(axis='y', pad=7); axb.set_yticks([]); axc.set_yticks([])
for yh, txt in heads: axa.text(-0.06, yh, txt, transform=axa.get_yaxis_transform(), ha='right', va='center', fontsize=6.6, fontweight='bold')
axa.set_xlim(-0.4, 72); axa.set_xticks([0, 12, 24, 36, 48, 60, 72]); axa.set_xlabel('Hours from ICU admission'); axa.spines['bottom'].set_visible(False); axa.tick_params(axis='x', length=0)
axb.axvspan(140, 180, color='#F4F2ED', lw=0, zorder=0)
for xv in (140, 180): axb.axvline(xv, color=LIGHT, lw=0.5)
axb.set_xlim(100, 230); axb.set_xticks([100, 140, 180, 220]); axb.set_xlabel('Median glucose (mg/dL)')
axb.text(0.5, 1.0, 'first 4 h → hour 68–72', transform=axb.transAxes, ha='center', fontsize=5.8, color=GREY, va='bottom')
axc.set_xlim(0, 125); axc.set_xticks([0, 50, 100]); axc.set_xlabel('IQR (mg/dL)')
for ax in (axb, axc): ax.spines['bottom'].set_color(LIGHT)
for xx, db in ((0.0, 'MIMIC'), (0.16, 'eICU')):
    axa.add_patch(Rectangle((xx, 1.014), 0.01, 0.026, transform=axa.transAxes, color=DBC[db], clip_on=False))
    axa.text(xx + 0.022, 1.0, DBN[db], transform=axa.transAxes, color=INK, fontsize=6.2, va='bottom')
letter(axa, 'a', x=-0.31, y=1.0); letter(axb, 'b', x=-0.05, y=1.0); letter(axc, 'c', x=-0.08, y=1.0)
cax = fig.add_axes([0.40, 0.055, 0.30, 0.016])
cb = fig.colorbar(mpl.cm.ScalarMappable(norm=gnorm, cmap=gmap), cax=cax, orientation='horizontal')
cb.set_ticks([90, 110, 140, 180, 230]); cb.outline.set_visible(False); cb.ax.tick_params(labelsize=5.8, length=0, pad=1.5)
cax.text(-0.02, 0.5, 'Median glucose (mg/dL)', transform=cax.transAxes, ha='right', va='center', fontsize=6.2)
cax.text(0.0, 1.6, 'low', transform=cax.transAxes, fontsize=5.6, color=GREY, ha='left'); cax.text(0.36, 1.6, 'in range', transform=cax.transAxes, fontsize=5.6, color=GREY, ha='center')
cax.text(1.0, 1.6, 'high', transform=cax.transAxes, fontsize=5.6, color=GREY, ha='right')
save(fig, 'Figure2_glucose_landscape')
""")
md(r"""
**Figure 2 | Glucose landscape over the first 72 hours in the ICU.**
Rows are stroke type × diabetes status × database. The coloured marker at the left of each row shows the database: ink is MIMIC-IV and teal is eICU-CRD. The three panels share the rows, so each row can be read across.

**a.** Median glucose of all readings (laboratory and bedside) in 4-hour bins.
- Each cell is labelled with its median.
- The diverging scale is centred on 140 mg/dL: blue is below, warm white is in range, and crimson is high.

**b.** Change in median glucose from the first 4 hours (open circle) to hours 68–72 (arrowhead). The shaded band is the ADA ICU goal of 140–180 mg/dL.

**c.** Within-bin glucose spread: the interquartile range (IQR), averaged over the 18 bins.

**Notes:**
- Patients analysed: MIMIC-IV n = 1,882 / 1,323 / 710 and eICU-CRD n = 3,599 / 1,567 / 419 for ischaemic stroke / ICH / SAH. Every bin contains at least 25 patients.
""")

# ======================= FIGURE 3 =======================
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
save(fig, 'Figure3_INTERACT3_attainment_ICH')
""")
md(r"""
**Figure 3 | Attainment of the INTERACT3 glucose target in intracerebral haemorrhage.**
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

# ======================= FIGURE 4 =======================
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
save(fig, 'Figure4_ADA_standard_all_strokes')
""")
md(r"""
**Figure 4 | Glucose control against the ADA 2026 hospital standard across stroke types.**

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

# ======================= EXTENDED DATA FIGURE 1 (definitions; synthetic illustration) =======================
code(r"""
# ILLUSTRATIVE SYNTHETIC TRACE - not patient data. It only shows how each pre-specified measure is computed.
h = np.array([0.5, 3, 6.5, 8, 14, 15.2, 21, 27, 33.5, 34.2, 40, 47, 53, 60, 66, 71])
v = np.array([212, 196, 171, 158, 128, 104, 66, 92, 118, 134, 186, 191, 165, 149, 137, 129])
end, CAP = 72.0, 6.0
dur = np.minimum(np.append(h[1:], end) - h, CAP)
def band(val, lo, hi): return G_LINE['below'] if val < lo else (G_MID if val <= hi else G_LINE['above'])
fig, axs = plt.subplots(3, 1, figsize=(180 * MM, 118 * MM), sharex=True, gridspec_kw={'hspace': 0.42})
fig.subplots_adjust(left=0.08, right=0.8, top=0.95, bottom=0.08)
# a  time-weighted time in range
ax = axs[0]; lo, hi = 110, 140
ax.axhspan(lo, hi, color='#F4F2ED', lw=0)
for x0, dd, val in zip(h, dur, v):
    ax.add_patch(Rectangle((x0, 60), dd, 6, color=band(val, lo, hi), lw=0))
    ax.plot([x0, x0 + dd], [val, val], color=INK, lw=0.6, alpha=0.5)
    if x0 + dd < (np.append(h[1:], end)[list(h).index(x0)]) - 0.01:
        ax.add_patch(Rectangle((x0 + dd, 60), np.append(h[1:], end)[list(h).index(x0)] - x0 - dd, 6, fc='white', ec=LIGHT, hatch='////', lw=0.3))
ax.plot(h, v, 'o', ms=3, color=INK)
ax.set_ylim(55, 230); ax.set_yticks([70, 110, 140, 180, 220]); ax.set_ylabel('Glucose (mg/dL)')
tir = dur[(v >= lo) & (v <= hi)].sum() / dur.sum() * 100
ax.text(1.02, 0.78, 'Time in range', transform=ax.transAxes, fontsize=6.6, fontweight='bold')
ax.text(1.02, 0.6, f'= time in target ÷ observed time\n= {tir:.0f}% in this example', transform=ax.transAxes, fontsize=6, color=GREY, va='top', linespacing=1.4)
ax.text(1.02, 0.18, 'each value holds until the next,\nfor at most 6 h; hatched =\nunobserved, excluded', transform=ax.transAxes, fontsize=5.8, color=GREY, va='top', linespacing=1.35)
ax.text(40.5, 125, 'INTERACT3 target (no diabetes) 110–140', fontsize=5.8, color=GREY, va='center')
letter(ax, 'a', x=-0.075)
# b  persistent hyperglycaemia and insulin windows
ax = axs[1]
ax.axhline(180, color=G_HIGH2, lw=0.6, ls=(0, (3, 2)))
ax.plot(h, v, '-', color=LIGHT, lw=0.7); ax.plot(h, v, 'o', ms=3, color=[G_HIGH2 if x >= 180 else INK for x in v][0])
for x0, val in zip(h, v): ax.plot(x0, val, 'o', ms=3, color=G_HIGH2 if val >= 180 else INK)
t0 = 3
ax.annotate('', xy=(t0, 240), xytext=(0.5, 240), arrowprops=dict(arrowstyle='<->', color=G_HIGH2, lw=0.6, shrinkA=0, shrinkB=0))
ax.text(t0 + 0.8, 240, '≤12 h between the two values', va='center', fontsize=5.6, color=G_HIGH2)
ax.axvline(t0, color=G_HIGH2, lw=0.6); ax.text(t0 - 0.5, 62, 'time zero', fontsize=5.8, color=G_HIGH2, va='bottom', ha='right', rotation=90)
ax.add_patch(Rectangle((t0, 214), 24, 9, color='#F4F0E7', lw=0)); ax.add_patch(Rectangle((t0, 214), 6, 9, color='#E3D8C2', lw=0))
ax.text(t0 + 3, 218.5, '6 h', fontsize=5.6, va='center', ha='center'); ax.text(t0 + 15, 218.5, '24 h insulin window', fontsize=5.6, va='center', ha='center', color=GREY)
ax.set_ylim(55, 250); ax.set_yticks([70, 140, 180, 220]); ax.set_ylabel('Glucose (mg/dL)')
ax.text(1.02, 0.78, 'Persistent hyperglycaemia', transform=ax.transAxes, fontsize=6.6, fontweight='bold')
ax.text(1.02, 0.6, 'two values ≥180 mg/dL within 12 h;\ntime zero = the second value;\ninsulin start counted within\n6 h and 24 h (insulin-naive only)', transform=ax.transAxes, fontsize=6, color=GREY, va='top', linespacing=1.4)
letter(ax, 'b', x=-0.075)
# c  hypoglycaemia episodes
ax = axs[2]
ax.axhline(70, color=G_LINE['below'], lw=0.6, ls=(0, (3, 2))); ax.axhline(54, color=G_LOW2, lw=0.6, ls=(0, (1, 1.5)))
ax.plot(h, v, '-', color=LIGHT, lw=0.7)
for x0, val in zip(h, v): ax.plot(x0, val, 'o', ms=3, color=G_LOW2 if val < 70 else INK)
ax.add_patch(Rectangle((21, 56), 6, 18, fc='#E3ECF6', ec='none', zorder=0)); ax.text(24, 76, '1 episode', ha='center', fontsize=5.8, color=G_LOW2)
ax.set_ylim(45, 230); ax.set_yticks([54, 70, 140, 220]); ax.set_ylabel('Glucose (mg/dL)'); ax.set_xlabel('Hours from ICU admission')
ax.set_xlim(0, 72); ax.set_xticks([0, 12, 24, 36, 48, 60, 72])
ax.text(1.02, 0.78, 'Hypoglycaemia episode', transform=ax.transAxes, fontsize=6.6, fontweight='bold')
ax.text(1.02, 0.6, 'level 1 <70, level 2 <54 mg/dL;\nconsecutive lows form one episode\nuntil a value ≥70 or a ≥2 h gap;\nlaboratory-only sensitivity analysis', transform=ax.transAxes, fontsize=6, color=GREY, va='top', linespacing=1.4)
letter(ax, 'c', x=-0.075)
for ax in axs: ax.spines['left'].set_color(LIGHT); ax.spines['bottom'].set_color(LIGHT)
save(fig, 'ExtendedData1_measure_definitions')
""")
md(r"""
**Extended Data Figure 1 | How each pre-specified measure is computed, shown on one illustrative synthetic glucose trace (not patient data).**

**a.** Time-weighted time in range.
- Each reading holds until the next reading, for at most 6 hours.
- Unobserved time (hatched) is excluded from the denominator.
- The coloured strip shows time below (blue), within (grey) and above (red) the INTERACT3 target for patients without diabetes. Patients with diabetes use 140–180 mg/dL.

**b.** Persistent hyperglycaemia.
- Defined as two values ≥180 mg/dL within 12 hours. Time zero is the second value.
- Among insulin-naive patients, insulin starts within 6 and 24 hours of time zero were counted (ADA 2026, recommendation 16.4a).

**c.** Hypoglycaemia episodes.
- Level 1 is below 70 mg/dL and level 2 below 54 mg/dL.
- Consecutive low values form one episode until a value ≥70 mg/dL or a gap of at least 2 hours.
- A sensitivity analysis uses laboratory values only.
""")

# ======================= EXTENDED DATA FIGURE 2 =======================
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
save(fig, 'ExtendedData2_data_quality_checks')
""")
md(r"""
**Extended Data Figure 2 | Data-quality checks behind two withdrawn or rejected analyses.**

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
    import matplotlib; matplotlib.use("Agg"); os.environ["FIG_OUT"] = "local_check_v4"; g = {}
    for t, s in CELLS:
        if t == "code": exec(s, g)
    print("local run ok")
