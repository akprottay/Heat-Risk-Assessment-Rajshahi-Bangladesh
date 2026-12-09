"""
03_hazard_stability.py

Stability of the hazard across the March–May seasons 2012–2026 (VIIRS): year-to-year rank correlations
and overlap of the hottest units. Writes Data/Excel_Sheets/Results/Tables/Hazard_Stability_*.csv.

Usage: python Analysis/Python/03_hazard_stability.py [--root <repository root>]
"""
import argparse, os
import numpy as np, pandas as pd
from scipy.stats import spearmanr
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # repository root

TOP = 0.20   # "hot spot" = hottest 20 % of units in that season

def main(fc):
    my = pd.read_csv(os.path.join(fc, 'Data', 'Excel_Sheets', 'Inputs', 'Earth_Engine', 'GEE_LST_VIIRS_MultiYear_2012_2026.csv')).set_index('GID_4')
    out = os.path.join(fc, 'Data', 'Excel_Sheets', 'Results', 'Tables'); os.makedirs(out, exist_ok=True)
    years = sorted(int(c[5:]) for c in my.columns if c.startswith('LSTd_') and c[5:].isdigit())
    ref = my['LSTd_2026']
    hot = lambda s: set(s[s >= s.quantile(1 - TOP)].index)
    ref_hot, mean_hot = hot(ref), hot(my['LSTd_mean'])

    rows = []
    for y in years:
        s = my[f'LSTd_{y}']
        rows.append(dict(year=y, division_mean_day_C=s.mean(), division_mean_night_C=my[f'LSTn_{y}'].mean(),
                         median_clear_days=my[f'nd_{y}'].median(),
                         rho_vs_2026=spearmanr(s, ref, nan_policy='omit').statistic,
                         rho_vs_mean=spearmanr(s, my['LSTd_mean'], nan_policy='omit').statistic,
                         hot20_overlap_with_2026=len(hot(s) & ref_hot) / len(ref_hot),
                         hot20_overlap_with_mean=len(hot(s) & mean_hot) / len(mean_hot)))
    by = pd.DataFrame(rows).round(3)
    by.to_csv(os.path.join(out, 'Hazard_Stability_by_Year.csv'), index=False)

    others = by[by.year != 2026]
    summ = pd.DataFrame([
        ('seasons', len(years), ''),
        ('rho 2026 vs 2012-2026 mean', spearmanr(ref, my['LSTd_mean']).statistic, 'Spearman, 654 units'),
        ('hot-20% overlap 2026 vs mean', len(ref_hot & mean_hot) / len(ref_hot), 'share of 2026 hot spots that are hot spots on the mean'),
        ('rho 2026 vs other years: median', others.rho_vs_2026.median(), ''),
        ('rho 2026 vs other years: min', others.rho_vs_2026.min(), f"year {int(others.loc[others.rho_vs_2026.idxmin(), 'year'])}"),
        ('rho 2026 vs 2022 (census year)', by.set_index('year').loc[2022, 'rho_vs_2026'], ''),
        ('hot-20% overlap 2026 vs 2022', by.set_index('year').loc[2022, 'hot20_overlap_with_2026'], ''),
        ('2026 division mean minus 2012-2026 mean (C)', ref.mean() - my['LSTd_mean'].mean(), ''),
    ], columns=['statistic', 'value', 'note'])
    summ['value'] = summ['value'].astype(float).round(3)
    summ.to_csv(os.path.join(out, 'Hazard_Stability_Summary.csv'), index=False)

    freq = pd.DataFrame({y: my[f'LSTd_{y}'] >= my[f'LSTd_{y}'].quantile(1 - TOP) for y in years}).sum(axis=1)
    uf = my[['NAME_2', 'NAME_3', 'NAME_4']].assign(years_in_hottest20=freq, n_seasons=len(years),
                                                 hot_2026=my.index.isin(ref_hot).astype(int),
                                                 LSTd_2026=ref.round(2), LSTd_mean=my['LSTd_mean'].round(2))
    uf.sort_values('years_in_hottest20', ascending=False).to_csv(os.path.join(out, 'Hazard_Stability_Union_Frequency.csv'))
    print(summ.to_string(index=False))
    print('2026 hot spots that are hot in >= 10 of 15 seasons:',
          int(((uf.hot_2026 == 1) & (uf.years_in_hottest20 >= 10)).sum()), 'of', len(ref_hot))

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--root', default=ROOT)
    main(ap.parse_args().root)
