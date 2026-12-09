"""
13_manuscript_items.py

Main-text items: the ten highest-risk units, the highest-risk upazilas (table and map) and the hot-spot
typology. Writes Data/Excel_Sheets/Results/Manuscript_Items/ and Maps_Figures/.

Usage: python Analysis/Python/13_manuscript_items.py [--root <repository root>]
"""
import argparse, os, importlib.util
import numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # repository root

def _figdir(out):
    """Maps_Figures/ at the repository root (figures are kept apart from the result tables)."""
    d = os.path.join(out.split(os.sep + 'Data' + os.sep)[0], 'Maps_Figures'); os.makedirs(d, exist_ok=True); return d


HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('f8', os.path.join(HERE, '08_figures.py'))
F8 = importlib.util.module_from_spec(spec); spec.loader.exec_module(F8)

N_TOP_UPZ = 5          # upazilas outlined on the map (Table 7 lists ten)
WATER_CHAR = 15.0      # % open water (WorldCover) above which a union is a river/char union


def load(fc):
    T = lambda *p: os.path.join(fc, *p)
    d = pd.read_csv(T('Data', 'Excel_Sheets', 'Inputs', 'Analysis_Dataset.csv'))
    r = pd.read_csv(T('Data', 'Excel_Sheets', 'Results', 'Tables', 'Risk_Index.csv'))
    l = pd.read_csv(T('Data', 'Excel_Sheets', 'Results', 'Spatial', 'LISA_HR.csv'))[['GID_4', 'LISA_cluster', 'LISA_cluster_FDR']]
    u = pd.read_csv(T('Data', 'Excel_Sheets', 'Results', 'Sensitivity', 'Uncertainty_by_unit.csv'))[['GID_4', 'certainty', 'models_top20_of9', 'share_runs_top20pct']]
    x = (r.merge(l, on='GID_4', validate='1:1').merge(u, on='GID_4', validate='1:1')
          .merge(d[['GID_4', 'WC_pct_water', 'WC_pct_built', 'LST_day_C', 'PD', 'BD', 'DistToHF', 'EP', 'LR']], on='GID_4', validate='1:1'))
    for c in ['H', 'E', 'V', 'S', 'AC']:
        x[c + '_pct'] = 100 * x[c].rank(pct=True)
    return x


def top10(x, out):
    t = x.sort_values('HR_rank').head(10)
    t = t[['HR_rank', 'District', 'Upazila', 'Union', 'Adm_Type', 'Population', 'H', 'E', 'V', 'HR', 'HR_class', 'LISA_cluster', 'certainty']]
    t.to_csv(os.path.join(out, 'Table6_Top10_Units.csv'), index=False)
    return t


def upazilas(x, out):
    hi = x.HR_class.isin(['High', 'Very high'])
    g = x.assign(popHR=x.HR * x.Population, popH=x.H * x.Population, popE=x.E * x.Population, popV=x.V * x.Population,
                 pop_hi=np.where(hi, x.Population, 0), robust=(x.certainty == 'robust hot spot').astype(int))
    a = g.groupby(['District', 'Upazila']).agg(units=('GID_4', 'size'), population=('Population', 'sum'), popHR=('popHR', 'sum'),
                                              popH=('popH', 'sum'), popE=('popE', 'sum'), popV=('popV', 'sum'),
                                              pop_hi=('pop_hi', 'sum'), max_HR=('HR', 'max'), robust=('robust', 'sum')).reset_index()
    for k in ['HR', 'H', 'E', 'V']:
        a['mean_' + k] = a['pop' + k] / a.population
    a['pct_pop_high_veryhigh'] = 100 * a.pop_hi / a.population
    a = a.sort_values('mean_HR', ascending=False).reset_index(drop=True)
    a.insert(0, 'rank', np.arange(1, len(a) + 1))
    cols = ['rank', 'District', 'Upazila', 'units', 'population', 'mean_H', 'mean_E', 'mean_V', 'mean_HR', 'max_HR',
            'pct_pop_high_veryhigh', 'robust']
    a[cols].to_csv(os.path.join(out, 'Table7_All_Upazilas.csv'), index=False)
    a[cols].head(10).to_csv(os.path.join(out, 'Table7_Top_Upazilas.csv'), index=False)
    return a[cols]


def typology(x, out):
    hs = x[x.certainty != 'not a hot spot'].copy()
    def kind(r):
        if r.Adm_Type == 'Ward':
            return 'T1 City core'
        if r.Adm_Type == 'Paurashava':
            return 'T2 Town centres'
        if r.WC_pct_water >= WATER_CHAR:
            return 'T3 River and char unions'
        if r.E_pct >= 60:
            return 'T4 Peri-urban unions'
        return 'T5 Rural heat–poverty unions'
    hs['type'] = hs.apply(kind, axis=1)
    hs[['GID_4', 'District', 'Upazila', 'Union', 'Adm_Type', 'Population', 'HR_rank', 'certainty', 'type',
        'H_pct', 'E_pct', 'V_pct', 'S_pct', 'AC_pct', 'WC_pct_water']].sort_values(['type', 'HR_rank']).to_csv(
        os.path.join(out, 'Hotspot_Typology_by_unit.csv'), index=False)
    rows = []
    for t, g in hs.groupby('type'):
        dist = g.District.value_counts()
        rows.append(dict(type=t, units=len(g), robust=int((g.certainty == 'robust hot spot').sum()), population=int(g.Population.sum()),
                         districts='; '.join(f'{k} {v}' for k, v in dist.items()),
                         H_pct=g.H_pct.median(), E_pct=g.E_pct.median(), V_pct=g.V_pct.median(), S_pct=g.S_pct.median(),
                         AC_pct=g.AC_pct.median(), LST_day_C=g.LST_day_C.median(), water_pct=g.WC_pct_water.median(),
                         DistToHF_km=g.DistToHF.median(), EP_pct=g.EP.median(), LR_pct=g.LR.median(),
                         examples='; '.join(g.sort_values('HR_rank').head(4).apply(lambda r: f'{r.Union} ({r.Upazila})', axis=1))))
    t = pd.DataFrame(rows).round(1)
    t.to_csv(os.path.join(out, 'Table10_Hotspot_Typology.csv'), index=False)
    return t


