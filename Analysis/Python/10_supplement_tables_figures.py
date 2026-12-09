"""
10_supplement_tables_figures.py

Supplementary tables (unit diagnostics, crosswalk rules, PCA eigenvalues, LISA and certainty
by district, High-High units) and Figs. S2–S4. Writes Data/Excel_Sheets/Results/Supplementary/ and Maps_Figures/.

Usage: python Analysis/Python/10_supplement_tables_figures.py [--root <repository root>]
"""
import argparse, os, importlib.util
import numpy as np, pandas as pd
import matplotlib, matplotlib.ticker
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # repository root

def _figdir(out):
    """Maps_Figures/ at the repository root (figures are kept apart from the result tables)."""
    d = os.path.join(out.split(os.sep + 'Data' + os.sep)[0], 'Maps_Figures'); os.makedirs(d, exist_ok=True); return d


HERE = os.path.dirname(os.path.abspath(__file__))
def _mod(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, file))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
F8 = _mod('f8', '08_figures.py')      # map style and helpers (same look as Fig. 1–6)
RI = _mod('ri', '04_risk_index.py')

LABEL = {'UTFVI': 'UTFVI (H)', 'PD': 'Population density (E)', 'BD': 'Building cover, % (E)',
         'HHS': 'Household size (S)', 'HQ': 'Non-permanent floor, % (S)', 'DT': 'Institutional/floating, % (S)',
         'NWR': 'Not working, % (S)', 'WU': 'No tap/tube-well, % (S)',
         'LR': 'Literacy, % (AC)', 'NDVI': 'NDVI (AC)', 'MNDWI': 'MNDWI (AC)',
         'FE': 'Unbanked, % (AC, −)', 'EP': 'No electricity, % (AC, −)',
         'DistToHF': 'Health access, km (AC, −)'}   # short, so that every title stays inside its map frame; units in the caption


def tables(fc, out):
    d = pd.read_csv(os.path.join(fc, 'Data', 'Excel_Sheets', 'Inputs', 'Analysis_Dataset.csv'))
    # unit diagnostics
    cols = {'Area_geom_km2': 'Unit area (km²)', 'n_1km_px': 'VIIRS 1-km pixel centres inside unit',
            'nobs_VIIRS_day_2022_2026': 'Clear VIIRS day observations, 2022–2026 (unit mean)',
            'nclear_S2': 'Clear Sentinel-2 observations, Mar–May 2026 (unit mean)',
            'nobs_Landsat': 'Clear Landsat observations, Mar–May 2026 (unit mean)'}
    rows = []
    for c, lab in cols.items():
        x = d[c].astype(float)
        rows.append(dict(variable=lab, min=x.min(), p5=x.quantile(.05), median=x.median(), p95=x.quantile(.95), max=x.max()))
    pd.DataFrame(rows).round(2).to_csv(os.path.join(out, 'TabS_Unit_Diagnostics.csv'), index=False)
    # crosswalk rules
    cw = pd.read_csv(os.path.join(fc, 'Data', 'Excel_Sheets', 'Inputs', 'Census_BBS2022', 'Crosswalk_GIS_to_BBS2022.csv'))
    cw['census_unit'] = cw.District + '|' + cw.BBS_Upazila + '|' + cw.BBS_Name
    cr = cw.groupby('rule').agg(allocations=('GID_4', 'size'), census_units=('census_unit', 'nunique'),
                                gis_units=('GID_4', 'nunique'),
                                population=('Pop_allocated', 'sum')).sort_values('allocations', ascending=False)
    # total row with UNIQUE counts: 669 allocation rows = 663 census units (6 are split between polygons) falling in
    # 654 polygons (some polygons receive rows from more than one census unit or rule)
    cr.loc['Total (unique)'] = [len(cw), cw.census_unit.nunique(), cw.GID_4.nunique(), cw.Pop_allocated.sum()]
    cr.population = cr.population.round(0).astype(int)
    cr[['allocations', 'census_units', 'gis_units']] = cr[['allocations', 'census_units', 'gis_units']].astype(int)
    cr.to_csv(os.path.join(out, 'TabS_Crosswalk_Rules.csv'))
    # PCA eigen summary
    norm, _ = RI.normalise(d)
    rows = []
    for comp in ['E', 'S', 'AC']:
        v = [k for k, (c, _) in RI.INDICATORS.items() if c == comp]
        ev = np.sort(np.linalg.eigvalsh(np.corrcoef(norm[v].values, rowvar=False)))[::-1]
        for i, e in enumerate(ev, 1):
            rows.append(dict(component=comp, PC=i, eigenvalue=round(e, 3), pct_variance=round(100 * e / ev.sum(), 1),
                             cum_pct=round(100 * ev[:i].sum() / ev.sum(), 1), retained=bool(e > 1)))
    pd.DataFrame(rows).to_csv(os.path.join(out, 'TabS_PCA_Eigen.csv'), index=False)
    # LISA by district
    l = pd.read_csv(os.path.join(fc, 'Data', 'Excel_Sheets', 'Results', 'Spatial', 'LISA_HR.csv'))
    order = ['High-High', 'Low-Low', 'High-Low', 'Low-High', 'Not significant']
    a = pd.crosstab(l.District, l.LISA_cluster).reindex(columns=order, fill_value=0)
    b = pd.crosstab(l.District, l.LISA_cluster_FDR).reindex(columns=order, fill_value=0).add_suffix(' (FDR)')
    t = a.join(b); t.loc['Total'] = t.sum(); t.to_csv(os.path.join(out, 'TabS_LISA_by_District.csv'))
    # certainty by district
    u = pd.read_csv(os.path.join(fc, 'Data', 'Excel_Sheets', 'Results', 'Sensitivity', 'Uncertainty_by_unit.csv')).merge(
        d[['GID_4', 'Population']], on='GID_4')
    c = u.pivot_table(index='District', columns='certainty', values='GID_4', aggfunc='count', fill_value=0)
    p = u[u.certainty != 'not a hot spot'].pivot_table(index='District', columns='certainty', values='Population',
                                                         aggfunc='sum', fill_value=0).add_suffix(' population')
    cc = c.join(p).fillna(0).astype(int); cc.loc['Total'] = cc.sum()
    cc.to_csv(os.path.join(out, 'TabS_Certainty_by_District.csv'))
    # High-High list
    r = pd.read_csv(os.path.join(fc, 'Data', 'Excel_Sheets', 'Results', 'Tables', 'Risk_Index.csv'))[['GID_4', 'HR_rank']]
    hh = l[l.LISA_cluster == 'High-High'].merge(u[['GID_4', 'certainty']], on='GID_4').merge(r, on='GID_4')
    hh = hh.sort_values('HR_rank')[['District', 'Upazila', 'Union', 'Adm_Type', 'Population', 'HR', 'HR_rank', 'HR_class',
                                    'LISA_p', 'LISA_cluster_FDR', 'certainty']]
    hh.to_csv(os.path.join(out, 'TabS_HighHigh_Units.csv'), index=False)
    return d


