# Minimal dataset for Water manuscript water-443641

## Dataset title

Minimal dataset for Water manuscript water-443641: satellite-derived Chl-a seasonality and screening metrics for Fujian coastal bays, China.

## Manuscript information

- Journal: Water
- Manuscript ID: water-443641
- Study region: seven coastal bays in Fujian, China
- Analysis period: January 2003 to December 2024
- Primary analysis dataset: 122 common sampling cells and 19,003 cell-month records

## Description of the study

This package contains processed minimal data supporting the main conclusions of the manuscript. The study uses monthly satellite-derived chlorophyll-a (Chl-a) as a screening-level optical indicator to characterize seasonal climatology, exploratory seasonal-rhythm regimes, high Chl-a anomaly frequency, monitoring-priority classes, and exploratory machine-learning diagnostics for Fujian coastal bays.

The package does not include original third-party raster products or raw Google Earth Engine imagery exports. The original remote-sensing and ancillary datasets remain available from their respective providers.

## Contents of the dataset

- `data/sampling_cells.csv`: retained common-cell sampling-unit attributes.
- `data/monthly_chla_summary.csv`: processed cell-month Chl-a summaries and ancillary variables.
- `data/climatology_phenology_metrics.csv`: cell-level climatological, phenological, and exploratory regime metrics.
- `data/high_anomaly_frequency.csv`: cell-level high-anomaly frequencies under three P90 definitions.
- `data/monitoring_priority_classes.csv`: cell-level monitoring-priority classes and score components.
- `data/ml_input_table.csv`: model input table used for exploratory machine-learning diagnostics.
- `code/`: selected scripts used to build and summarize the processed analysis outputs.
- `metadata/`: source-data summary, processing notes, and file manifest.

## How to cite

If you use this dataset, please cite the associated Water manuscript and this GitHub dataset repository. Update the repository URL and author information in `CITATION.cff` before public release.

## Data sources

The processed tables were derived from public satellite and ancillary datasets, including Copernicus Marine satellite ocean-colour Chl-a products, Sentinel-2 surface reflectance for stable-water screening, NOAA OISST V2.1, GPM IMERG Monthly V07, ERA5 Daily/Hourly reanalysis products, and GHSL built-surface data. See `metadata/data_sources.md` for details.

## Processing overview

Sampling cells were constructed at an approximately 4-km scale, screened by long-term Chl-a support and stable-water fraction, and aggregated to monthly geometric-mean Chl-a records. Cell-level metrics were then used to calculate climatology, phenology, P90 high-anomaly frequency, exploratory seasonal-rhythm regimes, monitoring-priority classes, and machine-learning input features.

## File description

See `DATA_DICTIONARY.md` for column-level definitions and `metadata/file_manifest.csv` for row and column counts.

## Usage notes

Satellite-derived Chl-a is treated as a screening-level optical indicator. High Chl-a values or high-anomaly classes should not be interpreted as direct evidence of pollution, eutrophication, red tides, harmful algal blooms, or causal ecological degradation without field validation.

Low-sample bays, especially Luoyuan Bay and Meizhou Bay, should be interpreted cautiously.

## License

This dataset package is released under CC BY 4.0 unless the authors choose a different license before public release. See `LICENSE`.

## Contact

Please update this section with the corresponding author's name, institution, email, and final GitHub repository URL before public release.
