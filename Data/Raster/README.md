# Raster data (Google Earth Engine exports)

The rasters behind the unit-level Earth Engine tables in `Data/Excel_Sheets/Inputs/Earth_Engine/`. They are exported by
the scripts in `Analysis/GEE/` (set `EXPORT_TIFF = true`) and clipped to Rajshahi Division. The analysis itself uses
the unit-level CSV tables, so the rasters are needed only to map or re-check the indicators.

**Where to get them.** The GeoTIFF files are larger than GitHub allows (up to 461 MB), so they are git-ignored and are
included only in the Zenodo archive of this repository.

| File | Bands | Pixel, projection | Period | Script |
|---|---|---|---|---|
| `GEE_LST_VIIRS_MultiYear_2012_2026_raster.tif` | `LSTd_mean`, `LSTn_mean` (°C, mean of the seasonal means), `n_years_day` | ~927 m, MODIS sinusoidal | March–May 2012–2026 | `01c_LST_VIIRS_MultiYear.js` |
| `GEE_LST_VIIRS_2026_raster.tif` | `LST_day_C`, `LST_night_C`, `UTFVI_day`, `UTFVI_night`, `nobs_day`, `nobs_night`, `overpass_h_day` | ~927 m, MODIS sinusoidal | March–May 2026 | `01b_LST_VIIRS_DayNight.js` |
| `GEE_LST_MODIS_Terra_2026_raster.tif` | `LST_day_C`, `LST_night_C`, `UTFVI_day`, `UTFVI_night`, `nobs_day`, `nobs_night` | ~927 m, MODIS sinusoidal | March–May 2026 | `01_LST_MODIS_DayNight.js` |
| `GEE_LST_Landsat89_2026_raster.tif` | `LST_L_C` (°C), `UTFVI_L`, `nobs_L` | 30 m, UTM 46N (EPSG:32646) | March–May 2026 | `02_LST_Landsat89.js` |
| `GEE_S2_Indices_2026_raster_x10000.tif` | `NDVI`, `NDBI`, `MNDWI`, `NDWI` (× 10,000, Int16) | 20 m, UTM 46N | March–May 2026 | `03_S2_Indices.js` |
| `GEE_WorldCover2021_raster.tif` | `Map` (ESA WorldCover classes) | ~10 m, WGS 84 | 2021 | `04_LandCover_WorldCover.js` |
| `GEE_DistToHF_raster.tif` | `dist_m`: distance to the nearest health facility (m) | 100 m, UTM 46N | OSM snapshot 1 Dec 2026 | `06_DistToHF.js` |
| `GEE_DistToHF_facilities_used.shp` (+ .shx .dbf .prj .cpg) | the 648 health facilities used for `dist_m` (points) | WGS 84 | OSM snapshot 1 Dec 2026 | `06_DistToHF.js` |

Sources and licences are listed in `docs/data_sources.md`. The hazard (UTFVI) is computed from the March–May
seasonal means of 2022–2026 in the unit-level table `GEE_LST_VIIRS_MultiYear_2012_2026.csv` (one column per season).