def fig_indicators(d, fc, project, out):
    g, dist, upaz, div = F8.load(fc, project)
    g = g.merge(d[['GID_4'] + list(LABEL)], on='GID_4', validate='1:1')
    ex = F8.extent(div)
    fig, axs = plt.subplots(5, 3, figsize=(F8.PAGE_W, 10.2), gridspec_kw=dict(wspace=0.05, hspace=0.22))
    axs = axs.ravel()
    for i, (v, lab) in enumerate(LABEL.items()):
        ax = axs[i]
        x = g[v].astype(float)
        logv = v in ('PD', 'BD', 'DT', 'WU', 'EP')
        vals = np.log10(x + (x[x > 0].min() / 2 if (x <= 0).any() else 0)) if logv else x
        lo, hi = np.nanpercentile(vals, [2, 98])
        g.assign(_v=vals).plot(column='_v', ax=ax, cmap='YlOrRd', vmin=lo, vmax=hi, lw=0, zorder=2)
        F8.outline(ax, dist)
        F8.map_frame(ax, ex, 0.5, left=(i % 3 == 0), bottom=False)
        ax.tick_params(labelsize=6)
        sm = plt.cm.ScalarMappable(cmap='YlOrRd', norm=plt.Normalize(lo, hi))
        cb = fig.colorbar(sm, ax=ax, orientation='horizontal', fraction=0.045, pad=0.02, aspect=28)
        cb.ax.tick_params(labelsize=6, length=2, pad=1); cb.outline.set_linewidth(0.4)
        if logv:
            cand = [k * 10.0 ** e for e in range(-3, 6) for k in (1, 3)]
            off = (x[x > 0].min() / 2 if (x <= 0).any() else 0)
            t = [np.log10(c + off) for c in cand if lo <= np.log10(c + off) <= hi]
            t = t[::max(1, int(np.ceil(len(t) / 4)))]
            cb.set_ticks(t); cb.set_ticklabels([(f'{v:,.0f}' if v >= 1 else f'{v:.3g}') for v in [round(10 ** z - off, 6) for z in t]])
        else:
            cb.locator = matplotlib.ticker.MaxNLocator(4); cb.update_ticks()
        F8.title(ax, f'{chr(97 + i)}  {lab}', 7)
    for ax in axs[len(LABEL):]:
        ax.axis('off')
    F8.north_arrow(axs[0]); F8.scale_bar(axs[0], km=50)
    axs[14].text(0.0, 0.9, 'Colour scale: 2nd–98th percentile.\nPD, BD, DT, WU and EP on a log scale\n(as transformed in the index).\n'
                 '(−) indicators lower adaptive capacity.', transform=axs[14].transAxes, fontsize=7, va='top')
    p = os.path.join(_figdir(out), 'FigS2_Indicator_Maps.png'); fig.savefig(p); plt.close(fig); return p


