#!/usr/bin/env python3
"""Manuscript figures (main: Figures 1-4; supplement: Supplementary Figures S1-S6, numbered in order of citation). Re-cuts the published journal-edition figure code (10_journal_edition_figures/make_figs_v7_backup.py,
Kaggle version 7) into smaller figures for the paper. P-values, each with "sig." (p<0.05) or "n.s.", are printed only for comparisons the
paper interprets: time below vs above the ICH target (Fig 3a), 2008-2013 vs 2014-2022 (Fig 3d), diabetes vs no diabetes (Fig 4a, Supp Fig S4),
all readings vs laboratory-only lows (Fig 4c), the outcome models (Fig 5b-e), hospital heterogeneity (Supp Fig S3a) and insulin capture (Supp Fig S6a,b).
Database vs database, stroke type vs stroke type and sensitivity rows are descriptive and carry no p-value.
Reads aggregate tables only (../8_kaggle_showcase/data). Writes figures/<name>.pdf and .png (600 dpi).
Run from paper/:  python3 make_paper_figures.py [--only Fig4,Fig5out]   (--only renders some figures for a quick look; the build runs all)"""
import os, re, sys
import matplotlib; matplotlib.use("Agg")
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "10_journal_edition_figures", "make_figs_v7_backup.py")
src = open(SRC).read().split("\nnb = {")[0]
CELLS = []
ns = {"md": lambda s: CELLS.append(("markdown", s)), "code": lambda s: CELLS.append(("code", s)), "__name__": "cells"}
exec(compile(src, SRC, "exec"), ns)
code = [s for t, s in ns["CELLS"] if t == "code"]
setup, f1, f2, f3, f4, ed1, ed2 = code
def cut(s, a, b=None):
    i = s.index(a); j = s.index(b, i) if b else len(s)
    return s[i:j]
def rep(s, a, b, n=1):
    assert s.count(a) == n, (s.count(a), a[:70]); return s.replace(a, b)

# ---------------- setup: paper output folder, p-value table, helpers
setup = rep(setup, "def save(fig, name):\n    for ext in ('pdf', 'png'):", """import sys as _sys
_sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tools'))
import text_collisions as _tc
COLLISIONS = {}
def save(fig, name):
    COLLISIONS[name] = _tc.check(fig)
    for ext in ('pdf', 'png'):""")
setup = rep(setup, "print('tables loaded from', DATA)", r"""pv = rd('g1x_posthoc_pvalues.csv')
from scipy import stats as sst
def fp(p): return 'p<0.001' if p < 0.001 else (f'p={p:.3f}' if p < 0.01 else f'p={p + 1e-9:.2f}')
def sg(p, sep=', '): return fp(p) + sep + ('sig.' if p < 0.05 else 'n.s.')
SIGKEY = 'sig., significant (p<0.05); n.s., not significant'
ze = rd('g1_posthoc_zone_era_pvalues.csv')
def P(panel, col='p', **kw):
    q = pv[pv.panel == panel]
    for k, v in kw.items(): q = q[q[k].astype(str) == str(v)]
    return float(q[col].iloc[0]) if len(q) else float('nan')
print('tables loaded from', DATA)""")
setup = setup.replace("glob.glob('../8_kaggle_showcase/data/scorecard.csv')",
                      "glob.glob(os.path.join(os.path.dirname(os.path.abspath('__file__')), '..', '8_kaggle_showcase', 'data', 'scorecard.csv'))")

# ---------------- Figure 2: landscape (heat map + tracks), panels a-d
fig2 = rep(f2, "H2 = 228\n", "H2 = 142\n")
fig2 = fig2[:fig2.index("# e  percentile fans")] + "save(fig, 'Figure2_glucose_landscape')\n"

# ---------------- Figure 3: trajectories (fans) + database differences
fans = cut(f2, "# e  percentile fans", "# f  database difference")
diff = cut(f2, "# f  database difference", "save(fig, 'Figure2_glucose_landscape')")
fans = rep(fans, "ye, he, pw, pg = 148, 32, 20.2, 3.6", "ye, he, pw, pg = 9, 32, 20.2, 3.6")
fans = rep(fans, "lg.text(0.5, 141.5, 'e',", "lg.text(0.5, 2.5, 'a',")
diff = rep(diff, "yf = 199; lg.text(0.5, yf - 5.5, 'f',", "yf = 63; lg.text(0.5, yf - 5.5, 'b',")
fig3 = ("H2 = 86\nfig = plt.figure(figsize=(180 * MM, H2 * MM))\n"
        "axmm = lambda x, y, w, h: fig.add_axes([x / 180, 1 - (y + h) / H2, w / 180, h / H2])\n"
        "lg = fig.add_axes([0, 0, 1, 1]); lg.set_xlim(0, 180); lg.set_ylim(H2, 0); lg.axis('off')\n"
        "edges = np.arange(0, 76, 4)\n" + fans + diff + "save(fig, 'SuppFig2_glucose_trajectories')\n")

