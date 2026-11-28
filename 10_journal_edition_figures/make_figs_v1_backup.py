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
from matplotlib.patches import Rectangle, PathPatch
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
PILOT = '#C9A45C'
mpl.rcParams.update({
    'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Helvetica', 'Liberation Sans', 'Nimbus Sans', 'DejaVu Sans'],
    'font.size': 6.5, 'axes.labelsize': 6.5, 'axes.titlesize': 6.5, 'xtick.labelsize': 6, 'ytick.labelsize': 6, 'legend.fontsize': 6,
    'axes.linewidth': 0.5, 'xtick.major.width': 0.5, 'ytick.major.width': 0.5, 'xtick.major.size': 2.2, 'ytick.major.size': 2.2,
    'xtick.major.pad': 1.8, 'ytick.major.pad': 1.8, 'axes.labelpad': 3,
    'xtick.direction': 'out', 'ytick.direction': 'out', 'axes.spines.top': False, 'axes.spines.right': False,
    'axes.edgecolor': INK, 'axes.labelcolor': INK, 'xtick.color': INK, 'ytick.color': INK, 'text.color': INK,
    'axes.grid': False, 'legend.frameon': False, 'figure.dpi': 150, 'savefig.dpi': 600, 'pdf.fonttype': 42, 'ps.fonttype': 42,
    'lines.solid_capstyle': 'butt', 'figure.facecolor': 'white', 'axes.facecolor': 'white'})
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
    for yh, txt in heads: ax.text(xhead, yh, txt, transform=tr, ha='left', va='center', fontsize=6.4, fontweight='bold')
    return xhead

fan = rd('glucose_over_time.csv'); bud = rd('ada_time_budget.csv'); comp = rd('g1_time_composition.csv')
tq = rd('g1_tir_percentiles.csv'); g1 = rd('fig2_g1_attainment_and_sensitivity.csv'); fu = rd('g1_eicu_hospital_funnel.csv')
gx = rd('fig5_g1x_exposure_and_hypoglycaemia.csv'); cap = rd('fig8_insulin_capture_check.csv'); em = rd('g2_emulation_counts.csv')
print('tables loaded from', DATA)
""")

# ======================= FIGURE 1 (study overview, restrained) =======================
code(r"""
# All counts are copied from the logged analysis runs (aggregates; every shown count is >= 10 or a structural zero).
H = 184
fig = plt.figure(figsize=(180 * MM, H * MM)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 180); ax.set_ylim(H, 0); ax.axis('off')
T = ax.text
RIB, RIB_DM, RIB_EX = '#E2DFD8', '#C9C4BA', '#EEECE7'
def L(y, s): T(0.5, y, s, fontsize=8.5, fontweight='bold', va='top')
def ribbon(x0, a0, b0, x1, a1, b1, fc):
    xm = (x0 + x1) / 2
    v = [(x0, a0), (xm, a0), (xm, a1), (x1, a1), (x1, b1), (xm, b1), (xm, b0), (x0, b0), (x0, a0)]
    c = [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.LINETO, Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(v, c), fc=fc, lw=0))

# ---------- a  cohort flow, to scale ----------
L(1.5, 'a')
SX = [38, 57, 76, 95, 114]; XT, XD = 135, 155; K = 0.004; GT, GD = 3.0, 1.7
COLS = ['Stroke ICU\nadmissions', 'Adults, known\nvital status', 'ICU stay\n≥24 h', 'Pilot\nremoved', 'Main\nanalysis', 'Stroke\ntype', 'Diabetes\nstatus']
for x, s in zip(SX + [XT, XD], COLS): T(x, 10.2, s, ha='left' if x == XD else 'center', va='bottom', fontsize=5.5, color=GREY, linespacing=1.15)
ax.plot([SX[0] - 3, 180], [11.2, 11.2], color=INK, lw=0.4)
EXL = ['age <18 y or\nunknown status', 'ICU stay <24 h', '10% pilot', 'no glucose\nin 72 h']
FLOW = {'MIMIC': dict(n=[5039, 5039, 4382, 3944, 3915], ex=[0, 657, 438, 29], top=19, sub='v3.1 · 1 hospital\nBoston, 2008–2022',
                      types=[('Ischaemic', 1882, 1245, 637), ('ICH', 1323, 979, 344), ('SAH', 710, 624, 86)]),
        'eICU': dict(n=[8594, 8488, 6474, 5826, 5585], ex=[106, 2014, 648, 241], top=55, sub='v2.0 · 160 hospitals\nUS, 2014–2015',
                     types=[('Ischaemic', 3599, 2505, 1094), ('ICH', 1567, 1230, 337), ('SAH', 419, 348, 71)])}
