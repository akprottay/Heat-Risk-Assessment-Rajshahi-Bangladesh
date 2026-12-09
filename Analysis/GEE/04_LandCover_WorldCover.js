// =====================================================================
// 04_LandCover_WorldCover.js   — context, masking and validation layer
// ESA WorldCover 10 m v200 (2021): share of each union's area in each class
//   * built-up share = independent check on NDBI / building density
//   * water share    = identifies river/char unions (cool water pixels
//                      depress mean LST; this is tested in the analysis)
// Output: CSV keyed by GID_4 with % area per class; 10 m class GeoTIFF
// =====================================================================

// ---------------- CONFIG ---------------------------------------------
var UNITS_ASSET = 'projects/YOUR_EE_PROJECT/assets/Rajshahi_UL';
var FOLDER      = 'Rajshahi_Heat_Risk';
var EXPORT_TIFF = true;           // uint8 10 m (~300 MB)
// ---------------------------------------------------------------------

var units = ee.FeatureCollection(UNITS_ASSET).select(['GID_4', 'NAME_2', 'NAME_3', 'NAME_4']);
var aoi   = units.geometry().dissolve();
Map.centerObject(aoi, 8);

var wc = ee.ImageCollection('ESA/WorldCover/v200').first().select('Map');
var classes = {10: 'tree', 20: 'shrub', 30: 'grass', 40: 'crop', 50: 'built', 60: 'bare',
               70: 'snow', 80: 'water', 90: 'wetland', 95: 'mangrove', 100: 'moss'};
var keep = [10, 20, 30, 40, 50, 60, 80, 90];
var bands = keep.map(function (c) { return wc.eq(c).multiply(100).rename('pct_' + classes[c]); });
var shares = ee.Image.cat(bands);

Map.addLayer(wc.clip(aoi), {}, 'WorldCover 2021');

var zonal = shares.reduceRegions({collection: units, reducer: ee.Reducer.mean(), scale: 10, tileScale: 16});
Export.table.toDrive({
  collection: zonal, description: 'GEE_WorldCover2021_Shares', folder: FOLDER, fileFormat: 'CSV',
  selectors: ['GID_4', 'NAME_2', 'NAME_3', 'NAME_4'].concat(keep.map(function (c) { return 'pct_' + classes[c]; }))
});
if (EXPORT_TIFF) {
  Export.image.toDrive({
    image: wc.toUint8().clip(aoi), description: 'GEE_WorldCover2021_raster', folder: FOLDER,
    region: aoi.bounds(), scale: 10, crs: 'EPSG:4326', maxPixels: 1e13
  });
}
