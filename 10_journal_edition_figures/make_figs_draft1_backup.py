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
def hier_labels(ax, rows, ypos, heads, xdb=-0.012, xdm=-0.115, xhead=-0.26, dm_w=0.012):
    # three-level row labels: database (coloured tick labels) < diabetes bracket < stroke-type header
    ax.set_yticks(ypos, [DBN[db] for _, _, db in rows], fontsize=5.8)
    for tl, (_, _, db) in zip(ax.get_yticklabels(), rows): tl.set_color(DBC[db])
    tr = ax.get_yaxis_transform()
    for i in range(0, len(rows), 2):
        y0, y1 = ypos[i], ypos[i + 1]
        ax.plot([xdm, xdm], [y0 - 0.38, y1 + 0.38], color=LIGHT, lw=0.6, transform=tr, clip_on=False)
        ax.text(xdm - dm_w, (y0 + y1) / 2, 'Diabetes' if rows[i][1] else 'No diabetes', transform=tr, ha='right', va='center', fontsize=6)
    for yh, txt in heads: ax.text(xhead, yh, txt, transform=tr, ha='left', va='center', fontsize=6.4, fontweight='bold')

fan = rd('glucose_over_time.csv'); bud = rd('ada_time_budget.csv'); comp = rd('g1_time_composition.csv')
tq = rd('g1_tir_percentiles.csv'); g1 = rd('fig2_g1_attainment_and_sensitivity.csv'); fu = rd('g1_eicu_hospital_funnel.csv')
gx = rd('fig5_g1x_exposure_and_hypoglycaemia.csv'); cap = rd('fig8_insulin_capture_check.csv'); em = rd('g2_emulation_counts.csv')
print('tables loaded from', DATA)
""")

# ======================= FIGURE 1 (study overview) =======================
code(r"""
# All counts are copied from the logged analysis runs (aggregates; every shown count of patients is >= 10 or a structural zero).
H = 242
fig = plt.figure(figsize=(180 * MM, H * MM)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 180); ax.set_ylim(H, 0); ax.axis('off')
T = ax.text
def head(y, L, title, sub=None):
    T(0.5, y, L, fontsize=8.5, fontweight='bold', va='baseline')
    T(5.5, y, title, fontsize=7, fontweight='bold', va='baseline')
    if sub: T(5.5, y + 3.3, sub, fontsize=5.9, color=GREY, va='baseline')
def ribbon(x0, a0, b0, x1, a1, b1, fc, alpha=1.0):
    xm = (x0 + x1) / 2
    v = [(x0, a0), (xm, a0), (xm, a1), (x1, a1), (x1, b1), (xm, b1), (xm, b0), (x0, b0), (x0, a0)]
    c = [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.LINETO, Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(v, c), fc=fc, alpha=alpha, lw=0))

# ---------- a  data sources on a calendar ----------
head(6, 'a', 'Two US intensive care databases, both recorded before the INTERACT3 care bundle')
yr = lambda t: 33 + (t - 2007) * 3.85
ya = 34.5
ax.add_patch(Rectangle((yr(2023.5), 11), yr(2027) - yr(2023.5), ya - 11, fc=PAPER, lw=0))
ax.plot([yr(2007), yr(2027)], [ya, ya], color=INK, lw=0.5)
for t in range(2008, 2027, 2):
    ax.plot([yr(t)] * 2, [ya, ya + 0.9], color=INK, lw=0.5); T(yr(t), ya + 3.4, str(t), ha='center', fontsize=5.7)
for db, t0, t1, y, inside, right in (('MIMIC', 2008, 2023, 19, '2008–2022  ·  one academic centre, Boston', None),
                                     ('eICU', 2014, 2016, 27.5, None, '2014–2015  ·  160 hospitals')):
    ax.add_patch(Rectangle((yr(t0), y - 1.7), yr(t1) - yr(t0), 3.4, fc=DBC[db], lw=0))
    T(5.5, y, {'MIMIC': 'MIMIC-IV v3.1', 'eICU': 'eICU-CRD v2.0'}[db], va='center', fontsize=6.4, fontweight='bold', color=DBC[db])
    if inside: T(yr(t0) + 1.5, y + 0.1, inside, va='center', fontsize=5.6, color='white')
    if right: T(yr(t1) + 1.5, y + 0.1, right, va='center', fontsize=5.6, color=INK)