for db, F in FLOW.items():
    c = DBC[db]; top = F['top']; n = F['n']
    T(0.5, top - 0.6, DBN[db], fontsize=6.4, fontweight='bold', color=INK, va='top')
    T(0.5, top + 2.6, F['sub'], fontsize=5.4, color=GREY, va='top', linespacing=1.25)
    for i in range(5):
        ax.add_patch(Rectangle((SX[i] - 0.35, top), 0.7, n[i] * K, color=c, lw=0))
        T(SX[i], top - 0.9, f'{n[i]:,}', ha='center', va='baseline', fontsize=5.8)
        if i == 4: break
        ax.add_patch(Rectangle((SX[i] + 0.35, top), SX[i + 1] - SX[i] - 0.7, n[i + 1] * K, color=RIB, lw=0))
        e = F['ex'][i] * K; b = top + n[i] * K; drop = 2.4; xe = SX[i] + 6.0
        if F['ex'][i] > 0: ribbon(SX[i] + 0.35, b - e, b, xe, b + drop, b + drop + e, RIB_EX)
        ax.plot([xe, xe], [b + drop - 0.3, b + drop + max(e, 0.2) + 0.3], color=GREY, lw=0.5)
        ym = b + drop + max(e, 0.2) / 2
        T(xe + 1.2, ym - 0.15, f"{F['ex'][i]:,} excluded" if i != 2 else f"{F['ex'][i]:,} held out", fontsize=5.3, va='bottom', color=INK)
        T(xe + 1.2, ym + 0.25, EXL[i], fontsize=5.1, va='top', color=GREY, linespacing=1.1)
    y4 = top; yt = top; yd = top
    for j, (tn, nt, n0, n1) in enumerate(F['types']):
        h = nt * K
        ribbon(SX[4] + 0.35, y4, y4 + h, XT - 0.35, yt, yt + h, RIB)
        ax.add_patch(Rectangle((XT - 0.35, yt), 0.7, h, color=c, lw=0))
        ys = yt
        for lab, nn, fc in (('No diabetes', n0, RIB), ('Diabetes', n1, RIB_DM)):
            hh = nn * K
            ribbon(XT + 0.35, ys, ys + hh, XD - 0.35, yd, yd + hh, fc)
            ax.add_patch(Rectangle((XD - 0.35, yd), 0.7, max(hh, 0.2), color=c, lw=0))
            T(XD + 1.3, yd + hh / 2, lab, fontsize=5.4, va='center', color=GREY)
            T(179.5, yd + hh / 2, f'{nn:,}', fontsize=5.6, va='center', ha='right')
            ys += hh; yd += hh + GD
        T(XT + 1.3, yt + h / 2, f'{tn}  {nt:,}', fontsize=5.5, va='center', color=INK)
        y4 += h; yt += h + GT; yd += GT - GD + 1.0

# ---------- b  study design (temporal anchors) ----------
yc = 104
L(yc, 'b')
X0, PRE = 66, 46
hx = lambda h: X0 + h * 1.1 if h <= 72 else X0 + 72 * 1.1 + (h - 72) * 0.165
END = hx(168)
SHADE = {'incl': dict(fc='#E4E1DA', ec='none'), 'excl': dict(fc='white', ec=INK, lw=0.4), 'cov': dict(fc='#EFEDE8', ec='none'),
         'meas': dict(fc='#D6D2C9', ec='none'), 'out': dict(fc='#C3BEB3', ec='none'), 'anc': dict(fc='white', ec=INK, lw=0.4, ls=(0, (2, 1)))}
ROWS = [('Inclusion', 'incl', PRE, END, 'Principal diagnosis of stroke; age ≥18 y; first stroke ICU stay', 'admission'),
        ('Exclusion', 'excl', hx(0), hx(24), 'ICU stay <24 h', '[0, 24]'),
        ('Covariate', 'cov', PRE, END, 'Diabetes: ICD codes, HbA1c ≥6.5%, oral agents (MIMIC-IV); diagnosis, past history (eICU-CRD)', 'admission'),
        ('Covariate', 'cov', hx(0), hx(24), 'APACHE IVa, GCS', '[0, 24]'),
        ('Measurement', 'meas', hx(0), hx(72), 'All laboratory and bedside glucose values', '[0, 72]'),
        ('Outcomes', 'out', hx(0), hx(72), 'Time in range; time >180 mg/dL; persistent hyperglycaemia; hypoglycaemia', '[0, 72]'),
        ('Insulin start', 'anc', hx(15), hx(39), '', '[t0, t0 + 24]')]
r0, step, bh = yc + 8.5, 4.4, 3.1
yb = r0 + len(ROWS) * step - 0.6
T(X0, r0 - 2.2, 'Day 0: ICU admission', ha='center', va='bottom', fontsize=5.5)
T(179.5, r0 - 2.2, 'Window (h)', ha='right', va='bottom', fontsize=5.5, color=GREY)
for k, (cat, sty, a, b, txt, win) in enumerate(ROWS):
    y = r0 + k * step
    T(PRE - 2, y + bh / 2, cat, ha='right', va='center', fontsize=5.5, color=INK)
    ax.add_patch(Rectangle((a, y), b - a, bh, **SHADE[sty]))
    if txt: T(max(a, X0) + 1.2, y + bh / 2 + 0.05, txt, va='center', fontsize=5.2, color=INK)
    T(179.5, y + bh / 2 + 0.05, win, ha='right', va='center', fontsize=5.2, color=GREY)
    if sty == 'meas':
        ax.plot([hx(72), END], [y + bh / 2] * 2, color=GREY, lw=0.5, ls=(0, (2, 1.2)))
        T(hx(72) + 1.0, y - 0.3, '168 h, sensitivity', va='bottom', fontsize=4.9, color=GREY)
    if sty == 'anc':
        ax.plot(hx(15), y + bh / 2, marker='v', ms=3, color=INK, mew=0)
        T(hx(15) + 1.5, y + bh / 2 + 0.05, 'from t0', va='center', fontsize=5.2)
        T(hx(39) + 1.4, y + bh / 2 + 0.05, 't0: second value ≥180 mg/dL within 12 h (finding withdrawn)', va='center', fontsize=5.1, color=GREY)
