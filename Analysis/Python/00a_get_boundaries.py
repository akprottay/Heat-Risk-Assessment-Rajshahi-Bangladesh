"""
00a_get_boundaries.py

Downloads the GADM 4.1 boundaries of Bangladesh and writes the files the analysis needs to Data/GIS/boundaries/:
  * Rajshahi_UL.shp  - the 654 level-4 units of Rajshahi Division (unions, paurashavas and city wards), key GID_4
  * gadm41_BGD_0.shp, gadm41_BGD_1.shp - country and divisions (inset of Fig. 1)
GADM data may not be redistributed, so they are not included in this repository (the folder is git-ignored);
see https://gadm.org/license.html.
The script checks that the 654 GID_4 codes match the analysis dataset.

Usage: python Analysis/Python/00a_get_boundaries.py [--root <repository root>]
"""
import argparse, io, os, urllib.request, zipfile
import geopandas as gpd
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # repository root
URL = 'https://geodata.ucdavis.edu/gadm/gadm4.1/shp/gadm41_BGD_shp.zip'


def main(root):
    out = os.path.join(root, 'Data', 'GIS', 'boundaries'); os.makedirs(out, exist_ok=True)
    tmp = os.path.join(out, '_gadm41_BGD_shp')
    if not os.path.exists(tmp):
        print('downloading', URL)
        with urllib.request.urlopen(URL, timeout=300) as r:
            zipfile.ZipFile(io.BytesIO(r.read())).extractall(tmp)
    for lv in (0, 1):
        gpd.read_file(os.path.join(tmp, f'gadm41_BGD_{lv}.shp')).to_file(os.path.join(out, f'gadm41_BGD_{lv}.shp'))
    g4 = gpd.read_file(os.path.join(tmp, 'gadm41_BGD_4.shp'))
    keep = ['GID_4', 'GID_0', 'COUNTRY', 'GID_1', 'NAME_1', 'GID_2', 'NAME_2', 'GID_3', 'NAME_3', 'NAME_4', 'VARNAME_4',
            'TYPE_4', 'ENGTYPE_4', 'CC_4', 'geometry']
    raj = g4[g4.NAME_1 == 'Rajshahi'][keep].reset_index(drop=True)
    raj.to_file(os.path.join(out, 'Rajshahi_UL.shp'))
    ids = set(pd.read_csv(os.path.join(root, 'Data', 'Excel_Sheets', 'Inputs', 'Analysis_Dataset.csv')).GID_4)
    print(f'Rajshahi Division: {len(raj)} units; GID_4 match with the analysis dataset: {set(raj.GID_4) == ids}')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--root', default=ROOT)
    main(ap.parse_args().root)