# ---------------- Figure 4: INTERACT3 attainment in ICH (mosaic, dot plots, sensitivity forest, era)
a_b_c = cut(f3, "# a  mosaic", "# d  funnel plot")
era = cut(f4, "ax = fig.add_subplot(sub[0, 3])", "# f  bubble chart")
era = rep(era, "ax = fig.add_subplot(sub[0, 3])", "ax = fig.add_subplot(gs[1, 1])")
era = rep(era, "letter(ax, 'e', x=-0.42, y=1.02)", "letter(ax, 'd', x=-0.2, y=1.02)")
a_b_c = rep(a_b_c, "    cx.append((x, x + w)); x += w + gap_",
    "    pz = ze[(ze.db == db) & (ze.group == ('diabetes' if dm else 'no diabetes')) & (ze.measure == 'share of patient-time')].p.iloc[0]\n"
    "    ax.text(x + w / 2, -14.0, sg(pz, chr(10)), ha='center', va='top', fontsize=4.8, color=INK, linespacing=1.15)\n"
    "    cx.append((x, x + w)); x += w + gap_")
a_b_c = rep(a_b_c, "color=GREY, fontsize=5.4, labelpad=14)", "color=GREY, fontsize=5.4, labelpad=29)\nax.text(-3, -14.0, 'time below\\nvs above', ha='right', va='top', fontsize=4.8, color=GREY, linespacing=1.15)")
era = rep(era, "ax.text(1.08, v[1], lab, va='center', fontsize=5.4, color=c)",
    "pe = ze[ze.comparison == '2008-2013 vs 2014-2022, ' + {'below': 'below target', 'in target': 'in target', 'above': 'above target'}[lab]].p.iloc[0]; "
    "ax.text(1.08, v[1] + {'below': 1.0, 'in target': -1.0, 'above': 0}[lab], lab + chr(10) + sg(pe), va='center', fontsize=5.0, color=c, linespacing=1.1)")
era = era + "ax.text(1.0, -0.215, SIGKEY, transform=ax.transAxes, ha='right', va='top', fontsize=4.8, color=GREY)\n"
fig4 = ("fig = plt.figure(figsize=(180 * MM, 128 * MM))\n"
        "gs = fig.add_gridspec(2, 2, width_ratios=[1.25, 1], wspace=0.5, hspace=0.62, left=0.19, right=0.935, top=0.92, bottom=0.09)\n"
        + a_b_c + era + "save(fig, 'Figure3_INTERACT3_attainment_ICH')\n")

# ---------------- Figure 5: hospital variation (funnel with heterogeneity test, caterpillar)
fun = cut(f3, "# d  funnel plot", "# e  caterpillar")
fun = rep(fun, "ax = fig.add_subplot(gs[1, 1])", "ax = fig.add_subplot(gs[0, 0])")
fun = rep(fun, "letter(ax, 'd')", "letter(ax, 'a')")
fun = rep(fun, "ax.text(0.98, 0.04, 'Adjusted MOR 1.22 (1.06–2.04)', transform=ax.transAxes, ha='right', fontsize=5.8)",
          "ch2 = sst.chi2_contingency(np.column_stack([num.k, num.patients - num.k]))\n"
          "ax.text(0.98, 0.04, f'Adjusted MOR 1.22 (1.06–2.04)\\nHeterogeneity χ² = {ch2[0]:.1f}, df = {ch2[2]}, {sg(ch2[1])}', transform=ax.transAxes, ha='right', fontsize=5.6, linespacing=1.3)")
cat = cut(f3, "# e  caterpillar", "save(fig, 'Figure3_INTERACT3_attainment_ICH')")
cat = rep(cat, "ax = fig.add_subplot(gs[2, :]); z_ = 1.96", "ax = fig.add_subplot(gs[0, 1]); z_ = 1.96")
cat = rep(cat, "letter(ax, 'e', x=-0.075, y=1.02)", "letter(ax, 'b', x=-0.1, y=1.02)")
cat = rep(cat, "(number = ICH patients; dot area ∝ patients)'.replace('∝', 'proportional to')", "(number = ICH patients)'")
fig5 = ("fig = plt.figure(figsize=(180 * MM, 74 * MM))\n"
        "gs = fig.add_gridspec(1, 2, width_ratios=[1, 1.55], wspace=0.42, left=0.075, right=0.955, top=0.9, bottom=0.17)\n"
        + fun + cat + "save(fig, 'SuppFig3_hospital_variation')\n")

