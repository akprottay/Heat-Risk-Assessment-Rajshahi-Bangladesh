// =====================================================================
// 01_LST_MODIS_DayNight.js   — HAZARD (H)
// Heat Risk Assessment, Rajshahi Division
//
// What it does
//   * MODIS 8-day LST (MOD11A2 Terra and/or MYD11A2 Aqua, v061), day AND night
//   * Pre-monsoon hot season window (default 1 Mar – 31 May)
//   * Quality filter: QC mandatory flag = good/other-quality AND LST error <= 2 K
//   * Mean of valid observations + number of valid observations per pixel
//   * UTFVI = (Ts - Tmean) / Tmean, Tmean = division-wide mean (Kelvin)
//   * Area-weighted zonal means per union (resampled to 100 m so that every
//     union, even <1 km2 wards, gets a value) -> CSV keyed by GID_4
//   * Number of 1-km MODIS pixel centres inside each union (for reporting)
//   * GeoTIFFs for maps
// =====================================================================

// ---------------- CONFIG (edit here only) ----------------------------
var UNITS_ASSET = 'projects/YOUR_EE_PROJECT/assets/Rajshahi_UL';   // upload Data/GIS/boundaries/Rajshahi_UL.shp (from Analysis/Python/00a_get_boundaries.py) (keeps GID_4)
var YEAR        = 2026;                                      // 2026 main run; 2022 = census-year check
var START       = YEAR + '-03-01';
var END         = YEAR + '-06-01';                           // end date is exclusive -> 31 May
var SENSOR      = 'Terra';                                   // 'Terra' (10:30/22:30), 'Aqua' (13:30/01:30) or 'Both'
var FOLDER      = 'Rajshahi_Heat_Risk';
var EXPORT_TIFF = true;
// ---------------------------------------------------------------------

var units = ee.FeatureCollection(UNITS_ASSET).select(['GID_4', 'NAME_2', 'NAME_3', 'NAME_4']);
var aoi   = units.geometry().dissolve();
print('Units (expect 654):', units.size());
Map.centerObject(aoi, 8);

// --- collections ---
var terra = ee.ImageCollection('MODIS/061/MOD11A2');
var aqua  = ee.ImageCollection('MODIS/061/MYD11A2');
var col = SENSOR === 'Terra' ? terra : (SENSOR === 'Aqua' ? aqua : terra.merge(aqua));
col = col.filterDate(START, END).filterBounds(aoi);
print('MODIS 8-day images in window:', col.size());

// --- QC: bits 0-1 mandatory QA (0 good, 1 other quality), bits 6-7 LST error (0 <=1K, 1 <=2K)
function bitField(img, start, end) {
  var mask = 0;
  for (var i = start; i <= end; i++) { mask += Math.pow(2, i); }
  return img.bitwiseAnd(mask).rightShift(start);
}
function maskLST(img) {
  var qd = img.select('QC_Day'), qn = img.select('QC_Night');
  var okD = bitField(qd, 0, 1).lte(1).and(bitField(qd, 6, 7).lte(1));
  var okN = bitField(qn, 0, 1).lte(1).and(bitField(qn, 6, 7).lte(1));
  var day   = img.select('LST_Day_1km').multiply(0.02).updateMask(okD).rename('LSTd_K');
  var night = img.select('LST_Night_1km').multiply(0.02).updateMask(okN).rename('LSTn_K');
  return day.addBands(night).copyProperties(img, ['system:time_start']);
}
var lst = col.map(maskLST);
var modisProj = terra.first().select('LST_Day_1km').projection();
var MODIS_CRS = 'SR-ORG:6974';          // MODIS sinusoidal
var MODIS_SCALE = 926.625433055833;     // 1 km MODIS grid (m)

var dayK   = lst.select('LSTd_K').mean();
var nightK = lst.select('LSTn_K').mean();
var nDay   = lst.select('LSTd_K').count().rename('nobs_day');
var nNight = lst.select('LSTn_K').count().rename('nobs_night');

