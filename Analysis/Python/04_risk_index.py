"""
04_risk_index.py

Builds the heat-risk index: transformation, min–max normalisation, equal-weight components H, E, S, AC,
V = [S + (1 − AC)]/2, HR = H × E × V, Fisher–Jenks classes; descriptive statistics, correlations, VIF,
KMO and Bartlett tests. Writes Data/Excel_Sheets/Results/Tables/.

Usage: python Analysis/Python/04_risk_index.py [--root <repository root>]
"""
import argparse, os, warnings
warnings.filterwarnings('ignore', message='Numba not installed')
import numpy as np, pandas as pd
from scipy import stats
import mapclassify
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # repository root

INDICATORS = {   # name: (component, direction)
    'UTFVI': ('H', +1),
    'PD': ('E', +1), 'BD': ('E', +1),
    'HHS': ('S', +1), 'HQ': ('S', +1), 'DT': ('S', +1), 'NWR': ('S', +1), 'WU': ('S', +1),
    'LR': ('AC', +1), 'NDVI': ('AC', +1), 'MNDWI': ('AC', +1),
    'FE': ('AC', -1), 'EP': ('AC', -1), 'DistToHF': ('AC', -1),
}
CLASSES = ['Very low', 'Low', 'Moderate', 'High', 'Very high']

def transform(x):
    """log-transform heavily skewed, strictly non-negative indicators."""
    sk, ku = stats.skew(x), stats.kurtosis(x)          # kurtosis = excess kurtosis
    if abs(sk) > 2 and ku > 3.5 and x.min() >= 0:
        c = 0 if x.min() > 0 else x[x > 0].min() / 2   # offset only when zeros exist
        return np.log10(x + c), f'log10(x+{c:.4g})', sk, ku
    return x, 'none', sk, ku

def minmax(x, lo=0.0, hi=1.0):
    return lo + (hi - lo) * (x - x.min()) / (x.max() - x.min())

def normalise(df, ind=None):
    ind = INDICATORS if ind is None else ind
    norm, log = pd.DataFrame(index=df.index), []
    for v, (comp, d) in ind.items():
        xt, how, sk, ku = transform(df[v].astype(float))
        z = minmax(xt)
        norm[v] = z if d > 0 else 1 - z
        log.append(dict(indicator=v, component=comp, direction='+' if d > 0 else '-', transform=how,
                        skewness=round(sk, 3), excess_kurtosis=round(ku, 3),
                        mean=df[v].mean(), sd=df[v].std(), min=df[v].min(), median=df[v].median(), max=df[v].max()))
    return norm, pd.DataFrame(log)

def components(norm, weights=None, ind=None):
    """equal-weight (or given-weight) arithmetic mean of normalised indicators per component."""
    ind = INDICATORS if ind is None else ind
    out = {}
    for comp in ['H', 'E', 'S', 'AC']:
        cols = [v for v, (c, _) in ind.items() if c == comp]
        w = np.ones(len(cols)) / len(cols) if weights is None else np.array([weights[c] for c in cols])
        out[comp] = norm[cols].values @ (w / w.sum())
    out = pd.DataFrame(out, index=norm.index)
    out['V'] = (out.S + (1 - out.AC)) / 2
    return out

def risk(comp, how='multiplicative', floor=0.01):
    h, e, v = (minmax(comp[c], floor, 1) for c in ['H', 'E', 'V'])
    if how == 'multiplicative':
        r = h * e * v
    elif how == 'geometric':
        r = (h * e * v) ** (1 / 3)
    elif how == 'additive':
        r = (h + e + v) / 3
    else:
        raise ValueError(how)
    return minmax(r)

def kmo_bartlett(X):
    R = np.corrcoef(X, rowvar=False); n, p = X.shape
    inv = np.linalg.pinv(R); d = np.sqrt(np.outer(np.diag(inv), np.diag(inv))); P = -inv / d
    np.fill_diagonal(R, 0); np.fill_diagonal(P, 0)
    kmo = (R ** 2).sum() / ((R ** 2).sum() + (P ** 2).sum())
    Rf = np.corrcoef(X, rowvar=False)
    chi2 = -(n - 1 - (2 * p + 5) / 6) * np.log(np.linalg.det(Rf)); dfree = p * (p - 1) / 2
    return kmo, chi2, dfree, stats.chi2.sf(chi2, dfree)