# ---------------- Figure 6: ADA standard (time budget; persistent hyperglycaemia; lows with paired test; severe lows)
ada = f4[:f4.index("ax = fig.add_subplot(sub[0, 3])")]
ada = rep(ada, "fig = plt.figure(figsize=(180 * MM, 236 * MM))\ngs = fig.add_gridspec(4, 1, height_ratios=[1.6, 0.85, 1.05, 0.95], hspace=0.38, left=0.2, right=0.985, top=0.972, bottom=0.04)",
          "fig = plt.figure(figsize=(180 * MM, 150 * MM))\ngs = fig.add_gridspec(2, 1, height_ratios=[1.6, 0.9], hspace=0.36, left=0.2, right=0.985, top=0.96, bottom=0.07)")
ada = rep(ada, "sub = gs[1].subgridspec(1, 4, width_ratios=[1, 1, 1, 0.95], wspace=0.32)", "sub = gs[1].subgridspec(1, 3, wspace=0.32)")
ada = rep(ada, "            ax.plot(r.pct_hypo70, y, 'o', ms=2.9, color=DBC[db], mec='white', mew=0.4); ax.plot(b_, y, 'o', ms=2.9, mfc='white', mec=DBC[db], mew=0.7)",
          "            ax.plot(r.pct_hypo70, y, 'o', ms=2.9, color=DBC[db], mec='white', mew=0.4); ax.plot(b_, y, 'o', ms=2.9, mfc='white', mec=DBC[db], mew=0.7)\n"
          "            pmc = P('4c paired', db=db, type=t); ax.text(r.pct_hypo70 + 0.22, y, sg(pmc), va='center', fontsize=4.6, color=INK)")
ada = rep(ada, "xx = 32\nfor c, s_ in",
    "for k_, t in enumerate(('IS', 'ICH', 'SAH')):\n"
    "    y0_ = ypos[4 * k_]; y1_ = ypos[4 * k_ + 3]; mx_ = pv[(pv.panel == '4f') & (pv.type == t) & pv.comparison.str.contains('time >180')].p.max()\n"
    "    ax.plot([76.5, 78, 78, 76.5], [y0_, y0_, y1_, y1_], color=GREY, lw=0.5); ax.text(76, y0_ + 0.5, 'Time >180, diabetes vs no diabetes:\\n' + sg(mx_) + ' in both databases', ha='right', va='center', fontsize=4.9, color=INK, linespacing=1.2)\n"
    "xx = 18\nfor c, s_ in")
ada = rep(ada, "ax.tick_params(axis='y', pad=8)", "ax.tick_params(axis='y', pad=13)")
ada = rep(ada, "Rectangle((-0.075, yy_ - 0.32), 0.04, 0.64,", "Rectangle((-0.075, yy_ - 0.32), 0.03, 0.64,")
fig6 = ada + "fig.text(0.985, 0.004, SIGKEY, ha='right', va='bottom', fontsize=4.8, color=GREY)\n" + "save(fig, 'Figure4_ADA_standard_all_strokes')\n"

# ---------------- Figure 7: diabetes vs no diabetes (bubbles) with the tested contrast
bub = cut(f4, "# f  bubble chart", "# g  robustness table")
bub = rep(bub, "sub3 = gs[2].subgridspec(1, 3, width_ratios=[1.05, 1.35, 0.85], wspace=0.32)", "")
bub = rep(bub, "    ax = fig.add_subplot(sub3[0, j]); ax.set_facecolor('#FBFAF8')", "    ax = fig.add_subplot(gs[0, j]); ax.set_facecolor('#FBFAF8')")
bub = rep(bub, "    if j == 0: ax.set_ylabel('Persistent hyperglycaemia (%)'); letter(ax, 'f', x=-0.3, y=1.04)",
          "    letter(ax, 'ab'[j], x=-0.3 if j == 0 else -0.16, y=1.04)\n    if j == 0: ax.set_ylabel('Persistent hyperglycaemia (%)')\n"
          "    else:\n        mx = pv[pv.panel == '4f'].p.max()\n"
          "        ax.text(0.98, 0.03, 'Diabetes vs no diabetes, every database × stroke type,\\nboth outcomes: ' + sg(mx), transform=ax.transAxes, ha='right', fontsize=5.2, color=INK, linespacing=1.3)")
bub = rep(bub, "lg4 = fig.add_subplot(sub3[0, 2])", "lg4 = fig.add_subplot(gs[0, 2])")
fig7 = ("fig = plt.figure(figsize=(180 * MM, 66 * MM))\n"
        "gs = fig.add_gridspec(1, 3, width_ratios=[1.05, 1.35, 0.85], wspace=0.32, left=0.08, right=0.985, top=0.88, bottom=0.17)\n"
        + bub + "save(fig, 'SuppFig4_diabetes_contrast')\n")

