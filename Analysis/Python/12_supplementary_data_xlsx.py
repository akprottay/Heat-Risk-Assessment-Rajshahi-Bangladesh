"""
12_supplementary_data_xlsx.py

Supplementary Data 1: all 654 units with indicators, components, classes, LISA and certainty
(Excel workbook with a data dictionary). Writes Data/Excel_Sheets/Unit_Results_654_Units.xlsx.

Usage: python Analysis/Python/12_supplementary_data_xlsx.py [--root <repository root>]
"""
import argparse, os
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # repository root

DICT = [
    ('GID_4', 'Identifier', 'GADM v4.1 level-4 unit ID (join key to the polygons)', ''),
    ('District, Upazila, Unit, Type', 'Identifier', 'Administrative names; Type = Union, Paurashava or Ward (Rajshahi City Corporation)', ''),
    ('Population', 'Census', 'Population, BBS Population and Housing Census 2022 (allocated to polygons, see S2)', 'persons'),
    ('Area_km2', 'Geometry', 'Polygon area (UTM 46N)', 'km²'),
    ('UTFVI', 'H (raw)', 'Urban Thermal Field Variance Index from VIIRS S-NPP day LST, mean of the March–May seasons 2022–2026', 'unitless'),
    ('LST_day_C', 'H (raw)', 'VIIRS S-NPP day LST (≈13:15), mean of the March–May seasons 2022–2026', '°C'),
    ('PD', 'E (raw)', 'Population density', 'persons/km²'),
    ('BD', 'E (raw)', 'Building footprint cover (Google Open Buildings v3, confidence ≥ 0.75)', '% of unit area'),
    ('HHS', 'S (raw)', 'Average size of general households', 'persons'),
    ('HQ', 'S (raw)', 'Households with a non-permanent floor', '%'),
    ('DT', 'S (raw)', 'Population in institutional and other (floating) households', '%'),
    ('NWR', 'S (raw)', 'Population aged 5+ who do not work', '%'),
    ('WU', 'S (raw)', 'Households whose main drinking water is neither tap nor tube-well', '%'),
    ('LR', 'AC (raw)', 'Literacy rate, population aged 15+', '%'),
    ('NDVI', 'AC (raw)', 'Sentinel-2 NDVI, median March–May 2026', 'unitless'),
    ('MNDWI', 'AC (raw)', 'Sentinel-2 MNDWI, median March–May 2026', 'unitless'),
    ('FE', 'AC (raw, −)', 'Population aged 15+ without an account in a financial institution', '%'),
    ('EP', 'AC (raw, −)', 'Households without an electricity connection', '%'),
    ('DistToHF', 'AC (raw, −)', 'Population-weighted straight-line distance to the nearest hospital, clinic, doctor or health centre', 'km'),
    ('H, E, S, AC, V', 'Components', 'Normalised component scores; H, E and V rescaled to 0.01–1; V = [S + (1 − AC)] / 2', '0–1'),
    ('HR', 'Index', 'Heat-risk index, HR = H × E × V, rescaled to 0–1', '0–1'),
    ('HR_rank', 'Index', 'Rank of HR (1 = highest risk)', ''),
    ('HR_class', 'Index', 'Five classes by Fisher–Jenks natural breaks', ''),
    ('LISA_cluster', 'Spatial', 'Local Moran’s I cluster of HR at p < 0.05 (Queen weights, 999 permutations)', ''),
    ('LISA_p', 'Spatial', 'Pseudo p-value of local Moran’s I', ''),
    ('LISA_cluster_FDR', 'Spatial', 'LISA cluster after false-discovery-rate correction', ''),
    ('MC_rank_p05, MC_rank_median, MC_rank_p95', 'Uncertainty', '5th, 50th and 95th percentile rank over 1,000 Monte Carlo weight sets', ''),
    ('MC_share_top20', 'Uncertainty', 'Share of Monte Carlo runs in which the unit is in the top 20 %', '0–1'),
    ('Models_top20_of9', 'Uncertainty', 'Number of the 9 weighting × aggregation models in which the unit is in the top 20 %', '0–9'),
    ('Certainty', 'Uncertainty', 'Robust hot spot: top 20 % in ≥ 90 % of runs and ≥ 7 of 9 models; probable: ≥ 50 % of runs or ≥ 5 of 9 models', ''),
    ('flag_lowobs_VIIRS, flag_water30, flag_small_unit, flag_dense_polygon', 'Flags', 'Diagnostic flags (Table S6); 1 = flagged. Used in exclusion tests only', '0/1'),
]