ax.plot([X0, X0], [r0 - 1.4, yb], color=INK, lw=0.6, zorder=3)
ax.plot([PRE, END], [yb, yb], color=INK, lw=0.4)
for h_ in (0, 12, 24, 36, 48, 60, 72, 168):
    ax.plot([hx(h_)] * 2, [yb, yb + 0.9], color=INK, lw=0.4); T(hx(h_), yb + 3.3, str(h_), ha='center', fontsize=5.4)
for xx in (hx(72) + 3.4, hx(72) + 4.4): ax.plot([xx - 0.45, xx + 0.45], [yb + 0.9, yb - 0.9], color=INK, lw=0.4)
T(PRE, yb + 3.3, 'Hospital\nadmission', ha='left', va='baseline', fontsize=4.9, color=GREY, linespacing=1.0)
T(hx(36), yb + 6.6, 'Hours from ICU admission', ha='center', fontsize=5.8)

# ---------- c  analysis log ----------
yd0 = yb + 12.5
L(yd0, 'c')
MK = {'frozen': dict(marker='s', ms=2.8, color=INK, mew=0), 'amend': dict(marker='o', ms=2.9, mfc='white', mec=INK, mew=0.55),
      'pilot': dict(marker='o', ms=2.9, color=GREY, mew=0), 'main': dict(marker='o', ms=2.9, color=INK, mew=0),
      'post': dict(marker='o', ms=2.9, mfc='white', mec=GREY, mew=0.55), 'out': dict(marker='o', ms=2.9, mfc='white', mec=INK, mew=0.55)}
XS = [44, 60, 76, 92, 108, 124, 140, 156, 172]
LANES = [('G1', 'ICH, INTERACT3 target', [(0, 'frozen', 'Protocol frozen\nSHA-256 4dfa70f2'), (1, 'amend', 'Amendments 1–4\nbefore results'), (2, 'pilot', '10% pilot'),
                                          (3, 'amend', 'Amendments 5–7\nafter pilot'), (4, 'main', 'Main analysis'), (5, 'post', 'Amendment 8\ninsulin timing'),
                                          (8, 'out', 'Insulin-linked lows\nwithdrawn')]),
         ('G1-X', 'All strokes, ADA 2026', [(0, 'frozen', 'Protocol frozen\nSHA-256 1666dfe2'), (1, 'amend', 'Amendment X1\nbefore results'), (2, 'pilot', '10% pilot'),
                                           (3, 'amend', 'Amendment X2\ncontrol redefined'), (4, 'main', 'Main analysis'), (5, 'post', 'X3 higher\nthresholds'),
                                           (6, 'post', 'X4 insulin\ncapture'), (7, 'post', 'X5 medication\ncoverage'), (8, 'out', 'Treatment gap\nwithdrawn')])]
T(XS[2], yd0 + 1.2, 'Pre-specified', ha='center', va='top', fontsize=5.3, color=GREY)
T((XS[5] + XS[7]) / 2, yd0 + 1.2, 'Post hoc', ha='center', va='top', fontsize=5.3, color=GREY)
ax.plot([XS[0], XS[4]], [yd0 + 4.3] * 2, color=GREY, lw=0.4); ax.plot([XS[5], XS[8]], [yd0 + 4.3] * 2, color=GREY, lw=0.4)
for li, (nm, sub, st) in enumerate(LANES):
    y = yd0 + 8.5 + li * 11.5
    T(0.5, y, nm, fontsize=6.2, fontweight='bold', va='center'); T(0.5, y + 2.9, sub, fontsize=5.2, color=GREY, va='center')
    last = max(k for k, _, _ in st)
    ax.plot([XS[0], XS[4]], [y, y], color=INK, lw=0.5)
    ax.plot([XS[4], XS[last]], [y, y], color=INK, lw=0.5, ls=(0, (1.6, 1.2)))
    for k, key, lab in st:
        ax.plot(XS[k], y, **MK[key], zorder=3)
        T(XS[k], y + 2.1, lab, ha='center', va='top', fontsize=5.0, color=INK if key in ('frozen', 'main') else ('#3A3936' if key != 'post' else GREY),
          style='italic' if key == 'out' else 'normal', linespacing=1.12)
save(fig, 'Figure1_study_overview')
""")
md(r"""
**Figure 1 | Study overview.**

**a.** Cohort flow in MIMIC-IV (one academic hospital, 2008–2022) and eICU-CRD (160 US hospitals, 2014–2015), drawn to scale: ribbon height is proportional to the number of patients. Both databases precede publication of the INTERACT3 care bundle (2023).
- Excluded patients leave the main ribbon from below. The seeded 10% pilot was used only for data-quality and known-result checks and was then permanently held out.
- The main-analysis cohort is split by stroke type (ICH, intracerebral haemorrhage; SAH, subarachnoid haemorrhage) and diabetes status (darker ribbons, diabetes).
- All counts come from the logged analysis runs.

**b.** Study design in the temporal-anchor format of Schneeweiss et al. (*Ann Intern Med* 2019).
- Day 0 is the first stroke ICU admission. Bars show when each criterion, covariate, measurement and outcome was assessed; windows are given in hours.
- Measurement and outcome windows end at 72 h or at earlier ICU discharge or death. A 168-h window was a sensitivity analysis.
- Insulin starts were counted from the second-order anchor t0 (the second glucose value ≥180 mg/dL within 12 h) to t0 + 24 h. This finding was later withdrawn (Extended Data Fig. 2).

