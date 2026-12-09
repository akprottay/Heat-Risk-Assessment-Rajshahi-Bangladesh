// =====================================================================
// 05_Building_Density.js   — EXPOSURE (BD)
// Replaces the OSM-centroid kernel density (incomplete OSM coverage in rural
// Bangladesh). Two independent sources, both computed per union:
//   A. Google Open Buildings v3 footprints (confidence >= 0.75):
//        bld_n            building count
//        bld_area_m2      total footprint area
//        BD_per_km2       buildings per km2
//        BD_cover_pct     footprint area / union area x 100  (recommended BD)
//   B. Google Open Buildings 2.5D Temporal (YEAR_T, 4 m raster):
//        bldT_count       sum of fractional building counts
//        bldT_cover_pct   mean building presence x 100
//        bldT_height_m    mean height where a building is present
//      B is an independent check and gives a 2023 (closest to 2022 census) value.
// Run A and B as separate tasks (both are started from this script).
// =====================================================================

// ---------------- CONFIG ---------------------------------------------
var UNITS_ASSET = 'projects/YOUR_EE_PROJECT/assets/Rajshahi_UL';
var CONF_MIN    = 0.75;     // Open Buildings v3 confidence threshold (Sirko et al. 2021; ~90% precision)
var YEAR_T      = 2023;     // latest year of the temporal product
var PRESENCE_T  = 0.5;      // presence threshold for height averaging
var FOLDER      = 'Rajshahi_Heat_Risk';
var RUN_A       = false;    // footprints: DONE 2026-12-08 (GEE_BD_OpenBuildingsV3.csv) — set true only to rerun
var RUN_B       = false;    // optional temporal check + 100 m cover raster for maps
// ---------------------------------------------------------------------

var units = ee.FeatureCollection(UNITS_ASSET).select(['GID_4', 'NAME_2', 'NAME_3', 'NAME_4']);
var aoi   = units.geometry().dissolve();
Map.centerObject(aoi, 9);

// ---------- A. footprints --------------------------------------------
var ob = ee.FeatureCollection('GOOGLE/Research/open-buildings/v3/polygons')
           .filterBounds(aoi).filter(ee.Filter.gte('confidence', CONF_MIN));
Map.addLayer(ob.limit(200000), {color: 'ff0000'}, 'Open Buildings v3 (subset)', false);

var bdA = units.map(function (u) {
  var g = u.geometry();
  // a building is assigned to the union containing its centroid (no double counting)
  var b = ob.filterBounds(g).map(function (f) { return f.setGeometry(f.geometry().centroid(1)); }).filterBounds(g);
  var n = b.size();
  var a = ee.Number(b.aggregate_sum('area_in_meters'));
  var akm2 = g.area(1).divide(1e6);
  return u.set({bld_n: n, bld_area_m2: a, area_km2_geom: akm2,
                BD_per_km2: n.divide(akm2), BD_cover_pct: a.divide(akm2.multiply(1e6)).multiply(100),
                conf_min: CONF_MIN});
});
if (RUN_A) Export.table.toDrive({
  collection: bdA, description: 'GEE_BD_OpenBuildingsV3', folder: FOLDER, fileFormat: 'CSV',
  selectors: ['GID_4', 'NAME_2', 'NAME_3', 'NAME_4', 'bld_n', 'bld_area_m2', 'area_km2_geom', 'BD_per_km2', 'BD_cover_pct', 'conf_min']
});

// ---------- B. temporal raster (OPTIONAL check; light version) -------
// First version summed fractional counts at full resolution: the product is on a
// ~0.5 m grid, so that ran 12 h without finishing and the 100 m raster failed
// ("need 39893 input pixels per output pixel"). This version SAMPLES presence and
// height on a 10 m grid (1 value per 10 m cell), which estimates % cover and mean
// height well and runs in minutes. Building counts come from part A only.
if (RUN_B) {
  var tcol = ee.ImageCollection('GOOGLE/Research/open-buildings-temporal/v1')
               .filterBounds(aoi)
               .filterDate(YEAR_T + '-01-01', (YEAR_T + 1) + '-01-01');
  print('Temporal tiles:', tcol.size());
  var t = tcol.mosaic().setDefaultProjection(tcol.first().projection());
  var pres = t.select('building_presence');
  var cov  = pres.gte(PRESENCE_T).multiply(100).rename('bldT_cover_pct');
  var hgt  = t.select('building_height').updateMask(pres.gte(PRESENCE_T)).rename('bldT_height_m');
  Map.addLayer(pres.clip(aoi), {min: 0, max: 1, palette: ['black', 'ff0000']}, 'Building presence ' + YEAR_T, false);

  var bdB = cov.addBands(hgt).reduceRegions({collection: units, reducer: ee.Reducer.mean(),
                                             crs: 'EPSG:32646', scale: 10, tileScale: 16})
    .map(function (f) { return f.set('year_temporal', YEAR_T).set('presence_thresh', PRESENCE_T); });
  Export.table.toDrive({
    collection: bdB, description: 'GEE_BD_OpenBuildingsTemporal_' + YEAR_T, folder: FOLDER, fileFormat: 'CSV',
    selectors: ['GID_4', 'NAME_2', 'NAME_3', 'NAME_4', 'bldT_cover_pct', 'bldT_height_m', 'year_temporal', 'presence_thresh']
  });
  // 100 m building-cover raster for maps: 10 m sample grid -> 100 m mean (100 inputs per output)
  var cov10 = cov.reproject({crs: 'EPSG:32646', scale: 10});
  Export.image.toDrive({
    image: cov10.reduceResolution({reducer: ee.Reducer.mean(), maxPixels: 1024})
                .reproject({crs: 'EPSG:32646', scale: 100}).rename('bld_cover_pct').toFloat().clip(aoi),
    description: 'GEE_BD_cover100m_' + YEAR_T + '_raster', folder: FOLDER,
    region: aoi.bounds(), scale: 100, crs: 'EPSG:32646', maxPixels: 1e13
  });
}