for t, lab, ha, dx in ((2023.5, 'INTERACT3 care bundle\npublished (Lancet, 2023)', 'right', -1.0), (2026, 'ADA Standards of\nCare 2026', 'left', 1.0)):
    ax.plot([yr(t)] * 2, [10.5, ya], color=INK, lw=0.5, ls=(0, (1.2, 1.2)))
    T(yr(t) + dx, 10.8, lab, ha=ha, va='top', fontsize=5.5, color=INK, linespacing=1.25)
T((yr(2023.5) + yr(2027)) / 2, ya - 1.6, 'post-\nbundle', ha='center', va='bottom', fontsize=5.2, color=GREY, style='italic', linespacing=1.1)
# hospital glyphs
gx0 = 136.5
T(129, 11, 'Hospitals contributing patients', fontsize=5.8, color=GREY, va='top')
T(133.5, 19.2, '1', fontsize=10, fontweight='bold', color=MIMIC, ha='right', va='center')
ax.plot(gx0, 19, 'o', ms=3.0, color=MIMIC, mew=0)
for i in range(160):
    r_, c_ = divmod(i, 20)
    ax.plot(gx0 + c_ * 2.0, 23.4 + r_ * 1.75, 'o', ms=3.0, color=EICU, mew=0)
T(133.5, 29.6, '160', fontsize=10, fontweight='bold', color=EICU, ha='right', va='center')

# ---------- b  cohort flow drawn to scale ----------
head(48, 'b', 'Cohort flow, drawn to scale', 'Ribbon height is proportional to the number of patients. The pilot was held out before any main result was computed')
SX = [37, 56, 75, 94, 113]; XT, XD = 134, 155; K = 0.004; GT, GD = 3.2, 1.8
COLS = ['Stroke ICU\nadmissions', 'Adults, known\nvital status', 'ICU stay\n≥24 h', 'After 10%\npilot hold-out', 'Main analysis\n≥1 glucose, 72 h', 'Stroke\ntype', 'Diabetes\nstatus']
for x, s in zip(SX + [XT, XD], COLS): T(x, 61.6, s, ha='center' if x < XD else 'left', va='bottom', fontsize=5.6, color=GREY, linespacing=1.2)
ax.plot([SX[0] - 3, 178], [62.4, 62.4], color=RULE, lw=0.5)
EXL = ['Age <18 y or\nunknown status', 'ICU stay\n<24 h', '10% pilot,\nheld out', 'No glucose\nin 72 h']
FLOW = {'MIMIC': dict(n=[5039, 5039, 4382, 3944, 3915], ex=[0, 657, 438, 29], top=69, sub='1 hospital\nBoston, 2008–2022',
                      types=[('Ischaemic', 1882, 1245, 637), ('ICH', 1323, 979, 344), ('SAH', 710, 624, 86)]),
        'eICU': dict(n=[8594, 8488, 6474, 5826, 5585], ex=[106, 2014, 648, 241], top=104, sub='160 hospitals\nUS, 2014–2015',
                     types=[('Ischaemic', 3599, 2505, 1094), ('ICH', 1567, 1230, 337), ('SAH', 419, 348, 71)])}