**c.** Analysis log for the two protocols: G1, intracerebral haemorrhage against the INTERACT3 target; G1-X, all stroke types against the ADA 2026 standard.
- Both protocols were frozen by SHA-256 hash (prefix shown) before any glucose result was computed. Every amendment is dated and logged with its reason.
- Steps after the main analysis (dashed) are post hoc and labelled as such in every output. Two led to findings being withdrawn.
- Between G1 and G1-X, seven upgrade designs were tested on counts and rejected.
""")

# ======================= FIGURE 2 (landscape) =======================
code(r"""
gmap = LinearSegmentedColormap.from_list('glucose', [(0, '#1B3B6A'), (0.2, '#4C79AD'), (0.40, '#B3C8DE'), (0.5, '#F5F2EC'),
                                                     (0.62, '#EBC2A4'), (0.8, '#C8705A'), (1, '#7E1F24')])
gnorm = TwoSlopeNorm(vmin=90, vcenter=140, vmax=230)
rows, ypos, heads, y = [], [], [], 0.0
for t in ('IS', 'ICH', 'SAH'):
    heads.append((y - 0.95, TYPES[t]))
    for dm in (False, True):
        for db in ('MIMIC', 'eICU'):
            rows.append((t, dm, db)); ypos.append(y); y += 1
        y += 0.3
    y += 1.1
fig = plt.figure(figsize=(180 * MM, 114 * MM))
gs = fig.add_gridspec(1, 3, width_ratios=[3.4, 1.2, 0.8], wspace=0.09, left=0.215, right=0.97, top=0.95, bottom=0.17)
axa, axb, axc = (fig.add_subplot(gs[0, k]) for k in range(3))
edges = np.arange(0, 76, 4)
for (t, dm, db), yy in zip(rows, ypos):
    d = fan[(fan.database == db) & (fan.stroke_type == t) & (fan.diabetes == dm)].set_index('hour_mid').reindex(edges[:-1] + 2)
    for k, v in enumerate(d.p50.values):
        axa.add_patch(Rectangle((edges[k] + 0.1, yy - 0.45), 3.8, 0.9, fc=gmap(gnorm(v)), ec='none'))
        axa.text(edges[k] + 2, yy, f'{v:.0f}', ha='center', va='center', fontsize=4.4, color='white' if (v >= 190 or v <= 104) else '#3B3936')
    first, last = d.p50.iloc[0], d.p50.iloc[-1]
    axb.plot([first, last], [yy, yy], color=DBC[db], lw=0.7)
    axb.plot(first, yy, 'o', ms=2.9, mfc='white', mec=DBC[db], mew=0.7); axb.plot(last, yy, 'o', ms=2.9, color=DBC[db], mew=0)
    iqr = float((d.p75 - d.p25).mean())
    axc.barh(yy, iqr, height=0.34, color=DBC[db], lw=0); axc.text(iqr + 3, yy, f'{iqr:.0f}', va='center', fontsize=5.4, color=GREY)
for ax in (axa, axb, axc):
    ax.set_ylim(ypos[-1] + 0.7, -1.6); ax.tick_params(axis='y', length=0); ax.spines['left'].set_visible(False)
xh = hier_labels(axa, rows, ypos, heads)
axb.set_yticks([]); axc.set_yticks([])
axa.set_xlim(-0.2, 72); axa.set_xticks([0, 12, 24, 36, 48, 60, 72]); axa.set_xlabel('Hours from ICU admission (4-h bins)')
axa.spines['bottom'].set_visible(False); axa.tick_params(axis='x', length=0)
axb.axvspan(140, 180, color=PAPER, lw=0, zorder=0)
for xv in (140, 180): axb.axvline(xv, color=RULE, lw=0.5, zorder=0)
axb.set_xlim(100, 230); axb.set_xticks([100, 140, 180, 220]); axb.set_xlabel('Median glucose (mg/dL)')
for xx_, filled, s_ in ((0.03, False, 'first 4 h'), (0.5, True, 'h 68–72')):
    axb.plot(xx_, 1.035, 'o', ms=2.9, mfc=GREY if filled else 'white', mec=GREY, mew=0.7, transform=axb.transAxes, clip_on=False)
    axb.text(xx_ + 0.05, 1.035, s_, va='center', fontsize=5.4, color=GREY, transform=axb.transAxes)
axb.text(160, ypos[-1] + 0.62, 'ADA goal', ha='center', va='bottom', fontsize=5, color=GREY)
axc.set_xlim(0, 125); axc.set_xticks([0, 50, 100]); axc.set_xlabel('IQR (mg/dL)')
for ax in (axb, axc): ax.spines['bottom'].set_color(INK)
letter(axa, 'a', x=xh - 0.02, y=1.06); letter(axb, 'b', x=-0.04, y=1.06); letter(axc, 'c', x=-0.06, y=1.06)
cax = fig.add_axes([0.42, 0.06, 0.3, 0.014])
cb = fig.colorbar(mpl.cm.ScalarMappable(norm=gnorm, cmap=gmap), cax=cax, orientation='horizontal')
cb.set_ticks([90, 110, 140, 180, 230]); cb.outline.set_visible(False); cb.ax.tick_params(labelsize=5.6, length=1.5, width=0.4, pad=1.2)
cax.text(-0.02, 0.5, 'Median glucose (mg/dL)', transform=cax.transAxes, ha='right', va='center', fontsize=6)
for xx, s, ha in ((0.0, 'low', 'left'), (0.36, 'in range', 'center'), (1.0, 'high', 'right')):
    cax.text(xx, 1.7, s, transform=cax.transAxes, fontsize=5.4, color=GREY, ha=ha)
