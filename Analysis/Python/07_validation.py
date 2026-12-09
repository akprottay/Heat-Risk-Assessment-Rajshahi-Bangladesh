"""
07_validation.py

Comparison with independent data (poverty map, Relative Wealth Index, ERA5-Land, BMD stations, Red Cross RCC ward
lists). None of these data are used to build the index. Writes Data/Excel_Sheets/Results/Tables/Validation_*.csv.

Usage: python Analysis/Python/07_validation.py [--root <repository root>]
"""
import argparse, os
import numpy as np, pandas as pd
from scipy.stats import spearmanr, mannwhitneyu
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # repository root

STATION_HOST = {   # BMD station -> (District, GADM upazila) hosting it
    'Rajshahi': ('Rajshahi', 'Boalia'), 'Ishurdi': ('Pabna', 'Ishwardi'), 'Bogura': ('Bogura', 'Bogura Sadar'),
    'Badalgachhi': ('Naogaon', 'Badalgachhi'), 'Tarash': ('Sirajganj', 'Tarash'), 'Baghabari': ('Sirajganj', 'Shahjadpur')}

def sp(x, y):
    r = spearmanr(x, y, nan_policy='omit'); return r.statistic, r.pvalue

def main(fc):
    V = os.path.join(fc, 'Data', 'Excel_Sheets', 'Inputs', 'Validation'); T = os.path.join(fc, 'Data', 'Excel_Sheets', 'Results', 'Tables')
    d = pd.read_csv(os.path.join(fc, 'Data', 'Excel_Sheets', 'Inputs', 'Analysis_Dataset.csv')).set_index('GID_4')
    r = pd.read_csv(os.path.join(T, 'Risk_Index.csv')).set_index('GID_4')
    u = d[['District', 'Upazila', 'Union', 'Adm_Type', 'Population', 'LST_day_C', 'LST_day_2026_C']].join(r[['H', 'E', 'S', 'AC', 'V', 'HR']])
    rows = []
    add = lambda check, x, y, n, rho, p, expect, note='': rows.append(dict(check=check, x=x, y=y, n=n, spearman_rho=rho, p_value=p, expected_sign=expect, note=note))

    # A. poverty map (upazila)
    pm = pd.read_csv(os.path.join(V, 'PovertyMap2022_RajshahiDivision_Upazila.csv'))
    pm['Upazila_StudyDataset'] = pm.Upazila_StudyDataset.replace({'Nawabganj Sadar': 'Chapainawabganj Sadar', 'Bogra Sadar': 'Bogura Sadar'})
    pm = pm.dropna(subset=['Upazila_StudyDataset'])
    up = u.groupby(['District', 'Upazila']).apply(lambda g: pd.Series({c: np.average(g[c], weights=g.Population) for c in ['V', 'S', 'AC', 'HR']}), include_groups=False)
    a = pm.merge(up, left_on=['District', 'Upazila_StudyDataset'], right_index=True)
    a.to_csv(os.path.join(T, 'Validation_A_Poverty_Upazila.csv'), index=False)
    for c, e in [('V', '+'), ('S', '+'), ('AC', '-')]:
        add('A poverty map 2022 (upazila)', 'HCR_upper_2022_pct', c, len(a), *sp(a.HCR_upper_2022_pct, a[c]), e,
            'Chandrima, Kashiadanga, Naldanga have no GADM polygon and are excluded')

    # B. Meta RWI (union)
    rwi = pd.read_csv(os.path.join(V, 'RWI_Meta_Union.csv')).set_index('GID_4')
    b = u.join(rwi.RWI_mean)
    for c, e in [('AC', '+'), ('V', '-'), ('S', '-')]:
        add('B Meta Relative Wealth Index (union)', 'RWI_mean', c, int(b.RWI_mean.notna().sum()), *sp(b.RWI_mean, b[c]), e)

    # C. ERA5-Land air temperature
    era = pd.read_csv(os.path.join(V, 'ERA5Land_OpenMeteo_Union_2026.csv')).set_index('GID_4')
    c_ = u.join(era[['MAM_tmax', 'grid_lat', 'grid_lon']])
    add('C ERA5-Land Tmax MAM 2026 (union)', 'MAM_tmax', 'LST_day_C (2022-26)', len(c_), *sp(c_.MAM_tmax, c_.LST_day_C), '+',
        'unions share 0.1-deg cells: not independent')
    add('C ERA5-Land Tmax MAM 2026 (union)', 'MAM_tmax', 'LST_day_2026_C', len(c_), *sp(c_.MAM_tmax, c_.LST_day_2026_C), '+', 'same season')
    cell = c_.groupby(['grid_lat', 'grid_lon']).apply(
        lambda g: pd.Series({'MAM_tmax': g.MAM_tmax.iloc[0], 'LST26': np.average(g.LST_day_2026_C, weights=g.Population),
                             'LST5': np.average(g.LST_day_C, weights=g.Population)}), include_groups=False)
    cell.to_csv(os.path.join(T, 'Validation_C_ERA5_cells.csv'))
    add('C ERA5-Land Tmax MAM 2026 (grid cell)', 'MAM_tmax', 'LST_day_2026_C', len(cell), *sp(cell.MAM_tmax, cell.LST26), '+', 'one value per ERA5 cell')

    # D. BMD stations
    st = pd.read_csv(os.path.join(V, 'BMD_Station_Summary_MAM2026.csv'))
    st['LST_day_2026_C'] = [u[(u.District == STATION_HOST[s][0]) & (u.Upazila == STATION_HOST[s][1])].pipe(
        lambda g: np.average(g.LST_day_2026_C, weights=g.Population)) for s in st.station]
    st['LST_day_2022_26_C'] = [u[(u.District == STATION_HOST[s][0]) & (u.Upazila == STATION_HOST[s][1])].pipe(
        lambda g: np.average(g.LST_day_C, weights=g.Population)) for s in st.station]
    st.to_csv(os.path.join(T, 'Validation_D_BMD_Stations.csv'), index=False)
    add('D BMD station Tmax MAM 2026', 'MAM_mean_tmax', 'host-upazila LST 2026', len(st), *sp(st.MAM_mean_tmax, st.LST_day_2026_C), '+', 'n = 6, descriptive only')

    # E. RCC Rajshahi city wards
    rc = pd.read_csv(os.path.join(V, 'RCCC2022_Rajshahi_Ward_Hotspots.csv'))
    w = u[u.Adm_Type == 'Ward'].copy(); w['wno'] = w.Union.str.extract(r'(\d+)')[0].astype(int)
    alias = {2: [1], 4: [3, 5]}   # wards without a GADM polygon -> polygons that contain them
    det = []
    for _, row in rc.iterrows():
        listed = [int(x) for x in str(row.RCC_wards).split(',') if x.strip().isdigit()]
        poly = sorted({p for x in listed for p in alias.get(x, [x])})
        w['in_list'] = w.wno.isin(poly)
        for c in ['H', 'E', 'V', 'HR']:
            if w.in_list.sum() and (~w.in_list).sum():
                s = mannwhitneyu(w.loc[w.in_list, c], w.loc[~w.in_list, c], alternative='greater')
                det.append(dict(rccc_list=row.category, metric=c, wards_listed=len(listed), polygons=int(w.in_list.sum()),
                                median_listed=w.loc[w.in_list, c].median(), median_other=w.loc[~w.in_list, c].median(),
                                MannWhitney_U=s.statistic, p_one_sided=s.pvalue))
    pd.DataFrame(det).round(4).to_csv(os.path.join(T, 'Validation_E_RCCC_Wards.csv'), index=False)

    out = pd.DataFrame(rows)
    # support: expected sign AND p < 0.05; with very few points (BMD, n = 6) a correct sign is reported as 'direction only'
    sign_ok = np.sign(out.spearman_rho) == out.expected_sign.map({'+': 1, '-': -1})
    out['agrees'] = np.select([sign_ok & (out.p_value < 0.05), sign_ok & (out.n < 10)], ['yes', 'direction only'], 'no')
    out.round(4).to_csv(os.path.join(T, 'Validation_Summary.csv'), index=False)
    print(out.round(3).to_string(index=False)); print(pd.DataFrame(det).round(3).to_string(index=False))
    print(st[['station', 'MAM_mean_tmax', 'LST_day_2026_C', 'LST_day_2022_26_C']].round(2).to_string(index=False))

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--root', default=ROOT)
    main(ap.parse_args().root)
