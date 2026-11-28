#!/usr/bin/env python3
"""Journal-edition figure notebook (glucose study): 4 main + 2 extended-data figures.
New design pass after the v5 set (9_publication_figures/, left untouched):
  - no rounded boxes, pills, numbered circles or tinted call-out cards; hairlines, alignment and type hierarchy carry the layout
  - Figure 1 rebuilt as a full-page study overview: (a) data sources on a calendar with hospital counts,
    (b) cohort flow drawn to scale (Sankey), (c) study-design diagram with temporal anchors (Schneeweiss et al. 2019),
    (d) audit trail of every protocol step, amendment, post hoc check and withdrawal
  - hierarchical row labels (type > diabetes > database) shared by the heat map and the time-budget chart
Writes kaggle_kernel/glucose_journal_edition.ipynb; --run-local renders into local_check/.
Reads aggregate tables only (../8_kaggle_showcase/data or the Kaggle dataset)."""
import json, os, sys
CELLS = []
md = lambda s: CELLS.append(("markdown", s.strip("\n")))
code = lambda s: CELLS.append(("code", s.strip("\n")))

md(r"""
# Glucose control after stroke in US intensive care units: figures (journal edition)
- **Content:** four main figures and two extended-data figures, drawn from aggregate result tables only. Extended Data Figure 1 uses an illustrative synthetic trace.
- **Sources:** MIMIC-IV v3.1 (single centre, 2008–2022) and eICU-CRD v2.0 (multicentre, 2014–2015). No patient-level data are used, and cells with fewer than 10 patients are suppressed.
- **Design:** protocols were frozen before analysis and a 10% pilot was held out. Pilot patients are excluded from every result figure.
""")

code(r"""
import os, glob
import numpy as np, pandas as pd
import matplotlib as mpl, matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, PathPatch, Circle, Ellipse, Arc, Polygon, FancyBboxPatch
from matplotlib.collections import LineCollection
from matplotlib.colors import to_rgb
from matplotlib.path import Path
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

hits = glob.glob('/kaggle/input/**/scorecard.csv', recursive=True) + glob.glob('../8_kaggle_showcase/data/scorecard.csv')
DATA = os.path.dirname(hits[0]); OUT = os.environ.get('FIG_OUT', '.'); os.makedirs(OUT, exist_ok=True)
rd = lambda f: pd.read_csv(os.path.join(DATA, f))

MM = 1 / 25.4                       # millimetres -> inches; double column = 180 mm
MIMIC, EICU = '#2B2D42', '#2A9D8F'   # ink (MIMIC-IV), teal (eICU-CRD)
DBC = {'MIMIC': MIMIC, 'eICU': EICU}; DBN = {'MIMIC': 'MIMIC-IV', 'eICU': 'eICU-CRD'}
INK, GREY, LIGHT, RULE, PAPER = '#1F1F1F', '#6E6B66', '#BDB9B1', '#E4E1DA', '#F4F2EE'
# one glucose scale everywhere: deep blue (low) -> warm paper (in range) -> terracotta -> oxblood (high)
G_LOW2, G_LOW1, G_MID, G_HIGH1, G_HIGH2 = '#22467A', '#A9C1DA', '#E3DED4', '#E9B796', '#9C2F2A'
G_LINE = {'below': '#4C79AD', 'in': '#8A8478', 'above': '#B9553C'}
PILOT, PILOT_EC = '#DCD8D0', '#8C877E'   # held-out pilot: light fill + outline (never confused with a stroke colour)
STC = {'IS': '#5D3A9B', 'ICH': '#E69F00', 'SAH': '#CC79A7'}   # stroke type: violet / amber / rose (Okabe-Ito based, off the glucose and database hues)
mpl.rcParams.update({
    'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Helvetica', 'Liberation Sans', 'Nimbus Sans', 'DejaVu Sans'],
    'font.size': 6.5, 'axes.labelsize': 6.5, 'axes.titlesize': 6.5, 'xtick.labelsize': 6, 'ytick.labelsize': 6, 'legend.fontsize': 6,
    'axes.linewidth': 0.5, 'xtick.major.width': 0.5, 'ytick.major.width': 0.5, 'xtick.major.size': 2.2, 'ytick.major.size': 2.2,
    'xtick.major.pad': 1.8, 'ytick.major.pad': 1.8, 'axes.labelpad': 3,
    'xtick.direction': 'out', 'ytick.direction': 'out', 'axes.spines.top': False, 'axes.spines.right': False,
    'axes.edgecolor': INK, 'axes.labelcolor': INK, 'xtick.color': INK, 'ytick.color': INK, 'text.color': INK,
    'axes.grid': False, 'legend.frameon': False, 'figure.dpi': 150, 'savefig.dpi': 600, 'pdf.fonttype': 42, 'ps.fonttype': 42,
    'lines.solid_capstyle': 'butt', 'figure.facecolor': 'white', 'axes.facecolor': 'white'})
gmap = LinearSegmentedColormap.from_list('glucose', [(0, '#1B3B6A'), (0.2, '#4C79AD'), (0.40, '#B3C8DE'), (0.5, '#F5F2EC'),
                                                     (0.62, '#EBC2A4'), (0.8, '#C8705A'), (1, '#7E1F24')])
gnorm = TwoSlopeNorm(vmin=90, vcenter=140, vmax=230)
blend = lambda c, f: tuple(np.array(to_rgb(c)) * (1 - f) + f)   # mix colour c with white by fraction f
TYPES = {'IS': 'Ischaemic stroke', 'ICH': 'Intracerebral haemorrhage', 'SAH': 'Subarachnoid haemorrhage'}

def letter(ax, s, x=-0.16, y=1.04):
    ax.text(x, y, s, transform=ax.transAxes, fontsize=8.5, fontweight='bold', va='bottom', ha='left')
def save(fig, name):
    for ext in ('pdf', 'png'): fig.savefig(os.path.join(OUT, f'{name}.{ext}'), bbox_inches='tight', pad_inches=0.03)
    plt.show()
def hier_labels(ax, rows, ypos, heads, gap=0.012, **_):
    # three-level row labels: database (coloured tick labels) < diabetes bracket < stroke-type header; positions measured from rendered text
    ax.set_yticks(ypos, [DBN[db] for _, _, db in rows], fontsize=5.8)
    for tl, (_, _, db) in zip(ax.get_yticklabels(), rows): tl.set_color(DBC[db])
    fig_ = ax.figure; rnd = fig_.canvas.get_renderer(); inv = ax.transAxes.inverted()
    left_ax = lambda arts: min(inv.transform((t.get_window_extent(rnd).x0, 0))[0] for t in arts)
    xdm = left_ax(ax.get_yticklabels()) - gap
    tr = ax.get_yaxis_transform(); dms = []
    for i in range(0, len(rows), 2):
        y0, y1 = ypos[i], ypos[i + 1]
        ax.plot([xdm, xdm], [y0 - 0.38, y1 + 0.38], color=LIGHT, lw=0.6, transform=tr, clip_on=False)
        dms.append(ax.text(xdm - gap, (y0 + y1) / 2, 'Diabetes' if rows[i][1] else 'No diabetes', transform=tr, ha='right', va='center', fontsize=6))
    xhead = left_ax(dms) if dms else xdm
    mmw = ax.get_position().width * fig_.get_size_inches()[0] * 25.4; inv_t = {v_: k_ for k_, v_ in TYPES.items()}
    for yh, txt in heads:
        if txt in inv_t:
            ax.add_patch(Rectangle((xhead, yh - 0.32), 1.7 / mmw, 0.64, transform=tr, color=STC[inv_t[txt]], clip_on=False, lw=0))
            ax.text(xhead + 2.7 / mmw, yh, txt, transform=tr, ha='left', va='center', fontsize=6.4, fontweight='bold')
        else: ax.text(xhead, yh, txt, transform=tr, ha='left', va='center', fontsize=6.4, fontweight='bold')
    return xhead

fan = rd('glucose_over_time.csv'); bud = rd('ada_time_budget.csv'); comp = rd('g1_time_composition.csv')
tq = rd('g1_tir_percentiles.csv'); g1 = rd('fig2_g1_attainment_and_sensitivity.csv'); fu = rd('g1_eicu_hospital_funnel.csv')
gx = rd('fig5_g1x_exposure_and_hypoglycaemia.csv'); cap = rd('fig8_insulin_capture_check.csv'); em = rd('g2_emulation_counts.csv')
pv = rd('g1x_posthoc_pvalues.csv')     # POST HOC p-values (G1-X amendment X6); aggregates only
from math import erf, sqrt
from scipy import stats as sst
def fp(p): return 'p<0.001' if p < 0.001 else (f'p={p:.3f}' if p < 0.01 else f'p={p:.2f}')
def stars(p): return '***' if p < 0.001 else '**' if p < 0.01 else '*' if p < 0.05 else 'ns'
def zp(m1, lo1, hi1, m2, lo2, hi2):   # Wald z-test from two independent 95% CIs (SE = width / 3.92)
    z = (m2 - m1) / np.hypot((hi1 - lo1) / 3.92, (hi2 - lo2) / 3.92); return 2 * (1 - 0.5 * (1 + erf(abs(z) / sqrt(2))))
def P(panel, col='p', **kw):
    q = pv[pv.panel == panel]
    for k, v in kw.items(): q = q[(q[k] == v) if k == 'bin' else (q[k].astype(str) == str(v))]
    return float(q[col].iloc[0]) if len(q) else np.nan
GN = lambda dm: 'diabetes' if dm else 'no diabetes'
print('tables loaded from', DATA)
""")