# ---------------- Supplementary Figure S1 (definitions), S2 (robustness table), S3 (data quality, tested)
s1 = rep(ed1, "save(fig, 'ExtendedData1_measure_definitions')", "save(fig, 'SuppFig1_measure_definitions')")
rob = cut(f4, "# g  robustness table", "save(fig, 'Figure4_ADA_standard_all_strokes')")
rob = rep(rob, "ax = fig.add_subplot(gs[3])", "fig = plt.figure(figsize=(180 * MM, 62 * MM)); ax = fig.add_axes([0.2, 0.12, 0.78, 0.74])")
rob = rep(rob, "letter(ax, 'g', x=-0.25, y=1.02)\n", "")
s2 = rob + "save(fig, 'SuppFig5_robustness')\n"
# Both panels draw the two groups that are tested: (a) the same chart-defined insulin-naive patients, (b) hospitals below and above 80% coverage.
s3 = rep(ed2, "['ICU chart', '+ pharmacy\\norders']", "['ICU chart', '+ pharmacy orders,\\nsame patients']")
s3 = rep(s3, "['All\\nhospitals', 'Complete\\nmedication data']", "['Hospitals\\n<80% coverage', 'Hospitals\\n≥80% coverage']")
i_ = s3.index("        v0 = cap[(cap.database == db)"); j_ = s3.index("    ax.set_xticks([0, 1], xl)")
s3 = s3[:i_] + """        q_ = pv[(pv.panel == ('ED2a' if db == 'MIMIC' else 'ED2b')) & (pv.type == t)].iloc[0]; e0, e1 = q_.estimate_a, q_.estimate_b
        tested = e0 == e0       # estimates are suppressed, and no p-value is shown, when a group has fewer than 10 patients
        if not tested: e1 = cap[(cap.database == db) & (cap.stroke_type == t) & (cap.insulin_source == pairs[db][1])].pct_insulin_24h.iloc[0]
        ax.plot([0, 1] if tested else [1], [e0, e1] if tested else [e1], color=STC[t], lw=1.0, marker=mk, ms=3.6, mec='white', mew=0.5)
        off = {('MIMIC', 'ICH'): 3.6, ('MIMIC', 'IS'): -3.6, ('eICU', 'ICH'): 4.2, ('eICU', 'IS'): -4.2}.get((db, t), 0)
        ax.text(1.08, e1 + off, {'IS': 'Ischaemic', 'ICH': 'ICH', 'SAH': 'SAH'}[t] + chr(10) + (sg(q_.p) if tested else 'too few to test'), va='center', fontsize=5.0, color=STC[t], fontweight='bold', linespacing=1.1)
""" + s3[j_:]
s3 = rep(s3, "save(fig, 'ExtendedData2_data_quality_checks')", "fig.text(0.07, 0.005, SIGKEY, ha='left', va='bottom', fontsize=4.8, color=GREY)\nsave(fig, 'ExtendedData2_data_quality_checks')")
s3 = rep(s3, "gs = fig.add_gridspec(1, 3, width_ratios=[1, 1, 1.35], wspace=0.5,", "gs = fig.add_gridspec(1, 3, width_ratios=[1, 1, 1.3], wspace=0.68,")
s3 = rep(s3, "save(fig, 'ExtendedData2_data_quality_checks')", "save(fig, 'SuppFig6_insulin_capture')")