save(fig, 'Figure2_glucose_landscape')
""")
md(r"""
**Figure 2 | Glucose landscape over the first 72 hours in the ICU.**
Rows are stroke type, then diabetes status, then database (MIMIC-IV, ink; eICU-CRD, teal). The three panels share the rows, so each row can be read across.

**a.** Median glucose of all readings (laboratory and bedside) in 4-hour bins, labelled in each cell. The diverging scale is centred on 140 mg/dL: blue is lower, paper white is around 140 and red is higher.

**b.** Median glucose in the first 4 hours (open circle) and in hours 68–72 (filled circle). The shaded band is the ADA ICU goal of 140–180 mg/dL.

**c.** Within-bin glucose spread: the interquartile range (IQR), averaged over the 18 bins.

Patients analysed: MIMIC-IV n = 1,882 / 1,323 / 710 and eICU-CRD n = 3,599 / 1,567 / 419 for ischaemic stroke / ICH / SAH. Every bin contains at least 25 patients.
""")

# ======================= FIGURE 3 =======================
code(r"""
fig = plt.figure(figsize=(180 * MM, 118 * MM))
gs = fig.add_gridspec(2, 2, wspace=0.42, hspace=0.55, left=0.15, right=0.98, top=0.93, bottom=0.09)
# a  time composition
ax = fig.add_subplot(gs[0, 0]); rows = [('ICH', False, 'MIMIC'), ('ICH', False, 'eICU'), ('ICH', True, 'MIMIC'), ('ICH', True, 'eICU')]
ypos = [0, 1, 2.35, 3.35]
segs = [('pct_below', 'below', G_LOW1, G_LINE['below']), ('pct_in', 'in target', G_MID, G_LINE['in']), ('pct_above', 'above', G_HIGH1, G_LINE['above'])]
for (t, dm, db), yy in zip(rows, ypos):
    r = comp[(comp.database == db) & (comp.diabetes == dm)].iloc[0]; left = 0
    for col, lab, c, lc in segs:
        ax.barh(yy, r[col], left=left, color=c, height=0.72, edgecolor='white', linewidth=0.7)
        ax.text(left + r[col] / 2, yy, f'{r[col]:.0f}', ha='center', va='center', fontsize=6, color=INK, fontweight='bold' if col == 'pct_in' else 'normal')
        if yy == 0: ax.text(left + r[col] / 2, -0.62, lab, ha='center', va='bottom', fontsize=5.8, color=lc)
        left += r[col]
ax.set_ylim(3.8, -0.75); ax.set_xlim(0, 100); ax.set_xticks([0, 25, 50, 75, 100])
xh = hier_labels(ax, rows, ypos, [])
ax.set_xlabel('Share of observed patient-time (%)'); ax.tick_params(axis='y', length=0); ax.spines['left'].set_visible(False)
letter(ax, 'a', x=xh - 0.03, y=1.02)
# b  per-patient distribution
ax = fig.add_subplot(gs[0, 1])
for db in ('MIMIC', 'eICU'):
    for dm, ls in ((False, '-'), (True, (0, (3, 1.5)))):
        d = tq[(tq.database == db) & (tq.diabetes == dm)].sort_values('percentile')
        ax.plot(d.tir_pct, 100 - d.percentile, color=DBC[db], lw=1.0, ls=ls)
        y50 = g1[(g1.analysis == 'main') & (g1.database == db) & (g1.group == ('diabetes' if dm else 'no diabetes'))].pct_tir_ge50.iloc[0]
        ax.plot(50, y50, 'o', ms=3, color=DBC[db], mec='white', mew=0.5, zorder=4)
ax.axvline(50, color=GREY, lw=0.4, ls=(0, (1, 1.5)))
ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.set_xticks([0, 25, 50, 75, 100])
ax.set_xlabel('Time in INTERACT3 target per patient (%)'); ax.set_ylabel('Patients at or above level (%)')
ax.text(72, 24, 'no diabetes', fontsize=5.8, color=GREY, ha='left'); ax.annotate('', xy=(66, 19), xytext=(71.5, 24.5), arrowprops=dict(arrowstyle='-', color=GREY, lw=0.4))
ax.text(14, 30, 'diabetes', fontsize=5.8, color=GREY, ha='left'); ax.annotate('', xy=(26, 45), xytext=(20, 33), arrowprops=dict(arrowstyle='-', color=GREY, lw=0.4))
ax.text(98, 94, 'MIMIC-IV', color=MIMIC, fontsize=6, fontweight='bold', ha='right'); ax.text(98, 86, 'eICU-CRD', color=EICU, fontsize=6, fontweight='bold', ha='right')
ax.text(51.5, 97, '≥50% of time', fontsize=5.4, color=GREY, va='top')
letter(ax, 'b')
# c  robustness
ax = fig.add_subplot(gs[1, 0])
lab = {'main': 'Primary analysis', 'S1 lab only': 'Laboratory glucose only', 'S2 >=6 values': '≥6 glucose values',
       'S3a no-diabetes target for all': 'Non-diabetic target for all', 'S4a cap 4 h': 'Carry-forward 4 h', 'S4b cap 8 h': 'Carry-forward 8 h',
       'S5 7-day window': '7-day window', 'S7 observed >=12 h': 'Observed ≥12 h', 'S6a era 2008-2013': 'Years 2008–2013', 'S6b era 2014-2022': 'Years 2014–2022'}