# ======================= FIGURE 1 (illustrated study overview) =======================
code(r"""
# Counts are copied from the logged analysis runs (aggregates). Panel b is an ILLUSTRATIVE SYNTHETIC trace, not patient data.
H = 146
fig = plt.figure(figsize=(180 * MM, H * MM)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 180); ax.set_ylim(H, 0); ax.axis('off'); T = ax.text
mm2fig = lambda x, y, w, h: [x / 180, 1 - (y + h) / H, w / 180, h / H]
LW = 0.6
def L(y, s): T(0.5, y, s, fontsize=8.5, fontweight='bold', va='top')
def tag(x, y, s, **k): T(x, y, s, fontsize=5.7, color=GREY, va='top', **k)
def person(x, y, fc, ec=None, s=1.0):
    ec = ec or fc
    ax.add_patch(Circle((x + 1.1 * s, y + 0.68 * s), 0.6 * s, fc=fc, ec=ec, lw=0.35))
    ax.add_patch(FancyBboxPatch((x + 0.32 * s, y + 1.5 * s), 1.56 * s, 2.25 * s, boxstyle=f'round,pad=0,rounding_size={0.62 * s}', fc=fc, ec=ec, lw=0.35))
def cylinder(x, y, w, h, fc):
    e = w * 0.3; lt = blend(fc, 0.86)
    ax.add_patch(Rectangle((x, y + e / 2), w, h - e, fc=lt, ec='none'))
    ax.add_patch(Ellipse((x + w / 2, y + h - e / 2), w, e, fc=lt, ec=fc, lw=LW))
    ax.add_patch(Rectangle((x, y + e / 2), w, h - e - 0.01, fc=lt, ec='none'))
    for xx in (x, x + w): ax.plot([xx, xx], [y + e / 2, y + h - e / 2], color=fc, lw=LW)
    for k in (1, 2): ax.add_patch(Arc((x + w / 2, y + e / 2 + k * (h - e) / 3), w, e, theta1=0, theta2=180, color=fc, lw=LW))
    ax.add_patch(Ellipse((x + w / 2, y + e / 2), w, e, fc='white', ec=fc, lw=LW))
def hospital(x, y, s=1.0):
    w, h = 6 * s, 4.8 * s
    ax.add_patch(Rectangle((x, y + 1.3 * s), w, h - 1.3 * s, fc='white', ec=INK, lw=LW))
    ax.add_patch(Rectangle((x + 1.7 * s, y), w - 3.4 * s, 1.3 * s, fc='white', ec=INK, lw=LW))
    cx, cy = x + w / 2, y + 0.66 * s
    ax.plot([cx - 0.42 * s, cx + 0.42 * s], [cy, cy], color=INK, lw=LW); ax.plot([cx, cx], [cy - 0.42 * s, cy + 0.42 * s], color=INK, lw=LW)
    for i in range(3):
        for j in range(2): ax.add_patch(Rectangle((x + (0.75 + i * 1.75) * s, y + (2.0 + j * 1.05) * s), 0.7 * s, 0.55 * s, fc=INK, ec='none'))
def counts(parts, total):
    raw = np.array(parts, float) / 100; base = np.floor(raw).astype(int); need = int(round(total / 100)) - base.sum()
    for i in np.argsort(-(raw - base))[:max(need, 0)]: base[i] += 1
    return base

# ---------- a  every admission sorted by fate (one figure = 100 patients) ----------
L(0.5, 'a')
tag(4, 1.4, 'Data source'); tag(38, 1.4, 'Every stroke ICU admission, sorted by fate (one figure = 100 patients)'); tag(153, 1.4, 'Analysed')
PS, PX, PY, G, KS = 1.1, 3.0, 4.7, 5.5, 5.0 / 8594
CAT = [('Excluded', dict(fc='white', ec='#A8A39A'), GREY, '#CFCAC1'), ('Pilot', dict(fc=PILOT, ec=PILOT_EC), GREY, '#B9B4AB'),
       ('Ischaemic', dict(fc=STC['IS']), STC['IS'], STC['IS']), ('ICH', dict(fc=STC['ICH']), STC['ICH'], STC['ICH']), ('SAH', dict(fc=STC['SAH']), STC['SAH'], STC['SAH'])]
FL = {'MIMIC': dict(n0=5039, parts=[657 + 29, 438, 1882, 1323, 710], top=11.0, rows=2, ver='v3.1 · 2008–2022', hosp='1 hospital, Boston'),
      'eICU': dict(n0=8594, parts=[106 + 2014 + 241, 648, 3599, 1567, 419], top=34.0, rows=3, ver='v2.0 · 2014–2015', hosp='160 hospitals, US')}
for db, F in FL.items():
    c = DBC[db]; top = F['top']; rows = F['rows']; k = counts(F['parts'], F['n0'])
    bottom = top + rows * PY; sp_top = bottom + 2.2; sp_h = F['n0'] * KS
    cylinder(3.5, top + 0.4, 7, 8.6, c)
    T(13.5, top + 0.4, DBN[db], fontsize=6.8, va='top', color=INK)
    T(13.5, top + 3.5, F['ver'], fontsize=5.4, color=GREY, va='top')
    T(13.5, top + 6.4, F['hosp'], fontsize=5.4, color=GREY, va='top')
    # buckets of pictograms
    x = 38; centres = []
    for (nm, st, tc, bc), kk, n_ in zip(CAT, k, F['parts']):
        cols = int(np.ceil(kk / rows)); w = cols * PX - (PX - 2.2 * PS)
        for m in range(kk):
            r_, q_ = divmod(m, cols); person(x + q_ * PX, top + r_ * PY, s=PS, **st)
        T(x + w / 2, top - 1.0, nm if nm in ('Excluded', 'Pilot') else nm, ha='center', va='bottom', fontsize=5.4, color=tc)
        T(x + w / 2, top - 3.4, f'{n_:,}', ha='center', va='bottom', fontsize=5.3, color=INK)
        centres.append((x + w / 2, n_ * KS, bc)); x += w + G
    # proportional trunk: each fate leaves as a tooth; the trunk thins smoothly after each tooth
    ax.add_patch(FancyBboxPatch((10.0, top + 9.4), 1.0, sp_top - top - 9.4 + sp_h, boxstyle='round,pad=0,rounding_size=0.3', fc=blend(c, 0.55), ec='none'))
    xg = np.linspace(10.6, centres[-1][0] + centres[-1][1] / 2, 900); topc = np.full_like(xg, sp_top)
    for xc, w_, bc in centres: topc = topc + w_ / (1 + np.exp(-(xg - (xc + w_ / 2 + 1.0)) / 0.5))
    ax.fill_between(xg, topc, sp_top + sp_h, color=blend(c, 0.55), lw=0)
    used = 0.0
    for xc, w_, bc in centres:
        ax.add_patch(FancyBboxPatch((xc - w_ / 2, bottom + 0.5), w_, sp_top + used + w_ - bottom - 0.5, boxstyle=f'round,pad=0,rounding_size={min(w_ / 2, 0.45):.2f}', fc=bc, ec='none'))
        used += w_
    n_main = sum(F['parts'][2:])
    T(153, top + 0.6, f'{n_main:,}', fontsize=8.5, va='top', color=INK)
    T(153, top + 5.2, f'of {F["n0"]:,} admissions ({100 * n_main / F["n0"]:.0f}%)', fontsize=5.3, color=GREY, va='top')
    bar_y = top + 8.6; xx = 153
    for (nm, st, tc, bc), n_ in zip(CAT[2:], F['parts'][2:]):
        w_ = 25 * n_ / n_main; ax.add_patch(Rectangle((xx, bar_y), w_, 1.8, fc=bc, ec='white', lw=0.4)); xx += w_
T(38, 58.2, 'Excluded: age <18 y or unknown vital status, ICU stay <24 h, or no glucose value in 72 h.  Pilot: seeded 10% used only for checks, then held out.', fontsize=5.0, color=GREY, va='center')

# ---------- b  one patient's first 72 hours (illustrative) ----------
yb0 = 62
L(yb0, 'b')
tag(4, yb0 + 0.9, 'Measurement: one illustrative patient, first 72 h (synthetic, not patient data)')
h = np.array([0.5, 3, 6.5, 8, 14, 15.2, 21, 27, 33.5, 34.2, 40, 47, 53, 60, 66, 71])
v = np.array([212, 196, 171, 158, 128, 104, 66, 92, 118, 134, 186, 191, 165, 149, 137, 129])
lab_idx = {0, 4, 9, 13}
axT = fig.add_axes(mm2fig(40, yb0 + 6, 84, 33)); axT.set_facecolor('none')
axT.axhspan(110, 140, color='#E9EEF3', lw=0); axT.axhspan(140, 180, color=PAPER, lw=0)
axT.text(40.5, 125, 'INTERACT3 target, no diabetes', ha='left', va='center', fontsize=4.9, color=GREY)
axT.text(19.5, 160, 'ADA ICU goal', ha='left', va='center', fontsize=4.9, color=GREY)
hd = np.linspace(h[0], h[-1], 500); vd = np.interp(hd, h, v)
seg = np.stack([np.column_stack([hd[:-1], vd[:-1]]), np.column_stack([hd[1:], vd[1:]])], axis=1)
lc = LineCollection(seg, colors=gmap(gnorm((vd[:-1] + vd[1:]) / 2)), lw=1.7, capstyle='round'); axT.add_collection(lc)
for i, (x_, y_) in enumerate(zip(h, v)):
    if i in lab_idx: axT.plot(x_, y_, 's', ms=2.6, color=INK, mew=0, zorder=4)
    else: axT.plot(x_, y_, 'o', ms=2.7, mfc='white', mec=INK, mew=0.6, zorder=4)
axT.plot([3, 3], [196, 232], color=G_HIGH2, lw=0.5); axT.plot([3, 27], [232, 232], color=G_HIGH2, lw=0.5)
axT.plot([27, 27], [229, 235], color=G_HIGH2, lw=0.5)
axT.text(3.6, 236, 't0: second value ≥180 mg/dL; insulin window 24 h', fontsize=4.9, color=G_HIGH2, va='bottom')
axT.annotate('below 70 mg/dL', xy=(21, 64), xytext=(25.5, 72), fontsize=4.9, color=G_LOW2, va='center',
             arrowprops=dict(arrowstyle='-', color=G_LOW2, lw=0.4, shrinkA=0, shrinkB=2))
nx_ = np.append(h[1:], 72.0); du_ = np.minimum(nx_ - h, 6.0)
for x0_, d_, val_, n_x in zip(h, du_, v, nx_):
    axT.add_patch(Rectangle((x0_, 56.5), d_, 5.5, color=G_LOW1 if val_ < 110 else (G_MID if val_ <= 140 else G_HIGH1), lw=0))
    if x0_ + d_ < n_x - 0.01: axT.add_patch(Rectangle((x0_ + d_, 56.5), n_x - x0_ - d_, 5.5, fc='white', ec=LIGHT, hatch='////', lw=0.3))
for x_, y_, cc in ((0.5, 212, G_HIGH2), (3, 196, G_HIGH2), (21, 66, G_LOW2)): axT.plot(x_, y_, 'o', ms=6.4, mfc='none', mec=cc, mew=0.7, zorder=5)
axT.set_xlim(0, 72); axT.set_ylim(55, 245); axT.set_xticks([0, 12, 24, 36, 48, 60, 72]); axT.set_yticks([70, 140, 180, 220])
axT.tick_params(labelsize=5.4); axT.set_xlabel('Hours from ICU admission', fontsize=5.8, labelpad=1.5); axT.set_ylabel('mg/dL', fontsize=5.6, labelpad=1)
for sp in ('left', 'bottom'): axT.spines[sp].set_color(GREY)
# readouts
nxt = np.append(h[1:], 72.0); dur = np.minimum(nxt - h, 6.0)
sh = [dur[v < 110].sum(), dur[(v >= 110) & (v <= 140)].sum(), dur[v > 140].sum()]; sh = 100 * np.array(sh) / dur.sum()
gl, tx, ry = 130.5, 144, yb0 + 7.5      # glyph column, text column, first row
def readout(y, title, detail):
    T(tx, y, title, fontsize=6.2, va='top', color=INK); T(tx, y + 3.0, detail, fontsize=5.1, color=GREY, va='top', linespacing=1.2)
# 1 time in range: mini stacked bar
xx = gl
for val, col in zip(sh, (G_LOW1, G_MID, G_HIGH1)):
    w_ = val / 100 * 11; ax.add_patch(Rectangle((xx, ry + 0.6), w_, 3.0, fc=col, ec='white', lw=0.4)); xx += w_
ax.plot([gl + sh[0] / 100 * 11] * 2, [ry + 0.1, ry + 4.1], color=INK, lw=0.4); ax.plot([gl + (sh[0] + sh[1]) / 100 * 11] * 2, [ry + 0.1, ry + 4.1], color=INK, lw=0.4)
readout(ry, 'Time in range', f'{sh[1]:.0f}% of observed time in target\n({sh[0]:.0f}% below, {sh[2]:.0f}% above)')
# 2 persistent hyperglycaemia: two dots above the 180 line, <=12 h apart
y2 = ry + 11.5
ax.plot([gl - 0.3, gl + 11.3], [y2 + 3.0] * 2, color=G_HIGH2, lw=0.5, ls=(0, (2, 1.2)))
for dx_, dy_ in ((1.6, 1.4), (8.4, 1.9)): ax.add_patch(Circle((gl + dx_, y2 + dy_), 0.75, fc=G_HIGH2, ec='none'))
ax.plot([gl + 1.6, gl + 8.4], [y2 - 0.2] * 2, color=G_HIGH2, lw=0.4)
for xx_ in (gl + 1.6, gl + 8.4): ax.plot([xx_] * 2, [y2 - 0.6, y2 + 0.2], color=G_HIGH2, lw=0.4)
readout(y2, 'Persistent hyperglycaemia', 'two values ≥180 mg/dL\nwithin 12 h')
# 3 hypoglycaemia: a dip below the 70 line
y3 = ry + 23
hx_ = np.linspace(0, 11, 50); hy_ = y3 + 0.4 + 3.4 * np.exp(-((hx_ - 5.5) ** 2) / 4.2)
ax.plot(gl + hx_, hy_, color=G_LINE['below'], lw=0.9); ax.plot([gl - 0.3, gl + 11.3], [y3 + 2.4] * 2, color=G_LOW2, lw=0.5, ls=(0, (2, 1.2)))
ax.add_patch(Circle((gl + 5.5, y3 + 3.8), 0.75, fc=G_LOW2, ec='none'))
readout(y3, 'Hypoglycaemia', 'episodes <70 and <54 mg/dL;\nlaboratory-only sensitivity')
def tube(x, y):      # sample tube: centred at x, cap top at y
    ax.add_patch(FancyBboxPatch((x - 1.0, y + 4.4), 2.0, 3.4, boxstyle='round,pad=0,rounding_size=0.95', fc=blend(G_HIGH2, 0.55), ec='none'))
    ax.add_patch(FancyBboxPatch((x - 1.0, y + 1.2), 2.0, 6.6, boxstyle='round,pad=0,rounding_size=0.95', fc='none', ec=INK, lw=LW))
    ax.add_patch(Rectangle((x - 1.35, y), 2.7, 1.3, fc=blend(INK, 0.75), ec=INK, lw=0.45))
def meter(x, y):     # bedside meter: centred at x, strip top at y
    ax.add_patch(Rectangle((x - 0.45, y), 0.9, 1.9, fc='white', ec=INK, lw=0.45))
    ax.add_patch(FancyBboxPatch((x - 1.9, y + 1.8), 3.8, 5.8, boxstyle='round,pad=0,rounding_size=0.8', fc='white', ec=INK, lw=LW))
    ax.add_patch(Rectangle((x - 1.2, y + 2.6), 2.4, 1.8, fc=blend(G_LOW1, 0.35), ec=INK, lw=0.45))
    ax.add_patch(Circle((x, y + 6.0), 0.6, fc='none', ec=INK, lw=0.45))
T(3, yb0 + 8.5, 'Glucose sources', fontsize=5.6, color=INK, va='top')
tube(5.2, yb0 + 12.5); T(8.6, yb0 + 16.6, 'laboratory\nsample (■)', fontsize=5.1, va='center', color=GREY, linespacing=1.15)
meter(5.2, yb0 + 23.2); T(8.6, yb0 + 27.6, 'bedside\nmeter (○)', fontsize=5.1, va='center', color=GREY, linespacing=1.15)
T(3, yb0 + 35.5, 'Hour 0 = ICU\nadmission', fontsize=5.1, color=GREY, va='top', linespacing=1.15)

# ---------- c  safeguards ----------
yc0 = 114
L(yc0, 'c')
tag(4, yc0 + 0.9, 'Safeguards, in the order they were applied')
XC = [16, 45, 74, 103, 132, 161]; yi = yc0 + 13
for a_, b_ in zip(XC[:-1], XC[1:]): ax.plot([a_ + 9.5, b_ - 9.5], [yi, yi], color=LIGHT, lw=0.5)
def lock(x, y):
    ax.add_patch(Rectangle((x - 2.6, y - 0.6), 5.2, 4.0, fc='white', ec=INK, lw=0.7))
    ax.add_patch(Arc((x, y - 0.6), 3.4, 5.0, theta1=180, theta2=360, color=INK, lw=0.7))
    ax.add_patch(Circle((x, y + 1.0), 0.45, fc=INK, ec='none'))
def split(x, y):
    ax.plot([x - 4, x - 0.6], [y, y], color=INK, lw=0.7)
    ax.plot([x - 0.6, x + 3.6], [y, y - 2.6], color=INK, lw=0.7); ax.plot([x - 0.6, x + 3.6], [y, y + 2.6], color=PILOT_EC, lw=0.9, ls=(0, (1.6, 1)))
    for yy_, cc in ((y - 2.6, INK), (y + 2.6, PILOT_EC)): ax.add_patch(Circle((x + 3.9, yy_), 0.55, fc=cc, ec='none'))
def boot(x, y):
    xs = np.linspace(-2.4, 2.4, 60)
    for k_, a_ in ((-1.0, 0.35), (0, 0.65), (1.0, 1.0)):
        ax.plot(x + xs + k_ * 0.6, y + 2.6 - 4.2 * np.exp(-xs ** 2 / 1.1) + k_ * 0.25, color=INK, lw=0.7, alpha=a_)
    ax.plot([x - 3.2, x + 3.8], [y + 2.9, y + 2.9], color=INK, lw=0.5)
def doc(x, y):
    ax.add_patch(Polygon([(x - 2.4, y - 3.2), (x + 1.2, y - 3.2), (x + 2.4, y - 2.0), (x + 2.4, y + 3.2), (x - 2.4, y + 3.2)], closed=True, fc='white', ec=INK, lw=0.7))
    for k_ in range(4): ax.plot([x - 1.5, x + 1.5], [y - 1.4 + k_ * 1.2, y - 1.4 + k_ * 1.2], color=LIGHT, lw=0.6)
    ax.plot([x - 2.0, x + 2.0], [y + 0.4, y + 0.4], color=G_HIGH2, lw=0.8)
SENS = ['main', 'S1 lab only', 'S2 >=6 values', 'S3a no-diabetes target for all', 'S4a cap 4 h', 'S4b cap 8 h', 'S5 7-day window', 'S7 observed >=12 h', 'S6a era 2008-2013', 'S6b era 2014-2022']
r_main = g1[(g1.analysis == 'main') & (g1.database == 'MIMIC') & (g1.group == 'no diabetes')].iloc[0]
def pilot_mini(x, y):
    for k_ in range(10):
        person(x - 7.6 + k_ * 1.55, y - 2.6, s=0.68, **(dict(fc=PILOT, ec=PILOT_EC) if k_ == 6 else dict(fc=blend(INK, 0.55))))
def boot_mini(x, y):
    se = (r_main.tir_hi - r_main.tir_lo) / 3.92; xs = np.linspace(r_main.tir_mean - 3.3 * se, r_main.tir_mean + 3.3 * se, 120)
    sx = lambda v_: x - 7 + (v_ - xs[0]) / (xs[-1] - xs[0]) * 14
    yy = y + 3.2 - 6.2 * np.exp(-0.5 * ((xs - r_main.tir_mean) / se) ** 2); ins = (xs >= r_main.tir_lo) & (xs <= r_main.tir_hi)
    ax.fill_between(sx(xs[ins]), yy[ins], y + 3.2, color=blend(MIMIC, 0.72), lw=0)
    ax.plot(sx(xs), yy, color=INK, lw=0.7); ax.plot([x - 7, x + 7], [y + 3.2] * 2, color=INK, lw=0.5)
def sens_mini(x, y):
    sx = lambda v_: x - 7 + (v_ - 33) / 12 * 14
    ax.plot([sx(r_main.tir_mean)] * 2, [y - 3.8, y + 3.6], color=GREY, lw=0.45, ls=(0, (1, 1)))
    for k_, a_ in enumerate(SENS):
        r_ = g1[(g1.analysis == a_) & (g1.database == 'MIMIC') & (g1.group == 'no diabetes')].iloc[0]; yy = y - 3.4 + k_ * 0.76
        ax.plot([sx(r_.tir_lo), sx(r_.tir_hi)], [yy, yy], color=INK, lw=0.5); ax.plot(sx(r_.tir_mean), yy, 's' if a_ == 'main' else 'o', ms=1.9, color=INK, mew=0)
def capture_mini(x, y):
    sx = lambda k_: x - 5 + k_ * 10; sy = lambda v_: y + 3.6 - v_ / 100 * 7.2
    ax.plot([x - 6.2, x + 6.2], [y + 3.6] * 2, color=LIGHT, lw=0.4)
    for t_ in ('IS', 'ICH', 'SAH'):
        v0_ = cap[(cap.database == 'MIMIC') & (cap.stroke_type == t_) & (cap.insulin_source == 'inputevents only (main)')].pct_insulin_24h.iloc[0]
        v1_ = cap[(cap.database == 'MIMIC') & (cap.stroke_type == t_) & (cap.insulin_source == 'inputevents + prescription orders')].pct_insulin_24h.iloc[0]
        ax.plot([sx(0), sx(1)], [sy(v0_), sy(v1_)], color=STC[t_], lw=0.9, marker='o', ms=1.9, mew=0)
ICONS = [(lock, 'Protocols frozen', 'SHA-256 before any result:\n4dfa70f2… · 1666dfe2…'),
         (pilot_mini, 'Pilot held out', 'seeded 10%, checks only,\nnever re-used'),
         (boot_mini, 'Resampling', f'2,000 draws: e.g. {r_main.tir_mean:.1f}%\n({r_main.tir_lo:.1f}–{r_main.tir_hi:.1f}) in range'),
         (sens_mini, 'Sensitivity', '10 pre-specified variants;\nestimates stay within 37–41%'),
         (capture_mini, 'Validity checks', 'insulin capture 36–60% →\n80–95% with pharmacy orders'),
         (doc, 'Withdrawals', 'two findings withdrawn\nand reported')]
for x_, (fn, t1, t2) in zip(XC, ICONS):
    fn(x_, yi); T(x_, yi + 6.6, t1, ha='center', va='top', fontsize=6.1, color=INK)
    T(x_, yi + 9.6, t2, ha='center', va='top', fontsize=5.1, color=GREY, linespacing=1.2)
save(fig, 'Figure1_study_overview')
""")
md(r"""
**Figure 1 | Study overview.**

**a.** Every stroke ICU admission, sorted by fate. MIMIC-IV (one academic hospital in Boston, 2008–2022) and eICU-CRD (160 US hospitals, 2014–2015) both precede publication of the INTERACT3 care bundle (2023). Each figure is 100 admissions (largest-remainder rounding); exact counts are printed above each group.
- Outlined figures were excluded (age <18 y or unknown vital status, ICU stay <24 h, or no glucose value in 72 h). Light grey figures are the seeded 10% pilot, used only for data-quality and known-result checks and then permanently held out.
- Coloured figures are analysed patients by stroke type: violet, ischaemic stroke; amber, intracerebral haemorrhage (ICH); rose, subarachnoid haemorrhage (SAH). These stroke-type colours are used in every figure.
- The bar under each row is drawn to scale: each fate takes its share of the database's admissions as a vertical tooth. The right-hand bar shows the stroke-type mix of the analysed patients.

**b.** How glucose control was measured, on one illustrative synthetic patient (not patient data).
- Every laboratory (square; tube icon) and bedside (circle; meter icon) glucose value in the first 72 h was used. The line is coloured with the glucose scale used in Fig. 2.
- Shaded bands are the INTERACT3 target for patients without diabetes (110–140 mg/dL) and the ADA ICU goal (140–180 mg/dL).
- The strip under the trace classifies observed time against the no-diabetes INTERACT3 target (blue below, grey in target, peach above; hatched = unobserved beyond the 6-h carry-forward). Rings mark the two values that define persistent hyperglycaemia (red) and the low value (blue).
- t0 is the second value ≥180 mg/dL within 12 h. Insulin starts (vial icon) were counted in the 24 h after t0 (this finding was later withdrawn; Extended Data Fig. 2). Exact definitions are in Extended Data Fig. 1.

**c.** Safeguards, in the order applied, each drawn with its own result where one exists.
- Both protocols (G1, ICH against INTERACT3; G1-X, all stroke types against ADA 2026) were frozen by SHA-256 hash (prefixes shown) before any glucose result.
- One in ten admissions (the seeded pilot) was held out.
- Resampling: normal approximation of the bootstrap interval for MIMIC-IV, ICH without diabetes, time in target 38.6% (36.9–40.3), shaded. Bootstrap used 2,000 draws (patients in MIMIC-IV, hospital clusters in eICU-CRD).
- Sensitivity: the primary estimate (square) and nine pre-specified variants for the same group, all between 37% and 41%.
- Validity: insulin within 24 h of persistent hyperglycaemia in MIMIC-IV by stroke type, ICU chart alone vs with pharmacy orders. This check and the eICU-CRD medication-coverage check led to two findings being withdrawn.

Figure 1 is descriptive; it makes no statistical comparison.
""")