for db, F in FLOW.items():
    c = DBC[db]; top = F['top']; n = F['n']
    T(0.5, top + 1.2, DBN[db], fontsize=7, fontweight='bold', color=c, va='top')
    T(0.5, top + 5.0, F['sub'], fontsize=5.6, color=GREY, va='top', linespacing=1.3)
    for i in range(5):
        ax.add_patch(Rectangle((SX[i] - 0.5, top), 1.0, n[i] * K, color=c, lw=0))
        T(SX[i], top - 1.0, f'{n[i]:,}', ha='center', va='baseline', fontsize=6, fontweight='bold')
        if i == 4: break
        ax.add_patch(Rectangle((SX[i] + 0.5, top), SX[i + 1] - SX[i] - 1.0, n[i + 1] * K, color=c, alpha=0.2, lw=0))
        e = F['ex'][i] * K; b = top + n[i] * K; drop = 2.6; xe = SX[i] + 6.5
        fc = PILOT if i == 2 else '#B5B0A6'
        if F['ex'][i] > 0:
            ribbon(SX[i] + 0.5, b - e, b, xe, b + drop, b + drop + e, fc, 0.55)
            ax.add_patch(Rectangle((xe, b + drop), 0.7, max(e, 0.22), color=fc, lw=0))
        else:
            ax.plot([SX[i] + 0.5, xe + 0.7], [b + drop, b + drop], color='#B5B0A6', lw=0.4)
        ym = b + drop + max(e, 0.22) / 2
        T(xe + 1.6, ym - 0.2, f"{F['ex'][i]:,}", fontsize=5.8, fontweight='bold', va='bottom', color=INK if i != 2 else '#8A6A2A')
        T(xe + 1.6, ym + 0.2, EXL[i], fontsize=5.2, va='top', color=GREY, linespacing=1.15)
    # split into stroke types, then diabetes status
    y4 = top; yt = top; yd = top
    for j, (tn, nt, n0, n1) in enumerate(F['types']):
        h = nt * K
        ribbon(SX[4] + 0.5, y4, y4 + h, XT - 0.5, yt, yt + h, c, 0.2)
        ax.add_patch(Rectangle((XT - 0.5, yt), 1.0, h, color=c, lw=0))
        ys = yt
        for lab, nn, al in (('No diabetes', n0, 0.16), ('Diabetes', n1, 0.36)):
            hh = nn * K
            ribbon(XT + 0.5, ys, ys + hh, XD - 0.5, yd, yd + hh, c, al)
            ax.add_patch(Rectangle((XD - 0.5, yd), 1.0, max(hh, 0.22), color=c, lw=0))
            T(XD + 1.4, yd + hh / 2, f'{lab}  ', fontsize=5.5, va='center', color=GREY)
            T(XD + 15.2, yd + hh / 2, f'{nn:,}', fontsize=5.6, va='center', ha='left', fontweight='bold')
            ys += hh; yd += hh + GD
        T(XT + 1.5, yt + h / 2, f'{tn}  {nt:,}', fontsize=5.6, va='center', fontweight='bold', color=INK)
        y4 += h; yt += h + GT; yd += GT - GD + 1.0

# ---------- c  study design with temporal anchors ----------
yc = 158
head(yc, 'c', 'Study design', 'Temporal anchors drawn after the framework of Schneeweiss et al. (Ann Intern Med 2019). Windows are in hours from ICU admission')
X0, PRE = 66, 47
hx = lambda h: X0 + h * 1.1 if h <= 72 else X0 + 72 * 1.1 + (h - 72) * 0.165
END = hx(168)
STY = {'incl': dict(fc='#E6E3DC', ec='none'), 'excl': dict(fc='white', ec=GREY, lw=0.5), 'cov': dict(fc=PAPER, ec='none'),
       'meas': dict(fc='#D3DEEA', ec='none'), 'out': dict(fc='#F0D9CC', ec='none')}
ROWS = [('Inclusion', 'incl', PRE, END, 'Principal diagnosis of stroke  ·  age ≥18 y  ·  first stroke ICU stay', 'hospital stay'),
        ('Exclusion', 'excl', hx(0), hx(24), 'ICU stay <24 h', '[0, 24]'),
        ('Covariate', 'cov', PRE, END, 'Diabetes: codes, HbA1c ≥6.5%, oral drugs (MIMIC-IV); diagnosis, history (eICU-CRD)', 'hospital stay'),
        ('Covariate', 'cov', hx(0), hx(24), 'APACHE IVa, GCS', '[0, 24]'),
        ('Measurement', 'meas', hx(0), hx(72), 'Every glucose value, laboratory and bedside', '[0, 72]'),
        ('Outcomes', 'out', hx(0), hx(72), 'Time in range  ·  time >180  ·  persistent hyperglycaemia  ·  lows', '[0, 72]'),
        ('Second anchor', 'out', hx(15), hx(39), 'Insulin start', '[t0, t0 + 24]')]