s = g1[(g1.group == 'no diabetes') & g1.analysis.isin(lab)]
for k, db in enumerate(('MIMIC', 'eICU')):
    r0 = s[(s.analysis == 'main') & (s.database == db)].iloc[0]
    ax.axvline(r0.tir_mean, color=DBC[db], lw=0.5, ls=(0, (1, 1.3)), zorder=0)
    for i, a_ in enumerate(lab):
        r = s[(s.analysis == a_) & (s.database == db)]
        if not len(r): continue
        r = r.iloc[0]; y = i + (k - .5) * 0.34
        ax.plot([r.tir_lo, r.tir_hi], [y, y], color=DBC[db], lw=0.8)
        ax.plot(r.tir_mean, y, 's' if a_ == 'main' else 'o', ms=3.2 if a_ == 'main' else 2.6, color=DBC[db], mec='white', mew=0.4)
ax.axhline(0.5, color=RULE, lw=0.5)
ax.set_yticks(range(len(lab)), list(lab.values())); ax.invert_yaxis(); ax.set_xlim(32, 46); ax.tick_params(axis='y', length=0)
ax.spines['left'].set_visible(False); ax.set_xlabel('Mean time in target, no diabetes (%, 95% CI)')
ax.text(0.74, 1.03, 'MIMIC-IV', color=MIMIC, fontsize=5.8, fontweight='bold', ha='right', transform=ax.transAxes); ax.text(1.0, 1.03, 'eICU-CRD', color=EICU, fontsize=5.8, fontweight='bold', ha='right', transform=ax.transAxes)
letter(ax, 'c', x=-0.5)
# d  hospital funnel (eICU)
ax = fig.add_subplot(gs[1, 1])
num = fu[fu.in_target_ge50 != '<10'].copy(); num['k'] = num.in_target_ge50.astype(int); num['p'] = 100 * num.k / num.patients
p0 = num.k.sum() / num.patients.sum(); n = np.linspace(18, fu.patients.max() * 1.05, 200)
for z, ls in ((1.96, (0, (3, 2))), (3.09, (0, (1, 1.5)))):
    se = np.sqrt(p0 * (1 - p0) / n)
    for sgn in (-1, 1): ax.plot(n, 100 * (p0 + sgn * z * se), color=GREY, lw=0.5, ls=ls)
ax.axhline(100 * p0, color=INK, lw=0.5)
for _, r in fu[fu.in_target_ge50 == '<10'].iterrows(): ax.plot([r.patients] * 2, [0, 100 * 9 / r.patients], color=LIGHT, lw=1.3)
ax.scatter(num.patients, num.p, s=10, color=EICU, edgecolor='white', linewidth=0.4, zorder=3)
ax.set_xlim(15, n[-1]); ax.set_ylim(0, 80); ax.set_xlabel('ICH patients per hospital'); ax.set_ylabel('Patients ≥50% of time in target (%)')
ax.text(n[-1], 100 * p0 + 4.5, '95% limits', ha='right', fontsize=5.6, color=GREY); ax.text(n[-1], 100 * (p0 + 3.09 * np.sqrt(p0 * (1 - p0) / n[-1])) + 1.5, '99.8% limits', ha='right', fontsize=5.6, color=GREY)
ax.text(0.98, 0.04, 'Adjusted MOR 1.22 (1.06–2.04)', transform=ax.transAxes, ha='right', fontsize=6)
letter(ax, 'd')
save(fig, 'Figure3_INTERACT3_attainment_ICH')
""")
md(r"""
**Figure 3 | Attainment of the INTERACT3 glucose target in intracerebral haemorrhage.**
Target: 110–140 mg/dL without diabetes and 140–180 mg/dL with diabetes, over the first 72 hours.

**a.** Share of observed patient-time below, within and above the target. Without diabetes: MIMIC-IV n = 987 and eICU-CRD n = 1,245; with diabetes: n = 349 and n = 340.

**b.** Distribution of per-patient time in target: the share of patients reaching at least each level (solid, no diabetes; dashed, diabetes). Dots mark the share with ≥50% of time in target.

**c.** Mean time in target (95% CI) without diabetes, across pre-specified sensitivity analyses. CIs come from a patient bootstrap (MIMIC-IV) or a hospital-cluster bootstrap (eICU-CRD). Dotted lines mark the primary estimates.

**d.** Funnel plot of eICU-CRD hospitals with at least 20 ICH patients (n = 24).
- The solid line is the pooled proportion; dashed and dotted lines are 95% and 99.8% binomial limits.
- Grey bars mark hospitals with fewer than 10 patients in target, suppressed and shown as their possible range.
- MOR is the median odds ratio from a random-intercept model adjusted for age, sex, diabetes, APACHE IVa and first-day GCS.
""")

# ======================= FIGURE 4 =======================
code(r"""
fig = plt.figure(figsize=(180 * MM, 114 * MM))
gs = fig.add_gridspec(2, 3, width_ratios=[1.45, 1, 1], wspace=0.62, hspace=0.62, left=0.205, right=0.985, top=0.93, bottom=0.1)
# a  ADA time budget
ax = fig.add_subplot(gs[:, 0])
bands = [('pct_lt70', '<70', G_LOW2), ('pct_70_139', '70–139', G_LOW1), ('pct_140_180', '140–180', G_MID), ('pct_gt180', '>180', G_HIGH2)]
rows, ypos, heads, yy = [], [], [], 0.0
for t in ('IS', 'ICH', 'SAH'):
    heads.append((yy - 0.95, TYPES[t]))
    for dm in (False, True):
        for db in ('MIMIC', 'eICU'):
            r = bud[(bud.stroke_type == t) & (bud.diabetes == dm) & (bud.database == db)].iloc[0]; left = 0
            for col, lab, c in bands:
                ax.barh(yy, r[col], left=left, color=c, height=0.74, edgecolor='white', linewidth=0.5); left += r[col]
            ax.text(101.5, yy, f'{r.pct_gt180:.0f}', va='center', fontsize=5.8, color=G_HIGH2)
            rows.append((t, dm, db)); ypos.append(yy); yy += 1
        yy += 0.3
    yy += 1.1