# ======================= FIGURE 2 (annotated landscape) =======================
code(r"""
rows, ypos, heads, y = [], [], [], 0.0
for t in ('IS', 'ICH', 'SAH'):
    heads.append((y - 0.95, TYPES[t]))
    for dm in (False, True):
        for db in ('MIMIC', 'eICU'):
            rows.append((t, dm, db)); ypos.append(y); y += 1
        y += 0.3
    y += 1.1
H2 = 228
fig = plt.figure(figsize=(180 * MM, H2 * MM))
axmm = lambda x, y, w, h: fig.add_axes([x / 180, 1 - (y + h) / H2, w / 180, h / H2])
TOP, HT = 21, 92; YL = (ypos[-1] + 0.6, -1.3)
TSH = STC
axh = axmm(37, TOP, 77, HT); axk = axmm(30.2, TOP, 5.6, HT); axm = axmm(37, 5.5, 77, 11)
axd = axmm(119, TOP, 24, HT); axc = axmm(147, TOP, 16, HT); axe = axmm(167, TOP, 11.5, HT)
edges = np.arange(0, 76, 4)
for (t, dm, db), yy in zip(rows, ypos):
    d = fan[(fan.database == db) & (fan.stroke_type == t) & (fan.diabetes == dm)].set_index('hour_mid').reindex(edges[:-1] + 2)
    for k, v in enumerate(d.p50.values):
        axh.add_patch(Rectangle((edges[k] + 0.1, yy - 0.45), 3.8, 0.9, fc=gmap(gnorm(v)), ec='none'))
        axh.text(edges[k] + 2, yy, f'{v:.0f}', ha='center', va='center', fontsize=4.2, color='white' if (v >= 190 or v <= 104) else '#3B3936')
    # annotation tracks: database, stroke type, diabetes
    axk.add_patch(Rectangle((0.08, yy - 0.45), 0.84, 0.9, fc=DBC[db], ec='none'))
    axk.add_patch(Rectangle((1.08, yy - 0.45), 0.84, 0.9, fc=TSH[t], ec='none'))
    axk.add_patch(Rectangle((2.08, yy - 0.45), 0.84, 0.9, fc=INK if dm else 'white', ec=INK if dm else LIGHT, lw=0.4))
    # b distribution strip (bin-averaged percentiles)
    p = d[['p10', 'p25', 'p50', 'p75', 'p90']].mean()
    axd.plot([p.p10, p.p90], [yy, yy], color=GREY, lw=0.6)
    axd.add_patch(Rectangle((p.p25, yy - 0.3), p.p75 - p.p25, 0.6, fc=gmap(gnorm(p.p50)), ec='none'))
    axd.plot([p.p50, p.p50], [yy - 0.34, yy + 0.34], color=INK, lw=0.9)
    if dm:
        for a_ in (axd, axc, axe): a_.axhspan(yy - 0.5, yy + 0.5, color='#F5F3EF', lw=0, zorder=0)
    # c change
    first, last = d.p50.iloc[0], d.p50.iloc[-1]
    axc.plot([first, last], [yy, yy], color=DBC[db], lw=0.7)
    axc.plot(first, yy, 'o', ms=2.7, mfc='white', mec=DBC[db], mew=0.7); axc.plot(last, yy, 'o', ms=2.7, color=DBC[db], mew=0)
    pc_ = P('2c', db=db, type=t, group=GN(dm)); axc.text(max(first, last) + 5, yy, stars(pc_), va='center', fontsize=4.6, color=INK if pc_ < 0.05 else LIGHT, clip_on=False)
    # d time >180
    g180 = bud[(bud.stroke_type == t) & (bud.diabetes == dm) & (bud.database == db)].pct_gt180.iloc[0]
    axe.barh(yy, g180, height=0.42, color=G_HIGH2, lw=0); axe.text(g180 + 2, yy, f'{g180:.0f}', va='center', fontsize=4.8, color=GREY)
    if db == 'eICU':
        pd_ = P('2d,4a', type=t, group=GN(dm)); axe.plot([50, 51, 51, 50], [yy - 1, yy - 1, yy, yy], color=GREY, lw=0.4, clip_on=False)
        axe.text(52, yy - 0.5, stars(pd_), va='center', fontsize=4.6, color=INK if pd_ < 0.05 else LIGHT, clip_on=False)
for a_ in (axh, axk, axd, axc, axe):
    a_.set_ylim(*YL); a_.set_yticks([]); a_.spines['left'].set_visible(False)
axk.set_xlim(0, 3); axk.axis('off')
for k_, s_ in enumerate(('Database', 'Stroke type', 'Diabetes')):
    axk.text(k_ + 0.5, YL[0] + 0.15, s_, rotation=90, ha='center', va='top', fontsize=4.9, color=GREY)
xk = lambda mm_: (mm_ - 30.2) / 5.6 * 3
for i in range(0, len(rows), 2):
    axk.text(xk(29.4), (ypos[i] + ypos[i + 1]) / 2, 'Diabetes' if rows[i][1] else 'No diabetes', ha='right', va='center', fontsize=5.6)
inv_t = {v_: k_ for k_, v_ in TYPES.items()}
for yh, txt in heads:
    axk.add_patch(Rectangle((xk(1.0), yh - 0.32), xk(2.7) - xk(1.0), 0.64, color=STC[inv_t[txt]], clip_on=False, lw=0))
    axk.text(xk(3.6), yh, txt, ha='left', va='center', fontsize=6.2, fontweight='bold')
axh.set_xlim(-0.2, 72); axh.set_xticks([0, 12, 24, 36, 48, 60, 72]); axh.set_xlabel('Hours from ICU admission (4-h bins)')
axh.spines['bottom'].set_visible(False); axh.tick_params(axis='x', length=0)
# top margin: share of each cohort with a glucose value in the bin
for db in ('MIMIC', 'eICU'):
    tot = bud[bud.database == db].patients.sum()
    s_ = fan[fan.database == db].groupby('hour_mid').patients.sum().reindex(edges[:-1] + 2)
    axm.plot(s_.index, 100 * s_.values / tot, color=DBC[db], lw=0.9, marker='o', ms=1.8, mew=0)
    axm.text(72.6, 100 * s_.values[-1] / tot + (7 if db == 'MIMIC' else -7), DBN[db], va='center', fontsize=4.9, color=DBC[db])
axm.set_xlim(-0.2, 72); axm.set_ylim(0, 100); axm.set_yticks([0, 50, 100]); axm.set_xticks([]); axm.spines['bottom'].set_color(LIGHT)
axm.tick_params(labelsize=5); axm.text(-0.075, 0.5, 'Patients with a\nglucose value (%)', transform=axm.transAxes, ha='right', va='center', fontsize=5.4, linespacing=1.15)
for a_, lim, tk, ttl in ((axd, (60, 300), [70, 140, 180, 250], 'Spread\nP10, P25–P75, P90'), (axc, (100, 230), [140, 180, 220], 'First 4 h →\nh 68–72'),
                         (axe, (0, 52), [0, 25, 50], 'Time >180\n(%)')):
    a_.set_xlim(*lim); a_.set_xticks(tk); a_.tick_params(labelsize=5.2); a_.spines['bottom'].set_color(INK)
    a_.set_title(ttl, fontsize=5.4, color=GREY, pad=2.5, linespacing=1.1)
for a_ in (axd, axc): a_.axvspan(140, 180, color=PAPER, lw=0, zorder=0)
axd.set_xlabel('mg/dL', fontsize=5.6); axc.set_xlabel('mg/dL', fontsize=5.6)
for x_, s_ in ((0.5, 'a'), (116.5, 'b'), (144.8, 'c'), (164.6, 'd')): fig.text(x_ / 180, 1 - 1.0 / H2, s_, fontsize=8.5, fontweight='bold', va='top')
cax = axmm(64, 125.5, 50, 2.1)
cb = fig.colorbar(mpl.cm.ScalarMappable(norm=gnorm, cmap=gmap), cax=cax, orientation='horizontal')
cb.set_ticks([90, 110, 140, 180, 230]); cb.outline.set_visible(False); cb.ax.tick_params(labelsize=5.2, length=1.5, width=0.4, pad=1.2)
cax.text(-0.03, 0.5, 'Median glucose (mg/dL)', transform=cax.transAxes, ha='right', va='center', fontsize=5.6)
lg = fig.add_axes([0, 0, 1, 1]); lg.set_xlim(0, 180); lg.set_ylim(H2, 0); lg.axis('off')
xx, yy = 37, 135.4
for title, items in (('Database', [(MIMIC, None, 'MIMIC-IV'), (EICU, None, 'eICU-CRD')]), ('Stroke type', [(TSH['IS'], None, 'ischaemic'), (TSH['ICH'], None, 'ICH'), (TSH['SAH'], None, 'SAH')]),
                     ('Diabetes', [(INK, None, 'yes'), ('white', LIGHT, 'no')])):
    lg.text(xx, yy, title, va='center', fontsize=5.2, color=GREY); xx += len(title) * 1.0 + 1.8
    for fc, ec, s_ in items:
        lg.add_patch(Rectangle((xx, yy - 1.0), 1.6, 2.0, fc=fc, ec=ec or 'none', lw=0.4)); lg.text(xx + 2.3, yy, s_, va='center', fontsize=5.2); xx += 4.4 + len(s_) * 0.95
    xx += 4
# e  percentile fans, small multiples
ye, he, pw, pg = 148, 32, 20.2, 3.6
lg.text(0.5, 141.5, 'e', fontsize=8.5, fontweight='bold', va='top')
lg.text(1.5, ye + 6, 'Glucose percentiles\nover 72 h:\nP10–P90 (light),\nP25–P75 (dark),\nmedian (line)', fontsize=5.3, color=GREY, va='top', linespacing=1.25)
for i, (t, dm) in enumerate([(t, dm) for t in ('IS', 'ICH', 'SAH') for dm in (False, True)]):
    a_ = axmm(37 + i * (pw + pg), ye, pw, he)
    a_.axhspan(140, 180, color=PAPER, lw=0, zorder=0)
    for db in ('MIMIC', 'eICU'):
        d = fan[(fan.database == db) & (fan.stroke_type == t) & (fan.diabetes == dm)].sort_values('hour_mid')
        a_.fill_between(d.hour_mid, d.p10, d.p90, color=DBC[db], alpha=0.10, lw=0)
        a_.fill_between(d.hour_mid, d.p25, d.p75, color=DBC[db], alpha=0.24, lw=0)
        a_.plot(d.hour_mid, d.p50, color=DBC[db], lw=0.9)
    a_.set_xlim(0, 72); a_.set_ylim(60, 340); a_.set_xticks([0, 24, 48, 72]); a_.set_yticks([70, 140, 180, 300])
    a_.tick_params(labelsize=5); a_.spines['left'].set_color(GREY); a_.spines['bottom'].set_color(GREY)
    if i: a_.set_yticklabels([])
    else: a_.set_ylabel('mg/dL', fontsize=5.4, labelpad=1)
    a_.add_patch(Rectangle((0, 1.05), 0.07, 0.07, transform=a_.transAxes, color=STC[t], clip_on=False, lw=0))
    a_.text(0.1, 1.085, {'IS': 'Ischaemic', 'ICH': 'ICH', 'SAH': 'SAH'}[t] + (', diabetes' if dm else ', no diabetes'), transform=a_.transAxes, fontsize=5.1, va='center')
    a_.text(0.97, 0.97, 'MIMIC vs eICU ' + fp(P('2e', type=t, group=GN(dm))), transform=a_.transAxes, ha='right', va='top', fontsize=4.6, color=GREY)
lg.text(37 + 3 * (pw + pg) - pg / 2, ye + he + 7.5, 'Hours from ICU admission', ha='center', fontsize=6)
# f  database difference: eICU-CRD minus MIMIC-IV median glucose
yf = 199; lg.text(0.5, yf - 5.5, 'f', fontsize=8.5, fontweight='bold', va='top')
dmap = LinearSegmentedColormap.from_list('dbdiff', [MIMIC, '#F5F3EF', EICU]); dnorm = TwoSlopeNorm(vmin=-30, vcenter=0, vmax=30)
axf = axmm(37, yf, 77, 18); strata = [(t, dm) for t in ('IS', 'ICH', 'SAH') for dm in (False, True)]
for i, (t, dm) in enumerate(strata):
    g_ = {db: fan[(fan.database == db) & (fan.stroke_type == t) & (fan.diabetes == dm)].set_index('hour_mid').reindex(edges[:-1] + 2).p50 for db in ('MIMIC', 'eICU')}
    for k, dv in enumerate((g_['eICU'] - g_['MIMIC']).values):
        axf.add_patch(Rectangle((edges[k] + 0.1, i + 0.06), 3.8, 0.88, fc=dmap(dnorm(dv)), ec='none'))
        if P('2f', col='p_holm_panel', type=t, group=GN(dm), bin=k) < 0.05: axf.plot(edges[k] + 3.45, i + 0.25, 'o', ms=1.4, color=INK, mew=0)
        axf.text(edges[k] + 2, i + 0.5, '0' if round(dv) == 0 else f'{dv:+.0f}', ha='center', va='center', fontsize=3.9, color='white' if abs(dv) >= 20 else '#3B3936')
    lg.add_patch(Rectangle((2.0, yf + i * 3 + 0.9), 1.4, 1.2, color=STC[t], lw=0))
    lg.text(4.2, yf + i * 3 + 1.5, {'IS': 'Ischaemic', 'ICH': 'ICH', 'SAH': 'SAH'}[t] + (', diabetes' if dm else ', no diabetes'), va='center', fontsize=5.2)
axf.set_xlim(-0.2, 72); axf.set_ylim(6, 0); axf.set_yticks([]); axf.set_xticks([0, 12, 24, 36, 48, 60, 72]); axf.tick_params(axis='x', length=0, labelsize=5.2)
for sp_ in ('left', 'bottom'): axf.spines[sp_].set_visible(False)
cf = axmm(122, yf + 4, 44, 2.0)
cbf = fig.colorbar(mpl.cm.ScalarMappable(norm=dnorm, cmap=dmap), cax=cf, orientation='horizontal'); cbf.outline.set_visible(False)
cbf.set_ticks([-30, -15, 0, 15, 30]); cbf.ax.tick_params(labelsize=5, length=1.5, width=0.4, pad=1.2)
cf.text(0.0, 1.8, 'MIMIC-IV higher', transform=cf.transAxes, fontsize=5.1, color=MIMIC, ha='left'); cf.text(1.0, 1.8, 'eICU-CRD higher', transform=cf.transAxes, fontsize=5.1, color=EICU, ha='right')
cf.text(0.5, -3.6, 'Difference in median glucose (mg/dL)', transform=cf.transAxes, fontsize=5.3, ha='center', va='top')
save(fig, 'Figure2_glucose_landscape')
""")
md(r"""
**Figure 2 | Glucose landscape over the first 72 hours in the ICU.**
Rows are stroke type × diabetes status × database; annotation tracks on the left code the database (ink, MIMIC-IV; teal, eICU-CRD), stroke type (violet, amber, rose) and diabetes status (black, yes). Light bands across panels b–d mark rows with diabetes. All panels share the rows.

**a.** Median glucose of all readings (laboratory and bedside) in 4-hour bins, labelled in each cell; the diverging scale is centred on 140 mg/dL. The top margin shows the share of each analysed cohort with at least one glucose value in each bin; it falls as patients leave the ICU.

**b.** Glucose spread per row, averaged over the 18 bins: the bar spans the 25th–75th percentiles and is coloured by the median (black tick); the line spans the 10th–90th percentiles.

**c.** Median glucose in the first 4 hours (open circle) and in hours 68–72 (filled circle).

**d.** Share of observed patient-time above 180 mg/dL.

**f.** Difference between databases: eICU-CRD minus MIMIC-IV median glucose (mg/dL) in each 4-hour bin and stratum; teal, eICU-CRD higher; ink, MIMIC-IV higher.

**e.** Glucose percentile fans over the first 72 hours for each stroke type and diabetes stratum, both databases overlaid (ink, MIMIC-IV; teal, eICU-CRD): light band, 10th–90th percentiles; dark band, 25th–75th; line, median. The shaded band is the ADA ICU goal.

**Statistics.** **c**, Wilcoxon signed-rank test of per-patient medians, first 4 h vs hours 68–72 (patients with values in both bins). **d**, brackets: MIMIC-IV vs eICU-CRD share of time >180 mg/dL, bootstrap of the difference (2,000 draws; patients in MIMIC-IV, hospital clusters in eICU-CRD). **e**, Mann–Whitney U test of per-patient mean glucose between databases. **f**, a black dot marks a bin where the Mann–Whitney U test of per-patient bin medians remains p<0.05 after Holm correction across all 108 cells. Panels **a** and **b** are descriptive. Significance: * p<0.05, ** p<0.01, *** p<0.001, ns not significant; all p-values two-sided and **post hoc** (G1-X amendment X6 / G1 amendment 9), with the full table in `g1x_posthoc_pvalues.csv`.

Shaded bands in **b**, **c** and **e** are the ADA ICU goal of 140–180 mg/dL. Patients analysed: MIMIC-IV n = 1,882 / 1,323 / 710 and eICU-CRD n = 3,599 / 1,567 / 419 for ischaemic stroke / ICH / SAH; every bin contains at least 25 patients.
""")

