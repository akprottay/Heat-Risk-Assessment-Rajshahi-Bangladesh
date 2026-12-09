"""
15_gis_layers.py

Writes the results as GIS layers for QGIS or ArcGIS, on the GADM 4.1 polygons from 00a_get_boundaries.py:
  * Data/GIS/Layers/Rajshahi_Heat_Risk.gpkg - layer units (654 unions, paurashavas and city wards: indicators,
    H, E, S, AC, V, HR, rank, class, LISA cluster and p-value, hot-spot certainty), layer upazilas (population-weighted
    mean HR, Fig. 4) and layer districts (mean components, Table 8)
  * Data/GIS/Layers/Rajshahi_Heat_Risk_Units.shp - the units layer as a shapefile (field names cut to 10 characters;
    the field list is in Rajshahi_Heat_Risk_Units_fields.csv)
The polygons come from GADM, whose licence does not allow redistribution, so Data/GIS/Layers/ is git-ignored and is
not part of the archive; every reader can make it with 00a and this script. The attribute values are in
Data/Excel_Sheets/Unit_Results_654_Units.xlsx. Run after 02-13.

Usage: python Analysis/Python/15_gis_layers.py [--root <repository root>]
"""
import argparse, os
import geopandas as gpd
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # repository root


def main(root):
    X = os.path.join(root, 'Data', 'Excel_Sheets'); out = os.path.join(root, 'Data', 'GIS', 'Layers')
    os.makedirs(out, exist_ok=True)
    g = gpd.read_file(os.path.join(root, 'Data', 'GIS', 'boundaries', 'Rajshahi_UL.shp'))[['GID_4', 'geometry']]
    u = pd.read_excel(os.path.join(X, 'Unit_Results_654_Units.xlsx'), sheet_name='Unit_Results')
    units = g.merge(u, on='GID_4', how='inner', validate='1:1')
    assert len(units) == 654, len(units)
    gpkg = os.path.join(out, 'Rajshahi_Heat_Risk.gpkg')
    if os.path.exists(gpkg):
        os.remove(gpkg)
    units.to_file(gpkg, layer='units', driver='GPKG')
    # upazilas: population-weighted mean HR (Fig. 4); districts: mean components (Table 8)
    w = units.assign(_w=units.HR * units.Population)
    up = w.dissolve(by=['District', 'Upazila'], aggfunc={'_w': 'sum', 'Population': 'sum', 'GID_4': 'count'}).reset_index()
    up['HR_popw'] = up._w / up.Population
    up = up.drop(columns='_w').rename(columns={'GID_4': 'n_units'})
    up['HR_popw_rank'] = up.HR_popw.rank(ascending=False, method='min').astype(int)
    up.to_file(gpkg, layer='upazilas', driver='GPKG')
    di = units.dissolve(by='District', aggfunc={'H': 'mean', 'E': 'mean', 'S': 'mean', 'AC': 'mean', 'V': 'mean', 'HR': 'mean',
                                                'GID_4': 'count'}).reset_index().rename(columns={'GID_4': 'n_units'})
    di.to_file(gpkg, layer='districts', driver='GPKG')
    # shapefile copy of the units layer (10-character field names)
    short = {}
    for c in units.columns:
        if c == 'geometry':
            continue
        s = c[:10]; k = 1
        while s in short.values():
            s = c[:8] + f'_{k}'; k += 1
        short[c] = s
    units.rename(columns=short).to_file(os.path.join(out, 'Rajshahi_Heat_Risk_Units.shp'))
    pd.DataFrame({'field_shp': list(short.values()), 'field_full': list(short.keys())}) \
      .to_csv(os.path.join(out, 'Rajshahi_Heat_Risk_Units_fields.csv'), index=False)
    print('saved', gpkg, '(units, upazilas, districts) and the units shapefile in', out)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--root', default=ROOT)
    main(ap.parse_args().root)
