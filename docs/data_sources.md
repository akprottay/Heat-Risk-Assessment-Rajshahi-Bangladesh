# Data sources

| Dataset | Used for | Period | File in this repository | Source and licence |
|---|---|---|---|---|
| BBS Population and Housing Census 2022, District Reports (8 districts) | population, sensitivity and adaptive-capacity indicators | reference time 15 June 2022 | `Data/Excel_Sheets/Inputs/Census_BBS2022/` (parsed values, crosswalk) | Bangladesh Bureau of Statistics (2024), https://bbs.gov.bd. Public report; PDFs not included |
| GADM v4.1, levels 0, 1 and 4 | analysis units (654, key `GID_4`), maps | 2022 release | not included; `Analysis/Python/00a_get_boundaries.py` downloads it | https://gadm.org; redistribution not permitted |
| VIIRS S-NPP LST/E VNP21A1D v002 (and VNP21A1N) | hazard (UTFVI), 1 km, daily | 1 Mar–31 May, 2012–2026 | `Data/Excel_Sheets/Inputs/Earth_Engine/GEE_LST_VIIRS_*.csv` (unit means) | NASA LP DAAC, doi:10.5067/VIIRS/VNP21A1D.002; via Google Earth Engine |
| Landsat 8/9 Collection 2 Level-2 | hazard robustness test (30 m) | 1 Mar–31 May 2026 | `Data/Excel_Sheets/Inputs/Earth_Engine/GEE_LST_Landsat89_2026.csv` | USGS; via Google Earth Engine |
| MODIS Terra LST v061 | hazard comparison (overpass check) | 1 Mar–31 May 2026 | `Data/Excel_Sheets/Inputs/Earth_Engine/GEE_LST_MODIS_Terra_2026.csv` | NASA LP DAAC; via Google Earth Engine |
| Sentinel-2 L2A with Cloud Score+ | NDVI, MNDWI (adaptive capacity); NDBI (test only) | 1 Mar–31 May 2026 | `Data/Excel_Sheets/Inputs/Earth_Engine/GEE_S2_Indices_2026.csv` | ESA Copernicus; Google Cloud Score+; via Google Earth Engine |
| Google Open Buildings v3 (confidence ≥ 0.75) | building-footprint cover (exposure) | v3 | `Data/Excel_Sheets/Inputs/Earth_Engine/GEE_BD_OpenBuildingsV3.csv` | Google Research, CC BY 4.0 / ODbL |
| ESA WorldCover 2021 v200 | land-cover shares (diagnostics) | 2021 | `Data/Excel_Sheets/Inputs/Earth_Engine/GEE_WorldCover2021_Shares.csv` | ESA, CC BY 4.0 |
| OpenStreetMap health facilities (HOT export) + WorldPop 2020 | distance to health facilities (adaptive capacity) | OSM snapshot 1 Dec 2026 | `Data/Excel_Sheets/Inputs/Earth_Engine/GEE_DistToHF.csv` | © OpenStreetMap contributors, ODbL; WorldPop CC BY 4.0 |
| ERA5-Land daily maximum temperature (Open-Meteo archive) | validation | Mar–May 2026 | `Data/Excel_Sheets/Inputs/Validation/ERA5Land_OpenMeteo_Union_2026.csv` | Copernicus/ECMWF; Open-Meteo, CC BY 4.0 |
| BMD station maximum temperature (6 stations) | validation | Mar–May 2026 | `Data/Excel_Sheets/Inputs/Validation/BMD_Station_Summary_MAM2026.csv` (seasonal summary only) | Bangladesh Meteorological Department daily bulletins, https://www.bamis.gov.bd |
| Meta Relative Wealth Index | validation | – | `Data/Excel_Sheets/Inputs/Validation/RWI_Meta_Union.csv` (unit means) | Chi et al. (2022) PNAS; HDX, CC BY-NC 4.0 |
| Poverty Map of Bangladesh 2022 (upazila headcount rates) | validation | 2022 | `Data/Excel_Sheets/Inputs/Validation/PovertyMap2022_RajshahiDivision_Upazila.csv` | BBS, World Bank, WFP (2024), public report |
| Red Cross Climate Centre (2022) RCC ward lists | validation | 2010–2020 | `Data/Excel_Sheets/Inputs/Validation/RCCC2022_Rajshahi_Ward_Hotspots.csv` | Subedi et al. (2022), Red Cross Red Crescent Climate Centre, public report |
| Natural Earth 1:50m countries | inset map | – | `Data/GIS/NaturalEarth/` | public domain |
