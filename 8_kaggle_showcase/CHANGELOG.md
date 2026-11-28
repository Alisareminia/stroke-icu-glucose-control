# Showcase notebook: change log
| Date | Change | Why |
|---|---|---|
| 2026-11-27 | New aggregate tables built locally by `build_showcase_data.py`: glucose over time in 4-h bins (min 25 patients per bin); ADA time budget; INTERACT3 percentiles and time composition; anonymised eICU hospital funnel (cells with <10 patients suppressed). Engine, near-miss and design-check counts copied from the logged run outputs | Richer figures need distributions; patient rows never leave the machine |
| 2026-11-27 | Bug fix: the analysis functions are reused via `exec`, which needed `__file__` defined | NameError on the first local build |
| 2026-11-27 | Visual QC fixes: amendment count 12 → 13; osmolar-gap threshold labels moved off the axis; design-box text wrapped to box width; waffle height reduced; fan charts keep only the middle-50% band (subtitle corrected: diabetic glucose settles within about 12 h); distribution dots use the exact published shares; one note for the suppressed funnel hospitals; slope-chart and emulation labels de-collided | Overlaps, overflow and two imprecise captions found by inspecting every PNG |
| 2026-11-27 | Kaggle v1 ran cleanly (15 figures). Private dataset `alisaremi/stroke-icu-glucose-showcase-data`; private notebook `alisaremi/stroke-icu-glucose-showcase` | — |