def fig_upazila(fc, project, a, out):
    g, dist, upaz, div = F8.load(fc, project)
    up = g.dissolve(['District', 'Upazila']).reset_index()[['District', 'Upazila', 'geometry']]   # names as in the tables
    up = up.merge(a, on=['District', 'Upazila'], how='left', validate='1:1')
    assert up.mean_HR.notna().all()
    ex = F8.extent(div)
    fig, axs, w_, h_ = F8.map_grid(1, 1, ex, bottom_in=F8.XLAB_IN + 0.62, width=F8.PAGE_W * 0.66); ax = axs[0]
    bins = np.quantile(up.mean_HR, [0, .2, .4, .6, .8, 1])
    cls = np.clip(np.searchsorted(bins[1:-1], up.mean_HR, side='right'), 0, 4)
    cols = np.array(F8.CLASS_COLS)[cls]
    up.plot(ax=ax, color=cols, ec='#636363', lw=0.3, zorder=2)
    F8.outline(ax, dist)
    top = up.sort_values('mean_HR', ascending=False).head(N_TOP_UPZ)
    top.boundary.plot(ax=ax, color='black', lw=1.6, zorder=6)
    F8.map_frame(ax, ex, 0.5); F8.north_arrow(ax); F8.scale_bar(ax, km=50)
    # zoom on Rajshahi City (the top thanas of the city corporation)
    city = top[top.Upazila.isin(['Boalia', 'Rajpara', 'Matihar', 'Shah Makhdum'])]
    far = top[~top.index.isin(city.index)]
    for _, r in far.iterrows():                     # number the others on the main map
        p = r.geometry.representative_point()
        ax.text(p.x, p.y, str(int(r['rank'])), ha='center', va='center', fontsize=F8.SMALL, fontweight='bold', zorder=8,
                bbox=dict(boxstyle='circle,pad=0.15', fc='white', ec='black', lw=0.6))
    ins = ax.inset_axes([0.03, 0.12, 0.30, 0.28])
    up.plot(ax=ins, color=cols, ec='#636363', lw=0.4)
    city.boundary.plot(ax=ins, color='black', lw=1.6)
    cx0, cy0, cx1, cy1 = city.total_bounds; pad = 0.02
    ins.set_xlim(cx0 - pad, cx1 + pad); ins.set_ylim(cy0 - pad, cy1 + pad); ins.set_aspect(F8.ASPECT)
    ins.set_xticks([]); ins.set_yticks([]); ins.set_xlabel(''); ins.set_ylabel('')
    for s_ in ins.spines.values(): s_.set_visible(True); s_.set_linewidth(0.8)
    for _, r in city.iterrows():
        p = r.geometry.representative_point()
        ins.text(p.x, p.y, str(int(r['rank'])), ha='center', va='center', fontsize=F8.SMALL, fontweight='bold',
                 bbox=dict(boxstyle='circle,pad=0.15', fc='white', ec='black', lw=0.6))
    ax.indicate_inset_zoom(ins, edgecolor='black', lw=0.6)
    ins.text(0.03, 0.97, 'Rajshahi City', transform=ins.transAxes, ha='left', va='top', fontsize=F8.SMALL,
             bbox=dict(boxstyle='square,pad=0.15', fc='white', ec='none', alpha=0.85))
    labs = [f'{bins[i]:.2f}–{bins[i + 1]:.2f}' for i in range(5)]
    h = [Patch(fc=c, ec='#636363', lw=0.4, label=l) for c, l in zip(F8.CLASS_COLS, labs)]
    h.append(Patch(fc='white', ec='black', lw=1.6, label=f'Top {N_TOP_UPZ} upazilas/thanas (Table 7)'))
    F8.legend_below(ax, h, ncol=2)
    F8.title(ax, 'Population-weighted mean HR by upazila/thana (quintiles)')
    p = os.path.join(_figdir(out), 'Fig04_Upazila_Heat_Risk.png'); fig.savefig(p); plt.close(fig)
    return p


def main(fc, project):
    out = os.path.join(fc, 'Data', 'Excel_Sheets', 'Results', 'Manuscript_Items'); os.makedirs(out, exist_ok=True)
    x = load(fc)
    print(top10(x, out).to_string())
    a = upazilas(x, out); print(a.head(10).round(3).to_string())
    print(typology(x, out).to_string())
    print('saved', fig_upazila(fc, project, a, out))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--root', default=ROOT); ap.add_argument('--project', default=ROOT)
    a = ap.parse_args(); main(a.root, a.project)
