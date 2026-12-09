// =====================================================================
// 03_S2_Indices.js   — EXPOSURE (NDBI) and ADAPTIVE CAPACITY (NDVI, MNDWI/NDWI)
// Sentinel-2 L2A (COPERNICUS/S2_SR_HARMONIZED)
//   * Same hot-season window as the hazard (default 1 Mar – 31 May)
//   * Pixel-level cloud masking with Cloud Score+ (cs_cdf >= 0.60) instead of
//     a <5 % scene filter (keeps far more clear pixels, removes cloud edges)
//   * Median composite -> NDVI, NDBI, MNDWI, NDWI, plus water fraction
//   * Area-weighted zonal means per union -> CSV keyed by GID_4
//   * 20 m GeoTIFF for maps (NDBI/MNDWI use the 20 m SWIR band)
// =====================================================================

// ---------------- CONFIG ---------------------------------------------
var UNITS_ASSET = 'projects/YOUR_EE_PROJECT/assets/Rajshahi_UL';
var YEAR        = 2026;
var START       = YEAR + '-03-01';
var END         = YEAR + '-06-01';
var CS_THRESH   = 0.60;              // Cloud Score+ clear threshold (Google recommendation 0.5–0.65)
var FOLDER      = 'Rajshahi_Heat_Risk';
var EXPORT_TIFF = true;              // 4-band 20 m GeoTIFF, int16 x 10000 (~0.7 GB)
// ---------------------------------------------------------------------

var units = ee.FeatureCollection(UNITS_ASSET).select(['GID_4', 'NAME_2', 'NAME_3', 'NAME_4']);
var aoi   = units.geometry().dissolve();
Map.centerObject(aoi, 8);

var s2 = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED').filterBounds(aoi).filterDate(START, END);
var cs = ee.ImageCollection('GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED');
print('Sentinel-2 scenes in window:', s2.size());

var clear = s2.linkCollection(cs, ['cs_cdf']).map(function (img) {
  return img.updateMask(img.select('cs_cdf').gte(CS_THRESH))
            .select(['B2', 'B3', 'B4', 'B8', 'B11'])
            .copyProperties(img, ['system:time_start']);
});
var comp = clear.median();
var nClear = clear.select('B4').count().rename('nclear_S2');

var ndvi  = comp.normalizedDifference(['B8', 'B4']).rename('NDVI');
var ndbi  = comp.normalizedDifference(['B11', 'B8']).rename('NDBI');
var mndwi = comp.normalizedDifference(['B3', 'B11']).rename('MNDWI');   // Xu (2006)
var ndwi  = comp.normalizedDifference(['B3', 'B8']).rename('NDWI');     // McFeeters (1996)
var water = mndwi.gt(0).rename('water_frac');                           // share of union area that is open water
var idx = ndvi.addBands(ndbi).addBands(mndwi).addBands(ndwi).addBands(water).addBands(nClear);

Map.addLayer(comp.clip(aoi), {bands: ['B4', 'B3', 'B2'], min: 0, max: 3000}, 'S2 RGB median');
Map.addLayer(ndvi.clip(aoi), {min: -0.2, max: 0.8, palette: ['8c510a', 'f6e8c3', '5ab4ac', '01665e']}, 'NDVI');
Map.addLayer(ndbi.clip(aoi), {min: -0.4, max: 0.3, palette: ['2166ac', 'f7f7f7', 'b2182b']}, 'NDBI', false);
Map.addLayer(mndwi.clip(aoi), {min: -0.6, max: 0.6, palette: ['a6611a', 'f5f5f5', '0571b0']}, 'MNDWI', false);
Map.addLayer(nClear.clip(aoi), {min: 0, max: 20, palette: ['white', 'black']}, 'Clear observations', false);

var zonal = idx.reduceRegions({collection: units, reducer: ee.Reducer.mean(), scale: 20, crs: 'EPSG:32646', tileScale: 16})
  .map(function (f) { return f.set('year', YEAR).set('window', START + '/' + END).set('cs_thresh', CS_THRESH); });

Export.table.toDrive({
  collection: zonal, description: 'GEE_S2_Indices_' + YEAR, folder: FOLDER, fileFormat: 'CSV',
  selectors: ['GID_4', 'NAME_2', 'NAME_3', 'NAME_4', 'NDVI', 'NDBI', 'MNDWI', 'NDWI', 'water_frac', 'nclear_S2', 'year', 'window', 'cs_thresh']
});

if (EXPORT_TIFF) {
  Export.image.toDrive({
    image: ndvi.addBands(ndbi).addBands(mndwi).addBands(ndwi).multiply(10000).round().toInt16().clip(aoi),
    description: 'GEE_S2_Indices_' + YEAR + '_raster_x10000', folder: FOLDER,
    region: aoi.bounds(), scale: 20, crs: 'EPSG:32646', maxPixels: 1e13
  });
}
