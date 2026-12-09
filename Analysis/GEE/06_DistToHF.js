// =====================================================================
// 06_DistToHF.js   [version 2026-12-08b: amenity OR healthcare tag -> 648 facilities]   — ADAPTIVE CAPACITY (access to health care)
// Method notes:
//   * facilities were clipped to the AOI -> border unions measured only to
//     facilities inside the division; now facilities within 30 km OUTSIDE the
//     division are kept (edge effect removed)
//   * old script was labelled "Distance to Market" and exported at 100 m with a
//     30 km cap; now a straight-line distance surface (FeatureCollection.distance)
//     at 100 m with a 60 km search radius
//   * pharmacies (shops, no clinical care) can be excluded (default)
//   * output per union: area-mean distance AND population-weighted mean distance
//     (WorldPop 2020, 100 m) — the population-weighted value is what people
//     actually travel and is the recommended indicator
// =====================================================================

// ---------------- CONFIG ---------------------------------------------
var UNITS_ASSET = 'projects/YOUR_EE_PROJECT/assets/Rajshahi_UL';
// One or more facility assets. Best: the FULL Bangladesh HOT/OSM export, points AND
// polygons (hospitals are often mapped as building polygons), not the 554-point
// Rajshahi-only file. Polygons are converted to centroids below.
var FAC_ASSETS  = ['projects/YOUR_EE_PROJECT/assets/BGD_HF_points',      // oex/HOT export, snapshot 2026-12-01 (7,465 points)
                   'projects/YOUR_EE_PROJECT/assets/BGD_HF_polygons'];    // same export (764 polygons -> centroids)
// old provisional run: ['projects/YOUR_EE_PROJECT/assets/HotOSM_BGD_Health_Facilities_OSM'] (554 points, division only)
var TYPE_FIELD  = 'amenity';                                   // OSM tag used for filtering
var KEEP_TYPES  = ['hospital', 'clinic', 'doctors'];           // amenity tag; add 'pharmacy','dentist' to reproduce the old run
var KEEP_HC     = ['hospital', 'clinic', 'doctor', 'centre'];  // healthcare tag, for facilities with no amenity tag
                                                               // (adds union health sub-centres etc.); [] to switch off
var BUFFER_M    = 30000;                                       // keep facilities up to 30 km outside the division
var SEARCH_M    = 60000;
var POP_YEAR    = 2020;                                        // WorldPop GP 100 m (latest year in GEE)
var FOLDER      = 'Rajshahi_Heat_Risk';
// ---------------------------------------------------------------------

var units = ee.FeatureCollection(UNITS_ASSET).select(['GID_4', 'NAME_2', 'NAME_3', 'NAME_4']);
var aoi   = units.geometry().dissolve();
var zone  = aoi.buffer(BUFFER_M, 100);
Map.centerObject(aoi, 8);

var fac = ee.FeatureCollection(FAC_ASSETS[0]);
for (var k = 1; k < FAC_ASSETS.length; k++) { fac = fac.merge(ee.FeatureCollection(FAC_ASSETS[k])); }
fac = fac.map(function (f) { return f.setGeometry(f.geometry().centroid(1)); })
  .filterBounds(zone);
print('Facilities in division + buffer, by type:', fac.aggregate_histogram(TYPE_FIELD));
if (KEEP_TYPES.length > 0) {
  var byAmenity = ee.Filter.inList(TYPE_FIELD, KEEP_TYPES);
  fac = KEEP_HC.length > 0
    ? fac.filter(ee.Filter.or(byAmenity, ee.Filter.and(ee.Filter.inList('healthcare', KEEP_HC), ee.Filter.inList(TYPE_FIELD, ['pharmacy', 'dentist']).not())))
    : fac.filter(byAmenity);
}
print('Facilities used (expect 648 with the full BGD export):', fac.size());

var dist = fac.distance({searchRadius: SEARCH_M, maxError: 50}).rename('dist_m')
              .reproject({crs: 'EPSG:32646', scale: 100});
Map.addLayer(dist.clip(aoi), {min: 0, max: 15000, palette: ['1a9850', 'fee08b', 'd73027']}, 'Distance to facility (m)');
Map.addLayer(fac, {color: '000000'}, 'Facilities');

var pop = ee.ImageCollection('WorldPop/GP/100m/pop')
            .filter(ee.Filter.eq('country', 'BGD')).filter(ee.Filter.eq('year', POP_YEAR)).first()
            .rename('pop');
var stack = dist.addBands(dist.multiply(pop).rename('distxpop')).addBands(pop);

var z = stack.reduceRegions({collection: units, reducer: ee.Reducer.mean().combine(ee.Reducer.sum(), null, true),
                             crs: 'EPSG:32646', scale: 100, tileScale: 8})
  .map(function (f) {
    var pw = ee.Algorithms.If(ee.Number(f.get('pop_sum')).gt(0),
                              ee.Number(f.get('distxpop_sum')).divide(f.get('pop_sum')), f.get('dist_m_mean'));
    return f.set({DistToHF_area_m: f.get('dist_m_mean'), DistToHF_popw_m: pw,
                  worldpop_sum: f.get('pop_sum'), n_facilities_used: fac.size(),
                  types_used: KEEP_TYPES.join('|')});
  });
Export.table.toDrive({
  collection: z, description: 'GEE_DistToHF', folder: FOLDER, fileFormat: 'CSV',
  selectors: ['GID_4', 'NAME_2', 'NAME_3', 'NAME_4', 'DistToHF_area_m', 'DistToHF_popw_m', 'worldpop_sum', 'n_facilities_used', 'types_used']
});
Export.image.toDrive({
  image: dist.toFloat().clip(aoi), description: 'GEE_DistToHF_raster', folder: FOLDER,
  region: aoi.bounds(), scale: 100, crs: 'EPSG:32646', maxPixels: 1e13
});
// facilities actually used (for the methods table / map)
Export.table.toDrive({collection: fac, description: 'GEE_DistToHF_facilities_used', folder: FOLDER, fileFormat: 'SHP'});
