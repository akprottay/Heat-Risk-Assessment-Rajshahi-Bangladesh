# GIS data

| Folder / file | Content | In the repository? |
|---|---|---|
| `NaturalEarth/ne_50m_admin_0_countries.geojson` | Natural Earth 1:50m countries, for the South Asia key map of Fig. 1 | yes (public domain) |
| `boundaries/` | GADM 4.1: `Rajshahi_UL.shp` (the 654 analysis units, key `GID_4`), `gadm41_BGD_0.shp`, `gadm41_BGD_1.shp` | no: made by `Analysis/Python/00a_get_boundaries.py` |
| `Layers/Rajshahi_Heat_Risk.gpkg` | results as GIS layers: `units` (654 units with every indicator, H, E, S, AC, V, HR, rank, class, LISA and hot-spot certainty), `upazilas` (population-weighted mean HR, Fig. 4), `districts` (mean components, Table 8) | no: made by `Analysis/Python/15_gis_layers.py` |
| `Layers/Rajshahi_LISA.gpkg` | LISA statistics of HR and its components by unit (written by `06_spatial_autocorrelation.py`) | no |
| `Layers/Rajshahi_Heat_Risk_Units.shp` | the `units` layer as a shapefile; full field names in `Rajshahi_Heat_Risk_Units_fields.csv` | no: made by `15_gis_layers.py` |

GADM data may be used freely for research but may not be redistributed (https://gadm.org/license.html), so the
polygons and the layers built on them are not shared here. To make them:

```
python Analysis/Python/00a_get_boundaries.py     # downloads GADM 4.1 and writes boundaries/
python Analysis/Python/15_gis_layers.py          # after the analysis (02–14): writes Layers/
```

All layers use WGS 84 (EPSG:4326). The attribute values of every unit are also in
`Data/Excel_Sheets/Unit_Results_654_Units.xlsx`, which can be joined to any copy of the GADM level-4 polygons by `GID_4`.
