"""
09_framework_figure.py

Methodological framework flowchart. Writes Maps_Figures/Fig02_Framework.png.

Usage: python Analysis/Python/09_framework_figure.py [--out Maps_Figures]
"""
import argparse, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # repository root

BASE, MID, SMALL = 9, 8, 7
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Helvetica', 'Liberation Sans', 'DejaVu Sans'], 'font.size': BASE, 'savefig.dpi': 600,
                     'savefig.bbox': 'tight', 'pdf.fonttype': 42, 'mathtext.default': 'regular'})
INK = '#252525'
HEAD_FC = '#d9d9d9'
PANEL_FC = '#f4f4f4'
CLASS_COLS = ['#ffffcc', '#fed976', '#fd8d3c', '#e31a1c', '#800026']      # as Fig. 2
LISA_COLS = {'HH': '#d7191c', 'LL': '#2c7bb6', 'HL': '#fdae61', 'LH': '#abd9e9'}  # as Fig. 3


def box(ax, x, y, w, h, text='', fs=SMALL, bold=False, fc='white', ls='-', lw=0.7, tc=INK, italic=False, va='center'):
    ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec=INK, lw=lw, ls=ls, zorder=2))
    if text:
        ty = y + h / 2 if va == 'center' else y + h - 0.8
        ax.text(x + w / 2, ty, text, ha='center', va=va, fontsize=fs, color=tc, zorder=3,
                fontweight='bold' if bold else 'normal', style='italic' if italic else 'normal', linespacing=1.15)


def arrow(ax, x0, y0, x1, y1):
    ax.annotate('', xy=(x1, y1), xytext=(x0, y0), zorder=4,
                arrowprops=dict(arrowstyle='-|>', lw=0.8, color=INK, mutation_scale=7, shrinkA=0, shrinkB=0))


def line(ax, xs, ys):
    ax.plot(xs, ys, color=INK, lw=0.8, zorder=1, solid_capstyle='butt')