# ======================= FIGURE 3 =======================
code(r"""
fig = plt.figure(figsize=(180 * MM, 172 * MM))
gs = fig.add_gridspec(3, 2, height_ratios=[1, 1, 0.72], wspace=0.5, hspace=0.62, left=0.15, right=0.935, top=0.94, bottom=0.065)
# a  mosaic: column width = patients, height = share of observed time
ax = fig.add_subplot(gs[0, 0]); rows = [('ICH', False, 'MIMIC'), ('ICH', False, 'eICU'), ('ICH', True, 'MIMIC'), ('ICH', True, 'eICU')]
segs = [('pct_below', 'below', G_LOW1, G_LINE['below']), ('pct_in', 'in target', G_MID, G_LINE['in']), ('pct_above', 'above', G_HIGH1, G_LINE['above'])]
ns = [comp[(comp.database == db) & (comp.diabetes == dm)].patients.iloc[0] for t, dm, db in rows]
gap_, big_ = 1.0, 5.0; usable = 100 - 2 * gap_ - big_; x = 0.0; cx = []
for i, ((t, dm, db), n_) in enumerate(zip(rows, ns)):
    if i == 2: x += big_ - gap_
    w = usable * n_ / sum(ns); r = comp[(comp.database == db) & (comp.diabetes == dm)].iloc[0]; bot = 0
    for col, lab, c, lc in segs:
        ax.bar(x + w / 2, r[col], width=w, bottom=bot, color=c, edgecolor='white', linewidth=0.8)
        ax.text(x + w / 2, bot + r[col] / 2, f'{r[col]:.0f}', ha='center', va='center', fontsize=5.8, fontweight='bold' if col == 'pct_in' else 'normal')
        bot += r[col]
    ax.text(x + w / 2, -2.5, f'{"MIMIC" if db == "MIMIC" else "eICU"}\n{n_:,}', ha='center', va='top', fontsize=5.0, color=DBC[db], linespacing=1.15)
    cx.append((x, x + w)); x += w + gap_
for (x0_, x1_), lab in ((((cx[0][0], cx[1][1])), 'No diabetes'), (((cx[2][0], cx[3][1])), 'Diabetes')):
    ax.plot([x0_, x1_], [103, 103], color=LIGHT, lw=0.6, clip_on=False); ax.text((x0_ + x1_) / 2, 104.5, lab, ha='center', va='bottom', fontsize=6)
rl = comp[(comp.database == 'eICU') & (comp.diabetes == True)].iloc[0]; bot = 0
for col, lab, c, lc in segs:
    ax.text(101.5, bot + rl[col] / 2, lab, va='center', fontsize=5.6, color=lc); bot += rl[col]
ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.set_xticks([]); ax.spines['bottom'].set_visible(False)
gm = g1[g1.analysis == 'main'].set_index(['database', 'group'])
T_ = lambda a, b: zp(*gm.loc[a][['tir_mean', 'tir_lo', 'tir_hi']], *gm.loc[b][['tir_mean', 'tir_lo', 'tir_hi']])
ax.set_ylabel('Share of observed patient-time (%)')
ax.set_xlabel('Mean time in target, MIMIC-IV vs eICU-CRD: no diabetes ' + fp(T_(('MIMIC', 'no diabetes'), ('eICU', 'no diabetes'))) + ', diabetes ' + fp(T_(('MIMIC', 'diabetes'), ('eICU', 'diabetes')))
              + '\nDiabetes vs no diabetes: MIMIC-IV ' + fp(T_(('MIMIC', 'no diabetes'), ('MIMIC', 'diabetes'))) + ', eICU-CRD ' + fp(T_(('eICU', 'no diabetes'), ('eICU', 'diabetes'))) + '   (column width proportional to patients)',
              color=GREY, fontsize=5.0, labelpad=14, linespacing=1.3)
letter(ax, 'a', x=-0.2, y=1.1)
# b  quantile dot plot: each dot = 5% of patients
ax = fig.add_subplot(gs[0, 1]); yp = [0, 1.4, 3.15, 4.55]; dots = []
for (t, dm, db), y0 in zip(rows, yp):
    q = tq[(tq.database == db) & (tq.diabetes == dm)].sort_values('percentile').tir_pct.values
    mids = (q[:-1] + q[1:]) / 2; bins = np.clip(np.round(mids / 5) * 5, 0, 100); cnt = {}
    for m_, b_ in zip(mids, bins): dots.append((b_, y0, cnt.get(b_, 0), m_ >= 50, db)); cnt[b_] = cnt.get(b_, 0) + 1
step = min(0.24, 1.05 / (max(d_[2] for d_ in dots) + 1))
for b_, y0, k_, hi, db in dots:
    ax.plot(b_, y0 + 0.5 - k_ * step, 'o', ms=2.9, mfc=DBC[db] if hi else 'white', mec=DBC[db], mew=0.6, clip_on=False)
for y0 in yp: ax.plot([0, 100], [y0 + 0.68] * 2, color=RULE, lw=0.5, zorder=0)
ax.axvline(50, color=GREY, lw=0.4, ls=(0, (1, 1.5)))
ax.set_xlim(-3, 103); ax.set_ylim(yp[-1] + 0.85, -0.95); ax.set_xticks([0, 25, 50, 75, 100])
xh = hier_labels(ax, rows, yp, [])
ax.tick_params(axis='y', length=0); ax.spines['left'].set_visible(False); ax.set_xlabel('Time in INTERACT3 target per patient (%)')
ax.text(103, -0.95, 'one dot = 5% of patients; filled = ≥50% of time in target', ha='right', va='bottom', fontsize=5.1, color=GREY)
for (t, dm, db), y0 in zip(rows, yp):
    sh_ = g1[(g1.analysis == 'main') & (g1.database == db) & (g1.group == ('diabetes' if dm else 'no diabetes'))].pct_tir_ge50.iloc[0]
    ax.text(106, y0 + 0.3, f'{sh_:.0f}%', va='center', fontsize=5.6, color=DBC[db], clip_on=False)
ax.text(106, -0.95, '≥50%', va='bottom', fontsize=5.0, color=GREY, clip_on=False)
for (y1_, y2_), grp_ in (((yp[0], yp[1]), 'no diabetes'), ((yp[2], yp[3]), 'diabetes')):
    pb_ = T_g = zp(*gm.loc[('MIMIC', grp_)][['pct_tir_ge50', 'pct_lo', 'pct_hi']], *gm.loc[('eICU', grp_)][['pct_tir_ge50', 'pct_lo', 'pct_hi']])
    ax.plot([113, 114.5, 114.5, 113], [y1_ + 0.3, y1_ + 0.3, y2_ + 0.3, y2_ + 0.3], color=GREY, lw=0.4, clip_on=False)
    ax.text(115.5, (y1_ + y2_) / 2 + 0.3, stars(pb_) + '\n' + fp(pb_), va='center', fontsize=4.6, color=INK if pb_ < 0.05 else GREY, clip_on=False, linespacing=1.1)
letter(ax, 'b', x=xh - 0.03, y=1.02)
# c  forest plot with estimate columns
ax = fig.add_subplot(gs[1, 0])
lab = {'main': 'Primary analysis', 'S1 lab only': 'Laboratory glucose only', 'S2 >=6 values': '≥6 glucose values',
       'S3a no-diabetes target for all': 'Non-diabetic target for all', 'S4a cap 4 h': 'Carry-forward 4 h', 'S4b cap 8 h': 'Carry-forward 8 h',
       'S5 7-day window': '7-day window', 'S7 observed >=12 h': 'Observed ≥12 h', 'S6a era 2008-2013': 'Years 2008–2013', 'S6b era 2014-2022': 'Years 2014–2022'}
s = g1[(g1.group == 'no diabetes') & g1.analysis.isin(lab)]
for i in range(0, len(lab), 2): ax.axhspan(i - 0.5, i + 0.5, color='#F3F1EC', lw=0, zorder=0)
for k, db in enumerate(('MIMIC', 'eICU')):
    r0 = s[(s.analysis == 'main') & (s.database == db)].iloc[0]
    ax.plot([r0.tir_mean] * 2, [-0.5, len(lab) - 0.5], color=DBC[db], lw=0.5, ls=(0, (1, 1.3)), zorder=1)
    for i, a_ in enumerate(lab):
        r = s[(s.analysis == a_) & (s.database == db)]
        if not len(r): continue
        r = r.iloc[0]; y = i + (k - .5) * 0.32
        ax.plot([r.tir_lo, r.tir_hi], [y, y], color=DBC[db], lw=0.8)
        ax.plot(r.tir_mean, y, 's' if a_ == 'main' else 'o', ms=3.0 if a_ == 'main' else 2.5, color=DBC[db], mec='white', mew=0.4)
        ax.text(47.0 + k * 7.2, i, f'{r.tir_mean:.1f} ({r.tir_lo:.1f}–{r.tir_hi:.1f})', va='center', fontsize=4.7, color=DBC[db])
for k, db in enumerate(('MIMIC', 'eICU')): ax.text(47.0 + k * 7.2, -0.95, DBN[db], va='bottom', fontsize=5.3, color=DBC[db], fontweight='bold')
ax.text(62.6, -0.95, 'p', va='bottom', fontsize=5.3, fontweight='bold')
for i, a_ in enumerate(lab):
    rr = s[s.analysis == a_].set_index('database')
    if {'MIMIC', 'eICU'} <= set(rr.index):
        pc3 = zp(*rr.loc['MIMIC'][['tir_mean', 'tir_lo', 'tir_hi']], *rr.loc['eICU'][['tir_mean', 'tir_lo', 'tir_hi']])
        ax.text(62.6, i, fp(pc3).replace('p=', '').replace('p', ''), va='center', fontsize=4.8, color=INK if pc3 < 0.05 else GREY)
ax.set_yticks(range(len(lab)), list(lab.values())); ax.set_ylim(len(lab) - 0.5, -1.4); ax.set_xlim(32, 66.5)
ax.spines['bottom'].set_bounds(32, 46); ax.set_xticks([32, 36, 40, 44]); ax.tick_params(axis='y', length=0); ax.spines['left'].set_visible(False)
ax.set_xlabel('Mean time in target, no diabetes (%, 95% CI)'); ax.xaxis.label.set_x((39 - 32) / 34.5)
letter(ax, 'c', x=-0.5)
# d  funnel plot with shaded control limits
ax = fig.add_subplot(gs[1, 1])
num = fu[fu.in_target_ge50 != '<10'].copy(); num['k'] = num.in_target_ge50.astype(int); num['p'] = 100 * num.k / num.patients
p0 = num.k.sum() / num.patients.sum(); n = np.linspace(18, fu.patients.max() * 1.05, 200)
for z, fc in ((3.09, '#F4F2EE'), (1.96, '#E6E2DA')):
    se = np.sqrt(p0 * (1 - p0) / n); ax.fill_between(n, 100 * (p0 - z * se), 100 * (p0 + z * se), color=fc, lw=0)
ax.axhline(100 * p0, color=INK, lw=0.5)
for _, r in fu[fu.in_target_ge50 == '<10'].iterrows(): ax.plot([r.patients] * 2, [0, 100 * 9 / r.patients], color=LIGHT, lw=1.2)
ax.scatter(num.patients, num.p, s=10, color=EICU, edgecolor='white', linewidth=0.4, zorder=3)
ax.set_xlim(15, n[-1]); ax.set_ylim(0, 80); ax.set_xlabel('ICH patients per hospital'); ax.set_ylabel('Patients ≥50% of time in target (%)')
ax.text(n[-1] - 2, 100 * (p0 + 1.96 * np.sqrt(p0 * (1 - p0) / n[-1])) + 1.0, '95%', ha='right', fontsize=5.3, color=GREY)
ax.text(n[-1] - 2, 100 * (p0 + 3.09 * np.sqrt(p0 * (1 - p0) / n[-1])) + 1.0, '99.8%', ha='right', fontsize=5.3, color=GREY)
ch2 = sst.chi2_contingency(np.column_stack([num.k, num.patients - num.k]))
ax.text(0.98, 0.04, f'Adjusted MOR 1.22 (1.06–2.04)\nHeterogeneity χ² = {ch2[0]:.1f}, df = {ch2[2]}, {fp(ch2[1])}', transform=ax.transAxes, ha='right', fontsize=5.6, linespacing=1.3)
letter(ax, 'd')
mg = ax.inset_axes([1.03, 0, 0.13, 1], sharey=ax)
hb = np.arange(0, 85, 5); hc, _ = np.histogram(num.p, bins=hb)
mg.barh(hb[:-1] + 2.5, hc, height=4.2, color=EICU, alpha=0.75, lw=0)
mg.axhline(100 * p0, color=INK, lw=0.5); mg.set_xlim(0, max(hc) + 1); mg.axis('off')
mg.text(0.5, 1.01, 'hospitals', transform=mg.transAxes, ha='center', va='bottom', fontsize=5, color=GREY)
# e  caterpillar: hospitals ranked, Wilson 95% CIs
ax = fig.add_subplot(gs[2, :]); z_ = 1.96
cat = fu.copy(); cat['num'] = cat.in_target_ge50 != '<10'
cat['k'] = np.where(cat.num, pd.to_numeric(cat.in_target_ge50, errors='coerce'), np.nan); cat['p'] = 100 * cat.k / cat.patients
cat['sort'] = np.where(cat.num, cat.p, 100 * 4.5 / cat.patients); cat = cat.sort_values('sort').reset_index(drop=True)
ax.axhline(100 * p0, color=INK, lw=0.5, zorder=1); ax.text(len(cat) - 0.1, 100 * p0, f'pooled\n{100 * p0:.0f}%', ha='left', va='center', fontsize=5.2, color=GREY, clip_on=False, linespacing=1.1)
for i, r in cat.iterrows():
    n_ = r.patients
    if not r.num:
        ax.add_patch(Rectangle((i - 0.22, 0), 0.44, 100 * 9 / n_, fc='white', ec=LIGHT, hatch='////', lw=0.4)); continue
    ph = r.k / n_; den = 1 + z_ ** 2 / n_; cen = (ph + z_ ** 2 / (2 * n_)) / den; hw = z_ * np.sqrt(ph * (1 - ph) / n_ + z_ ** 2 / (4 * n_ ** 2)) / den
    lo_, hi_ = 100 * (cen - hw), 100 * (cen + hw); pbin = sst.binomtest(int(r.k), int(n_), p0).pvalue; out = pbin < 0.05
    if out: ax.text(i, hi_ + 2, stars(pbin), ha='center', va='bottom', fontsize=4.8)
    ax.plot([i, i], [lo_, hi_], color=EICU, lw=0.9, alpha=0.85)
    ax.scatter(i, r.p, s=6 + n_ * 0.35, color=EICU if out else 'white', edgecolor=EICU, linewidth=0.8, zorder=3)
    ax.text(i, 3, f'{n_}', ha='center', va='bottom', fontsize=4.4, color=GREY)
ax.set_xlim(-0.8, len(cat) - 0.2); ax.set_ylim(0, 90); ax.set_xticks([]); ax.spines['bottom'].set_visible(False)
ax.set_ylabel('Patients ≥50% of time\nin target (%)'); ax.set_xlabel('eICU-CRD hospitals with ≥20 ICH patients, ranked (number = ICH patients; dot area ∝ patients)'.replace('∝', 'proportional to'), fontsize=5.8)
letter(ax, 'e', x=-0.075, y=1.02)
save(fig, 'Figure3_INTERACT3_attainment_ICH')
""")
md(r"""
**Figure 3 | Attainment of the INTERACT3 glucose target in intracerebral haemorrhage.**
Target: 110–140 mg/dL without diabetes and 140–180 mg/dL with diabetes, over the first 72 hours.

**a.** Mosaic of observed patient-time below, within and above the target: column width is proportional to the number of patients (without diabetes, MIMIC-IV n = 987 and eICU-CRD n = 1,245; with diabetes, n = 349 and n = 340) and column height is 100% of observed time.

**b.** Quantile dot plots of per-patient time in target. Each dot is 5% of patients, placed at the midpoint of consecutive 5% quantiles; filled dots are patients with ≥50% of time in target, and the percentage on the right is the observed share with ≥50%.

**c.** Mean time in target (95% CI) without diabetes across pre-specified sensitivity analyses, with estimates and the MIMIC-IV vs eICU-CRD p-value on the right. CIs come from a patient bootstrap (MIMIC-IV) or a hospital-cluster bootstrap (eICU-CRD); dotted lines mark the primary estimates.

**d.** Funnel plot of eICU-CRD hospitals with at least 20 ICH patients (n = 24). Shaded regions are 95% (darker) and 99.8% binomial control limits around the pooled proportion. Grey bars mark hospitals with fewer than 10 patients in target, suppressed and shown as their possible range. MOR is the median odds ratio from a random-intercept model adjusted for age, sex, diabetes, APACHE IVa and first-day GCS. Heterogeneity across hospitals: chi-square test (hospitals with ≥10 patients in target). The marginal histogram on the right shows the distribution of hospital proportions (hospitals with ≥10 patients in target).

**e.** Caterpillar plot of the same hospitals ranked by the share of patients with ≥50% of time in target, with Wilson 95% CIs; dot area is proportional to ICH patients (number below). Filled dots (with stars) differ from the pooled proportion by an exact binomial test (p<0.05). Hatched bars are hospitals with fewer than 10 patients in target, suppressed and shown as their possible range.

**Statistics.** **a**–**c**, Wald z-tests with standard errors taken from the published bootstrap 95% CIs (patient bootstrap in MIMIC-IV, hospital-cluster bootstrap in eICU-CRD); **a** compares mean per-patient time in target (bootstrap CIs); **b** the share with ≥50% of time in target, using its published 95% CI (for eICU-CRD this CI does not account for hospital clustering, so this p-value may be too small). **d**, chi-square test of heterogeneity; **e**, exact binomial test of each hospital against the pooled proportion. Sensitivity rows in **c** are not tested against the primary analysis (same patients). Significance: * p<0.05, ** p<0.01, *** p<0.001, ns not significant; all p-values two-sided and **post hoc** (G1-X amendment X6 / G1 amendment 9), with the full table in `g1x_posthoc_pvalues.csv`.
""")