// --- UTFVI relative to the division-wide mean (Kelvin)
var meanD = ee.Number(dayK.reduceRegion({reducer: ee.Reducer.mean(), geometry: aoi, crs: MODIS_CRS, scale: MODIS_SCALE, maxPixels: 1e13}).get('LSTd_K'));
var meanN = ee.Number(nightK.reduceRegion({reducer: ee.Reducer.mean(), geometry: aoi, crs: MODIS_CRS, scale: MODIS_SCALE, maxPixels: 1e13}).get('LSTn_K'));
print('Division mean LST day / night (K):', meanD, meanN);
var utfviD = dayK.subtract(meanD).divide(meanD).rename('UTFVI_day');
var utfviN = nightK.subtract(meanN).divide(meanN).rename('UTFVI_night');

var out = dayK.subtract(273.15).rename('LST_day_C')
  .addBands(nightK.subtract(273.15).rename('LST_night_C'))
  .addBands(utfviD).addBands(utfviN)
  .addBands(nDay).addBands(nNight)
  .setDefaultProjection(modisProj);

Map.addLayer(out.select('LST_day_C').clip(aoi), {min: 30, max: 45, palette: ['313695','74add1','ffffbf','f46d43','a50026']}, 'LST day (C)');
Map.addLayer(out.select('LST_night_C').clip(aoi), {min: 18, max: 28, palette: ['313695','74add1','ffffbf','f46d43','a50026']}, 'LST night (C)', false);
Map.addLayer(units.style({color: '000000', fillColor: '00000000', width: 0.5}), {}, 'Unions');

// --- zonal statistics (area-weighted: 1 km pixels read on a 100 m grid)
var zonal = out.reduceRegions({
  collection: units,
  reducer: ee.Reducer.mean(),
  crs: 'EPSG:32646', scale: 100, tileScale: 4
});
// number of MODIS pixel centres inside each union (native 1 km grid, unweighted)
var nPix = ee.Image.constant(1).rename('n_modis_px').reduceRegions({
  collection: units.select(['GID_4']), reducer: ee.Reducer.count().unweighted(), crs: MODIS_CRS, scale: MODIS_SCALE
});
var joined = ee.Join.inner().apply(zonal, nPix, ee.Filter.equals({leftField: 'GID_4', rightField: 'GID_4'}))
  .map(function (p) {
    var a = ee.Feature(p.get('primary')), b = ee.Feature(p.get('secondary'));
    return a.set('n_modis_px', b.get('count'))
            .set('area_km2_geom', a.geometry().area(1).divide(1e6))
            .set('year', YEAR).set('sensor', SENSOR).set('window', START + '/' + END)
            .set('meanLSTd_K_division', meanD).set('meanLSTn_K_division', meanN);
  });
print('Sample row:', joined.first());

Export.table.toDrive({
  collection: joined, description: 'GEE_LST_MODIS_' + SENSOR + '_' + YEAR,
  folder: FOLDER, fileFormat: 'CSV',
  selectors: ['GID_4', 'NAME_2', 'NAME_3', 'NAME_4', 'LST_day_C', 'LST_night_C', 'UTFVI_day', 'UTFVI_night',
              'nobs_day', 'nobs_night', 'n_modis_px', 'area_km2_geom', 'meanLSTd_K_division', 'meanLSTn_K_division',
              'year', 'sensor', 'window']
});

if (EXPORT_TIFF) {
  Export.image.toDrive({
    image: out.select(['LST_day_C', 'LST_night_C', 'UTFVI_day', 'UTFVI_night', 'nobs_day', 'nobs_night']).toFloat().clip(aoi),
    description: 'GEE_LST_MODIS_' + SENSOR + '_' + YEAR + '_raster', folder: FOLDER,
    region: aoi.bounds(), crs: MODIS_CRS, scale: MODIS_SCALE,
    maxPixels: 1e13
  });
}
print('Go to Tasks and click RUN on each export.');