# ---------------- Figure 5: outcome analysis (POST HOC, amendment X7), adjusted odds ratios of in-hospital death after 72 h
fig_out = r"""
# Figure 5 (POST HOC, amendment X7): glucose in hours 0-72 and in-hospital death after a 72-h landmark. Aggregates only.
from matplotlib.patches import FancyBboxPatch, Circle, Rectangle
oc = rd('g1x_posthoc_outcomes.csv'); cr = rd('g1x_posthoc_outcomes_crude.csv'); se = rd('g1x_posthoc_outcome_sensitivity.csv')
H5 = 172
fig = plt.figure(figsize=(180 * MM, H5 * MM))
axmm = lambda x, y, w, h: fig.add_axes([x / 180, 1 - (y + h) / H5, w / 180, h / H5])
ov = fig.add_axes([0, 0, 1, 1]); ov.set_xlim(0, 180); ov.set_ylim(H5, 0); ov.axis('off'); ov.set_zorder(-1)
def L(x, y, s): ov.text(x, y, s, fontsize=8.5, fontweight='bold', va='top')
def sub(x, y, s): ov.text(x, y, s, fontsize=6.2, color=INK, va='top')
CATC = {'0': '#E3DED4', '>0-10': '#E9B796', '>10-30': '#C8705A', '>30': '#7E1F24'}
CATL = {'0': 'none', '>0-10': '>0–10%', '>10-30': '>10–30%', '>30': '>30%'}
def get(db, model, term):
    r = oc[(oc.db == db) & (oc.model == model) & (oc.term == term)]
    return r.iloc[0] if len(r) else None
def est(ax, x, y, r, c, horiz=True, lim=(0.1, 6), size=1.0, txt=None):
    # estimate glyph: translucent CI band, thin CI line, white-edged diamond
    lo, hi = max(r.lo, lim[0]), min(r.hi, lim[1])
    if horiz:
        ax.plot([lo, hi], [y, y], color=c, lw=5.2 * size, alpha=0.18, solid_capstyle='round')
        ax.plot([lo, hi], [y, y], color=c, lw=0.8)
        ax.plot(r.OR, y, 'D', ms=4.2 * size, color=c, mec='white', mew=0.6, zorder=4)
        if r.lo < lim[0]: ax.annotate('', xy=(lim[0], y), xytext=(lim[0] * 1.35, y), arrowprops=dict(arrowstyle='-|>', color=c, lw=0.7, mutation_scale=5))
    else:
        ax.plot([x, x], [lo, hi], color=c, lw=5.2 * size, alpha=0.18, solid_capstyle='round')
        ax.plot([x, x], [lo, hi], color=c, lw=0.8)
        ax.plot(x, r.OR, 'D', ms=4.2 * size, color=c, mec='white', mew=0.6, zorder=4)

# ---------------- a  observed mortality gradient (mosaic: width = patients, height = % died)
L(0.5, 1.5, 'a'); sub(5.5, 1.9, 'Observed in-hospital death after 72 h, by time above 180 mg/dL in hours 0–72')
for k, db in enumerate(('MIMIC', 'eICU')):
    ax = axmm(14 + k * 44, 12, 38, 40)
    q = cr[(cr.db == db) & (cr.exposure == 'time >180')].set_index('level')
    n = q.patients.astype(int); tot = n.sum(); x = 0.0
    for lv in ('0', '>0-10', '>10-30', '>30'):
        w = 100 * n[lv] / tot; d = int(q.deaths[lv]); m = 100 * d / n[lv]
        ax.add_patch(Rectangle((x + 0.4, 0), w - 0.8, m, fc=CATC[lv], ec='none'))
        ax.add_patch(Rectangle((x + 0.4, m), w - 0.8, 25 - m, fc='#F7F5F1', ec='none', zorder=0))
        ax.text(x + w / 2, m + 0.6, f'{m:.0f}%', ha='center', va='bottom', fontsize=5.6, fontweight='bold', color=INK)
        if lv == '0':
            ax.text(x + w / 2, m / 2, f'{d}/{n[lv]:,}', ha='center', va='center', fontsize=4.8, color=INK)
            ax.text(x + w / 2, -0.8, f'no time >180 ({100 * n[lv] / tot:.0f}% of patients)', ha='center', va='top', fontsize=4.9, color=GREY)
        x += w
    ax.set_xlim(0, 100); ax.set_ylim(0, 25); ax.set_xticks([]); ax.spines['bottom'].set_visible(False)
    ax.set_yticks([0, 10, 20]); ax.tick_params(labelsize=5.2)
    if k == 0: ax.set_ylabel('Died in hospital (%)', fontsize=5.8)
    else: ax.set_yticklabels([])
    ax.set_title(DBN[db], loc='left', fontsize=6.2, color=DBC[db], fontweight='bold', pad=2)
xk = 14; ov.text(xk, 58.2, 'Time >180 mg/dL:', fontsize=5.2, color=GREY, va='center'); xk += 16
for lv in ('0', '>0-10', '>10-30', '>30'):
    ov.add_patch(Rectangle((xk, 57.2), 2.4, 2.0, fc=CATC[lv], ec='none')); ov.text(xk + 3.2, 58.2, CATL[lv], fontsize=5.2, va='center'); xk += 6 + len(CATL[lv]) * 1.05
ov.text(14, 62.0, 'Column width proportional to patients; deaths/patients for each group in Supplementary Table S2', fontsize=4.8, color=GREY, va='center')

# ---------------- b  adjusted dose-response across categories
L(100, 1.5, 'b'); sub(105, 1.9, 'Adjusted odds of death vs no time above 180 mg/dL')
ax = axmm(112, 12, 64, 40)
xs = {'0': 0, '>0-10': 1, '>10-30': 2, '>30': 3}
for lv, x in xs.items(): ax.axvspan(x - 0.42, x + 0.42, color=blend(CATC[lv], 0.72), lw=0, zorder=0)
for k, db in enumerate(('MIMIC', 'eICU')):
    off = (k - 0.5) * 0.24; pts = [(0 + off, 1.0)]
    ax.plot(0 + off, 1.0, 'o', ms=3.2, mfc='white', mec=DBC[db], mew=0.8, zorder=4)
    for term in ('>0-10%', '>10-30%', '>30%'):
        r = get(db, 'E1 time >180 categories (ref 0%)', term); x = xs[term[:-1]] + off
        est(ax, x, None, r, DBC[db], horiz=False); pts.append((x, r.OR))
        ax.text(xs[term[:-1]], 0.855 - k * 0.09, sg(r.p), ha='center', va='center', fontsize=4.6, color=DBC[db])
    ax.plot(*zip(*pts), color=DBC[db], lw=0.7, ls=(0, (2, 1.4)), zorder=3)
    ax.text(0.02, 0.95 - k * 0.07, DBN[db], transform=ax.transAxes, color=DBC[db], fontsize=5.6, va='top', fontweight='bold')
ax.axhline(1, color=INK, lw=0.6, zorder=1)
ax.set_yscale('log'); ax.set_ylim(0.7, 4.5); ax.set_yticks([0.75, 1, 1.5, 2, 3, 4], ['0.75', '1', '1.5', '2', '3', '4'])
ax.set_xlim(-0.55, 3.45); ax.set_xticks(list(xs.values()), ['none\n(reference)', '>0–10%', '>10–30%', '>30%'], fontsize=5.4)
ax.tick_params(axis='y', labelsize=5.2); ax.set_ylabel('Adjusted odds ratio (log)', fontsize=5.8)
ax.set_xlabel('Share of observed time above 180 mg/dL', fontsize=5.8)

# ---------------- c  per-10-point estimate by stratum (small multiples by database)
L(0.5, 69, 'c'); sub(5.5, 69.4, 'Each 10 percentage points of time above 180 mg/dL')
ROWS = [('All patients', 'E1 time >180 per 10 points', None), ('No diabetes', 'E1 time >180 per 10 points, no diabetes', ('dm', False)),
        ('Diabetes', 'E1 time >180 per 10 points, diabetes', ('dm', True)), ('Ischaemic stroke', 'E1 time >180 per 10 points, IS', ('st', 'IS')),
        ('ICH', 'E1 time >180 per 10 points, ICH', ('st', 'ICH')), ('SAH', 'E1 time >180 per 10 points, SAH', ('st', 'SAH'))]
yy = {i: i + (0.5 if i >= 1 else 0) + (0.5 if i >= 3 else 0) for i in range(len(ROWS))}
for k, db in enumerate(('MIMIC', 'eICU')):
    ax = axmm(30 + k * 45, 79, 28, 44)
    for i, (lab, mdl, tag) in enumerate(ROWS):
        y = yy[i]
        if i % 2 == 0: ax.axhspan(y - 0.5, y + 0.5, color='#F7F5F1', lw=0, zorder=0)
        r = get(db, mdl, 'per 10 percentage points'); est(ax, None, y, r, DBC[db], lim=(0.85, 1.75), size=0.95 if i else 1.15)
        ax.text(1.04, y, f'{r.OR:.2f}', transform=ax.get_yaxis_transform(), va='center', fontsize=5.2, color=DBC[db], fontweight='bold' if i == 0 else 'normal')
        ax.text(1.04, y + 0.36, f'{r.lo:.2f}–{r.hi:.2f}', transform=ax.get_yaxis_transform(), va='center', fontsize=4.3, color=GREY)
        ax.text(1.32, y + 0.16, sg(r.p, chr(10)), transform=ax.get_yaxis_transform(), va='center', fontsize=4.6, color=DBC[db], linespacing=1.15)
    pi_ = se[(se.db == db) & se.term.str.startswith('interaction: diabetes')].p.iloc[0]
    ax.text(1.72, yy[2] + 0.76, 'interaction: ' + sg(pi_), ha='right', va='center', fontsize=4.3, color=DBC[db], style='italic')
    ax.axvline(1, color=INK, lw=0.6)
    ax.set_xscale('log'); ax.set_xlim(0.85, 1.75); ax.set_xticks([0.9, 1, 1.25, 1.5], ['0.9', '1', '1.25', '1.5']); ax.minorticks_off()
    ax.set_ylim(yy[len(ROWS) - 1] + 0.6, -0.6); ax.set_yticks([]); ax.spines['left'].set_visible(False); ax.tick_params(labelsize=5.2)
    ax.set_title(DBN[db], loc='left', fontsize=6.2, color=DBC[db], fontweight='bold', pad=2)
    ax.set_xlabel('Adjusted OR', fontsize=5.6)
    if k == 0:
        tr = ax.get_yaxis_transform()
        for i, (lab, mdl, tag) in enumerate(ROWS):
            y = yy[i]
            ax.text(-0.97, y, lab, transform=tr, va='center', ha='left', fontsize=5.8, fontweight='bold' if i == 0 else 'normal')
            if tag and tag[0] == 'dm': ax.add_patch(Rectangle((-1.12, y - 0.22), 0.07, 0.44, transform=tr, fc=INK if tag[1] else 'white', ec=INK if tag[1] else LIGHT, lw=0.5, clip_on=False))
            if tag and tag[0] == 'st': ax.add_patch(Rectangle((-1.12, y - 0.22), 0.07, 0.44, transform=tr, fc=STC[tag[1]], ec='none', clip_on=False))

# ---------------- d  low glucose: bedside-only vs laboratory-confirmed
L(124, 69, 'd'); sub(129, 69.4, 'Glucose below 70 mg/dL, vs none')
ax = axmm(146, 79, 23, 44)
for i, (term, lab) in enumerate((('bedside-only', 'Bedside\nreading only'), ('laboratory-confirmed', 'Laboratory-\nconfirmed'))):
    y = i * 1.6
    if i == 0: ax.axhspan(y - 0.7, y + 0.7, color='#F7F5F1', lw=0, zorder=0)
    for k, db in enumerate(('MIMIC', 'eICU')):
        r = get(db, 'E2 hypoglycaemia <70 (ref none)', term); est(ax, None, y + (k - 0.5) * 0.5, r, DBC[db], lim=(0.1, 6))
        note = '*' if (db == 'eICU' and term == 'laboratory-confirmed') else ''
        ax.text(1.03, y + (k - 0.5) * 0.5, f'{r.OR:.2f}{note}\n{sg(r.p)}', transform=ax.get_yaxis_transform(), va='center', fontsize=4.7, color=DBC[db], linespacing=1.15)
    ov.text(131.5, 90.6 + i * 20.8, lab, ha='left', va='center', fontsize=5.6, linespacing=1.1)
ax.axvline(1, color=INK, lw=0.6)
ax.set_xscale('log'); ax.set_xlim(0.1, 6); ax.set_xticks([0.1, 0.3, 1, 3], ['0.1', '0.3', '1', '3']); ax.minorticks_off()
ax.set_ylim(2.5, -0.9); ax.set_yticks([]); ax.spines['left'].set_visible(False); ax.tick_params(labelsize=5.2); ax.set_xlabel('Adjusted OR', fontsize=5.6)
ov.text(176, 76.5, '* fewer than 10 deaths', fontsize=4.6, color=GREY, ha='right', va='center')
# icons: bedside meter and laboratory tube, as in Figure 1
def meter(x, y, s=0.55):
    ov.add_patch(FancyBboxPatch((x - 1.9 * s, y), 3.8 * s, 5.8 * s, boxstyle=f'round,pad=0,rounding_size={0.8 * s}', fc='white', ec=INK, lw=0.5))
    ov.add_patch(Rectangle((x - 1.2 * s, y + 0.8 * s), 2.4 * s, 1.8 * s, fc=blend(G_LOW1, 0.35), ec=INK, lw=0.4)); ov.add_patch(Circle((x, y + 4.2 * s), 0.6 * s, fc='none', ec=INK, lw=0.4))
def tube(x, y, s=0.55):
    ov.add_patch(FancyBboxPatch((x - 1.0 * s, y + 4.4 * s), 2.0 * s, 3.4 * s, boxstyle=f'round,pad=0,rounding_size={0.95 * s}', fc=blend(G_HIGH2, 0.55), ec='none'))
    ov.add_patch(FancyBboxPatch((x - 1.0 * s, y + 1.2 * s), 2.0 * s, 6.6 * s, boxstyle=f'round,pad=0,rounding_size={0.95 * s}', fc='none', ec=INK, lw=0.5))
    ov.add_patch(Rectangle((x - 1.35 * s, y), 2.7 * s, 1.3 * s, fc=blend(INK, 0.75), ec=INK, lw=0.4))
meter(128.0, 89.0); tube(128.0, 109.2)

# ---------------- e  ICH: the INTERACT3 zones on a glucose ruler, with the estimate of each zone below it
L(0.5, 136, 'e'); sub(5.5, 136.4, 'Intracerebral haemorrhage: time in each INTERACT3 zone, per 10 percentage points')
ax = axmm(22, 147, 72, 6)
for a_, b_, c_ in ((60, 110, G_LOW1), (110, 140, '#E3DED4'), (140, 180, G_HIGH1), (180, 230, G_HIGH2)):
    ax.add_patch(Rectangle((a_, 0), b_ - a_, 1, fc=c_, ec='white', lw=0.8))
ax.text(85, 0.5, 'below target', ha='center', va='center', fontsize=5.4, color=INK)
ax.text(125, 0.5, 'target', ha='center', va='center', fontsize=5.4, color=INK, fontweight='bold')
ax.text(160, 0.5, '140–180', ha='center', va='center', fontsize=5.0, color=INK); ax.text(205, 0.5, '>180', ha='center', va='center', fontsize=5.0, color='white')
ax.set_xlim(60, 230); ax.set_ylim(0, 1); ax.set_yticks([]); ax.set_xticks([70, 110, 140, 180, 220]); ax.tick_params(labelsize=5, length=1.5)
for sp in ('left', 'bottom'): ax.spines[sp].set_visible(False)
ax.set_xlabel('Glucose (mg/dL)', fontsize=5.2, labelpad=1)
ax2 = axmm(126, 140, 28, 26)
for i, (mdl, lab, zc) in enumerate((('E3 ICH no diabetes, time below target per 10 points', 'Time below target\n(no diabetes)', G_LOW1),
                                    ('E3 ICH time in INTERACT3 target per 10 points', 'Time in target\n(all ICH)', '#CFC8BA'))):
    y = i * 1.5
    ax2.add_patch(Rectangle((-0.06, y - 0.6), 0.045, 1.2, transform=ax2.get_yaxis_transform(), fc=zc, ec='none', clip_on=False))
    for k, db in enumerate(('MIMIC', 'eICU')):
        r = get(db, mdl, 'per 10 percentage points'); yk = y + (k - 0.5) * 0.5
        est(ax2, None, yk, r, DBC[db], lim=(0.7, 1.2))
        ax2.text(1.04, yk, f'{r.OR:.2f} ({r.lo:.2f}–{r.hi:.2f})  {sg(r.p)}', transform=ax2.get_yaxis_transform(), va='center', fontsize=4.5, color=DBC[db])
    ax2.text(-0.1, y, lab, transform=ax2.get_yaxis_transform(), ha='right', va='center', fontsize=5.5, linespacing=1.1)
ax2.axvline(1, color=INK, lw=0.6)
ax2.set_xscale('log'); ax2.set_xlim(0.7, 1.2); ax2.set_xticks([0.75, 0.9, 1, 1.1], ['0.75', '0.9', '1', '1.1']); ax2.minorticks_off()
ax2.set_ylim(2.2, -0.8); ax2.set_yticks([]); ax2.spines['left'].set_visible(False); ax2.tick_params(labelsize=5.2); ax2.set_xlabel('Adjusted OR', fontsize=5.6)
ov.text(22, 143.5, 'Zones of the INTERACT3 target for patients without diabetes; the colour bar beside each estimate marks its zone', fontsize=4.8, color=GREY, va='center')
# shared key
ov.text(5.5, 167.9, 'P-values: each estimate against an odds ratio of 1; interaction, no diabetes vs diabetes. Sig' + SIGKEY[3:] + '.', fontsize=4.9, color=GREY, va='bottom')
ov.text(5.5, 170.5, 'Diamond, adjusted odds ratio; band, 95% CI; ink, MIMIC-IV; teal, eICU-CRD. Adjusted for age, sex, diabetes, stroke type and first-day GCS.', fontsize=4.9, color=GREY, va='bottom')
save(fig, 'Figure5_outcomes')
"""