ax.set_ylim(ypos[-1] + 0.6, -2.6); ax.set_xlim(0, 100); ax.tick_params(axis='y', length=0); ax.spines['left'].set_visible(False)
xh = hier_labels(ax, rows, ypos, heads)
ax.set_xlabel('Share of observed patient-time (%)')
xx = 0
for col, lab, c in bands:
    ax.add_patch(Rectangle((xx, -2.45), 3.2, 0.62, color=c, clip_on=False, lw=0))
    ax.text(xx + 4.4, -2.14, lab, va='center', fontsize=5.8); xx += 9 + len(lab) * 2.6
ax.text(xx - 2, -2.14, 'mg/dL', va='center', fontsize=5.8, color=GREY)
ax.text(101.5, -1.2, '>180', fontsize=5.4, color=G_HIGH2, ha='left', va='center')
letter(ax, 'a', x=xh - 0.04, y=1.005)
def dotci(ax, col, lo, hi, xl, lim):
    for i, t in enumerate(('IS', 'ICH', 'SAH')):
        for k, db in enumerate(('MIMIC', 'eICU')):
            r = gx[(gx.analysis == 'main') & (gx.group == 'all') & (gx.database == db) & (gx.stroke_type == t)].iloc[0]; y = i + (k - .5) * 0.36
            ax.plot([r[lo], r[hi]], [y, y], color=DBC[db], lw=0.8); ax.plot(r[col], y, 'o', ms=3, color=DBC[db], mec='white', mew=0.4)
    ax.set_yticks(range(3), ['Ischaemic', 'ICH', 'SAH']); ax.set_ylim(2.55, -0.55); ax.set_xlim(*lim); ax.set_xlabel(xl)
    ax.tick_params(axis='y', length=0); ax.spines['left'].set_visible(False)
ax = fig.add_subplot(gs[0, 1]); dotci(ax, 'pct_persistent', 'pers_lo', 'pers_hi', 'Persistent hyperglycaemia (%)', (10, 30)); letter(ax, 'b', x=-0.4)
ax.text(0.0, 1.06, 'MIMIC-IV', color=MIMIC, fontsize=5.8, fontweight='bold', transform=ax.transAxes); ax.text(0.4, 1.06, 'eICU-CRD', color=EICU, fontsize=5.8, fontweight='bold', transform=ax.transAxes)
ax = fig.add_subplot(gs[0, 2]); dotci(ax, 'pct_hypo54', 'hypo54_lo', 'hypo54_hi', 'Glucose <54 mg/dL (%)', (0, 3)); letter(ax, 'c', x=-0.4)
ax = fig.add_subplot(gs[1, 1])
for i, t in enumerate(('IS', 'ICH', 'SAH')):
    for k, db in enumerate(('MIMIC', 'eICU')):
        a_ = gx[(gx.analysis == 'main') & (gx.group == 'all') & (gx.database == db) & (gx.stroke_type == t)].iloc[0].pct_hypo70
        b_ = gx[(gx.analysis == 'S1 lab only') & (gx.group == 'all') & (gx.database == db) & (gx.stroke_type == t)].iloc[0].pct_hypo70
        y = i + (k - .5) * 0.36
        ax.plot([b_, a_], [y, y], color=DBC[db], lw=0.6, alpha=0.7)
        ax.plot(a_, y, 'o', ms=3, color=DBC[db], mec='white', mew=0.4); ax.plot(b_, y, 'o', ms=3, mfc='white', mec=DBC[db], mew=0.7)
ax.set_yticks(range(3), ['Ischaemic', 'ICH', 'SAH']); ax.set_ylim(2.55, -1.15); ax.set_xlim(0, 8); ax.tick_params(axis='y', length=0); ax.spines['left'].set_visible(False)
ax.set_xlabel('Glucose <70 mg/dL (%)')
ax.plot(3.0, -0.95, 'o', ms=3, mfc='white', mec=GREY, mew=0.7, clip_on=False); ax.text(3.3, -0.95, 'laboratory only', va='center', fontsize=5.4, color=GREY)
ax.plot(3.0, -0.45, 'o', ms=3, color=GREY, mew=0, clip_on=False); ax.text(3.3, -0.45, 'all readings', va='center', fontsize=5.4, color=GREY)
letter(ax, 'd', x=-0.4)
ax = fig.add_subplot(gs[1, 2])
e = g1[(g1.database == 'MIMIC') & (g1.group == 'no diabetes') & g1.analysis.isin(['S6a era 2008-2013', 'S6b era 2014-2022'])].set_index('analysis')
for col, lab, c in (('below_median', 'below', G_LINE['below']), ('tir_median', 'in target', G_LINE['in']), ('above_median', 'above', G_LINE['above'])):
    v = [e.loc['S6a era 2008-2013', col], e.loc['S6b era 2014-2022', col]]
    ax.plot([0, 1], v, color=c, lw=0.8, marker='o', ms=2.8, mec='white', mew=0.4); ax.text(1.08, v[1], lab, va='center', fontsize=5.8, color=c)