def fig_corr(fc, out):
    c = pd.read_csv(os.path.join(fc, 'Data', 'Excel_Sheets', 'Results', 'Tables', 'Indicator_Correlation_Spearman.csv'), index_col=0)
    order = ['UTFVI', 'PD', 'BD', 'NDBI', 'HHS', 'HQ', 'DT', 'NWR', 'WU', 'LR', 'NDVI', 'MNDWI', 'FE', 'EP', 'DistToHF']
    c = c.loc[order, order]
    fig, ax = plt.subplots(figsize=(6.0, 5.2))
    im = ax.imshow(c.values, cmap='RdBu_r', vmin=-1, vmax=1)
    ax.set_xticks(range(len(order))); ax.set_yticks(range(len(order)))
    ax.set_xticklabels(order, rotation=90, fontsize=7); ax.set_yticklabels(order, fontsize=7)
    for i in range(len(order)):
        for j in range(len(order)):
            if i != j:
                v = c.values[i, j]
                ax.text(j, i, f'{v:.2f}'.replace('0.', '.').replace('-.', '−.'), ha='center', va='center', fontsize=5,
                        color='white' if abs(v) > 0.6 else 'black')
    k = order.index('NDBI')
    for s in (k - 0.5, k + 0.5):
        ax.axhline(s, color='black', lw=0.8); ax.axvline(s, color='black', lw=0.8)
    for s in ax.spines.values(): s.set_visible(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02); cb.set_label('Spearman ρ (n = 654)', fontsize=7)
    cb.ax.tick_params(labelsize=7)
    ax.set_title('NDBI (outlined) is shown for reference; it is not in the baseline index', fontsize=7, loc='left')
    p = os.path.join(_figdir(out), 'FigS3_Indicator_Correlation.png'); fig.savefig(p); plt.close(fig); return p


def fig_mc(fc, out):
    u = pd.read_csv(os.path.join(fc, 'Data', 'Excel_Sheets', 'Results', 'Sensitivity', 'Uncertainty_by_unit.csv')).sort_values('rank_baseline')
    col = {'robust hot spot': '#b2182b', 'probable hot spot': '#ef8a62', 'not a hot spot': '#9e9e9e'}
    fig, ax = plt.subplots(figsize=(6.0, 3.6))
    for k, s in u.groupby('certainty'):
        ax.vlines(s.rank_baseline, s.rank_MC_p05, s.rank_MC_p95, color=col[k], lw=0.6, alpha=0.8)
        ax.scatter(s.rank_baseline, s.rank_MC_median, s=2, color=col[k], label=k.capitalize() + f' ({len(s)})', zorder=3)
    ax.plot([1, 654], [1, 654], color='black', lw=0.6, ls='--')
    ax.axhline(654 * 0.2, color='#4d4d4d', lw=0.5, ls=':'); ax.text(300, 654 * 0.2 - 6, 'top 20 %', ha='left', fontsize=7)
    ax.set_xlim(0, 660); ax.set_ylim(660, 0)
    ax.set_xlabel('Baseline rank (1 = highest risk)'); ax.set_ylabel('Rank across 1,000\nMonte Carlo weight sets')
    ax.legend(loc='upper right', fontsize=7, markerscale=3, handletextpad=0.3, frameon=True, framealpha=0.9, edgecolor='none')
    ax.text(0.01, 0.02, 'dot = median, line = 5th–95th percentile', transform=ax.transAxes, fontsize=7)
    p = os.path.join(_figdir(out), 'FigS4_Rank_Uncertainty.png'); fig.savefig(p); plt.close(fig); return p


def main(fc, project):
    out = os.path.join(fc, 'Data', 'Excel_Sheets', 'Results', 'Supplementary'); os.makedirs(out, exist_ok=True)
    d = tables(fc, out)
    for p in (fig_indicators(d, fc, project, out), fig_corr(fc, out), fig_mc(fc, out)):
        print('saved', p)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--root', default=ROOT); ap.add_argument('--project', default=ROOT)
    a = ap.parse_args(); main(a.root, a.project)