r0, step, bh = yc + 9.5, 4.55, 3.3
yb = r0 + len(ROWS) * step
ax.plot([X0, X0], [r0 - 2.2, yb + 0.4], color=INK, lw=0.7)
T(X0, r0 - 2.8, 'ICU admission (day 0)', ha='center', va='bottom', fontsize=5.6, fontweight='bold')
for k, (cat, sty, a, b, txt, win) in enumerate(ROWS):
    y = r0 + k * step
    T(PRE - 2, y + bh / 2, cat, ha='right', va='center', fontsize=5.7, color=GREY)
    ax.add_patch(Rectangle((a, y), b - a, bh, **STY[sty]))
    fits = (b - a) > len(txt) * 0.93 + 3
    T((max(a, X0) + 1.2) if fits else b + 1.4, y + bh / 2 + 0.05, txt, va='center', fontsize=5.4, color=INK)
    T(179.5, y + bh / 2 + 0.05, win, ha='right', va='center', fontsize=5.4, color=GREY)
    if sty == 'meas':
        ax.plot([hx(72), END], [y + bh / 2] * 2, color='#8EA8C6', lw=0.8, ls=(0, (2, 1.2)))
        T((hx(72) + END) / 2, y - 0.4, 'to 168 h (sensitivity)', ha='center', va='bottom', fontsize=4.9, color=GREY)
    if cat == 'Second anchor':
        ax.plot(hx(15), y + bh / 2, marker='v', ms=3.6, color=G_HIGH2, mew=0); ax.plot([hx(15)] * 2, [y - 1.2, y + bh + 0.2], color=G_HIGH2, lw=0.6)
        T(hx(39) + 1.4, y + bh / 2, 't0 = second value ≥180 mg/dL within 12 h', ha='left', va='center', fontsize=5.1, color=G_HIGH2)
T(179.5, r0 - 2.8, 'window (h)', ha='right', va='bottom', fontsize=5.4, color=GREY)
ax.plot([PRE, END], [yb + 0.4] * 2, color=INK, lw=0.5)
T(PRE, yb + 3.6, 'hospital\nadmission', ha='left', va='baseline', fontsize=5.0, color=GREY, linespacing=1.0)
for h_ in (0, 12, 24, 36, 48, 60, 72, 168):
    ax.plot([hx(h_)] * 2, [yb + 0.4, yb + 1.3], color=INK, lw=0.5); T(hx(h_), yb + 3.6, str(h_), ha='center', fontsize=5.6)
for xx in (hx(72) + 3.6, hx(72) + 4.6): ax.plot([xx - 0.5, xx + 0.5], [yb + 1.4, yb - 0.6], color=INK, lw=0.5)
T(hx(36), yb + 6.8, 'Hours from ICU admission', ha='center', fontsize=6)

# ---------- d  audit trail ----------
yd0 = yb + 13.2
head(yd0, 'd', 'Audit trail')
MK = {'frozen': dict(marker='D', ms=3.6, color=INK, mew=0), 'amend': dict(marker='o', ms=3.8, mfc='white', mec=INK, mew=0.7),
      'pilot': dict(marker='o', ms=3.8, color=PILOT, mew=0), 'main': dict(marker='s', ms=3.8, color=INK, mew=0),
      'post': dict(marker='D', ms=3.4, mfc='white', mec=INK, mew=0.7), 'out': dict(marker='X', ms=4.6, color=G_HIGH2, mew=0)}
lx = 50
for key, lab in (('frozen', 'protocol frozen'), ('amend', 'amendment'), ('pilot', 'pilot'), ('main', 'main analysis'), ('post', 'post hoc check'), ('out', 'withdrawn')):
    ax.plot(lx, yd0 - 0.9, **MK[key]); T(lx + 1.8, yd0 - 0.9, lab, va='center', fontsize=5.5, color=GREY); lx += 6.5 + len(lab) * 1.05
XS = [42, 58, 74, 90, 106, 122, 138, 154, 171]
LANES = [('G1', 'ICH · INTERACT3 target', [(0, 'frozen', 'Protocol frozen\n#4dfa70f2'), (1, 'amend', 'Amendments 1–4\nbefore results'), (2, 'pilot', '10% pilot\nchecks'),
                                           (3, 'amend', 'Amendments 5–7\nafter pilot'), (4, 'main', 'Main\nanalysis'), (5, 'post', 'Amendment 8\ninsulin timing'),
                                           (8, 'out', 'Insulin-linked\nlows withdrawn')]),
         ('G1-X', 'all strokes · ADA 2026', [(0, 'frozen', 'Protocol frozen\n#1666dfe2'), (1, 'amend', 'Amendment X1\nbefore results'), (2, 'pilot', '10% pilot\nchecks'),
                                            (3, 'amend', 'Amendment X2\ncontrol redefined'), (4, 'main', 'Main\nanalysis'), (5, 'post', 'X3 higher\nthresholds'),
                                            (6, 'post', 'X4 insulin\ncapture'), (7, 'post', 'X5 medication\ncoverage'), (8, 'out', 'Treatment gap\nwithdrawn')])]
