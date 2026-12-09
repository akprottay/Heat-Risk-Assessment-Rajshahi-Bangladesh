"""
05_sensitivity.py

Sensitivity and uncertainty analysis: nine weighting × aggregation models, 1,000 Monte Carlo weight sets,
hot-spot certainty, component importance and alternative data choices. Writes Data/Excel_Sheets/Results/Sensitivity/.

Usage: python Analysis/Python/05_sensitivity.py [--root <repository root>]
"""
import argparse, os, sys, warnings
warnings.filterwarnings('ignore', message='Numba not installed')
import numpy as np, pandas as pd
from scipy.stats import spearmanr
import mapclassify

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # repository root
ri = importlib.import_module('04_risk_index')
IND, CLASSES = ri.INDICATORS, ri.CLASSES
COMPS = ['E', 'S', 'AC']

def cols_of(c): return [v for v, (k, _) in IND.items() if k == c]

def pca_weights(norm):
    """Nicoletti et al. (2000): squared loadings of retained PCs (eigenvalue > 1), weighted by explained variance."""
    w = {}
    for c in COMPS:
        X = norm[cols_of(c)].values; X = (X - X.mean(0)) / X.std(0)
        ev, vec = np.linalg.eigh(np.corrcoef(X, rowvar=False)); o = np.argsort(ev)[::-1]; ev, vec = ev[o], vec[:, o]
        keep = max(1, int((ev > 1).sum()))
        load2 = (vec[:, :keep] * np.sqrt(ev[:keep])) ** 2
        sq = load2 / load2.sum(0)                     # scaled squared loadings per PC
        share = ev[:keep] / ev[:keep].sum()
        wi = (sq * share).max(1)                      # each indicator assigned to the PC where it loads most
        wi = wi / wi.sum()
        w.update(dict(zip(cols_of(c), wi)))
    w['UTFVI'] = 1.0
    return w

def entropy_weights(norm):
    w = {}
    for c in COMPS:
        X = norm[cols_of(c)].values + 1e-9; P = X / X.sum(0); n = len(X)
        e = -(P * np.log(P)).sum(0) / np.log(n); d = 1 - e
        w.update(dict(zip(cols_of(c), d / d.sum())))
    w['UTFVI'] = 1.0
    return w

def classify(hr):
    """quintile classes (0-4). Used to COMPARE models: Fisher-Jenks breaks move with the shape of each
    model's score distribution, so Jenks classes are not comparable across aggregation rules."""
    return pd.qcut(pd.Series(hr).rank(method='first'), 5, labels=False).values

def model(norm, weights, agg):
    comp = ri.components(norm, weights)
    return ri.risk(comp, agg)

def top(s, q=0.2): return set(s[s >= s.quantile(1 - q)].index)

def compare(base, alt, base_cls, alt_cls):
    return dict(spearman=spearmanr(base, alt).statistic,
                same_class=(base_cls == alt_cls).mean(), within_one_class=(np.abs(base_cls - alt_cls) <= 1).mean(),
                top20_overlap=len(top(base) & top(alt)) / len(top(base)))

