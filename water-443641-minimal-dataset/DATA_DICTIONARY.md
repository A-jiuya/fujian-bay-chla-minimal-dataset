# Data dictionary

## `data/sampling_cells.csv`

- Rows: 122
- Columns: 16

| Column | Meaning / units / possible values |
| --- | --- |
| `analysis_cell_set` | Dataset role; common_cell_2003_2024 indicates cells shared by the 2003-2019 source data and 2020-2024 GEE extension. |
| `cell_id` | Unique sampling-cell identifier built from bay ID and cell-centre coordinates. |
| `bay_id` | Short bay identifier. Values: DSB, LYB, MZB, QZB, SSB, XHB, XMB. |
| `bay_name` | English bay name. |
| `bay_name_cn` | Chinese bay name. |
| `lon` | Longitude of sampling-cell centre in decimal degrees east. |
| `lat` | Latitude of sampling-cell centre in decimal degrees north. |
| `chl_a_baseline` | Long-term geometric-mean Chl-a baseline used during cell construction, mg m^-3. |
| `n_valid_chla_days_total` | Total valid Chl-a observation count used during sampling-cell screening. |
| `water_fraction_2km` | Stable-water fraction within the 2-km footprint buffer, unitless proportion. |
| `footprint_radius_m` | Approximate sampling-cell footprint radius, metres. |
| `bay_area_km2` | Bay polygon area, square kilometres. |
| `dist_to_mouth_km` | Distance from sampling-cell centre to the assigned bay-mouth point, kilometres. |
| `built_share_pct_2000_10km` | GHSL built-surface share within 10-km buffer in 2000, percent. |
| `built_share_pct_2015_10km` | GHSL built-surface share within 10-km buffer in 2015, percent. |
| `built_growth_pp_2000_2015_10km` | Change in built-surface share from 2000 to 2015, percentage points. |

## `data/monthly_chla_summary.csv`

- Rows: 19,003
- Columns: 27

| Column | Meaning / units / possible values |
| --- | --- |
| `analysis_cell_set` | Dataset role; common_cell_2003_2024 indicates cells shared by the 2003-2019 source data and 2020-2024 GEE extension. |
| `cell_id` | Unique sampling-cell identifier built from bay ID and cell-centre coordinates. |
| `bay_id` | Short bay identifier. Values: DSB, LYB, MZB, QZB, SSB, XHB, XMB. |
| `bay_name` | English bay name. |
| `bay_name_cn` | Chinese bay name. |
| `lon` | Longitude of sampling-cell centre in decimal degrees east. |
| `lat` | Latitude of sampling-cell centre in decimal degrees north. |
| `year` | Calendar year. |
| `month` | Calendar month, 1-12. |
| `date` | Month-start date for a cell-month record. |
| `chl_a_geo_mean` | Monthly geometric-mean satellite-derived Chl-a, mg m^-3. |
| `log_chla` | Natural logarithm of chl_a_geo_mean. |
| `n_chl_days` | Number of valid positive Chl-a observation days contributing to the monthly aggregate. |
| `days_in_month` | Number of days in the calendar month. |
| `sst_c` | Monthly mean sea surface temperature from NOAA OISST, degrees Celsius. |
| `air_temp_c` | Monthly mean 2-m air temperature from ERA5, degrees Celsius. |
| `precip_mm` | Approximate monthly accumulated precipitation from GPM IMERG, millimetres. |
| `u10_ms` | Monthly mean 10-m eastward wind component from ERA5, m s^-1. |
| `v10_ms` | Monthly mean 10-m northward wind component from ERA5, m s^-1. |
| `wind_speed_ms` | Monthly mean 10-m wind speed magnitude from ERA5 components, m s^-1. |
| `dist_to_mouth_km` | Distance from sampling-cell centre to the assigned bay-mouth point, kilometres. |
| `bay_area_km2` | Bay polygon area, square kilometres. |
| `water_fraction_2km` | Stable-water fraction within the 2-km footprint buffer, unitless proportion. |
| `built_share_pct_2000_10km` | GHSL built-surface share within 10-km buffer in 2000, percent. |
| `built_share_pct_2015_10km` | GHSL built-surface share within 10-km buffer in 2015, percent. |
| `built_growth_pp_2000_2015_10km` | Change in built-surface share from 2000 to 2015, percentage points. |
| `source_file` | Name of the processed source CSV used to assemble the cell-month record. |

## `data/climatology_phenology_metrics.csv`

- Rows: 122
- Columns: 37

