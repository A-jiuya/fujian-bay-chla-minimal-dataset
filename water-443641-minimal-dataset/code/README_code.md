# Code notes

This folder contains selected scripts copied from the local analysis project to document how the processed tables were generated.

Included scripts:

- `01_merge_and_qc_2003_2024.py`: merge old 2003-2019 records and 2020-2024 GEE exports; perform dataset QC and create common-cell/all-available datasets.
- `02_chla_phenology_anomaly_priority_2003_2024.py`: calculate phenology metrics, P90 anomaly labels, seasonal regimes, and monitoring-priority classes.
- `03_ml_diagnostics_2003_2024.py`: run exploratory machine-learning diagnostics and ERA5 transition sensitivity checks.
- `04_make_publication_figures_2003_2024.py`: generate publication-facing figures and summary reports from processed tables.
- `05_topjournal_extra_outputs_2003_2024.py`: generate additional audit, stability, and top-journal-style supporting outputs.
- `requirements.txt`: Python package requirements from the analysis project.

The scripts are provided for transparency. They may require the original local project structure and processed GEE CSV exports to rerun exactly. Raw third-party raster products and provider-hosted data are not included in this minimal dataset package.
