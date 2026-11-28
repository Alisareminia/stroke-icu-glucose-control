# Kaggle figures notebook: change log
| Date | Version | Change | Why |
|---|---|---|---|
| 2026-11-27 | local | Figure 2: invert the shared y-axis once (it was flipped twice); legends moved above the panels in Figures 2, 3, 5 and 6; headroom added in Figure 8 | Visual QC: rows upside down and legends covering data |
| 2026-11-27 | Kaggle v1 → v2 | Data-folder search made recursive (`/kaggle/input/**/fig1_cohorts.csv`), with a folder listing if the data are not found | Kaggle v1 failed: the dataset is mounted deeper than `/kaggle/input/<slug>/` |
| 2026-11-27 | tooling | Kaggle calls go through `kapi.py` (direct API, bearer token never printed) | The installed CLI (1.7.4.5, Python 3.9) does not support token login (401) |