def main(fc, runs, seed):
    d = pd.read_csv(os.path.join(fc, 'Data', 'Excel_Sheets', 'Inputs', 'Analysis_Dataset.csv')).set_index('GID_4')
    out = os.path.join(fc, 'Data', 'Excel_Sheets', 'Results', 'Sensitivity'); os.makedirs(out, exist_ok=True)
    norm, _ = ri.normalise(d)
    base_comp = ri.components(norm); base = ri.risk(base_comp, 'multiplicative'); base_cls = classify(base.values)

    # ---- 1-2. model grid and consensus ----------------------------------
    W = {'equal': None, 'PCA': pca_weights(norm), 'entropy': entropy_weights(norm)}
    pd.DataFrame({k: v for k, v in W.items() if v is not None}).round(4) \
      .to_csv(os.path.join(out, 'Weights_PCA_Entropy.csv'), index_label='indicator')
    grid, hr_all, hi_count = [], pd.DataFrame(index=d.index), pd.Series(0, index=d.index)
    for wn, w in W.items():
        for agg in ['multiplicative', 'geometric', 'additive']:
            hr = model(norm, w, agg); cls = classify(hr.values); name = f'{wn}|{agg}'
            hr_all[name] = hr; hi_count += (cls == 4)
            grid.append(dict(model=name, weighting=wn, aggregation=agg, **compare(base, hr, base_cls, cls)))
    pd.DataFrame(grid).round(3).to_csv(os.path.join(out, 'Model_Grid_Agreement.csv'), index=False)
    hr_all.round(4).to_csv(os.path.join(out, 'Model_Grid_HR_by_unit.csv'))

    # ---- 3. Monte Carlo weights ------------------------------------------
    rng = np.random.default_rng(seed); ranks = np.empty((runs, len(d)))
    for r in range(runs):
        w = {'UTFVI': 1.0}
        for c in COMPS:
            cc = cols_of(c); w.update(dict(zip(cc, rng.dirichlet(np.ones(len(cc))))))
        ranks[r] = model(norm, w, 'multiplicative').rank(ascending=False).values
    base_rank = base.rank(ascending=False)
    q = np.percentile(ranks, [5, 50, 95], axis=0)
    unc = pd.DataFrame({'rank_baseline': base_rank.values, 'rank_MC_p05': q[0], 'rank_MC_median': q[1], 'rank_MC_p95': q[2],
                        'rank_MC_width90': q[2] - q[0],
                        'share_runs_top20pct': (ranks <= 0.2 * len(d)).mean(0),
                        'models_top20_of9': hi_count.values,
                        'HR_baseline': base.values,
                        'class_baseline_jenks': [CLASSES[i] for i in mapclassify.FisherJenks(base.values, k=5).yb]}, index=d.index)
    unc = d[['District', 'Upazila', 'Union', 'Adm_Type']].join(unc)
    unc['certainty'] = np.select([(unc.share_runs_top20pct >= 0.9) & (unc.models_top20_of9 >= 7),
                                  (unc.share_runs_top20pct >= 0.5) | (unc.models_top20_of9 >= 5)],
                                 ['robust hot spot', 'probable hot spot'], 'not a hot spot')
    unc.round(3).to_csv(os.path.join(out, 'Uncertainty_by_unit.csv'))

    # ---- 4. component importance (baseline and the original indicator set) ----
    IND_NDBI = dict(IND); IND_NDBI['NDBI'] = ('E', +1)
    IND_NONDVI = {k: v for k, v in IND.items() if k != 'NDVI'}
    IND_NOENV = {k: v for k, v in IND.items() if k not in ('NDVI', 'MNDWI')}   # AC without environmental cooling indicators
    imps = []
    for label, ind in [('baseline (E = PD, BD)', IND), ('original set (E = PD, BD, NDBI)', IND_NDBI)]:
        n_ = ri.normalise(d, ind)[0]; c_ = ri.components(n_, ind=ind); hr_ = ri.risk(c_)
        h, e, v = (ri.minmax(c_[c], 0.01, 1) for c in ['H', 'E', 'V'])
        lhr = np.log(h * e * v)
        imp = pd.DataFrame({'indicator_set': label, 'component': ['H', 'E', 'V'],
                            'share_var_logHR': [np.cov(np.log(x), lhr)[0, 1] / lhr.var() for x in (h, e, v)],
                            'r2_with_HR': [np.corrcoef(x, hr_)[0, 1] ** 2 for x in (h, e, v)],
                            'spearman_H_E': spearmanr(c_.H, c_.E).statistic})
        imp['r2_normalised'] = imp.r2_with_HR / imp.r2_with_HR.sum(); imps.append(imp)
    imp = pd.concat(imps, ignore_index=True)
    imp.round(3).to_csv(os.path.join(out, 'Component_Importance.csv'), index=False)

    # ---- 5. data robustness ------------------------------------------------
    rob = []
    for label, col in [('H = 2026 only', 'LST_day_2026_C'), ('H = 2012-2026 mean', 'LST_day_2012_2026_C'),
                       ('H = 2022 (census year)', 'LST_day_2022_C'),
                       ('H = Landsat 8/9, 2026 (30 m)', 'LST_Landsat_C')]:
        d2 = d.copy(); d2['UTFVI'] = d2[col]                 # min-max(UTFVI) == min-max(LST)
        n2, _ = ri.normalise(d2); hr = ri.risk(ri.components(n2)); cls = classify(hr.values)
        rob.append(dict(test=label, n_units=len(d), **compare(base, hr, base_cls, cls)))
    for label, ind in [('E with NDBI (original indicator set)', IND_NDBI), ('AC without NDVI', IND_NONDVI),
                       ('AC without NDVI and MNDWI', IND_NOENV)]:
        n2, _ = ri.normalise(d, ind); hr = ri.risk(ri.components(n2, ind=ind)); cls = classify(hr.values)
        rob.append(dict(test=label, n_units=len(d), **compare(base, hr, base_cls, cls)))
    for label, mask in [('exclude low-observation units', d.flag_lowobs_VIIRS == 0),
                        ('exclude water > 30 % units', d.flag_water30 == 0),
                        ('exclude units < 1 km2', d.flag_small_unit == 0),
                        ('exclude dense outdated polygons', d.flag_dense_polygon == 0),
                        ('normalise without the 30 RCC wards', d.Adm_Type != 'Ward')]:
        d2 = d[mask]; n2, _ = ri.normalise(d2); hr = ri.risk(ri.components(n2)); cls = classify(hr.values)
        b = ri.minmax(base[mask]); bc = classify(b.values)
        rob.append(dict(test=label, n_units=int(mask.sum()), **compare(b, hr, bc, cls)))
    pd.DataFrame(rob).round(3).to_csv(os.path.join(out, 'Robustness_Data_Choices.csv'), index=False)

    print(pd.DataFrame(grid).round(3).to_string(index=False)); print(imp.round(3).to_string(index=False))
    print(pd.DataFrame(rob).round(3).to_string(index=False)); print(unc.certainty.value_counts().to_string())

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--root', default=ROOT)
    ap.add_argument('--runs', type=int, default=1000); ap.add_argument('--seed', type=int, default=42)
    a = ap.parse_args(); main(a.root, a.runs, a.seed)