if __name__ == "__main__":
    os.environ["FIG_OUT"] = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figures")
    g = {"__file__": os.path.abspath(__file__)}
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
    for name, c in (("setup", setup), ("Fig1", f1), ("Fig2", fig2), ("Fig3", fig3), ("Fig4", fig4), ("Fig5", fig5), ("Fig6", fig6),
                    ("Fig7", fig7), ("S1", s1), ("S2", s2), ("S3", s3), ("Fig5out", fig_out)):
        if only and name != "setup" and name not in only: continue
        exec(compile(c, name, "exec"), g); print("rendered", name, flush=True)
    rep_ = os.path.join(os.environ["FIG_OUT"], "collision_report.txt"); bad = {k: v for k, v in g["COLLISIONS"].items() if v}
    if only: print(bad or "clean"); sys.exit(0)
    with open(rep_, "w") as f:
        for k, v in g["COLLISIONS"].items(): f.write(f"{k}: {'clean' if not v else str(len(v)) + ' problem(s)'}\n" + "".join(f"   {x}\n" for x in v))
    print("text-collision check:", "all figures clean" if not bad else f"{sum(map(len, bad.values()))} problem(s) in {len(bad)} figure(s), see {rep_}")
    if bad and "--allow-collisions" not in sys.argv: sys.exit(1)