for li, (nm, sub, st) in enumerate(LANES):
    y = yd0 + 7.5 + li * 12.5
    T(0.5, y, nm, fontsize=6.6, fontweight='bold', va='center'); T(0.5, y + 3.2, sub, fontsize=5.4, color=GREY, va='center')
    ax.plot([XS[0], XS[4]], [y, y], color=INK, lw=0.8)
    ax.plot([XS[4], XS[8]], [y, y], color=INK, lw=0.8, ls=(0, (2, 1.4)))
    for k, key, lab in st:
        ax.plot(XS[k], y, **MK[key], zorder=3)
        T(XS[k], y + 2.5, lab, ha='center', va='top', fontsize=5.15, color=INK if key != 'out' else G_HIGH2, linespacing=1.15,
          fontfamily=None)
T(XS[4] + 1.5, yd0 + 4.8, 'post hoc, labelled in every output', fontsize=5.1, color=GREY, style='italic', va='center')
save(fig, 'Figure1_study_overview')
""")
md(r"""
**Figure 1 | Study overview.**

**a.** Data sources. Calendar years covered by each database, set against the INTERACT3 care bundle (2023) and the ADA Standards of Care 2026. All study data precede the bundle. Dots on the right are the hospitals that contributed stroke patients to the main analysis.

**b.** Cohort flow, drawn to scale: ribbon height is proportional to the number of patients.
- Patients flow from left to right. Excluded patients peel off below the main ribbon: grey for exclusions, sand for the seeded 10% pilot, which was used only for data-quality and known-result checks and then permanently held out.
- The main-analysis cohort is split by stroke type (ICH, intracerebral haemorrhage; SAH, subarachnoid haemorrhage) and diabetes status (darker ribbons, diabetes).
- All counts come from the logged analysis runs.

**c.** Study design in the temporal-anchor format of Schneeweiss et al. (*Ann Intern Med* 2019).
- Day 0 is the first stroke ICU admission. Boxes show when each criterion, covariate, measurement and outcome is assessed. Windows are in hours (right).
- Measurement and outcome windows end at 72 h or at earlier ICU discharge or death; a 168-h window is a sensitivity analysis.
- The second-order anchor t0 is the second glucose value ≥180 mg/dL within 12 h. Insulin starts were counted from t0 to t0 + 24 h (this result was later withdrawn; Extended Data Fig. 2).

**d.** Audit trail of both protocols (G1, ICH against the INTERACT3 target; G1-X, all stroke types against the ADA 2026 standard).
- Both protocols were frozen by SHA-256 hash (prefix shown) before any glucose result was computed. Amendments are dated and logged with their reason.
- Steps after the main analysis (dashed) are post hoc and labelled as such in every output. Two of them led to findings being withdrawn.
- Between G1 and G1-X, seven upgrade designs for a higher-impact journal were tested on counts and rejected.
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
gs = fig.add_gridspec(1, 3, width_ratios=[3.4, 1.2, 0.8], wspace=0.09, left=0.2, right=0.97, top=0.95, bottom=0.17)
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
    axc.barh(yy, iqr, height=0.5, color=DBC[db], alpha=0.85, lw=0); axc.text(iqr + 3, yy, f'{iqr:.0f}', va='center', fontsize=5.4, color=GREY)
for ax in (axa, axb, axc):
    ax.set_ylim(ypos[-1] + 0.7, -1.6); ax.tick_params(axis='y', length=0); ax.spines['left'].set_visible(False)
