# Data sources

This package contains processed minimal tables only. Original third-party raster products and raw imagery exports are not included.

## Satellite-derived Chl-a

- Provider/product: Copernicus Marine satellite ocean-colour product available through Google Earth Engine.
- GEE collection: `COPERNICUS/MARINE/SATELLITE_OCEAN_COLOR/V6`.
- Band used: `chlor_a`.
- Use in manuscript: monthly satellite-derived Chl-a screening indicator for 2003-2024.

## Stable-water mask

- Provider/product: Sentinel-2 surface reflectance.
- GEE collection identified in the processing script: `COPERNICUS/S2_SR_HARMONIZED`.
- Use in manuscript: MNDWI-based stable-water screening for candidate sampling cells.

## Sea surface temperature

- Provider/product: NOAA OISST V2.1.
- GEE collection identified in the processing script: `NOAA/CDR/OISST/V2_1`.
- Use in manuscript: monthly SST covariate.

## Precipitation

- Provider/product: GPM IMERG Monthly V07.
- GEE collection identified in the processing script: `NASA/GPM_L3/IMERG_MONTHLY_V07`.
- Use in manuscript: approximate monthly accumulated precipitation covariate.

## Air temperature and wind

- Provider/product: ERA5 reanalysis.
- GEE products identified in project files: ERA5 Daily for the earlier period and ERA5 Hourly for the 2020-2024 extension.
- Use in manuscript: monthly air temperature, 10-m wind components, and wind speed covariates.
- Note: the project includes an ERA5 Daily-to-Hourly transition assessment; machine-learning diagnostics are exploratory.

## Coastal-development proxy

- Provider/product: Global Human Settlement Layer built-surface data.
- GEE collection identified in the processing script: `JRC/GHSL/P2023A/GHS_BUILT_S`.
- Use in manuscript: built-surface share within 10-km buffers in 2000 and 2015 and 2000-2015 change.

## Products mentioned in the prompt but not found as active inputs

Dynamic World and VIIRS night-time lights were searched for in the current project scripts and manuscript-related files. They were not found as active data inputs in the processed 2003-2024 workflow and are therefore not included in this minimal dataset package.

No login credentials, private account names, raw rasters, or provider-hosted source data are included.
