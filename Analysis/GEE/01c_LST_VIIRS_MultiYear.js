// =====================================================================
// 01c_LST_VIIRS_MultiYear.js   — HAZARD stability across years
//
// Question it answers: is the 2026 hot season representative, or would the
// hottest unions be different in another year?
//
// What it does
//   * Same sensor, QC and window as 01b (VIIRS S-NPP, 1 Mar – 31 May, ~13:30)
//   * One March–May mean LST per year, START_YEAR … END_YEAR (default 2012–2026,
//     i.e. every hot season VIIRS v002 covers)
//   * Multi-year mean = average of the yearly means (each year counts equally)
//   * Per-union values for every year -> ONE wide CSV:
//       LSTd_2012 … LSTd_2026   day LST (°C) per year
//       LSTn_2012 … LSTn_2026   night LST (°C) per year
//       nd_2012  … nd_2026      clear day observations per year
//       LSTd_mean, LSTn_mean    multi-year mean (°C)
//       n_years_day             number of years with a valid day value
//   * The 2022 columns also give the census-year hazard, so a
//     separate 01b run with YEAR = 2022 is NOT needed.
// The rank comparison (each year vs 2026 vs the multi-year mean) is done in
// Python (03_Code/Python), not here.
// =====================================================================

// ---------------- CONFIG ---------------------------------------------
var UNITS_ASSET = 'projects/YOUR_EE_PROJECT/assets/Rajshahi_UL';
var START_YEAR  = 2012;     // VIIRS VNP21 v002 starts Jan 2012
var END_YEAR    = 2026;
var FOLDER      = 'Rajshahi_Heat_Risk';
var EXPORT_TIFF = true;     // multi-year mean day/night raster (1 km)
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
function clean(img) {                         // identical QC to 01b
  var qc = img.select('QC');
  var ok = bitField(qc, 0, 1).eq(0)
    .and(bitField(qc, 4, 5).eq(0))
    .and(bitField(qc, 14, 15).gte(1));
  var lst = img.select('LST_1KM').updateMask(ok);
  return lst.updateMask(lst.gt(250)).updateMask(lst.lt(345)).subtract(273.15).rename('LST')
            .copyProperties(img, ['system:time_start']);
}

var DAY   = ee.ImageCollection('NASA/VIIRS/002/VNP21A1D');
var NIGHT = ee.ImageCollection('NASA/VIIRS/002/VNP21A1N');
var proj  = DAY.first().select('LST_1KM').projection();
var SC    = 926.625433055833;

var years = [];
for (var y = START_YEAR; y <= END_YEAR; y++) { years.push(y); }

var dayBands = [], nightBands = [], nBands = [], counts = [];
years.forEach(function (y) {
  var s = y + '-03-01', e = y + '-06-01';
  var d = DAY.filterDate(s, e).filterBounds(aoi).map(clean);
  var n = NIGHT.filterDate(s, e).filterBounds(aoi).map(clean);
  dayBands.push(d.mean().rename('LSTd_' + y));
  nightBands.push(n.mean().rename('LSTn_' + y));
  nBands.push(d.count().rename('nd_' + y));
  counts.push(ee.Dictionary({year: y, day_images: d.size(), night_images: n.size()}));
});
print('Images per year (day / night):', ee.List(counts));

var dayStack   = ee.Image.cat(dayBands);
var nightStack = ee.Image.cat(nightBands);
// average of yearly means (masked years are skipped pixel by pixel)
var dayMean   = dayStack.reduce(ee.Reducer.mean()).rename('LSTd_mean');
var nightMean = nightStack.reduce(ee.Reducer.mean()).rename('LSTn_mean');
var nYears    = dayStack.reduce(ee.Reducer.count()).rename('n_years_day');

var out = dayStack.addBands(nightStack).addBands(ee.Image.cat(nBands))
                  .addBands(dayMean).addBands(nightMean).addBands(nYears)
                  .setDefaultProjection(proj);

var dm = ee.Number(dayMean.setDefaultProjection(proj).reduceRegion({reducer: ee.Reducer.mean(), geometry: aoi, crs: proj, scale: SC, maxPixels: 1e13}).get('LSTd_mean'));
print('Division mean day LST, multi-year (C):', dm);

var pal = ['313695', '74add1', 'ffffbf', 'f46d43', 'a50026'];
Map.addLayer(dayMean.clip(aoi), {min: 28, max: 40, palette: pal}, 'VIIRS day LST, ' + START_YEAR + '–' + END_YEAR + ' mean (C)');
Map.addLayer(out.select('LSTd_' + END_YEAR).clip(aoi), {min: 28, max: 40, palette: pal}, 'VIIRS day LST ' + END_YEAR + ' (C)', false);
Map.addLayer(units.style({color: '000000', fillColor: '00000000', width: 0.5}), {}, 'Unions');

var zonal = out.reduceRegions({collection: units, reducer: ee.Reducer.mean(), crs: 'EPSG:32646', scale: 100, tileScale: 8})
  .map(function (f) { return f.set('start_year', START_YEAR).set('end_year', END_YEAR); });

var cols = ['GID_4', 'NAME_2', 'NAME_3', 'NAME_4'];
years.forEach(function (y) { cols.push('LSTd_' + y); });
years.forEach(function (y) { cols.push('LSTn_' + y); });
years.forEach(function (y) { cols.push('nd_' + y); });
cols = cols.concat(['LSTd_mean', 'LSTn_mean', 'n_years_day', 'start_year', 'end_year']);

Export.table.toDrive({
  collection: zonal, description: 'GEE_LST_VIIRS_MultiYear_' + START_YEAR + '_' + END_YEAR,
  folder: FOLDER, fileFormat: 'CSV', selectors: cols
});
if (EXPORT_TIFF) {
  Export.image.toDrive({
    image: dayMean.addBands(nightMean).addBands(nYears).toFloat().clip(aoi),
    description: 'GEE_LST_VIIRS_MultiYear_' + START_YEAR + '_' + END_YEAR + '_raster', folder: FOLDER,
    region: aoi.bounds(), crs: 'SR-ORG:6974', scale: SC, maxPixels: 1e13
  });
}
print('Go to Tasks and click RUN on each export.');