| Column | Meaning / units / possible values |
| --- | --- |
| `analysis_cell_set` | Dataset role; common_cell_2003_2024 indicates cells shared by the 2003-2019 source data and 2020-2024 GEE extension. |
| `cell_id` | Unique sampling-cell identifier built from bay ID and cell-centre coordinates. |
| `bay_id` | Short bay identifier. Values: DSB, LYB, MZB, QZB, SSB, XHB, XMB. |
| `bay_name` | English bay name. |
| `bay_name_cn` | Chinese bay name. |
| `lon` | Longitude of sampling-cell centre in decimal degrees east. |
| `lat` | Latitude of sampling-cell centre in decimal degrees north. |
| `n_obs` | Number of valid cell-month records used for the metric. |
| `n_years` | Number of years represented by valid records. |
| `n_months_observed` | Number of calendar months with at least one valid record. |
| `long_term_chla_geo_mean` | Long-term geometric mean of monthly Chl-a, mg m^-3. |
| `long_term_chla_median` | Long-term median of monthly Chl-a, mg m^-3. |
| `seasonal_amplitude` | Difference between maximum and minimum monthly climatological Chl-a, mg m^-3. |
| `seasonal_amplitude_log_chla` | Seasonal amplitude calculated on log-transformed Chl-a. |
| `cv` | Coefficient of variation of monthly Chl-a. |
| `coefficient_of_variation` | Coefficient of variation of monthly Chl-a; duplicate descriptive alias for cv. |
| `peak_month` | Calendar month with peak climatological Chl-a. |
| `circular_peak_time` | Circular representation of peak month with January/December continuity. |
| `peak_month_sin` | Sine component of peak-month circular encoding. |
| `peak_month_cos` | Cosine component of peak-month circular encoding. |
| `hafreq` | High-anomaly frequency under the preferred bay-month P90 definition. |
| `high_anomaly_frequency` | High-anomaly frequency under the preferred bay-month P90 definition. |
| `n_high_anomaly_baymonth` | Count of high-anomaly cell-month records under the bay-month P90 definition. |
| `trend_slope_annual_log_chla` | Exploratory annual trend slope of log Chl-a. |
| `dist_to_mouth_km` | Distance from sampling-cell centre to the assigned bay-mouth point, kilometres. |
| `bay_area_km2` | Bay polygon area, square kilometres. |
| `water_fraction_2km` | Stable-water fraction within the 2-km footprint buffer, unitless proportion. |
| `built_share_pct_2000_10km` | GHSL built-surface share within 10-km buffer in 2000, percent. |
| `built_share_pct_2015_10km` | GHSL built-surface share within 10-km buffer in 2015, percent. |
| `built_growth_pp_2000_2015_10km` | Change in built-surface share from 2000 to 2015, percentage points. |
| `cluster_raw` | Raw K-means cluster identifier. |
| `regime` | Exploratory seasonal-rhythm regime. Values: C0, C1, C2, C3. |
| `reg_nm` | Descriptive name of the exploratory seasonal-rhythm regime. |
| `cluster_method` | Clustering method used for regime assignment. |
| `cluster_k` | Number of clusters used in the selected regime solution. |
| `cluster_silhouette_k4` | Silhouette score for the selected four-regime K-means solution. |
| `conf` | Data-confidence descriptor used in regime or priority summaries. |

## `data/high_anomaly_frequency.csv`

- Rows: 122
- Columns: 11

| Column | Meaning / units / possible values |
| --- | --- |
| `analysis_cell_set` | Dataset role; common_cell_2003_2024 indicates cells shared by the 2003-2019 source data and 2020-2024 GEE extension. |
| `cell_id` | Unique sampling-cell identifier built from bay ID and cell-centre coordinates. |
| `bay_id` | Short bay identifier. Values: DSB, LYB, MZB, QZB, SSB, XHB, XMB. |
| `bay_name` | English bay name. |
| `bay_name_cn` | Chinese bay name. |
| `lon` | Longitude of sampling-cell centre in decimal degrees east. |
| `lat` | Latitude of sampling-cell centre in decimal degrees north. |
| `cell_month` | High-anomaly frequency under the cell-month P90 definition. |
| `bay_month` | High-anomaly frequency under the bay-month P90 definition. |
| `regional_month` | High-anomaly frequency under the regional-month P90 definition. |
| `definition_spread` | Range of high-anomaly frequency across the three P90 definitions. |

## `data/monitoring_priority_classes.csv`

- Rows: 122
- Columns: 26