def vif(X):
    X = (X - X.mean()) / X.std(); out = {}
    for c in X.columns:
        y, Z = X[c].values, X.drop(columns=c).values
        Z = np.column_stack([np.ones(len(Z)), Z]); beta, *_ = np.linalg.lstsq(Z, y, rcond=None)
        r2 = 1 - ((y - Z @ beta) ** 2).sum() / ((y - y.mean()) ** 2).sum()
        out[c] = 1 / (1 - r2)
    return pd.Series(out)

def main(fc):
    d = pd.read_csv(os.path.join(fc, 'Data', 'Excel_Sheets', 'Inputs', 'Analysis_Dataset.csv')).set_index('GID_4')
    t = os.path.join(fc, 'Data', 'Excel_Sheets', 'Results', 'Tables'); os.makedirs(t, exist_ok=True)

    norm, desc = normalise(d)
    comp = components(norm)
    comp['HR'] = risk(comp, 'multiplicative')
    fj = mapclassify.FisherJenks(comp.HR.values, k=5)
    comp['HR_class'] = [CLASSES[i] for i in fj.yb]
    comp['HR_class_quintile'] = pd.qcut(comp.HR, 5, labels=CLASSES).astype(str)
    comp['HR_rank'] = comp.HR.rank(ascending=False, method='min').astype(int)

    ids = d[['District', 'Upazila', 'Union', 'Adm_Type', 'Population']]
    res = ids.join(norm.add_prefix('n_')).join(comp)
    res.to_csv(os.path.join(t, 'Risk_Index.csv'))
    desc.round(4).to_csv(os.path.join(t, 'Indicator_Descriptives.csv'), index=False)

    # correlation (raw indicators incl. the removed NDBI, Spearman) and VIF (normalised, indicators used)
    cols = list(INDICATORS)
    d[['UTFVI', 'PD', 'BD', 'NDBI'] + cols[3:]].corr(method='spearman').round(3).to_csv(os.path.join(t, 'Indicator_Correlation_Spearman.csv'))
    vifs = vif(norm[[c for c in cols if c != 'UTFVI']]).round(2).rename('VIF_all_indicators').to_frame()
    for c_ in ['E', 'S', 'AC']:
        cc = [v for v, (k, _) in INDICATORS.items() if k == c_]
        vifs.loc[cc, 'VIF_within_component'] = vif(norm[cc]).round(2)
    vifs.to_csv(os.path.join(t, 'Indicator_VIF.csv'), index_label='indicator')

    kb = []
    for c_ in ['E', 'S', 'AC']:
        cc = [v for v, (k, _) in INDICATORS.items() if k == c_]
        k, chi2, dfree, p = kmo_bartlett(norm[cc].values)
        kb.append(dict(component=c_, n_indicators=len(cc), KMO=round(k, 3), Bartlett_chi2=round(chi2, 1), df=int(dfree), p_value=p,
                       PCA_suitable='yes' if (k >= 0.6 and p < 0.05) else 'no (KMO < 0.6)' if k < 0.6 else 'no'))
    pd.DataFrame(kb).to_csv(os.path.join(t, 'Component_KMO_Bartlett.csv'), index=False)

    cs = res.groupby('HR_class').agg(units=('HR', 'size'), population=('Population', 'sum'),
                                     HR_min=('HR', 'min'), HR_max=('HR', 'max')).reindex(CLASSES)
    cs['population_share_pct'] = (100 * cs.population / cs.population.sum()).round(1)
    cs.to_csv(os.path.join(t, 'Risk_Class_Summary.csv'))
    print(desc[['indicator', 'transform', 'skewness']].to_string(index=False))
    print(pd.DataFrame(kb).to_string(index=False)); print(cs.to_string())

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--root', default=ROOT)
    main(ap.parse_args().root)