def main(fc):
    T = lambda *p: os.path.join(fc, *p)
    d = pd.read_csv(T('Data', 'Excel_Sheets', 'Inputs', 'Analysis_Dataset.csv'))
    r = pd.read_csv(T('Data', 'Excel_Sheets', 'Results', 'Tables', 'Risk_Index.csv'))
    l = pd.read_csv(T('Data', 'Excel_Sheets', 'Results', 'Spatial', 'LISA_HR.csv'))
    u = pd.read_csv(T('Data', 'Excel_Sheets', 'Results', 'Sensitivity', 'Uncertainty_by_unit.csv'))
    raw = ['UTFVI', 'LST_day_C', 'PD', 'BD', 'HHS', 'HQ', 'DT', 'NWR', 'WU', 'LR', 'NDVI', 'MNDWI', 'FE', 'EP', 'DistToHF']
    flags = ['flag_lowobs_VIIRS', 'flag_water30', 'flag_small_unit', 'flag_dense_polygon']
    x = (d[['GID_4', 'District', 'Upazila', 'Union', 'Adm_Type', 'Population', 'Area_geom_km2'] + raw + flags]
         .merge(r[['GID_4', 'H', 'E', 'S', 'AC', 'V', 'HR', 'HR_rank', 'HR_class']], on='GID_4', validate='1:1')
         .merge(l[['GID_4', 'LISA_cluster', 'LISA_p', 'LISA_cluster_FDR']], on='GID_4', validate='1:1')
         .merge(u[['GID_4', 'rank_MC_p05', 'rank_MC_median', 'rank_MC_p95', 'share_runs_top20pct', 'models_top20_of9', 'certainty']],
                on='GID_4', validate='1:1'))
    x = x.rename(columns={'Union': 'Unit', 'Adm_Type': 'Type', 'Area_geom_km2': 'Area_km2', 'rank_MC_p05': 'MC_rank_p05',
                          'rank_MC_median': 'MC_rank_median', 'rank_MC_p95': 'MC_rank_p95', 'share_runs_top20pct': 'MC_share_top20',
                          'models_top20_of9': 'Models_top20_of9', 'certainty': 'Certainty'})
    x[flags] = x[flags].astype(int)
    order = ['GID_4', 'District', 'Upazila', 'Unit', 'Type', 'Population', 'Area_km2'] + raw + \
            ['H', 'E', 'S', 'AC', 'V', 'HR', 'HR_rank', 'HR_class', 'LISA_cluster', 'LISA_p', 'LISA_cluster_FDR',
             'MC_rank_p05', 'MC_rank_median', 'MC_rank_p95', 'MC_share_top20', 'Models_top20_of9', 'Certainty'] + flags
    x = x[order].sort_values('HR_rank')
    assert len(x) == 654 and x.GID_4.is_unique
    out = T('Data', 'Excel_Sheets', 'Unit_Results_654_Units.xlsx')
    about = pd.DataFrame({'Supplementary Data 1': [
        'Heat Risk Assessment at Union Level Using Multiplicative Hazard-Exposure-Vulnerability Framework Integrating Remote Sensing and Socio-Economic Data',
        'Prottay AK, Paul V, Chamok SH. Heat risk assessment at union level, Rajshahi Division, Bangladesh. Discover Hazards.',
        'Results for all 654 analysis units of Rajshahi Division (unions, paurashavas and Rajshahi City Corporation wards), sorted by heat-risk rank.',
        'All values are produced by the analysis scripts (Python 02–07); see the Supplementary Materials (S1–S8) for methods and the Dictionary sheet for column definitions.',
        'Boundaries: GADM v4.1 level 4. Census: BBS Population and Housing Census 2022.']})
    with pd.ExcelWriter(out, engine='openpyxl') as w:
        x.to_excel(w, 'Unit_Results', index=False)
        pd.DataFrame(DICT, columns=['Column', 'Group', 'Definition', 'Unit']).to_excel(w, 'Dictionary', index=False)
        about.to_excel(w, 'About', index=False)
    wb = load_workbook(out)
    hdr = PatternFill('solid', start_color='D9D9D9')
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                c.font = Font(name='Arial', size=9, bold=(c.row == 1))
        for c in ws[1]:
            c.fill = hdr; c.alignment = Alignment(wrap_text=True, vertical='top')
        ws.freeze_panes = 'B2' if ws.title == 'Unit_Results' else 'A2'
    ws = wb['Unit_Results']
    fmt = {'Population': '#,##0', 'Area_km2': '0.00', 'UTFVI': '0.0000', 'LST_day_C': '0.00', 'PD': '#,##0', 'BD': '0.00',
           'HHS': '0.00', 'NDVI': '0.000', 'MNDWI': '0.000', 'DistToHF': '0.00', 'LISA_p': '0.000', 'MC_share_top20': '0.000'}
    cols = {c.value: c.column for c in ws[1]}
    for name in ['H', 'E', 'S', 'AC', 'V', 'HR']: fmt[name] = '0.0000'
    for name, nf in fmt.items():
        for row in ws.iter_rows(min_row=2, min_col=cols[name], max_col=cols[name]):
            row[0].number_format = nf
    for name, col in cols.items():
        ws.column_dimensions[get_column_letter(col)].width = max(9, min(18, len(name) + 2))
    ws.column_dimensions['A'].width = 16; ws.column_dimensions['D'].width = 20
    wd = wb['Dictionary']
    for col, wdt in zip('ABCD', [34, 14, 90, 14]): wd.column_dimensions[col].width = wdt
    for row in wd.iter_rows(min_row=2):
        row[2].alignment = Alignment(wrap_text=True, vertical='top')
    wb['About'].column_dimensions['A'].width = 140
    wb.save(out)
    print('saved', out, x.shape)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--root', default=ROOT); main(ap.parse_args().root)