| Column | Meaning / units / possible values |
| --- | --- |
| `analysis_cell_set` | Dataset role; common_cell_2003_2024 indicates cells shared by the 2003-2019 source data and 2020-2024 GEE extension. |
| `cell_id` | Unique sampling-cell identifier built from bay ID and cell-centre coordinates. |
| `bay_id` | Short bay identifier. Values: DSB, LYB, MZB, QZB, SSB, XHB, XMB. |
| `bay_name` | English bay name. |
| `bay_name_cn` | Chinese bay name. |
| `lon` | Longitude of sampling-cell centre in decimal degrees east. |
| `lat` | Latitude of sampling-cell centre in decimal degrees north. |
| `regime` | Exploratory seasonal-rhythm regime. Values: C0, C1, C2, C3. |
| `reg_nm` | Descriptive name of the exploratory seasonal-rhythm regime. |
| `amp` | Seasonal Chl-a amplitude used in monitoring-priority scoring, mg m^-3. |
| `seasonal_amplitude_log_chla` | Seasonal amplitude calculated on log-transformed Chl-a. |
| `cv` | Coefficient of variation of monthly Chl-a. |
| `peak_m` | Calendar month with peak climatological Chl-a. |
| `circular_peak_time` | Circular representation of peak month with January/December continuity. |
| `hafreq` | High-anomaly frequency under the preferred bay-month P90 definition. |
| `n_obs` | Number of valid cell-month records used for the metric. |
| `conf` | Data-confidence descriptor used in regime or priority summaries. |
| `data_conf` | Numeric data-confidence score used in monitoring-priority classification. |
| `low_conf` | Binary flag indicating low-confidence sampling support. |
| `prio_cls` | Monitoring-priority class. Values: High priority, Low priority, Low-confidence, Moderate priority. |
| `prio_rnk` | Ordinal monitoring-priority rank. |
| `prio_scr` | Composite monitoring-priority score used for screening. |
| `freq_component` | Frequency component of monitoring-priority score. |
| `amp_component` | Amplitude component of monitoring-priority score. |
| `cv_component` | Coefficient-of-variation component of monitoring-priority score. |
| `bay_cell_count` | Number of retained common cells in the corresponding bay. |

## `data/ml_input_table.csv`

- Rows: 19,003
- Columns: 29

| Column | Meaning / units / possible values |
| --- | --- |
| `analysis_cell_set` | Dataset role; common_cell_2003_2024 indicates cells shared by the 2003-2019 source data and 2020-2024 GEE extension. |
| `cell_id` | Unique sampling-cell identifier built from bay ID and cell-centre coordinates. |
| `bay_id` | Short bay identifier. Values: DSB, LYB, MZB, QZB, SSB, XHB, XMB. |
| `bay_name` | English bay name. |
| `bay_name_cn` | Chinese bay name. |
| `lon` | Longitude of sampling-cell centre in decimal degrees east. |
| `lat` | Latitude of sampling-cell centre in decimal degrees north. |
| `year` | Calendar year. |
| `month` | Calendar month, 1-12. |
| `date` | Month-start date for a cell-month record. |
| `chl_a_geo_mean` | Monthly geometric-mean satellite-derived Chl-a, mg m^-3. |
| `log_chla` | Natural logarithm of chl_a_geo_mean. |
| `n_chl_days` | Number of valid positive Chl-a observation days contributing to the monthly aggregate. |
| `sst_c` | Monthly mean sea surface temperature from NOAA OISST, degrees Celsius. |
| `air_temp_c` | Monthly mean 2-m air temperature from ERA5, degrees Celsius. |
| `precip_mm` | Approximate monthly accumulated precipitation from GPM IMERG, millimetres. |
| `u10_ms` | Monthly mean 10-m eastward wind component from ERA5, m s^-1. |
| `v10_ms` | Monthly mean 10-m northward wind component from ERA5, m s^-1. |
| `wind_speed_ms` | Monthly mean 10-m wind speed magnitude from ERA5 components, m s^-1. |
| `dist_to_mouth_km` | Distance from sampling-cell centre to the assigned bay-mouth point, kilometres. |
| `bay_area_km2` | Bay polygon area, square kilometres. |
| `water_fraction_2km` | Stable-water fraction within the 2-km footprint buffer, unitless proportion. |
| `built_share_pct_2000_10km` | GHSL built-surface share within 10-km buffer in 2000, percent. |
| `built_share_pct_2015_10km` | GHSL built-surface share within 10-km buffer in 2015, percent. |
| `built_growth_pp_2000_2015_10km` | Change in built-surface share from 2000 to 2015, percentage points. |
| `high_anomaly_baymonth` | Binary response label for exploratory ML; 1 indicates bay-month P90 high anomaly. |
| `high_anomaly_cell_month` | Binary label under cell-month P90 definition. |
| `high_anomaly_bay_month` | Binary label under bay-month P90 definition. |
| `high_anomaly_regional_month` | Binary label under regional-month P90 definition. |
