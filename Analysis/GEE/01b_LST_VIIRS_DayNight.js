// =====================================================================
// 01b_LST_VIIRS_DayNight.js   — HAZARD (H), RECOMMENDED for 2026
// Why: by 2026 Terra MODIS has drifted to an ~09:00 overpass (and Aqua to
// mid/late afternoon), so a 2026 MOD11A2 "day" LST is an early-morning value
// (first run gave a division mean of 26.7 C day vs 24.1 C night for Mar–May).
// Suomi-NPP VIIRS keeps a stable ~13:30 / ~01:30 overpass, close to peak heat.
//
// Data: NASA/VIIRS/002/VNP21A1D (day) and VNP21A1N (night), daily 1 km, Kelvin
// QC kept: mandatory QA = good (bits 0-1 = 0), cloud flag = cloud-free
// (bits 4-5 = 0), LST accuracy better than 2 K (bits 14-15 >= 1)
// Outputs mirror 01_LST_MODIS_DayNight.js (same column names) + mean overpass time.
// =====================================================================

// ---------------- CONFIG ---------------------------------------------
var UNITS_ASSET = 'projects/YOUR_EE_PROJECT/assets/Rajshahi_UL';
var YEAR        = 2026;
var START       = YEAR + '-03-01';
var END         = YEAR + '-06-01';
var FOLDER      = 'Rajshahi_Heat_Risk';
var EXPORT_TIFF = true;
// ---------------------------------------------------------------------

var units = ee.FeatureCollection(UNITS_ASSET).select(['GID_4', 'NAME_2', 'NAME_3', 'NAME_4']);
var aoi   = units.geometry().dissolve();
print('Units (expect 654):', units.size());
Map.centerObject(aoi, 8);

function bitField(img, start, end) {
  var mask = 0;
  for (var i = start; i <= end; i++) { mask += Math.pow(2, i); }
  return img.bitwiseAnd(mask).rightShift(start);
}
function clean(img) {
  var qc = img.select('QC');
  var ok = bitField(qc, 0, 1).eq(0)
    .and(bitField(qc, 4, 5).eq(0))
    .and(bitField(qc, 14, 15).gte(1));
  var lst = img.select('LST_1KM').updateMask(ok);
  lst = lst.updateMask(lst.gt(250)).updateMask(lst.lt(345));   // plausible range, K
  return lst.rename('LST_K').addBands(img.select('View_Time').updateMask(lst.mask()).rename('vtime'))
            .copyProperties(img, ['system:time_start']);
}

var dayCol   = ee.ImageCollection('NASA/VIIRS/002/VNP21A1D').filterDate(START, END).filterBounds(aoi).map(clean);
var nightCol = ee.ImageCollection('NASA/VIIRS/002/VNP21A1N').filterDate(START, END).filterBounds(aoi).map(clean);
print('VIIRS daily images (day / night):', dayCol.size(), nightCol.size());

var proj   = ee.ImageCollection('NASA/VIIRS/002/VNP21A1D').first().select('LST_1KM').projection();
var dayK   = dayCol.select('LST_K').mean();
var nightK = nightCol.select('LST_K').mean();
var nDay   = dayCol.select('LST_K').count().rename('nobs_day');
var nNight = nightCol.select('LST_K').count().rename('nobs_night');
var tDay   = dayCol.select('vtime').mean().rename('overpass_h_day');

var SC = 926.625433055833;
var meanD = ee.Number(dayK.setDefaultProjection(proj).reduceRegion({reducer: ee.Reducer.mean(), geometry: aoi, crs: proj, scale: SC, maxPixels: 1e13}).values().get(0));
var meanN = ee.Number(nightK.setDefaultProjection(proj).reduceRegion({reducer: ee.Reducer.mean(), geometry: aoi, crs: proj, scale: SC, maxPixels: 1e13}).values().get(0));
print('Division mean LST day / night (C) — expect day well above night:', meanD.subtract(273.15), meanN.subtract(273.15));

var out = dayK.subtract(273.15).rename('LST_day_C')
  .addBands(nightK.subtract(273.15).rename('LST_night_C'))
  .addBands(dayK.subtract(meanD).divide(meanD).rename('UTFVI_day'))
  .addBands(nightK.subtract(meanN).divide(meanN).rename('UTFVI_night'))
  .addBands(nDay).addBands(nNight).addBands(tDay)
  .setDefaultProjection(proj);

Map.addLayer(out.select('LST_day_C').clip(aoi), {min: 34, max: 46, palette: ['313695','74add1','ffffbf','f46d43','a50026']}, 'VIIRS LST day (C)');
Map.addLayer(out.select('LST_night_C').clip(aoi), {min: 20, max: 28, palette: ['313695','74add1','ffffbf','f46d43','a50026']}, 'VIIRS LST night (C)', false);
Map.addLayer(out.select('nobs_day').clip(aoi), {min: 0, max: 40, palette: ['white', 'black']}, 'Valid day obs', false);

var zonal = out.reduceRegions({collection: units, reducer: ee.Reducer.mean(), crs: 'EPSG:32646', scale: 100, tileScale: 4});
var nPix = ee.Image.constant(1).reduceRegions({collection: units.select(['GID_4']), reducer: ee.Reducer.count().unweighted(), crs: proj, scale: SC});
var joined = ee.Join.inner().apply(zonal, nPix, ee.Filter.equals({leftField: 'GID_4', rightField: 'GID_4'}))
  .map(function (p) {
    var a = ee.Feature(p.get('primary')), b = ee.Feature(p.get('secondary'));
    return a.set('n_viirs_px', b.get('count')).set('area_km2_geom', a.geometry().area(1).divide(1e6))
            .set('year', YEAR).set('sensor', 'VIIRS_SNPP').set('window', START + '/' + END)
            .set('meanLSTd_K_division', meanD).set('meanLSTn_K_division', meanN);
  });
print('Sample row:', joined.first());

Export.table.toDrive({
  collection: joined, description: 'GEE_LST_VIIRS_' + YEAR, folder: FOLDER, fileFormat: 'CSV',
  selectors: ['GID_4', 'NAME_2', 'NAME_3', 'NAME_4', 'LST_day_C', 'LST_night_C', 'UTFVI_day', 'UTFVI_night',
              'nobs_day', 'nobs_night', 'overpass_h_day', 'n_viirs_px', 'area_km2_geom',
              'meanLSTd_K_division', 'meanLSTn_K_division', 'year', 'sensor', 'window']
});
if (EXPORT_TIFF) {
  Export.image.toDrive({
    image: out.toFloat().clip(aoi), description: 'GEE_LST_VIIRS_' + YEAR + '_raster', folder: FOLDER,
    region: aoi.bounds(), crs: 'SR-ORG:6974', scale: SC, maxPixels: 1e13
  });
}