def draw():
    fig, ax = plt.subplots(figsize=(7.2, 6.0))
    ax.set_xlim(0, 100); ax.set_ylim(0, 80); ax.axis('off')

    C1, C2, C3, C4 = (0.3, 19.2), (23.0, 22.0), (48.5, 24.0), (76.4, 23.4)
    TOP = 72.0
    for (x, w), t in zip([C1, C2, C3, C4], ['DATA\nSOURCES', 'INDICATOR\nFRAMEWORK', 'INDEX\nCOMPUTATION',
                                           'ROBUSTNESS &\nSPATIAL ANALYSIS']):
        box(ax, x, TOP + 1.5, w, 6.3, t, fs=MID, bold=True)

    # ---------- column 1: data sources ----------
    src = [('VIIRS S-NPP LST\n(VNP21A1D v2)\nMar–May 2022–2026', 'UTFVI'),
           ('Sentinel-2 MSI\n(Cloud Score+)\nMar–May 2026', 'NDVI, MNDWI'),
           ('Google Open\nBuildings v3\n(confidence ≥ 0.75)', 'BD'),
           ('OSM health facilities\n+ WorldPop 2020', 'DistToHF'),
           ('BBS Census 2022\n(union tables)', 'PD, HHS, HQ, DT,\nNWR, WU, LR, FE, EP'),
           ('GADM 4.1\nboundaries', '654 analysis units')]
    h, gap = 10.6, 1.3
    ys = [TOP - (i + 1) * h - i * gap for i in range(len(src))]
    x, w = C1
    for (t, o), y in zip(src, ys):
        box(ax, x, y, w, h)
        ax.text(x + w / 2, y + h - 0.7, t, ha='center', va='top', fontsize=SMALL, color=INK, zorder=3, linespacing=1.15)
        ax.text(x + w / 2, y + 0.6, ('→ ' + o) if '\n' not in o else o, ha='center', va='bottom', fontsize=SMALL,
                style='italic', color='#525252', zorder=3, linespacing=1.1)
    bus1 = 21.1
    for y in ys[:5]:
        line(ax, [x + w, bus1], [y + h / 2] * 2)

    # ---------- column 2: indicator framework ----------
    x, w = C2
    hy0, hy1 = 63.0, 72.0
    box(ax, x, hy0, w, hy1 - hy0, fc=PANEL_FC)
    box(ax, x, hy1 - 3.2, w, 3.2, 'HAZARD (H)', fs=MID, bold=True, fc=HEAD_FC)
    box(ax, x + 3, hy0 + 1.3, w - 6, 3.6, 'UTFVI')
    ey0, ey1 = 48.5, 61.0
    box(ax, x, ey0, w, ey1 - ey0, fc=PANEL_FC)
    box(ax, x, ey1 - 3.2, w, 3.2, 'EXPOSURE (E)', fs=MID, bold=True, fc=HEAD_FC)
    bw = (w - 6 - 1.5) / 2
    box(ax, x + 3, ey0 + 5.0, bw, 3.6, 'PD')
    box(ax, x + 3 + bw + 1.5, ey0 + 5.0, bw, 3.6, 'BD')
    ax.text(x + w / 2, ey0 + 0.7, 'NDBI removed\n(collinear with UTFVI)', ha='center',
            va='bottom', fontsize=SMALL, style='italic', color='#525252', linespacing=1.1)
    vy0, vy1 = 0.8, 46.5
    box(ax, x, vy0, w, vy1 - vy0, fc=PANEL_FC)
    box(ax, x, vy1 - 3.2, w, 3.2, 'VULNERABILITY (V)', fs=MID, bold=True, fc=HEAD_FC)
    cw, cw2 = 10.2, w - 10.2
    ax.text(x + cw / 2 + 0.5, vy1 - 4.3, 'Sensitivity\n(S)', ha='center', va='top', fontsize=SMALL, fontweight='bold')
    ax.text(x + cw + cw2 / 2, vy1 - 4.3, 'Adaptive\ncapacity\n(AC)', ha='center', va='top', fontsize=SMALL,
            fontweight='bold')
    line(ax, [x + cw, x + cw], [vy0 + 4.0, vy1 - 10.5])
    bh, bg = 3.6, 1.3
    y_start = vy1 - 14.8
    for i, t in enumerate(['HHS', 'HQ', 'DT', 'NWR', 'WU']):
        box(ax, x + 1.3, y_start - i * (bh + bg), cw - 2.6, bh, t)
    for i, t in enumerate(['LR', 'NDVI', 'MNDWI', 'FE (−)', 'EP (−)', 'DistToHF (−)']):
        box(ax, x + cw + 0.4, y_start - i * (bh + bg), cw2 - 0.8, bh, t)
    ax.text(x + w / 2, vy0 + 0.7, '(−) = reverse-coded', ha='center', va='bottom', fontsize=SMALL,
            style='italic', color='#525252')
    hm, em, vm = (hy0 + hy1) / 2, (ey0 + ey1) / 2, (vy0 + vy1) / 2
    line(ax, [bus1, bus1], [ys[4] + h / 2, hm])
    for ym in (hm, em, vm):
        arrow(ax, bus1, ym, x, ym)
    bus2 = 46.8
    for ym in (hm, em, vm):
        line(ax, [x + w, bus2], [ym] * 2)

    # ---------- column 3: index computation ----------
    x, w = C3
    b1y, b1h = 64.5, 7.5
    box(ax, x, b1y, w, b1h, 'Log10 of skewed indicators\n(PD, BD, DT, WU, EP)')
    line(ax, [bus2, bus2], [vm, b1y + b1h / 2])
    arrow(ax, bus2, b1y + b1h / 2, x, b1y + b1h / 2)
    b2y, b2h = 52.0, 10.0
    box(ax, x, b2y, w, b2h)
    ax.text(x + w / 2, b2y + b2h - 0.8, 'Min–max normalisation', ha='center', va='top', fontsize=SMALL)
    ax.text(x + w / 2, b2y + b2h / 2 - 0.3, r'$X_{norm} = \dfrac{X - X_{min}}{X_{max} - X_{min}}$', ha='center',
            va='center', fontsize=MID)
    ax.text(x + w / 2, b2y + 0.6, '(−) indicators: 1 − X$_{norm}$', ha='center', va='bottom', fontsize=SMALL)
    arrow(ax, x + w / 2, b1y, x + w / 2, b2y + b2h)
    rg = 1.0; rw = (w - 3 * rg) / 4
    ry, rh = 38.5, 5.5
    rx = [x + i * (rw + rg) for i in range(4)]
    for xx, t in zip(rx, ['H', 'E', 'S', 'AC']):
        box(ax, xx, ry, rw, rh, t, fs=MID, bold=True)
    sy = ry + rh + 2.2
    line(ax, [x + w / 2, x + w / 2], [b2y, sy])
    ax.text(x + w / 2 - 0.8, (b2y + sy) / 2 + 0.3, 'Equal-weight\nmean', ha='right', va='center', fontsize=SMALL,
            style='italic')
    line(ax, [rx[0] + rw / 2, rx[3] + rw / 2], [sy] * 2)
    for xx in rx:
        arrow(ax, xx + rw / 2, sy, xx + rw / 2, ry + rh)
    vx0 = rx[2]; vw = rx[3] + rw - vx0
    vby, vbh = 28.0, 6.0
    vx0 = rx[1] + rw / 2 + 1.0; vw = x + w - vx0
    box(ax, vx0, vby, vw, vbh, r'$V = \dfrac{S + (1 - AC)}{2}$')
    for xx in rx[2:]:
        arrow(ax, xx + rw / 2, ry, xx + rw / 2, vby + vbh)
    hry, hrh = 13.8, 10.5
    box(ax, x, hry, w, hrh, lw=1.8)
    ax.text(x + w / 2, hry + hrh - 0.9, 'Heat Risk Index', ha='center', va='top', fontsize=MID, fontweight='bold')
    ax.text(x + w / 2, hry + hrh / 2 - 0.2, 'HR = H × E × V', ha='center', va='center', fontsize=BASE,
            fontweight='bold')
    ax.text(x + w / 2, hry + 0.8, 'H, E, V rescaled to 0.01–1', ha='center', va='bottom', fontsize=SMALL,
            style='italic', color='#525252')
    for xx in rx[:2]:
        arrow(ax, xx + rw / 2, ry, xx + rw / 2, hry + hrh)
    arrow(ax, vx0 + vw / 2, vby, vx0 + vw / 2, hry + hrh)
    jy, jh = 6.6, 5.0
    box(ax, x, jy, w, jh, 'Fisher–Jenks natural breaks\n(5 classes)')
    arrow(ax, x + w / 2, hry, x + w / 2, jy + jh)
    c5 = w / 5; sty = 2.6
    for i, c in enumerate(CLASS_COLS):
        ax.add_patch(Rectangle((x + i * c5, sty), c5, 2.6, fc=c, ec=INK, lw=0.5, zorder=2))
    arrow(ax, x + w / 2, jy, x + w / 2, sty + 2.6)
    ax.text(x, sty - 0.4, 'Very low', ha='left', va='top', fontsize=SMALL)
    ax.text(x + w, sty - 0.4, 'Very high', ha='right', va='top', fontsize=SMALL)

    # ---------- column 4: robustness & spatial analysis ----------
    x, w = C4
    P = [(51.0, 72.0, 'Sensitivity &\nuncertainty',
          '3 weightings ×\n3 aggregations\n= 9 models\nMonte Carlo: 1,000 runs\n'
          'Alternative data choices', '→ hot-spot certainty'),
         (34.0, 49.0, 'Validation',
          'Poverty Map 2022\nMeta RWI\nERA5-Land air temp.\nBMD station Tmax\n'
          'RCC ward hot spots', None),
         (0.8, 32.5, 'Spatial\nautocorrelation',
          "Global Moran's I\nLocal Moran's I (LISA)\nQueen weights,\n999 permutations, FDR", None)]
    for y0, y1, head, body, foot in P:
        box(ax, x, y0, w, y1 - y0, ls=(0, (3, 2)), lw=0.9)
        ax.text(x + w / 2, y1 - 0.8, head, ha='center', va='top', fontsize=MID, fontweight='bold', linespacing=1.1)
        ax.text(x + w / 2, y1 - (6.6 if '\n' in head else 4.0), body, ha='center', va='top', fontsize=SMALL, linespacing=1.25)
        if foot:
            ax.text(x + w / 2, y0 + 0.8, foot, ha='center', va='bottom', fontsize=SMALL, style='italic',
                    color='#525252')
    gw, gh = (w - 4.0 - 1.2) / 2, 4.2
    for (lab, c), (i, j) in zip(LISA_COLS.items(), [(0, 0), (1, 0), (0, 1), (1, 1)]):
        xx, yy = x + 2.0 + i * (gw + 1.2), 7.5 - j * (gh + 1.2)
        box(ax, xx, yy, gw, gh, lab, fs=SMALL, bold=True, fc=c, tc='white' if lab in ('HH', 'LL') else INK)
    bus3 = 74.6
    line(ax, [C3[0] + C3[1], bus3], [hry + hrh / 2] * 2)
    mids = [(a + b) / 2 for a, b, *_ in P]
    line(ax, [bus3, bus3], [min(mids), max(mids)])
    for ym in mids:
        arrow(ax, bus3, ym, x, ym)
    return fig


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(ROOT, 'Maps_Figures'))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    fig = draw()
    p = os.path.join(a.out, 'Fig02_Framework.png')
    fig.savefig(p)
    print('saved', p)