hier_labels(axa, rows, ypos, heads, xdb=-0.01, xdm=-0.115, xhead=-0.285)
axb.set_yticks([]); axc.set_yticks([])
axa.set_xlim(-0.2, 72); axa.set_xticks([0, 12, 24, 36, 48, 60, 72]); axa.set_xlabel('Hours from ICU admission (4-h bins)')
axa.spines['bottom'].set_visible(False); axa.tick_params(axis='x', length=0)
axb.axvspan(140, 180, color=PAPER, lw=0, zorder=0)
for xv in (140, 180): axb.axvline(xv, color=RULE, lw=0.5, zorder=0)
axb.set_xlim(100, 230); axb.set_xticks([100, 140, 180, 220]); axb.set_xlabel('Median glucose (mg/dL)')
axb.plot(108, -1.05, 'o', ms=2.9, mfc='white', mec=GREY, mew=0.7); axb.text(112, -1.05, 'first 4 h', va='center', fontsize=5.4, color=GREY)
axb.plot(160, -1.05, 'o', ms=2.9, color=GREY, mew=0); axb.text(164, -1.05, 'h 68–72', va='center', fontsize=5.4, color=GREY)
axb.text(160, ypos[-1] + 0.62, 'ADA goal', ha='center', va='bottom', fontsize=5, color=GREY)
axc.set_xlim(0, 125); axc.set_xticks([0, 50, 100]); axc.set_xlabel('IQR (mg/dL)')
for ax in (axb, axc): ax.spines['bottom'].set_color(INK)
letter(axa, 'a', x=-0.30, y=1.0); letter(axb, 'b', x=-0.04, y=1.0); letter(axc, 'c', x=-0.06, y=1.0)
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
hier_labels(ax, rows, ypos, [], xdm=-0.2)
ax.set_xlabel('Share of observed patient-time (%)'); ax.tick_params(axis='y', length=0); ax.spines['left'].set_visible(False)
letter(ax, 'a', x=-0.5, y=1.02)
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
ax.text(45.8, -0.9, 'MIMIC-IV', color=MIMIC, fontsize=5.8, fontweight='bold', ha='right'); ax.text(45.8, 0.05, 'eICU-CRD', color=EICU, fontsize=5.8, fontweight='bold', ha='right')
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
gs = fig.add_gridspec(2, 3, width_ratios=[1.55, 1, 1], wspace=0.5, hspace=0.62, left=0.2, right=0.985, top=0.93, bottom=0.1)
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
hier_labels(ax, rows, ypos, heads, xdm=-0.2, xhead=-0.5)
ax.set_xlabel('Share of observed patient-time (%)')
xx = 0
for col, lab, c in bands:
    ax.add_patch(Rectangle((xx, -2.45), 3.2, 0.62, color=c, clip_on=False, lw=0))
    ax.text(xx + 4.4, -2.14, lab, va='center', fontsize=5.8); xx += 9 + len(lab) * 2.6
ax.text(xx - 2, -2.14, 'mg/dL', va='center', fontsize=5.8, color=GREY)
ax.text(101.5, -1.2, '% >180', fontsize=5.4, color=G_HIGH2, ha='left', va='center')
letter(ax, 'a', x=-0.56, y=1.005)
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
ax.set_yticks(range(3), ['Ischaemic', 'ICH', 'SAH']); ax.set_ylim(2.55, -0.55); ax.set_xlim(0, 8); ax.tick_params(axis='y', length=0); ax.spines['left'].set_visible(False)
ax.set_xlabel('Glucose <70 mg/dL (%)')
ax.plot(0.2, -0.95, 'o', ms=3, mfc='white', mec=GREY, mew=0.7, clip_on=False); ax.text(0.5, -0.95, 'laboratory only', va='center', fontsize=5.4, color=GREY)
ax.plot(4.4, -0.95, 'o', ms=3, color=GREY, mew=0, clip_on=False); ax.text(4.7, -0.95, 'all readings', va='center', fontsize=5.4, color=GREY)
letter(ax, 'd', x=-0.4)
ax = fig.add_subplot(gs[1, 2])
e = g1[(g1.database == 'MIMIC') & (g1.group == 'no diabetes') & g1.analysis.isin(['S6a era 2008-2013', 'S6b era 2014-2022'])].set_index('analysis')
for col, lab, c in (('below_median', 'below', G_LINE['below']), ('tir_median', 'in target', G_LINE['in']), ('above_median', 'above', G_LINE['above'])):
    v = [e.loc['S6a era 2008-2013', col], e.loc['S6b era 2014-2022', col]]
    ax.plot([0, 1], v, color=c, lw=1.0, marker='o', ms=3, mec='white', mew=0.4); ax.text(1.08, v[1], lab, va='center', fontsize=5.8, color=c)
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