# ======================= FIGURE 4 =======================
code(r"""
fig = plt.figure(figsize=(180 * MM, 236 * MM))
gs = fig.add_gridspec(4, 1, height_ratios=[1.6, 0.85, 1.05, 0.95], hspace=0.38, left=0.2, right=0.985, top=0.972, bottom=0.04)
# a  diverging time budget around 140 mg/dL
ax = fig.add_subplot(gs[0])
rows, ypos, heads, yy = [], [], [], 0.0
for t in ('IS', 'ICH', 'SAH'):
    heads.append((yy - 0.95, TYPES[t]))
    for dm in (False, True):
        for db in ('MIMIC', 'eICU'):
            r = bud[(bud.stroke_type == t) & (bud.diabetes == dm) & (bud.database == db)].iloc[0]
            L1, L2, R1, R2 = r.pct_70_139, r.pct_lt70, r.pct_140_180, r.pct_gt180
            kw = dict(height=0.74, edgecolor='white', linewidth=0.5)
            ax.barh(yy, -L1, left=0, color=G_LOW1, **kw); ax.barh(yy, -L2, left=-L1, color=G_LOW2, **kw)
            ax.barh(yy, R1, left=0, color=G_MID, **kw); ax.barh(yy, R2, left=R1, color=G_HIGH2, **kw)
            if L1 >= 8: ax.text(-L1 / 2, yy, f'{L1:.0f}', ha='center', va='center', fontsize=5.3)
            if R1 >= 8: ax.text(R1 / 2, yy, f'{R1:.0f}', ha='center', va='center', fontsize=5.3)
            if R2 >= 5: ax.text(R1 + R2 / 2, yy, f'{R2:.0f}', ha='center', va='center', fontsize=5.3, color='white', fontweight='bold')
            if db == 'eICU':
                pa_ = P('2d,4a', type=t, group=GN(dm)); ax.plot([75, 76.5, 76.5, 75], [yy - 1, yy - 1, yy, yy], color=GREY, lw=0.4)
                ax.text(77.5, yy - 0.5, stars(pa_), va='center', fontsize=5.0, color=INK if pa_ < 0.05 else LIGHT)
            rows.append((t, dm, db)); ypos.append(yy); yy += 1
        yy += 0.3
    yy += 1.1
ax.axvline(0, color=INK, lw=0.6)
ax.set_ylim(ypos[-1] + 0.6, -3.3); ax.set_xlim(-90, 82); ax.tick_params(axis='y', length=0); ax.spines['left'].set_visible(False)
ax.set_xticks([-75, -50, -25, 0, 25, 50, 75], ['75', '50', '25', '0', '25', '50', '75'])
xh = hier_labels(ax, rows, ypos, heads)
ax.set_xlabel('Share of observed patient-time (%)')
ax.text(-2, -2.5, '← below 140 mg/dL', ha='right', va='center', fontsize=5.8, color=GREY)
ax.text(2, -2.5, '140 mg/dL and above →', ha='left', va='center', fontsize=5.8, color=GREY)
xx = 32
for c, s_ in ((G_LOW2, '<70'), (G_LOW1, '70–139'), (G_MID, '140–180'), (G_HIGH2, '>180 mg/dL')):
    ax.add_patch(Rectangle((xx, -1.75), 2.6, 0.62, color=c, lw=0, clip_on=False)); ax.text(xx + 3.6, -1.44, s_, va='center', fontsize=5.4); xx += 7 + len(s_) * 1.5
letter(ax, 'a', x=xh - 0.03, y=1.0)
# b-d  forest matrix by stroke type and database; e era change
sub = gs[1].subgridspec(1, 4, width_ratios=[1, 1, 1, 0.95], wspace=0.32)
Y2 = {('IS', 'MIMIC'): 0, ('IS', 'eICU'): 0.8, ('ICH', 'MIMIC'): 2.1, ('ICH', 'eICU'): 2.9, ('SAH', 'MIMIC'): 4.2, ('SAH', 'eICU'): 5.0}
def frame(ax, lim, xl, first):
    ax.axhspan(1.55, 3.45, color='#F3F1EC', lw=0, zorder=0)
    ax.set_ylim(5.6, -0.95); ax.set_xlim(*lim); ax.set_xlabel(xl); ax.spines['left'].set_visible(False); ax.tick_params(axis='y', length=0)
    ax.set_yticks([0.4, 2.5, 4.6], ['Ischaemic', 'ICH', 'SAH'] if first else ['', '', ''])
    if first:
        ax.tick_params(axis='y', pad=8)
        for yy_, t_ in zip((0.4, 2.5, 4.6), ('IS', 'ICH', 'SAH')): ax.add_patch(Rectangle((-0.075, yy_ - 0.32), 0.04, 0.64, transform=ax.get_yaxis_transform(), color=STC[t_], clip_on=False, lw=0))
def gget(t, db, an='main'): return gx[(gx.analysis == an) & (gx.group == 'all') & (gx.database == db) & (gx.stroke_type == t)].iloc[0]
for j, (col, lo, hi, xl, lim) in enumerate((('pct_persistent', 'pers_lo', 'pers_hi', 'Persistent hyperglycaemia (%)', (10, 30)),
                                           (None, None, None, 'Glucose <70 mg/dL (%)', (0, 8)), ('pct_hypo54', 'hypo54_lo', 'hypo54_hi', 'Glucose <54 mg/dL (%)', (0, 3)))):
    ax = fig.add_subplot(sub[0, j]); frame(ax, lim, xl, j == 0)
    for (t, db), y in Y2.items():
        r = gget(t, db)
        if col:
            ax.plot([r[lo], r[hi]], [y, y], color=DBC[db], lw=0.8); ax.plot(r[col], y, 'o', ms=2.9, color=DBC[db], mec='white', mew=0.4)
            if db == 'eICU':
                pq = P({'pct_persistent': '4b', 'pct_hypo54': '4d'}[col], type=t); xr = lim[1] - 0.04 * (lim[1] - lim[0])
                ax.plot([xr - 0.02 * (lim[1] - lim[0]), xr, xr, xr - 0.02 * (lim[1] - lim[0])], [y - 0.8, y - 0.8, y, y], color=GREY, lw=0.4)
                ax.text(xr + 0.015 * (lim[1] - lim[0]), y - 0.4, stars(pq), va='center', fontsize=4.8, color=INK if pq < 0.05 else LIGHT, clip_on=False)
        else:
            b_ = gget(t, db, 'S1 lab only').pct_hypo70
            ax.plot([b_, r.pct_hypo70], [y, y], color=DBC[db], lw=0.6, alpha=0.7)
            ax.plot(r.pct_hypo70, y, 'o', ms=2.9, color=DBC[db], mec='white', mew=0.4); ax.plot(b_, y, 'o', ms=2.9, mfc='white', mec=DBC[db], mew=0.7)
            ax.text(r.pct_hypo70 + 0.25, y, stars(P('4c paired', db=db, type=t)), va='center', fontsize=4.5, color=GREY)
            if db == 'eICU':
                pq = P('4c', type=t); ax.plot([7.45, 7.6, 7.6, 7.45], [y - 0.8, y - 0.8, y, y], color=GREY, lw=0.4)
                ax.text(7.72, y - 0.4, stars(pq), va='center', fontsize=4.8, color=INK if pq < 0.05 else LIGHT, clip_on=False)
    letter(ax, 'bcd'[j], x=-0.42 if j == 0 else -0.12, y=1.02)
    if j == 0:
        ax.text(0.0, 1.03, 'MIMIC-IV', color=MIMIC, fontsize=5.6, fontweight='bold', transform=ax.transAxes, va='bottom')
        ax.text(0.5, 1.03, 'eICU-CRD', color=EICU, fontsize=5.6, fontweight='bold', transform=ax.transAxes, va='bottom')
    if j == 1:
        ax.text(1.0, 1.03, '○ lab only  ● all readings', transform=ax.transAxes, ha='right', va='bottom', fontsize=5.1, color=GREY)
ax = fig.add_subplot(sub[0, 3])
e = g1[(g1.database == 'MIMIC') & (g1.group == 'no diabetes') & g1.analysis.isin(['S6a era 2008-2013', 'S6b era 2014-2022'])].set_index('analysis')
for col, lab, c in (('below_median', 'below', G_LINE['below']), ('tir_median', 'in target', G_LINE['in']), ('above_median', 'above', G_LINE['above'])):
    v = [e.loc['S6a era 2008-2013', col], e.loc['S6b era 2014-2022', col]]
    ax.plot([0, 1], v, color=c, lw=0.8, marker='o', ms=2.8, mec='white', mew=0.4); ax.text(1.08, v[1], lab, va='center', fontsize=5.4, color=c)
ax.set_xticks([0, 1], ['2008–13', '2014–22']); ax.set_xlim(-0.2, 1.75); ax.set_ylim(0, 45); ax.set_ylabel('Median time (%)')
ax.text(0.0, 1.03, 'MIMIC-IV, ICH, no diabetes', transform=ax.transAxes, va='bottom', fontsize=5.1, color=GREY)
ee = g1[(g1.database == 'MIMIC') & (g1.group == 'no diabetes')].set_index('analysis')
pe4 = zp(*ee.loc['S6a era 2008-2013'][['tir_mean', 'tir_lo', 'tir_hi']], *ee.loc['S6b era 2014-2022'][['tir_mean', 'tir_lo', 'tir_hi']])
ax.text(0.5, 0.04, f'mean time in target {fp(pe4)}', transform=ax.transAxes, ha='center', fontsize=4.8, color=GREY)
letter(ax, 'e', x=-0.42, y=1.02)
# f  bubble chart: time >180 vs persistent hyperglycaemia, 12 strata
sub3 = gs[2].subgridspec(1, 3, width_ratios=[1.05, 1.35, 0.85], wspace=0.32)
bb = gx[(gx.analysis == 'main') & (gx.group != 'all')]; nmax = bb.n.max(); SZ = lambda n_: 330 * n_ / nmax + 12
for j, (grp, xl_, yl_, ttl) in enumerate((('no diabetes', (2, 11), (2, 17), 'No diabetes'), ('diabetes', (22, 50), (35, 80), 'Diabetes'))):
    ax = fig.add_subplot(sub3[0, j]); ax.set_facecolor('#FBFAF8')
    for _, r in bb[bb.group == grp].sort_values('n', ascending=False).iterrows():
        c = STC[r.stroke_type]
        ax.plot([r.gt180_lo, r.gt180_hi], [r.pct_persistent] * 2, color=c, lw=0.7, alpha=0.85, zorder=1)
        ax.plot([r.pct_time_gt180] * 2, [r.pers_lo, r.pers_hi], color=c, lw=0.7, alpha=0.85, zorder=1)
        ax.scatter(r.pct_time_gt180, r.pct_persistent, s=SZ(r.n), color=c, alpha=0.9, edgecolor=DBC[r.database], linewidth=1.3, zorder=3)
    ax.set_xlim(*xl_); ax.set_ylim(*yl_); ax.set_title(ttl, loc='left', fontsize=6, fontweight='bold', pad=3)
    if j == 1:
        mx4f = pv[pv.panel == '4f'].p.max()
        ax.text(0.98, 0.03, f'Diabetes vs no diabetes, all 12 strata × 2 outcomes: {"p<0.001" if mx4f < 0.001 else "max " + fp(mx4f)}', transform=ax.transAxes, ha='right', fontsize=4.8, color=GREY)
    ax.set_xlabel('Time above 180 mg/dL (%)')
    if j == 0: ax.set_ylabel('Persistent hyperglycaemia (%)'); letter(ax, 'f', x=-0.3, y=1.04)
lg4 = fig.add_subplot(sub3[0, 2]); lg4.axis('off'); lg4.set_xlim(0, 1); lg4.set_ylim(1, 0)
lg4.text(0.04, 0.04, 'Fill: stroke type', fontsize=5.6, fontweight='bold', va='top')
for j, (t_, nm_) in enumerate((('IS', 'ischaemic'), ('ICH', 'ICH'), ('SAH', 'SAH'))):
    lg4.scatter(0.08, 0.17 + j * 0.085, s=40, color=STC[t_], lw=0); lg4.text(0.15, 0.17 + j * 0.085, nm_, va='center', fontsize=5.4)
lg4.text(0.04, 0.45, 'Outline: database', fontsize=5.6, fontweight='bold', va='top')
for j, db in enumerate(('MIMIC', 'eICU')):
    lg4.scatter(0.08, 0.58 + j * 0.085, s=40, color='white', edgecolor=DBC[db], lw=1.3); lg4.text(0.15, 0.58 + j * 0.085, DBN[db], va='center', fontsize=5.4)
lg4.text(0.04, 0.78, 'Size: patients', fontsize=5.6, fontweight='bold', va='top')
for j, n_ in enumerate((100, 1000, 2500)):
    lg4.scatter(0.1 + j * 0.27, 0.91, s=SZ(n_), color=LIGHT, lw=0); lg4.text(0.1 + j * 0.27, 0.985, f'{n_:,}', ha='center', va='top', fontsize=5.0, color=GREY)
lg4.text(0.04, 1.08, 'Lines: 95% CIs', fontsize=5.2, color=GREY, va='top')
# g  robustness table: sensitivity minus primary, percentage points, mean over stroke types
ax = fig.add_subplot(gs[3])
AN = {'S1 lab only': 'Laboratory glucose only', 'S2 >=6 values': '≥6 glucose values', 'S3a cap 4 h': 'Carry-forward 4 h', 'S3b cap 8 h': 'Carry-forward 8 h',
      'S4 7-day window': '7-day window', 'S5 persistent = 2 values within 24 h': 'Persistence: 2 values ≤24 h', 'S6a era 2008-2013': 'Years 2008–2013', 'S6b era 2014-2022': 'Years 2014–2022'}
ME = [('pct_time_gt180', 'Time >180'), ('pct_persistent', 'Persistent hyperglycaemia'), ('pct_hypo70', 'Any glucose <70'), ('pct_hypo54', 'Any glucose <54')]
rmap = LinearSegmentedColormap.from_list('rob', [G_LOW2, '#F5F3EF', G_HIGH2]); rnorm = TwoSlopeNorm(vmin=-4, vcenter=0, vmax=4)
ga = gx[gx.group == 'all']
for i, a_ in enumerate(AN):
    if i % 2 == 0: ax.axhspan(i, i + 1, xmin=0, xmax=1, color='#FAF9F6', lw=0, zorder=0)
    for j, (col, _) in enumerate(ME):
        for k, db in enumerate(('MIMIC', 'eICU')):
            xj = j * 2.25 + k
            s_ = ga[(ga.analysis == a_) & (ga.database == db)].set_index('stroke_type')[col]
            if not len(s_):
                ax.text(xj + 0.5, i + 0.5, '–', ha='center', va='center', fontsize=5.5, color=LIGHT); continue
            m_ = ga[(ga.analysis == 'main') & (ga.database == db)].set_index('stroke_type')[col]
            dv = float((s_ - m_.reindex(s_.index)).mean())
            ax.add_patch(Rectangle((xj + 0.05, i + 0.08), 0.9, 0.84, fc=rmap(rnorm(np.clip(dv, -4, 4))), ec='none'))
            NMG = {'pct_time_gt180': 'time >180', 'pct_persistent': 'persistent hyperglycaemia', 'pct_hypo70': 'any glucose <70', 'pct_hypo54': 'any glucose <54'}[col]
            if a_.startswith('S6b'): pg = P('4g era', db=db, comparison=f'2014-2022 vs 2008-2013, {NMG}')
            elif a_.startswith(('S2', 'S6a')): pg = np.nan
            else: pg = P('4g', db=db, comparison=f'{a_} vs primary, {NMG}')
            same = (pg == 1.0) and abs(dv) < 1e-9
            tx = '0 (=)' if same else f'{dv:+.1f}' + ('' if np.isnan(pg) else ' ' + (stars(pg) if pg < 0.05 else 'ns'))
            ax.text(xj + 0.5, i + 0.5, tx, ha='center', va='center', fontsize=4.7, color='white' if abs(dv) >= 2.5 else (LIGHT if same else INK))
for j, (_, nm) in enumerate(ME):
    ax.text(j * 2.25 + 1, -1.15, nm, ha='center', va='bottom', fontsize=5.8)
    ax.plot([j * 2.25 + 0.08, j * 2.25 + 1.92], [-0.95, -0.95], color=LIGHT, lw=0.5)
    for k, db in enumerate(('MIMIC', 'eICU')): ax.text(j * 2.25 + k + 0.5, -0.25, DBN[db], ha='center', va='bottom', fontsize=4.9, color=DBC[db])
ax.set_xlim(0, 4 * 2.25 - 0.25); ax.set_ylim(len(AN), -1.6); ax.set_xticks([]); ax.set_yticks([i + 0.5 for i in range(len(AN))], list(AN.values()), fontsize=5.8)
for sp_ in ('left', 'bottom'): ax.spines[sp_].set_visible(False)
ax.tick_params(axis='y', length=0)
ax.text(0, len(AN) + 0.35, 'Cell: sensitivity minus primary estimate, percentage points, mean over the three stroke types (red = higher, blue = lower; – = not applicable)', va='top', fontsize=5.2, color=GREY)
letter(ax, 'g', x=-0.25, y=1.02)
save(fig, 'Figure4_ADA_standard_all_strokes')
""")
md(r"""
**Figure 4 | Glucose control against the ADA 2026 hospital standard across stroke types.**

**a.** Share of observed patient-time in each glucose band over the first 72 hours, by stroke type, diabetes status and database, drawn as diverging bars around 140 mg/dL: time below 140 mg/dL extends left and time at or above 140 mg/dL extends right. Numbers are percentages; white numbers give the time above 180 mg/dL.

**b–d.** Percentage of patients (95% Wilson CI) with **b**, persistent hyperglycaemia (two values ≥180 mg/dL within 12 h); **c**, any glucose below 70 mg/dL, counting all readings (filled) vs laboratory values only (open); **d**, any glucose below 54 mg/dL. Most recorded lows are bedside readings without a laboratory low.

**e.** MIMIC-IV, ICH without diabetes: median share of time below, within and above the INTERACT3 target, 2008–2013 (n = 383) vs 2014–2022 (n = 604).

**f.** Time above 180 mg/dL against persistent hyperglycaemia for all 12 strata, shown in two zoomed panels (without and with diabetes). Bubble area is proportional to the number of patients, fill is stroke type, outline is database, and lines are 95% CIs.

**g.** Robustness of the four ADA outcomes to each sensitivity analysis: sensitivity minus primary estimate in percentage points, averaged over the three stroke types, by database (red, higher; blue, lower; –, not applicable because the era split is MIMIC-IV only). The laboratory-only analysis mostly lowers persistent hyperglycaemia because bedside values are excluded; carry-forward caps change only the time-weighted measure, and the persistence definition changes only persistent hyperglycaemia.

**Statistics.** **a**, brackets: MIMIC-IV vs eICU-CRD share of time >180 mg/dL; **b**–**d**, brackets: database comparisons of patient proportions; both by bootstrap of the difference (2,000 draws; patients in MIMIC-IV, hospital clusters in eICU-CRD). **c**, grey stars beside each row: all readings vs laboratory only in the same patients, exact McNemar test. **e**, Wald z-test of mean time in target between eras from the bootstrap CIs. **f**, diabetes vs no diabetes within each database and stroke type, joint cluster bootstrap. **g**, stars: sensitivity vs primary analysis in the same (matched) patients, paired cluster bootstrap pooled over stroke types; the 2014–2022 row compares the two eras (independent patients); the ≥6-values subset and the 2008–2013 reference row are not tested; '0 (=)' marks outcomes the variant cannot change. Significance: * p<0.05, ** p<0.01, *** p<0.001, ns not significant; all p-values two-sided and **post hoc** (G1-X amendment X6 / G1 amendment 9), with the full table in `g1x_posthoc_pvalues.csv`.

All panels exclude pilot patients.
""")

