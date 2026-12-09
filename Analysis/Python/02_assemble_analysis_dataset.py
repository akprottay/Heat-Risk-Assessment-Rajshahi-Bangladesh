"""
02_assemble_analysis_dataset.py

Joins the census indicators with the Earth Engine exports and writes the analysis dataset
(Data/Excel_Sheets/Inputs/Analysis_Dataset.csv) and its data dictionary.

Usage: python Analysis/Python/02_assemble_analysis_dataset.py [--root <repository root>]
"""
import argparse, os
import pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # repository root

def main(fc):
    d = os.path.join(fc, 'Data', 'Excel_Sheets', 'Inputs'); rs = os.path.join(d, 'Earth_Engine')
    rd = lambda f: pd.read_csv(os.path.join(rs, f)).set_index('GID_4')

    bbs = pd.read_csv(os.path.join(d, 'Census_BBS2022', 'Final_Dataset_BBS2022_Rebuilt.csv')).set_index('GID_4')
    my = rd('GEE_LST_VIIRS_MultiYear_2012_2026.csv')
    v = rd('GEE_LST_VIIRS_2026.csv'); l = rd('GEE_LST_Landsat89_2026.csv'); m = rd('GEE_LST_MODIS_Terra_2026.csv')
    s2 = rd('GEE_S2_Indices_2026.csv'); bd = rd('GEE_BD_OpenBuildingsV3.csv'); hf = rd('GEE_DistToHF.csv')
    wc = rd('GEE_WorldCover2021_Shares.csv')
    for name, t in dict(VIIRS_MY=my, VIIRS=v, Landsat=l, MODIS=m, S2=s2, BD=bd, HF=hf, WC=wc).items():
        assert len(t) == 654 and t.index.is_unique and set(t.index) == set(bbs.index), name

    out = bbs.copy()
    # official district name (GADM and the census tables use 'Nawabganj')
    out['District'] = out.District.replace({'Nawabganj': 'Chapainawabganj'})
    out['Upazila'] = out.Upazila.replace({'Nawabganj Sadar': 'Chapainawabganj Sadar', 'Bogra Sadar': 'Bogura Sadar'})
    out['Union'] = out.Union.replace({'Bogra Paurashava': 'Bogura Paurashava'})
    # the GADM polygon named only 'Paurashava' in Shajahanpur is the Shajahanpur part of Bogura Paurashava
    out.loc[(out.Upazila == 'Shajahanpur') & (out.Union == 'Paurashava'), 'Union'] = 'Bogura Paurashava (Shajahanpur part)'
    # ---- hazard (VIIRS S-NPP, ~13:15 overpass, March–May) ----
    # H = mean of the five seasons 2022-2026: includes the census year,
    # ~7x more clear observations than 2026 alone, rho = 0.98 with the 2012-2026 pattern.
    H_YEARS = list(range(2022, 2027))
    area = out['Area_geom_km2']
    lst5 = my[[f'LSTd_{y}' for y in H_YEARS]].mean(axis=1)
    lst5n = my[[f'LSTn_{y}' for y in H_YEARS]].mean(axis=1)
    tbar = ((lst5 + 273.15) * area).sum() / area.sum()            # area-weighted division mean, K
    tbarn = ((lst5n + 273.15) * area).sum() / area.sum()
    out['UTFVI'] = (lst5 + 273.15 - tbar) / tbar                   # H indicator (min-max of UTFVI == min-max of LST)
    out['LST_day_C'] = lst5
    out['LST_night_C'] = lst5n
    out['UTFVI_night'] = (lst5n + 273.15 - tbarn) / tbarn
    out['nobs_VIIRS_day_2022_2026'] = my[[f'nd_{y}' for y in H_YEARS]].sum(axis=1)
    # sensitivity alternatives
    out['UTFVI_2026'] = v.UTFVI_day
    out['LST_day_2026_C'] = v.LST_day_C
    out['LST_day_2012_2026_C'] = my.LSTd_mean
    out['LST_day_2022_C'] = my.LSTd_2022
    # ---- exposure ----
    out['BD'] = bd.BD_cover_pct                    # % of unit area covered by building footprints
    out['BD_per_km2'] = bd.BD_per_km2
    out['NDBI'] = s2.NDBI
    # ---- adaptive capacity (environmental and access) ----
    out['NDVI'] = s2.NDVI
    out['MNDWI'] = s2.MNDWI
    out['NDWI'] = s2.NDWI
    out['DistToHF'] = hf.DistToHF_popw_m / 1000    # km, population-weighted (WorldPop 2020)
    out['DistToHF_area_km'] = hf.DistToHF_area_m / 1000
    # ---- cross-checks and context ----
    out['LST_Landsat_C'] = l.LST_L_C
    out['LST_MODIS_Terra_day_C'] = m.LST_day_C
    for c in ['pct_built', 'pct_tree', 'pct_crop', 'pct_water', 'pct_bare', 'pct_wetland']:
        out['WC_' + c] = wc[c]
    out['water_frac_S2'] = s2.water_frac
    # ---- diagnostics ----
    out['nobs_VIIRS_day'] = v.nobs_day
    out['nobs_VIIRS_night'] = v.nobs_night
    out['n_1km_px'] = v.n_viirs_px
    out['nobs_Landsat'] = l.nobs_L
    out['nclear_S2'] = s2.nclear_S2
    out['n_facilities_used'] = hf.n_facilities_used
    # ---- quality flags (used in sensitivity tests, not to drop units) ----
    out['flag_lowobs_VIIRS'] = (out['nobs_VIIRS_day_2022_2026'] < 50).astype(int)   # <10 clear midday obs per season on average
    out['flag_water30'] = (wc.pct_water > 30).astype(int)             # river/char unit
    out['flag_small_unit'] = (out.Area_geom_km2 < 1).astype(int)      # < one 1-km pixel
    out['flag_dense_polygon'] = (out.PD > 30000).astype(int)          # outdated small polygon (e.g. Bogra Pau.)
    out = out.reset_index()
    out.to_csv(os.path.join(d, 'Analysis_Dataset.csv'), index=False)

    dic = [
        ('GID_4', 'id', 'GADM level-4 unit ID (join key)', 'Data/GIS/boundaries/Rajshahi_UL.shp (GADM 4.1, see Analysis/Python/00a_get_boundaries.py)'),
        ('Population, Households_BBS, HHS, HQ, DT, NWR, WU, LR, FE, EP', 'S/AC', 'see Data/Excel_Sheets/Inputs/Census_BBS2022/README.md', 'BBS PHC 2022 District Reports'),
        ('PD', 'E', 'population per km2 (GIS area)', 'BBS 2022 / GIS'),
        ('UTFVI', 'H', '(Ts - Tmean)/Tmean in K; Ts = mean of the 2022-2026 March-May seasonal means of VIIRS S-NPP clear-sky day LST; Tmean = area-weighted division mean', 'NASA VNP21A1D v002'),
        ('LST_day_C / LST_night_C / UTFVI_night', 'H (check)', 'VIIRS day (~13:15) and night LST, 2022-2026 seasonal mean, deg C', 'VNP21A1D/N'),
        ('nobs_VIIRS_day_2022_2026', 'diagnostic', 'clear VIIRS day observations, 5 seasons summed', 'GEE'),
        ('UTFVI_2026 / LST_day_2026_C / LST_day_2012_2026_C / LST_day_2022_C', 'H (sensitivity)', 'single-season 2026, 15-season mean, census-year 2022', 'VNP21A1D'),
        ('BD', 'E', 'building footprint cover, % of unit area (confidence >= 0.75)', 'Google Open Buildings v3'),
        ('BD_per_km2', 'E (alt)', 'buildings per km2', 'Google Open Buildings v3'),
        ('NDBI', 'E', 'median Mar-May 2026, (B11-B8)/(B11+B8)', 'Sentinel-2 L2A + Cloud Score+'),
        ('NDVI', 'AC', 'median Mar-May 2026', 'Sentinel-2 L2A'),
        ('MNDWI / NDWI', 'AC', 'Xu 2006 / McFeeters 1996', 'Sentinel-2 L2A'),
        ('DistToHF', 'AC (inverse)', 'population-weighted straight-line distance to nearest hospital/clinic/doctor/health centre, km', 'OSM via HOT export 2026-12-01; WorldPop 2020'),
        ('DistToHF_area_km', 'AC (alt)', 'area-mean distance, km', 'same'),
        ('LST_Landsat_C', 'check', 'Landsat 8/9 ST_B10 mean, Mar-May 2026, ~10:30', 'USGS C2 L2'),
        ('LST_MODIS_Terra_day_C', 'check', 'Terra MOD11A2 day LST (overpass drifted to ~09:00; not used for H)', 'MODIS v061'),
        ('WC_*', 'context', '% unit area per ESA WorldCover 2021 class', 'ESA WorldCover v200'),
        ('nobs_*, n_1km_px, nclear_S2', 'diagnostic', 'valid observations / pixels per unit', 'GEE'),
        ('flag_lowobs_VIIRS', 'flag', 'fewer than 50 clear VIIRS day observations over 2022-2026 (<10 per season)', 'derived'),
        ('flag_water30', 'flag', 'open water > 30% of unit area (river/char)', 'derived'),
        ('flag_small_unit', 'flag', 'unit smaller than 1 km2', 'derived'),
        ('flag_dense_polygon', 'flag', 'PD > 30,000/km2 (outdated small polygon)', 'derived'),
    ]
    pd.DataFrame(dic, columns=['field', 'role', 'definition', 'source']) \
      .to_csv(os.path.join(d, 'Analysis_Dataset_Dictionary.csv'), index=False)
    print('written', out.shape)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--root', default=ROOT)
    main(ap.parse_args().root)
