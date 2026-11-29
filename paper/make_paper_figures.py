#!/usr/bin/env python3
"""Manuscript figures (main: Figures 1-4; supplement: Supplementary Figures S1-S6, numbered in order of citation). Re-cuts the published journal-edition figure code (10_journal_edition_figures/make_figs_v7_backup.py,
Kaggle version 7) into smaller figures for the paper, and adds p-values only to the five comparisons the paper tests:
diabetes vs no diabetes (Supp Fig S4), all readings vs laboratory-only lows (Fig 4c), insulin capture (Supp Fig S6a),
eICU medication coverage (Supp Fig S6b) and between-hospital heterogeneity (Supp Fig S3a).
Reads aggregate tables only (../8_kaggle_showcase/data). Writes figures/<name>.pdf and .png (600 dpi).
Run from paper/:  python3 make_paper_figures.py"""
import os, re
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
setup = rep(setup, "print('tables loaded from', DATA)", r"""pv = rd('g1x_posthoc_pvalues.csv')
from scipy import stats as sst
def fp(p): return 'p<0.001' if p < 0.001 else (f'p={p:.3f}' if p < 0.01 else f'p={p:.2f}')
def stars(p): return '***' if p < 0.001 else '**' if p < 0.01 else '*' if p < 0.05 else 'ns'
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
fig4 = ("fig = plt.figure(figsize=(180 * MM, 128 * MM))\n"
        "gs = fig.add_gridspec(2, 2, width_ratios=[1.25, 1], wspace=0.5, hspace=0.62, left=0.15, right=0.935, top=0.92, bottom=0.09)\n"
        + a_b_c + era + "save(fig, 'Figure3_INTERACT3_attainment_ICH')\n")

# ---------------- Figure 5: hospital variation (funnel with heterogeneity test, caterpillar)
fun = cut(f3, "# d  funnel plot", "# e  caterpillar")
fun = rep(fun, "ax = fig.add_subplot(gs[1, 1])", "ax = fig.add_subplot(gs[0, 0])")
fun = rep(fun, "letter(ax, 'd')", "letter(ax, 'a')")
fun = rep(fun, "ax.text(0.98, 0.04, 'Adjusted MOR 1.22 (1.06–2.04)', transform=ax.transAxes, ha='right', fontsize=5.8)",
          "ch2 = sst.chi2_contingency(np.column_stack([num.k, num.patients - num.k]))\n"
          "ax.text(0.98, 0.04, f'Adjusted MOR 1.22 (1.06–2.04)\\nHeterogeneity χ² = {ch2[0]:.1f}, df = {ch2[2]}, {fp(ch2[1])}', transform=ax.transAxes, ha='right', fontsize=5.6, linespacing=1.3)")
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
          "            pmc = P('4c paired', db=db, type=t); ax.text(r.pct_hypo70 + 0.22, y, stars(pmc), va='center', fontsize=4.8, color=INK)")
ada = rep(ada, "ax.tick_params(axis='y', pad=8)", "ax.tick_params(axis='y', pad=13)")
ada = rep(ada, "Rectangle((-0.075, yy_ - 0.32), 0.04, 0.64,", "Rectangle((-0.075, yy_ - 0.32), 0.03, 0.64,")
fig6 = ada + "save(fig, 'Figure4_ADA_standard_all_strokes')\n"

# ---------------- Figure 7: diabetes vs no diabetes (bubbles) with the tested contrast
bub = cut(f4, "# f  bubble chart", "# g  robustness table")
bub = rep(bub, "sub3 = gs[2].subgridspec(1, 3, width_ratios=[1.05, 1.35, 0.85], wspace=0.32)", "")
bub = rep(bub, "    ax = fig.add_subplot(sub3[0, j]); ax.set_facecolor('#FBFAF8')", "    ax = fig.add_subplot(gs[0, j]); ax.set_facecolor('#FBFAF8')")
bub = rep(bub, "    if j == 0: ax.set_ylabel('Persistent hyperglycaemia (%)'); letter(ax, 'f', x=-0.3, y=1.04)",
          "    letter(ax, 'ab'[j], x=-0.3 if j == 0 else -0.16, y=1.04)\n    if j == 0: ax.set_ylabel('Persistent hyperglycaemia (%)')\n"
          "    else:\n        mx = pv[pv.panel == '4f'].p.max()\n"
          "        ax.text(0.98, 0.03, 'Diabetes vs no diabetes, every database × stroke type,\\nboth outcomes: ' + ('p<0.001' if mx < 0.001 else 'max ' + fp(mx)), transform=ax.transAxes, ha='right', fontsize=5.2, color=INK, linespacing=1.3)")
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
s3 = rep(ed2, "        ax.text(1.08, v1.pct_insulin_24h + off, {'IS': 'Ischaemic', 'ICH': 'ICH', 'SAH': 'SAH'}[t], va='center', fontsize=5.8, color=STC[t], fontweight='bold')",
         "        pe2 = P('ED2a' if db == 'MIMIC' else 'ED2b', type=t)\n"
         "        ax.text(1.08, v1.pct_insulin_24h + off, {'IS': 'Ischaemic', 'ICH': 'ICH', 'SAH': 'SAH'}[t] + ' ' + stars(pe2), va='center', fontsize=5.8, color=STC[t], fontweight='bold')")
s3 = rep(s3, "gs = fig.add_gridspec(1, 3, width_ratios=[1, 1, 1.35], wspace=0.5,", "gs = fig.add_gridspec(1, 3, width_ratios=[1, 1, 1.3], wspace=0.68,")
s3 = rep(s3, "save(fig, 'ExtendedData2_data_quality_checks')", "save(fig, 'SuppFig6_insulin_capture')")

# ---------------- Figure 5: outcome analysis (POST HOC, amendment X7), adjusted odds ratios of in-hospital death after 72 h
fig_out = r"""
oc = rd('g1x_posthoc_outcomes.csv')
ROWS_ = [('Time >180 mg/dL, per 10 percentage points', None, None, True),
         ('All patients', 'E1 time >180 per 10 points', 'per 10 percentage points', False),
         ('No diabetes', 'E1 time >180 per 10 points, no diabetes', 'per 10 percentage points', False),
         ('Diabetes', 'E1 time >180 per 10 points, diabetes', 'per 10 percentage points', False),
         ('Ischaemic stroke', 'E1 time >180 per 10 points, IS', 'per 10 percentage points', False),
         ('ICH', 'E1 time >180 per 10 points, ICH', 'per 10 percentage points', False),
         ('SAH', 'E1 time >180 per 10 points, SAH', 'per 10 percentage points', False),
         ('Time >180 mg/dL vs none', None, None, True),
         ('>0–10% of time', 'E1 time >180 categories (ref 0%)', '>0-10%', False),
         ('>10–30% of time', 'E1 time >180 categories (ref 0%)', '>10-30%', False),
         ('>30% of time', 'E1 time >180 categories (ref 0%)', '>30%', False),
         ('Glucose <70 mg/dL vs none', None, None, True),
         ('Bedside reading only', 'E2 hypoglycaemia <70 (ref none)', 'bedside-only', False),
         ('Laboratory-confirmed', 'E2 hypoglycaemia <70 (ref none)', 'laboratory-confirmed', False),
         ('ICH, INTERACT3 target, per 10 percentage points', None, None, True),
         ('Time in target', 'E3 ICH time in INTERACT3 target per 10 points', 'per 10 percentage points', False),
         ('Time below target, no diabetes', 'E3 ICH no diabetes, time below target per 10 points', 'per 10 percentage points', False)]
fig = plt.figure(figsize=(180 * MM, 128 * MM)); ax = fig.add_axes([0.3, 0.09, 0.42, 0.86])
y = 0; ylab = []
for lab, mdl, term, head in ROWS_:
    if head:
        ax.text(-0.72, y, lab, transform=ax.get_yaxis_transform(), ha='left', va='center', fontsize=6.4, fontweight='bold'); y += 1; continue
    if (y % 2) == 0: ax.axhspan(y - 0.5, y + 0.5, color='#F7F5F1', lw=0, zorder=0)
    ax.text(-0.69, y, lab, transform=ax.get_yaxis_transform(), ha='left', va='center', fontsize=6.2)
    for k, db in enumerate(('MIMIC', 'eICU')):
        r = oc[(oc.db == db) & (oc.model == mdl) & (oc.term == term)]
        if not len(r): continue
        r = r.iloc[0]; yy = y + (k - 0.5) * 0.36
        ax.plot([max(r.lo, 0.1), min(r.hi, 6)], [yy, yy], color=DBC[db], lw=0.9)
        ax.plot(r.OR, yy, 's', ms=3.2, color=DBC[db], mec='white', mew=0.4)
        if r.lo < 0.1: ax.annotate('', xy=(0.1, yy), xytext=(0.13, yy), arrowprops=dict(arrowstyle='-|>', color=DBC[db], lw=0.7, mutation_scale=5))
        pp = 'p<0.001' if r.p < 0.001 else f'p={r.p:.3f}' if r.p < 0.01 else f'p={r.p:.2f}'
        ax.text(1.03 + k * 0.5, y, f'{r.OR:.2f} ({r.lo:.2f}–{r.hi:.2f})\n{pp}', transform=ax.get_yaxis_transform(), ha='left', va='center',
                fontsize=5.2, color=DBC[db], linespacing=1.15)
    y += 1
ax.axvline(1, color=INK, lw=0.6)
ax.set_xscale('log'); ax.set_xlim(0.1, 6); ax.set_xticks([0.1, 0.25, 0.5, 1, 2, 4], ['0.1', '0.25', '0.5', '1', '2', '4'])
ax.set_ylim(y - 0.5, -0.6); ax.set_yticks([]); ax.spines['left'].set_visible(False)
ax.set_xlabel('Adjusted odds ratio of in-hospital death after 72 hours (95% CI, log scale)')
for k, db in enumerate(('MIMIC', 'eICU')):
    ax.text(1.03 + k * 0.5, -0.55, DBN[db], transform=ax.get_yaxis_transform(), ha='left', va='bottom', fontsize=6.2, color=DBC[db], fontweight='bold')
ax.text(0.98, -0.55, 'higher risk →', transform=ax.get_yaxis_transform(), ha='right', va='bottom', fontsize=5.4, color=GREY)
ax.text(0.02, -0.55, '← lower risk', transform=ax.get_yaxis_transform(), ha='left', va='bottom', fontsize=5.4, color=GREY)
save(fig, 'Figure5_outcomes')
"""

if __name__ == "__main__":
    os.environ["FIG_OUT"] = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figures")
    g = {"__file__": os.path.abspath(__file__)}
    for name, c in (("setup", setup), ("Fig1", f1), ("Fig2", fig2), ("Fig3", fig3), ("Fig4", fig4), ("Fig5", fig5), ("Fig6", fig6),
                    ("Fig7", fig7), ("S1", s1), ("S2", s2), ("S3", s3), ("Fig5out", fig_out)):
        exec(compile(c, name, "exec"), g); print("rendered", name)
