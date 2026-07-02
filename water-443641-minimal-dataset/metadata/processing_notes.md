# Processing notes

## Sampling-cell construction

The analysis uses approximately 4-km sampling cells designed to match the nominal resolution of the Copernicus Marine Chl-a product. Candidate points were generated within seven Fujian coastal bay polygons. Cells were screened using long-term valid Chl-a support and a Sentinel-2 MNDWI stable-water mask. The primary 2003-2024 analysis uses the common-cell dataset shared by the original 2003-2019 data and the 2020-2024 GEE extension.

## Monthly Chl-a extraction and aggregation

For each sampling cell and calendar month, valid positive `chlor_a` observations were log-transformed, averaged in log space, and back-transformed to produce a monthly geometric-mean Chl-a value. Cell-month records were retained when the number of valid Chl-a observation days was at least 3.

## Climatological and phenological metrics

Monthly climatology and cell-level phenological metrics were calculated from the retained cell-month records. Metrics include long-term Chl-a level, seasonal amplitude, coefficient of variation, peak month, circular peak timing, high-anomaly frequency, and related support counts.

## P90 high-anomaly definitions

High Chl-a anomalies were defined using percentile-based thresholds to account for seasonal and spatial background differences. The processed workflow compares cell-month P90, bay-month P90, and regional-month P90 definitions. The bay-month P90 definition is used as the preferred response label for monitoring-priority classification and exploratory machine-learning diagnostics.

## Monitoring-priority classification

Monitoring-priority classes combine high-anomaly frequency, seasonal variability, and data-confidence information. These classes are screening categories intended to guide field verification and monitoring design, not diagnoses of pollution, eutrophication, red tides, harmful algal blooms, or causal ecological degradation.

## Exploratory machine-learning input table

The model input table contains the bay-month P90 high-anomaly response label and predictor variables, including SST, air temperature, precipitation, 10-m wind components, wind speed, bay geometry, distance to bay mouth, stable-water fraction, built-surface proxies, month, and year. The machine-learning analysis is exploratory and should be interpreted as association diagnostics rather than causal inference or operational forecasting.

## Common-cell and all-available handling

The primary package tables use the 122 common sampling cells and 19,003 cell-month records. The all-available dataset was retained in the project for sensitivity checks but is not included as a primary data file in this minimal package to keep the GitHub release concise.