# ======================= EXTENDED DATA FIGURE 1 =======================
code(r"""
# ILLUSTRATIVE SYNTHETIC TRACE - not patient data. It only shows how each pre-specified measure is computed.
h = np.array([0.5, 3, 6.5, 8, 14, 15.2, 21, 27, 33.5, 34.2, 40, 47, 53, 60, 66, 71])
v = np.array([212, 196, 171, 158, 128, 104, 66, 92, 118, 134, 186, 191, 165, 149, 137, 129])
end, CAP = 72.0, 6.0
nxt = np.append(h[1:], end); dur = np.minimum(nxt - h, CAP)
def band(val, lo, hi): return G_LINE['below'] if val < lo else (G_MID if val <= hi else G_LINE['above'])
fig, axs = plt.subplots(3, 1, figsize=(180 * MM, 118 * MM), sharex=True, gridspec_kw={'hspace': 0.42})
fig.subplots_adjust(left=0.08, right=0.79, top=0.95, bottom=0.08)
ax = axs[0]; lo, hi = 110, 140
ax.axhspan(lo, hi, color=PAPER, lw=0)
for x0, dd, val, nx in zip(h, dur, v, nxt):
    ax.add_patch(Rectangle((x0, 60), dd, 6, color=band(val, lo, hi), lw=0))
    ax.plot([x0, x0 + dd], [val, val], color=gmap(gnorm(val)), lw=1.6, solid_capstyle='butt')
    if x0 + dd < nx - 0.01: ax.add_patch(Rectangle((x0 + dd, 60), nx - x0 - dd, 6, fc='white', ec=LIGHT, hatch='////', lw=0.3))
ax.plot(h, v, 'o', ms=2.8, mfc='white', mec=INK, mew=0.6, zorder=4)
ax.set_ylim(55, 230); ax.set_yticks([70, 110, 140, 180, 220]); ax.set_ylabel('Glucose (mg/dL)')
tir = dur[(v >= lo) & (v <= hi)].sum() / dur.sum() * 100
ax.text(1.02, 0.8, 'Time in range', transform=ax.transAxes, fontsize=6.4, fontweight='bold')
ax.text(1.02, 0.62, f'= time in target ÷ observed time\n= {tir:.0f}% in this example', transform=ax.transAxes, fontsize=5.8, color=GREY, va='top', linespacing=1.4)
ax.text(1.02, 0.2, 'each value holds until the next,\nfor at most 6 h; hatched =\nunobserved, excluded', transform=ax.transAxes, fontsize=5.6, color=GREY, va='top', linespacing=1.35)
ax.text(40.5, 125, 'INTERACT3 target (no diabetes) 110–140', fontsize=5.6, color=GREY, va='center')
letter(ax, 'a', x=-0.075)
ax = axs[1]
ax.axhline(180, color=G_HIGH2, lw=0.5, ls=(0, (3, 2)))
hd_ = np.linspace(h[0], h[-1], 400); vd_ = np.interp(hd_, h, v)
ax.add_collection(LineCollection(np.stack([np.column_stack([hd_[:-1], vd_[:-1]]), np.column_stack([hd_[1:], vd_[1:]])], axis=1), colors=gmap(gnorm((vd_[:-1] + vd_[1:]) / 2)), lw=1.3, alpha=0.75))
for x0, val in zip(h, v): ax.plot(x0, val, 'o', ms=2.8, mfc=G_HIGH2 if val >= 180 else 'white', mec=G_HIGH2 if val >= 180 else INK, mew=0.6, zorder=4)
t0 = 3
ax.annotate('', xy=(t0, 240), xytext=(0.5, 240), arrowprops=dict(arrowstyle='<->', color=G_HIGH2, lw=0.5, shrinkA=0, shrinkB=0))
ax.text(t0 + 0.8, 240, '≤12 h between the two values', va='center', fontsize=5.4, color=G_HIGH2)
ax.axvline(t0, color=G_HIGH2, lw=0.5); ax.text(t0 - 0.5, 62, 'time zero', fontsize=5.6, color=G_HIGH2, va='bottom', ha='right', rotation=90)
ax.add_patch(Rectangle((t0, 214), 24, 9, color=PAPER, lw=0)); ax.add_patch(Rectangle((t0, 214), 6, 9, color='#E2D9C6', lw=0))
ax.text(t0 + 3, 218.5, '6 h', fontsize=5.4, va='center', ha='center'); ax.text(t0 + 15, 218.5, '24 h insulin window', fontsize=5.4, va='center', ha='center', color=GREY)
ax.set_ylim(55, 250); ax.set_yticks([70, 140, 180, 220]); ax.set_ylabel('Glucose (mg/dL)')
ax.text(1.02, 0.8, 'Persistent hyperglycaemia', transform=ax.transAxes, fontsize=6.4, fontweight='bold')
ax.text(1.02, 0.62, 'two values ≥180 mg/dL within 12 h;\ntime zero = the second value;\ninsulin start counted within\n6 h and 24 h (insulin-naive only)', transform=ax.transAxes, fontsize=5.8, color=GREY, va='top', linespacing=1.4)
letter(ax, 'b', x=-0.075)
ax = axs[2]
ax.axhline(70, color=G_LINE['below'], lw=0.5, ls=(0, (3, 2))); ax.axhline(54, color=G_LOW2, lw=0.5, ls=(0, (1, 1.5)))
hd_ = np.linspace(h[0], h[-1], 400); vd_ = np.interp(hd_, h, v)
ax.add_collection(LineCollection(np.stack([np.column_stack([hd_[:-1], vd_[:-1]]), np.column_stack([hd_[1:], vd_[1:]])], axis=1), colors=gmap(gnorm((vd_[:-1] + vd_[1:]) / 2)), lw=1.3, alpha=0.75))
for x0, val in zip(h, v): ax.plot(x0, val, 'o', ms=2.8, mfc=G_LOW2 if val < 70 else 'white', mec=G_LOW2 if val < 70 else INK, mew=0.6, zorder=4)
ax.add_patch(Rectangle((21, 56), 6, 18, fc='#E1E9F2', ec='none', zorder=0)); ax.text(27.8, 62, '1 episode (level 1)', ha='left', va='center', fontsize=5.6, color=G_LOW2)
ax.set_ylim(45, 230); ax.set_yticks([54, 70, 140, 220]); ax.set_ylabel('Glucose (mg/dL)'); ax.set_xlabel('Hours from ICU admission')
ax.set_xlim(0, 72); ax.set_xticks([0, 12, 24, 36, 48, 60, 72])
ax.text(1.02, 0.8, 'Hypoglycaemia episode', transform=ax.transAxes, fontsize=6.4, fontweight='bold')
ax.text(1.02, 0.62, 'level 1 <70, level 2 <54 mg/dL;\nconsecutive lows form one episode\nuntil a value ≥70 or a ≥2 h gap;\nlaboratory-only sensitivity analysis', transform=ax.transAxes, fontsize=5.8, color=GREY, va='top', linespacing=1.4)
letter(ax, 'c', x=-0.075)
save(fig, 'ExtendedData1_measure_definitions')
""")
md(r"""
**Extended Data Figure 1 | How each pre-specified measure is computed, shown on one illustrative synthetic glucose trace (not patient data).**

**a.** Time-weighted time in range. Each reading holds until the next reading, for at most 6 hours; unobserved time (hatched) is excluded from the denominator. The strip shows time below (blue), within (grey) and above (red) the INTERACT3 target for patients without diabetes; patients with diabetes use 140–180 mg/dL.

**b.** Persistent hyperglycaemia: two values ≥180 mg/dL within 12 hours, with time zero at the second value. Among insulin-naive patients, insulin starts within 6 and 24 hours of time zero were counted (ADA 2026, recommendation 16.4a).

**c.** Hypoglycaemia episodes. Level 1 is below 70 mg/dL and level 2 below 54 mg/dL. Consecutive low values form one episode until a value ≥70 mg/dL or a gap of at least 2 hours. A sensitivity analysis uses laboratory values only.
""")

