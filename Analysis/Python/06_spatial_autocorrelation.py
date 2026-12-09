"""
06_spatial_autocorrelation.py

Global Moran’s I and LISA (Queen contiguity, 999 permutations, FDR correction).
Writes Data/Excel_Sheets/Results/Spatial/. Needs Data/GIS/boundaries/Rajshahi_UL.shp.

Usage: python Analysis/Python/06_spatial_autocorrelation.py [--root <repository root>]
"""
import argparse, os
import numpy as np, pandas as pd, geopandas as gpd
from libpysal.weights import Queen, KNN, attach_islands
from esda.moran import Moran, Moran_Local
from esda import fdr
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # repository root

PERM, SEED = 999, 12345
LABELS = {1: 'High-High', 2: 'Low-High', 3: 'Low-Low', 4: 'High-Low'}

def main(fc, project):
    g = gpd.read_file(os.path.join(project, 'Data', 'GIS', 'boundaries', 'Rajshahi_UL.shp'))[['GID_4', 'geometry']].to_crs(32646)
    r = pd.read_csv(os.path.join(fc, 'Data', 'Excel_Sheets', 'Results', 'Tables', 'Risk_Index.csv'))
    g = g.merge(r, on='GID_4', how='left', validate='1:1')
    assert g.HR.notna().all() and len(g) == 654
    out = os.path.join(fc, 'Data', 'Excel_Sheets', 'Results', 'Spatial'); os.makedirs(out, exist_ok=True)

    wq = Queen.from_dataframe(g, use_index=False)
    islands = list(wq.islands)
    w = attach_islands(wq, KNN.from_dataframe(g, k=1)) if islands else wq
    w.transform = 'r'
    print('units', w.n, '| islands fixed:', len(islands), '| mean neighbours', round(np.mean(list(w.cardinalities.values())), 2))

    rows = []
    for v in ['HR', 'H', 'E', 'V', 'S', 'AC']:
        np.random.seed(SEED); m = Moran(g[v].values, w, permutations=PERM)
        rows.append(dict(variable=v, morans_I=m.I, expected_I=m.EI, z_sim=m.z_sim, p_sim=m.p_sim, permutations=PERM))
    gm = pd.DataFrame(rows); gm.round(4).to_csv(os.path.join(out, 'Global_Morans_I.csv'), index=False)

    np.random.seed(SEED); lm = Moran_Local(g.HR.values, w, permutations=PERM, n_jobs=1)
    g['LISA_Ii'] = lm.Is; g['LISA_p'] = lm.p_sim; g['LISA_q'] = lm.q
    g['LISA_cluster'] = np.where(lm.p_sim < 0.05, pd.Series(lm.q).map(LABELS), 'Not significant')
    thr = fdr(lm.p_sim, 0.05)
    g['LISA_cluster_FDR'] = np.where(lm.p_sim <= thr, pd.Series(lm.q).map(LABELS), 'Not significant')
    keep = ['GID_4', 'District', 'Upazila', 'Union', 'Adm_Type', 'Population', 'HR', 'HR_class', 'LISA_Ii', 'LISA_p', 'LISA_cluster', 'LISA_cluster_FDR']
    g[keep].round(4).to_csv(os.path.join(out, 'LISA_HR.csv'), index=False)
    lay = os.path.join(fc, 'Data', 'GIS', 'Layers'); os.makedirs(lay, exist_ok=True)   # GADM geometry: git-ignored
    g.to_crs(4326).to_file(os.path.join(lay, 'Rajshahi_LISA.gpkg'), driver='GPKG', layer='lisa')

    print(gm.round(3).to_string(index=False))
    s = g.groupby('LISA_cluster').agg(units=('HR', 'size'), population=('Population', 'sum'))
    print(s.to_string()); print('FDR-significant:', g.LISA_cluster_FDR.value_counts().to_dict())
    print(g[g.LISA_cluster == 'High-High'].groupby('District').size().to_string())

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--root', default=ROOT); ap.add_argument('--project', default=ROOT)
    a = ap.parse_args(); main(a.root, a.project)
