// =====================================================================
// 02_LST_Landsat89.js   — HAZARD cross-check at 30 m (100 m TIRS)
// Landsat 8 + 9 Collection 2 Level-2 surface temperature (ST_B10)
//   * Same window as the MODIS run (default 1 Mar – 31 May)
//   * QA_PIXEL mask: fill, dilated cloud, cirrus, cloud, cloud shadow, snow
//   * Mean of clear observations + clear-observation count per pixel
//   * Zonal means per union -> CSV keyed by GID_4 (used to correlate with
//     MODIS and to show the hazard ranking is not an artefact of 1 km pixels)
// =====================================================================

// ---------------- CONFIG ---------------------------------------------
var UNITS_ASSET = 'projects/YOUR_EE_PROJECT/assets/Rajshahi_UL';
var YEAR        = 2026;
var START       = YEAR + '-03-01';
var END         = YEAR + '-06-01';
var MAX_SCENE_CLOUD = 60;          // scene filter only; pixels are masked by QA_PIXEL
var FOLDER      = 'Rajshahi_Heat_Risk';
var EXPORT_TIFF = true;            // 30 m GeoTIFF (~80 MB)
// ---------------------------------------------------------------------

var units = ee.FeatureCollection(UNITS_ASSET).select(['GID_4', 'NAME_2', 'NAME_3', 'NAME_4']);
var aoi   = units.geometry().dissolve();
Map.centerObject(aoi, 8);

function prep(img) {
  var qa = img.select('QA_PIXEL');
  // bits: 0 fill, 1 dilated cloud, 2 cirrus, 3 cloud, 4 cloud shadow, 5 snow
  var bad = qa.bitwiseAnd(1 << 0).neq(0)
    .or(qa.bitwiseAnd(1 << 1).neq(0))
    .or(qa.bitwiseAnd(1 << 2).neq(0))
    .or(qa.bitwiseAnd(1 << 3).neq(0))
    .or(qa.bitwiseAnd(1 << 4).neq(0))
    .or(qa.bitwiseAnd(1 << 5).neq(0));
  var st = img.select('ST_B10').multiply(0.00341802).add(149.0)       // Kelvin
              .subtract(273.15).rename('LST_L_C');
  // drop physically implausible values (ST product edge artefacts)
  st = st.updateMask(bad.not()).updateMask(st.gt(10)).updateMask(st.lt(70));
  return st.copyProperties(img, ['system:time_start', 'SPACECRAFT_ID']);
}

var l8 = ee.ImageCollection('LANDSAT/LC08/C02/T1_L2');
var l9 = ee.ImageCollection('LANDSAT/LC09/C02/T1_L2');
var col = l8.merge(l9).filterBounds(aoi).filterDate(START, END)
            .filter(ee.Filter.lt('CLOUD_COVER', MAX_SCENE_CLOUD));
print('Landsat 8/9 scenes in window:', col.size());
print('Scenes by date:', col.aggregate_array('DATE_ACQUIRED'));

var st = col.map(prep);
var meanC = st.mean().rename('LST_L_C');
var nObs  = st.count().rename('nobs_L');
var meanK = meanC.add(273.15);
var tm = ee.Number(meanK.reduceRegion({reducer: ee.Reducer.mean(), geometry: aoi, scale: 100, maxPixels: 1e13, tileScale: 4}).values().get(0));
var utfvi = meanK.subtract(tm).divide(tm).rename('UTFVI_L');
var out = meanC.addBands(utfvi).addBands(nObs);

Map.addLayer(meanC.clip(aoi), {min: 28, max: 48, palette: ['313695','74add1','ffffbf','f46d43','a50026']}, 'Landsat LST (C)');
Map.addLayer(nObs.clip(aoi), {min: 0, max: 8, palette: ['white', 'black']}, 'Clear observations', false);

var zonal = out.reduceRegions({collection: units, reducer: ee.Reducer.mean(), scale: 30, tileScale: 8})
  .map(function (f) { return f.set('year', YEAR).set('window', START + '/' + END).set('meanLST_K_division', tm); });

Export.table.toDrive({
  collection: zonal, description: 'GEE_LST_Landsat89_' + YEAR, folder: FOLDER, fileFormat: 'CSV',
  selectors: ['GID_4', 'NAME_2', 'NAME_3', 'NAME_4', 'LST_L_C', 'UTFVI_L', 'nobs_L', 'meanLST_K_division', 'year', 'window']
});
if (EXPORT_TIFF) {
  Export.image.toDrive({
    image: out.toFloat().clip(aoi), description: 'GEE_LST_Landsat89_' + YEAR + '_raster', folder: FOLDER,
    region: aoi.bounds(), scale: 30, crs: 'EPSG:32646', maxPixels: 1e13
  });
}