# ======================= EXTENDED DATA FIGURE 2 =======================
code(r"""
fig = plt.figure(figsize=(180 * MM, 62 * MM))
gs = fig.add_gridspec(1, 3, width_ratios=[1, 1, 1.3], wspace=0.68, left=0.07, right=0.98, top=0.86, bottom=0.2)
pairs = {'MIMIC': ('inputevents only (main)', 'inputevents + prescription orders', ['ICU chart', '+ pharmacy\norders']),
         'eICU': ('all hospitals (main)', 'hospitals with >=80% medication data', ['All\nhospitals', 'Complete\nmedication data'])}
for j, db in enumerate(('MIMIC', 'eICU')):
    ax = fig.add_subplot(gs[0, j]); a0, a1, xl = pairs[db]
    for t, mk in zip(('IS', 'ICH', 'SAH'), ('o', 's', '^')):
        v0 = cap[(cap.database == db) & (cap.stroke_type == t) & (cap.insulin_source == a0)].iloc[0]
        v1 = cap[(cap.database == db) & (cap.stroke_type == t) & (cap.insulin_source == a1)].iloc[0]
        ax.plot([0, 1], [v0.pct_insulin_24h, v1.pct_insulin_24h], color=STC[t], lw=1.0, marker=mk, ms=3.6, mec='white', mew=0.5)
        off = {('eICU', 'ICH'): 3.5, ('eICU', 'IS'): -3.5}.get((db, t), 0)
        pe2 = P('ED2a' if db == 'MIMIC' else 'ED2b', type=t)
        ax.text(1.08, v1.pct_insulin_24h + off, {'IS': 'Ischaemic', 'ICH': 'ICH', 'SAH': 'SAH'}[t] + ' ' + stars(pe2), va='center', fontsize=5.8, color=STC[t], fontweight='bold')
    ax.set_xticks([0, 1], xl); ax.set_xlim(-0.25, 1.6); ax.set_ylim(0, 100); ax.set_yticks([0, 25, 50, 75, 100])
    if j == 0: ax.set_ylabel('Insulin within 24 h of\npersistent hyperglycaemia (%)')
    ax.set_title(DBN[db], loc='left', color=DBC[db], fontweight='bold', pad=3); letter(ax, 'ab'[j], x=-0.3 if j == 0 else -0.22, y=1.1)
ax = fig.add_subplot(gs[0, 2])
lab = [f"{DBN[r.database]} · {'diabetes' if r.group == 'diabetes' else 'no diabetes'}" for _, r in em.iterrows()]
for i, (_, r) in enumerate(em.iterrows()):
    ax.barh(i, r.eligible_crossing_threshold, color=RULE, height=0.6, lw=0)
    ax.barh(i, r.started_insulin_within_6h, color=DBC[r.database], height=0.6, lw=0)
    ax.text(r.eligible_crossing_threshold + 12, i, f'{r.started_insulin_within_6h}/{r.eligible_crossing_threshold}', va='center', fontsize=5.8)
ax.set_yticks(range(len(em)), lab); ax.invert_yaxis(); ax.set_xlim(0, 820); ax.tick_params(axis='y', length=0); ax.spines['left'].set_visible(False)
ax.set_xlabel('Insulin-naive patients crossing start threshold'); letter(ax, 'c', x=-0.62, y=1.1)
save(fig, 'ExtendedData2_data_quality_checks')
""")
md(r"""
**Extended Data Figure 2 | Data-quality checks behind two withdrawn or rejected analyses.**

**a, b.** Insulin started within 24 hours of persistent hyperglycaemia in insulin-naive patients (violet circle, ischaemic stroke; amber square, ICH; rose triangle, SAH). **a**, MIMIC-IV: ICU input-chart insulin alone, then with pharmacy insulin orders added. **b**, eICU-CRD: all hospitals, then only hospitals where ≥80% of stroke stays have medication records. The apparent treatment gap largely reflects incomplete insulin capture, so that result was withdrawn.

**c.** Feasibility of a target-trial emulation of the INTERACT3 insulin strategy. Grey bars are insulin-naive patients whose glucose crossed the start threshold (140 mg/dL without diabetes; 180 mg/dL with diabetes); coloured bars are those who started insulin within 6 hours. The strategy arm was too small for a causal analysis.

**Statistics.** **a**, stars: exact McNemar test of insulin within 24 h by ICU chart vs chart plus pharmacy orders in the same chart-defined insulin-naive patients (the +orders points use their own insulin-naive set). **b**, stars: hospitals with ≥80% medication coverage vs the other hospitals, hospital-cluster bootstrap. **c** is descriptive. Significance: * p<0.05, ** p<0.01, *** p<0.001, ns not significant; all p-values two-sided and **post hoc** (G1-X amendment X6 / G1 amendment 9), with the full table in `g1x_posthoc_pvalues.csv`.
""")

nb = {"cells": [], "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 5}
for i, (t, s) in enumerate(CELLS):
    c = {"cell_type": t, "metadata": {}, "source": s.splitlines(keepends=True), "id": f"j{i:02d}"}
    if t == "code": c.update({"execution_count": None, "outputs": []})
    nb["cells"].append(c)
os.makedirs("kaggle_kernel", exist_ok=True)
json.dump(nb, open("kaggle_kernel/glucose_journal_edition.ipynb", "w"), indent=1)
print("notebook written")
if "--run-local" in sys.argv:
    import matplotlib; matplotlib.use("Agg"); os.environ["FIG_OUT"] = "local_check"; g = {}
    only = [a for a in sys.argv if a.startswith("--only=")]
    for k, (t, s) in enumerate(CELLS):
        if t != "code": continue
        if only and k > 1 and not any(w.split("=")[1] in s for w in only): continue
        exec(s, g)
    print("local run ok")