ax.set_xticks([0, 1], ['2008–13', '2014–22']); ax.set_xlim(-0.2, 1.6); ax.set_ylim(0, 45); ax.set_ylabel('Median time (%)')
letter(ax, 'e', x=-0.4)
save(fig, 'Figure4_ADA_standard_all_strokes')
""")
md(r"""
**Figure 4 | Glucose control against the ADA 2026 hospital standard across stroke types.**

**a.** Share of observed patient-time in each glucose band over the first 72 hours, by stroke type, diabetes status and database. Numbers on the right give the % of time above 180 mg/dL.

**b, c.** Percentage of patients (95% Wilson CI) with **b**, persistent hyperglycaemia (two values ≥180 mg/dL within 12 h), and **c**, any glucose below 54 mg/dL.

**d.** Patients with any glucose below 70 mg/dL, counting all readings (filled) vs laboratory values only (open). Most recorded lows are bedside readings without a laboratory low.

**e.** MIMIC-IV, ICH without diabetes: median share of time below, within and above the INTERACT3 target, 2008–2013 (n = 383) vs 2014–2022 (n = 604).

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
    ax.plot([x0, x0 + dd], [val, val], color=INK, lw=0.6, alpha=0.5)
    if x0 + dd < nx - 0.01: ax.add_patch(Rectangle((x0 + dd, 60), nx - x0 - dd, 6, fc='white', ec=LIGHT, hatch='////', lw=0.3))
ax.plot(h, v, 'o', ms=2.8, color=INK)
ax.set_ylim(55, 230); ax.set_yticks([70, 110, 140, 180, 220]); ax.set_ylabel('Glucose (mg/dL)')
tir = dur[(v >= lo) & (v <= hi)].sum() / dur.sum() * 100
ax.text(1.02, 0.8, 'Time in range', transform=ax.transAxes, fontsize=6.4, fontweight='bold')
ax.text(1.02, 0.62, f'= time in target ÷ observed time\n= {tir:.0f}% in this example', transform=ax.transAxes, fontsize=5.8, color=GREY, va='top', linespacing=1.4)
ax.text(1.02, 0.2, 'each value holds until the next,\nfor at most 6 h; hatched =\nunobserved, excluded', transform=ax.transAxes, fontsize=5.6, color=GREY, va='top', linespacing=1.35)
ax.text(40.5, 125, 'INTERACT3 target (no diabetes) 110–140', fontsize=5.6, color=GREY, va='center')
letter(ax, 'a', x=-0.075)
ax = axs[1]
ax.axhline(180, color=G_HIGH2, lw=0.5, ls=(0, (3, 2)))
ax.plot(h, v, '-', color=LIGHT, lw=0.6)
for x0, val in zip(h, v): ax.plot(x0, val, 'o', ms=2.8, color=G_HIGH2 if val >= 180 else INK)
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
ax.plot(h, v, '-', color=LIGHT, lw=0.6)
for x0, val in zip(h, v): ax.plot(x0, val, 'o', ms=2.8, color=G_LOW2 if val < 70 else INK)
ax.add_patch(Rectangle((21, 56), 6, 18, fc='#E1E9F2', ec='none', zorder=0)); ax.text(24, 76, '1 episode', ha='center', fontsize=5.6, color=G_LOW2)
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
gs = fig.add_gridspec(1, 3, width_ratios=[1, 1, 1.35], wspace=0.5, left=0.07, right=0.98, top=0.86, bottom=0.2)
pairs = {'MIMIC': ('inputevents only (main)', 'inputevents + prescription orders', ['ICU chart', '+ pharmacy\norders']),
         'eICU': ('all hospitals (main)', 'hospitals with >=80% medication data', ['All\nhospitals', 'Complete\nmedication data'])}
for j, db in enumerate(('MIMIC', 'eICU')):
    ax = fig.add_subplot(gs[0, j]); a0, a1, xl = pairs[db]
    for t, mk in zip(('IS', 'ICH', 'SAH'), ('o', 's', '^')):
        v0 = cap[(cap.database == db) & (cap.stroke_type == t) & (cap.insulin_source == a0)].iloc[0]
        v1 = cap[(cap.database == db) & (cap.stroke_type == t) & (cap.insulin_source == a1)].iloc[0]
        ax.plot([0, 1], [v0.pct_insulin_24h, v1.pct_insulin_24h], color=DBC[db], lw=0.8, marker=mk, ms=3.2, mec='white', mew=0.4)
        off = {('eICU', 'ICH'): 3.5, ('eICU', 'IS'): -3.5}.get((db, t), 0)
        ax.text(1.08, v1.pct_insulin_24h + off, {'IS': 'Ischaemic', 'ICH': 'ICH', 'SAH': 'SAH'}[t], va='center', fontsize=5.8, color=GREY)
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

**a, b.** Insulin started within 24 hours of persistent hyperglycaemia in insulin-naive patients (circle, ischaemic stroke; square, ICH; triangle, SAH). **a**, MIMIC-IV: ICU input-chart insulin alone, then with pharmacy insulin orders added. **b**, eICU-CRD: all hospitals, then only hospitals where ≥80% of stroke stays have medication records. The apparent treatment gap largely reflects incomplete insulin capture, so that result was withdrawn.

**c.** Feasibility of a target-trial emulation of the INTERACT3 insulin strategy. Grey bars are insulin-naive patients whose glucose crossed the start threshold (140 mg/dL without diabetes; 180 mg/dL with diabetes); coloured bars are those who started insulin within 6 hours. The strategy arm was too small for a causal analysis.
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
