"""
08_figures.py

Maps and charts (study area, H/E/V/HR, LISA, hot-spot certainty, sensitivity, validation, Fig. S1).
Writes Maps_Figures/. Needs Data/GIS/boundaries/ (GADM) and Natural Earth.

Usage: python Analysis/Python/08_figures.py [--root <repository root>]
"""
import argparse, os
import numpy as np, pandas as pd, geopandas as gpd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Rectangle, FancyArrow
from matplotlib.lines import Line2D
from matplotlib.colors import ListedColormap, BoundaryNorm
from scipy.stats import spearmanr
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # repository root

# ------------------------------------------------------------------ style
# Springer Nature artwork guidelines: Helvetica/Arial lettering of 8-12 pt at final size, little variation in type
# size, lines >= 0.3 pt, combination art >= 600 dpi, double-column width 174 mm.
# Three sizes only: panel letters 10 pt bold > titles 9 pt > all other text 8 pt.
LETTER, BASE, SMALL = 10, 9, 8
MID = SMALL
plt.rcParams.update({
    'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Helvetica', 'Liberation Sans', 'DejaVu Sans'],
    'font.size': SMALL, 'axes.titlesize': BASE, 'axes.labelsize': SMALL,
    'xtick.labelsize': SMALL, 'ytick.labelsize': SMALL, 'legend.fontsize': SMALL, 'legend.title_fontsize': SMALL,
    'legend.frameon': False, 'axes.titlelocation': 'left', 'axes.titleweight': 'normal', 'axes.spines.top': False,
    'axes.spines.right': False, 'xtick.direction': 'out', 'ytick.direction': 'out', 'axes.linewidth': 0.6,
    'savefig.dpi': 600, 'savefig.bbox': 'tight', 'savefig.pad_inches': 0.03, 'pdf.fonttype': 42, 'ps.fonttype': 42})
PAGE_W = 174 / 25.4             # Springer double-column width, 174 mm (6.85 in)
LAT0 = 24.55                    # mid latitude of the division
ASPECT = 1 / np.cos(np.radians(LAT0))
GREY_LINE = '#4d4d4d'
CLASS_COLS = ['#ffffcc', '#fed976', '#fd8d3c', '#e31a1c', '#800026']          # YlOrRd, 5 classes
CLASSES = ['Very low', 'Low', 'Moderate', 'High', 'Very high']
LISA_COLS = {'High-High': '#d7191c', 'High-Low': '#fdae61', 'Low-High': '#abd9e9',
             'Low-Low': '#2c7bb6', 'Not significant': '#e6e6e6'}
DISTRICT_LABEL = {'Bogra': 'Bogura', 'Nawabganj': 'Chapainawabganj'}
# page layout of the map figures (inches): left margin for latitude labels, gutter between map columns, right margin
L_IN, GUT_IN, R_IN = 0.40, 0.10, 0.04
TITLE_IN, XLAB_IN = 0.22, 0.24          # space for a title above a map, and for longitude labels below it

# ------------------------------------------------------------------ map furniture
def map_frame(ax, extent, grid_step=0.5, left=True, bottom=True):
    x0, y0, x1, y1 = extent
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect(ASPECT, adjustable='box', anchor='NW')
    for s in ax.spines.values():          # no frame (not required by the journal); the grid carries the coordinates
        s.set_visible(False)
    ax.tick_params(length=0)
    xt = np.arange(np.ceil(x0 / grid_step) * grid_step, x1, grid_step)
    yt = np.arange(np.ceil(y0 / grid_step) * grid_step, y1, grid_step)
    ax.set_xticks(xt); ax.set_yticks(yt)
    ax.set_xticklabels([f'{v:.1f}°E' for v in xt] if bottom else [])
    ax.set_yticklabels([f'{v:.1f}°N' for v in yt] if left else [], rotation=90, va='center')
    ax.tick_params(length=2.5, width=0.5, pad=1.5)
    ax.set_xlabel(''); ax.set_ylabel('')
    ax.grid(True, color='#bdbdbd', lw=0.3, ls=(0, (3, 3)), zorder=0)

def north_arrow(ax, x=0.955, y=0.80, size=0.10):
    """north arrow in the top-right corner of every map (same place on every panel)."""
    ax.annotate('', xy=(x, y + size), xytext=(x, y), xycoords='axes fraction',
                arrowprops=dict(arrowstyle='-|>', lw=0.9, color='black', mutation_scale=9), zorder=20)
    ax.text(x, y + size + 0.01, 'N', transform=ax.transAxes, ha='center', va='bottom', fontsize=SMALL,
            fontweight='bold', zorder=20)

def scale_bar(ax, km=50, x=None, y=0.035, segments=2):
    """bar of `km` kilometres in the bottom-right corner (x = start as axes fraction; default: right-aligned)."""
    x0, x1 = ax.get_xlim(); y0, y1 = ax.get_ylim()
    deg = km / (111.32 * np.cos(np.radians(LAT0)))
    if x is None:
        x = 0.86 - deg / (x1 - x0)
    bx, by = x0 + x * (x1 - x0), y0 + y * (y1 - y0); h = 0.012 * (y1 - y0)
    for i in range(segments):
        ax.add_patch(Rectangle((bx + i * deg / segments, by), deg / segments, h, lw=0.5, ec='black',
                               fc='black' if i % 2 == 0 else 'white', zorder=20))
    vals = np.linspace(0, km, segments + 1)
    for i, v in enumerate(vals):
        ax.text(bx + i * deg / segments, by + 1.6 * h, f'{v:g}' + (' km' if i == len(vals) - 1 else ''),
                ha='left' if i == len(vals) - 1 else 'center', va='bottom', fontsize=SMALL, zorder=20)

def boxed_letter(ax, letter):
    """bold panel letter in the top-left corner of the map (no box)."""
    from matplotlib.offsetbox import AnchoredText
    at = AnchoredText(letter, loc='upper left', frameon=False, pad=0.0, borderpad=0.0,
                      prop=dict(fontsize=LETTER, fontweight='bold'))
    at.patch.set_boxstyle('square,pad=0'); at.patch.set_linewidth(0.6); at.patch.set_edgecolor('black')
    at.set_zorder(25); ax.add_artist(at)

def title(ax, t, fs=None):
    ax.text(0.0, 1.0 + 0.06 / ax.get_position().height / ax.figure.get_figheight(), t, transform=ax.transAxes,
            ha='left', va='bottom', fontsize=fs or BASE)

def legend_below(ax, handles, ncol=2, y=None, center=False, title_=None):
    if y is None:
        y = -(XLAB_IN + 0.04) / (ax.get_position().height * ax.figure.get_figheight())
    ax.legend(handles=handles, loc='upper center' if center else 'upper left', bbox_to_anchor=(0.5 if center else 0.0, y),
              ncol=ncol, handlelength=1.3, handleheight=0.9, labelspacing=0.3, columnspacing=1.0, borderaxespad=0,
              fontsize=SMALL, title=title_, title_fontsize=SMALL, alignment='left')

def map_ratio(ex):
    """height / width of a map frame with extent ex at the division's aspect."""
    x0, y0, x1, y1 = ex
    return (y1 - y0) * ASPECT / (x1 - x0)

def add_axes_in(fig, x, y, w, h):
    """axes placed in inches from the lower-left corner of the figure."""
    W, H = fig.get_size_inches()
    return fig.add_axes([x / W, y / H, w / W, h / H])

def map_grid(nrows, ncols, ex, bottom_in, top_in=TITLE_IN, row_gap=TITLE_IN, width=PAGE_W):
    """figure with nrows x ncols map frames of identical size, aligned on a common grid (inches)."""
    w = (width - L_IN - R_IN - GUT_IN * (ncols - 1)) / ncols
    h = w * map_ratio(ex)
    H = bottom_in + nrows * h + (nrows - 1) * row_gap + top_in
    fig = plt.figure(figsize=(width, H))
    axs = []
    for r in range(nrows):
        for c in range(ncols):
            x = L_IN + c * (w + GUT_IN)
            y = bottom_in + (nrows - 1 - r) * (h + row_gap)
            axs.append(add_axes_in(fig, x, y, w, h))
    return fig, axs, w, h

# ------------------------------------------------------------------ data
def load(fc, project):
    g = gpd.read_file(os.path.join(project, 'Data', 'GIS', 'boundaries', 'Rajshahi_UL.shp'))[['GID_4', 'NAME_2', 'NAME_3', 'NAME_4', 'geometry']]
    r = pd.read_csv(os.path.join(fc, 'Data', 'Excel_Sheets', 'Results', 'Tables', 'Risk_Index.csv'))
    l = pd.read_csv(os.path.join(fc, 'Data', 'Excel_Sheets', 'Results', 'Spatial', 'LISA_HR.csv'))[['GID_4', 'LISA_p', 'LISA_cluster']]
    u = pd.read_csv(os.path.join(fc, 'Data', 'Excel_Sheets', 'Results', 'Sensitivity', 'Uncertainty_by_unit.csv'))[
        ['GID_4', 'certainty', 'models_top20_of9', 'share_runs_top20pct']]
    g = g.merge(r, on='GID_4', validate='1:1').merge(l, on='GID_4', validate='1:1').merge(u, on='GID_4', validate='1:1')
    dist = g.dissolve('NAME_2').reset_index()[['NAME_2', 'geometry']]
    upaz = g.dissolve(['NAME_2', 'NAME_3']).reset_index()[['NAME_2', 'NAME_3', 'geometry']]
    div = g.dissolve().reset_index(drop=True)[['geometry']]
    return g, dist, upaz, div

def extent(div, pad=0.06, bottom=0.17):
    """map extent with a wider band at the bottom that holds the scale bar (and inset) clear of the units."""
    x0, y0, x1, y1 = div.total_bounds
    return (x0 - pad, y0 - bottom, x1 + pad, y1 + pad)

def outline(ax, dist):
    dist.boundary.plot(ax=ax, color='black', lw=0.7, zorder=5)

# ------------------------------------------------------------------ Fig. 1
def _keymap_frame(ax, xlim, ylim, lat_c, xt, yt, xfmt, yfmt, edge='black'):
    ax.set_xlim(*xlim); ax.set_ylim(*ylim); ax.set_aspect(1 / np.cos(np.radians(lat_c)), adjustable='box', anchor='NW')
    ax.set_xticks(xt); ax.set_yticks(yt)
    ax.set_xticklabels([xfmt(v) for v in xt]); ax.set_yticklabels([yfmt(v) for v in yt], rotation=90, va='center')
    for s in ax.spines.values(): s.set_visible(False)
    ax.tick_params(length=0, pad=1.5); ax.set_xlabel(''); ax.set_ylabel('')

def _name_tag(ax, text):
    ax.text(0.97, 0.03, text, transform=ax.transAxes, ha='right', va='bottom', fontsize=SMALL, zorder=20,
            bbox=dict(boxstyle='square,pad=0.2', fc='white', ec='none', alpha=0.9))

def fig1(g, dist, upaz, div, countries, bgd_adm=None):
    """(a) division map; (b) South Asia and (c) Bangladesh key maps of identical size stacked on the right.
    The top of (a) is level with the top of (b) and the bottom of (a) with the bottom of (c)."""
    ex = extent(div); ra = map_ratio(ex)
    r_key = 1.25                                    # height / width of each key map frame
    V_GAP = XLAB_IN + 0.10                          # between (b) and (c): longitude labels of (b)
    G_IN = 0.36                                     # between (a) and the key maps: latitude labels of (b), (c)
    BOT = XLAB_IN + 0.60                            # longitude labels + legend of (a)
    # solve for the key-map width so that the row fills the page width exactly
    w_k = (PAGE_W - L_IN - G_IN - R_IN - V_GAP / ra) / (2 * r_key / ra + 1)
    h_k = r_key * w_k; h_a = 2 * h_k + V_GAP; w_a = h_a / ra
    fig = plt.figure(figsize=(PAGE_W, BOT + h_a + 0.04))
    ax = add_axes_in(fig, L_IN, BOT, w_a, h_a)
    a2 = add_axes_in(fig, L_IN + w_a + G_IN, BOT + h_k + V_GAP, w_k, h_k)
    a3 = add_axes_in(fig, L_IN + w_a + G_IN, BOT, w_k, h_k)
    # (a) Rajshahi Division
    g.plot(ax=ax, fc='#e8e8e8', ec='#9e9e9e', lw=0.15, zorder=2)
    upaz.boundary.plot(ax=ax, color='#525252', lw=0.4, zorder=3)
    dist.boundary.plot(ax=ax, color='black', lw=1.0, zorder=4)
    nudge = {'Nawabganj': (88.33, 24.72)}
    for _, d in dist.iterrows():
        p = d.geometry.representative_point(); px, py = nudge.get(d.NAME_2, (p.x, p.y))
        ax.text(px, py, DISTRICT_LABEL.get(d.NAME_2, d.NAME_2), ha='center', va='center', fontsize=SMALL,
                fontweight='bold', color='#252525', zorder=6,
                bbox=dict(boxstyle='round,pad=0.15', fc='white', ec='none', alpha=0.75))
    map_frame(ax, ex, 0.5)
    north_arrow(ax); scale_bar(ax, km=50)
    legend_below(ax, [Patch(fc='#e8e8e8', ec='#9e9e9e', lw=0.4, label='Union / paurashava / city ward (654)'),
                      Line2D([], [], color='#525252', lw=0.8, label='Upazila / thana'),
                      Line2D([], [], color='black', lw=1.3, label='District')], ncol=2)
    boxed_letter(ax, 'a')
    # (c) Bangladesh: extent set by the key-map ratio
    bx0, bx1 = 87.45, 93.05
    by_span = (bx1 - bx0) * r_key / (1 / np.cos(np.radians(23.7))); by0 = 23.65 - by_span / 2; by1 = by0 + by_span
    bgd0 = bgd_adm[0] if bgd_adm is not None else countries[countries.ADM0_A3 == 'BGD']
    nb = countries.cx[85:95, 19:28.5]
    nb[nb.ADM0_A3 != 'BGD'].plot(ax=a3, fc='#f0f0f0', ec='#bdbdbd', lw=0.3)
    bgd0.plot(ax=a3, fc='white', ec='black', lw=0.6, zorder=2)
    if bgd_adm is not None:   # GADM 4.1 divisions
        bgd_adm[1].boundary.plot(ax=a3, color='#969696', lw=0.35, zorder=3)
    div.plot(ax=a3, fc='#737373', ec='black', lw=0.5, zorder=4)
    a3.plot(90.41, 23.81, 'o', ms=3, mfc='white', mec='black', mew=0.6, zorder=5)
    a3.text(90.55, 23.81, 'Dhaka', fontsize=SMALL, va='center', zorder=5)
    a3.annotate('Rajshahi\nDivision', xy=(89.25, 24.95), xytext=(90.05, 26.15), fontsize=SMALL, ha='left', va='center',
                arrowprops=dict(arrowstyle='-', lw=0.6, color='black'), zorder=5)
    _keymap_frame(a3, (bx0, bx1), (by0, by1), 23.7, [88, 90, 92], [21, 23, 25, 27] if by1 > 27 else [21, 23, 25],
                  lambda v: f'{v:g}°E', lambda v: f'{v:g}°N', edge='#e31a1c')
    _name_tag(a3, 'Bangladesh'); boxed_letter(a3, 'c')
    # (b) South Asia: same frame size, extent set by the same ratio
    sx0, sx1 = 62.0, 100.0
    sy_span = (sx1 - sx0) * r_key / (1 / np.cos(np.radians(22))); sy0 = 22.0 - sy_span / 2; sy1 = sy0 + sy_span
    sa = countries.cx[50:110, -5:50]
    sa[sa.ADM0_A3 != 'BGD'].plot(ax=a2, fc='#f0f0f0', ec='#969696', lw=0.3)
    bgd0.plot(ax=a2, fc='#737373', ec='black', lw=0.4)
    a2.add_patch(Rectangle((bx0, by0), bx1 - bx0, by1 - by0, fill=False, ec='#e31a1c', lw=0.9, zorder=5))
    _keymap_frame(a2, (sx0, sx1), (sy0, sy1), 22, [70, 80, 90], [10, 20, 30, 40],
                  lambda v: f'{v:g}°E', lambda v: f'{v:g}°N')
    _name_tag(a2, 'South Asia'); boxed_letter(a2, 'b')
    return fig

# ------------------------------------------------------------------ Fig. 2 / S1 continuous maps
def _colorbar(fig, cmap, x_in, y_in, w_in, h_in=0.10):
    cax = add_axes_in(fig, x_in, y_in, w_in, h_in)
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(0, 1))
    cb = fig.colorbar(sm, cax=cax, orientation='horizontal'); cb.outline.set_linewidth(0.5)
    cb.set_label('Normalised score (0 = lowest, 1 = highest unit)', fontsize=SMALL)
    cb.ax.tick_params(labelsize=SMALL, length=2, width=0.5)
    return cb

def _city_inset(ax, g, column, cmap, vmin, vmax):
    rcc = g[g.Adm_Type == 'Ward']
    bx0, by0, bx1, by1 = rcc.total_bounds; pad = 0.01
    ins = ax.inset_axes([0.03, 0.12, 0.34, 0.30])
    g.cx[bx0 - 0.05:bx1 + 0.05, by0 - 0.05:by1 + 0.05].plot(column=column, ax=ins, cmap=cmap, vmin=vmin, vmax=vmax,
                                                            ec='#636363', lw=0.2)
    ins.set_xlim(bx0 - pad, bx1 + pad); ins.set_ylim(by0 - pad, by1 + pad); ins.set_aspect(ASPECT)
    ins.set_xticks([]); ins.set_yticks([]); ins.set_xlabel(''); ins.set_ylabel('')
    for sp in ins.spines.values(): sp.set_visible(True); sp.set_linewidth(0.6)
    ins.text(0.03, 0.97, 'Rajshahi City', transform=ins.transAxes, ha='left', va='top', fontsize=SMALL,
             bbox=dict(boxstyle='square,pad=0.15', fc='white', ec='none', alpha=0.85))
    ax.indicate_inset_zoom(ins, edgecolor='black', lw=0.6, alpha=1)

def comp_maps(g, dist, div, cols, titles, letters, class_panel=True):
    """2-column grid of identical map frames; every map has a panel box, north arrow and scale bar.
    Keys: colour bar centred under the continuous maps, class legend centred under the class map."""
    n = len(cols) + (1 if class_panel else 0); nr = int(np.ceil(n / 2)); ex = extent(div)
    KEY_IN = 0.62 if class_panel else 0.55
    fig, axs, w, h = map_grid(nr, 2, ex, bottom_in=XLAB_IN + KEY_IN, row_gap=0.32)
    cmap = plt.get_cmap('YlOrRd')
    for i, (c, t, L) in enumerate(zip(cols, titles, letters)):
        ax = axs[i]
        g.plot(column=c, ax=ax, cmap=cmap, vmin=0, vmax=1, ec='#8c8c8c', lw=0.08, zorder=2)
        outline(ax, dist)
        map_frame(ax, ex, 0.5, left=(i % 2 == 0), bottom=(i >= n - 2))
        title(ax, t); boxed_letter(ax, L); north_arrow(ax); scale_bar(ax, km=50)
    y_key = XLAB_IN + KEY_IN - 0.18                       # top of the keys, just under the longitude labels
    if class_panel:
        ax = axs[len(cols)]
        cmap5 = ListedColormap(CLASS_COLS)
        g['_cls'] = g.HR_class.map({c: i for i, c in enumerate(CLASSES)})
        g.plot(column='_cls', ax=ax, cmap=cmap5, vmin=-0.5, vmax=4.5, ec='#8c8c8c', lw=0.08, zorder=2)
        outline(ax, dist)
        map_frame(ax, ex, 0.5, left=(len(cols) % 2 == 0), bottom=True)
        title(ax, 'Heat-risk class, HR = H × E × V'); boxed_letter(ax, letters[len(cols)])
        north_arrow(ax); scale_bar(ax, km=50)
        _city_inset(ax, g, '_cls', cmap5, -0.5, 4.5)
        cnt = g.HR_class.value_counts()
        hd = [Patch(fc=CLASS_COLS[i], ec='#8c8c8c', lw=0.4, label=f'{c} ({cnt.get(c, 0)})')
              for i, c in enumerate(CLASSES)][::-1]
        x_r = L_IN + w + GUT_IN
        lax = add_axes_in(fig, x_r, 0.02, w, y_key - 0.02); lax.axis('off')
        lax.legend(handles=hd, loc='upper center', bbox_to_anchor=(0.5, 1.0), ncol=3, handlelength=1.3, handleheight=0.9,
                   labelspacing=0.3, columnspacing=1.0, borderaxespad=0, title='Heat-risk class (number of units)',
                   alignment='center')
        _colorbar(fig, cmap, L_IN + 0.1 * w, y_key - 0.12, 0.8 * w)
    else:   # colour bar centred under the whole row of maps
        tot = 2 * w + GUT_IN
        _colorbar(fig, cmap, L_IN + (tot - 0.5 * tot) / 2, y_key - 0.12, 0.5 * tot)
    for ax in axs[n:]: ax.set_visible(False)
    return fig

# ------------------------------------------------------------------ Fig. 3 LISA
def fig3(g, dist, div):
    ex = extent(div)
    fig, axs, w, h = map_grid(1, 2, ex, bottom_in=XLAB_IN + 0.86)
    ax = axs[0]
    order = ['High-High', 'High-Low', 'Low-High', 'Low-Low', 'Not significant']
    for k in order:
        sub = g[g.LISA_cluster == k]
        if len(sub): sub.plot(ax=ax, fc=LISA_COLS[k], ec='#8c8c8c', lw=0.08, zorder=2)
    outline(ax, dist); map_frame(ax, ex, 0.5)
    cnt = g.LISA_cluster.value_counts()
    lab = {'High-High': 'High-High (hot spot)', 'High-Low': 'High-Low (outlier)', 'Low-High': 'Low-High (outlier)',
           'Low-Low': 'Low-Low (cold spot)', 'Not significant': 'Not significant'}
    legend_below(ax, [Patch(fc=LISA_COLS[k], ec='#8c8c8c', lw=0.4, label=f'{lab[k]} ({cnt.get(k, 0)})') for k in order], ncol=1)
    title(ax, 'Local Moran cluster of heat risk'); boxed_letter(ax, 'a')
    north_arrow(ax); scale_bar(ax, km=50)
    ax = axs[1]
    bins = [(0.001, '#54278f', 'p ≤ 0.001'), (0.01, '#9e9ac8', 'p ≤ 0.01'), (0.05, '#dadaeb', 'p ≤ 0.05')]
    g.plot(ax=ax, fc='#f7f7f7', ec='#8c8c8c', lw=0.08, zorder=2)
    lo = 0
    for hi, col, _ in bins:
        sub = g[(g.LISA_p > lo) & (g.LISA_p <= hi)]
        if len(sub): sub.plot(ax=ax, fc=col, ec='#8c8c8c', lw=0.08, zorder=3)
        lo = hi
    outline(ax, dist); map_frame(ax, ex, 0.5, left=False)
    hs = [Patch(fc=c, ec='#8c8c8c', lw=0.4, label=f'{t} ({int(((g.LISA_p <= h_) & (g.LISA_p > ([0] + [b[0] for b in bins])[i])).sum())})')
          for i, (h_, c, t) in enumerate(bins)] + [Patch(fc='#f7f7f7', ec='#8c8c8c', lw=0.4, label=f'Not significant ({int((g.LISA_p > 0.05).sum())})')]
    legend_below(ax, hs, ncol=1)
    title(ax, 'Pseudo p-value of local Moran (999 permutations)'); boxed_letter(ax, 'b')
    north_arrow(ax); scale_bar(ax, km=50)
    return fig

# ------------------------------------------------------------------ Fig. 4 certainty
def fig4(g, dist, div):
    ex = extent(div)
    fig, axs, w, h = map_grid(1, 1, ex, bottom_in=XLAB_IN + 0.56, width=PAGE_W * 0.66)
    ax = axs[0]
    cols = {'robust hot spot': '#a50f15', 'probable hot spot': '#fc9272', 'not a hot spot': '#f0f0f0'}
    labs = {'robust hot spot': 'Robust hot spot', 'probable hot spot': 'Probable hot spot', 'not a hot spot': 'Not a hot spot'}
    for k in ['not a hot spot', 'probable hot spot', 'robust hot spot']:
        g[g.certainty == k].plot(ax=ax, fc=cols[k], ec='#8c8c8c', lw=0.08, zorder=2)
    outline(ax, dist); map_frame(ax, ex, 0.5)
    cnt = g.certainty.value_counts(); pop = g.groupby('certainty').Population.sum()
    legend_below(ax, [Patch(fc=cols[k], ec='#8c8c8c', lw=0.4,
                            label=f'{labs[k]}: {cnt.get(k, 0)} units, {pop.get(k, 0) / 1e6:.2f}M people')
                      for k in ['robust hot spot', 'probable hot spot', 'not a hot spot']], ncol=1)
    title(ax, 'Hot spots that survive weighting and model choices')
    north_arrow(ax); scale_bar(ax, km=50)
    return fig

# ------------------------------------------------------------------ Fig. 5 sensitivity
def fig5(fc):
    S = os.path.join(fc, 'Data', 'Excel_Sheets', 'Results', 'Sensitivity'); T = os.path.join(fc, 'Data', 'Excel_Sheets', 'Results', 'Tables')
    grid = pd.read_csv(os.path.join(S, 'Model_Grid_Agreement.csv'))
    grid = grid[grid.model != 'equal|multiplicative']
    rob = pd.read_csv(os.path.join(S, 'Robustness_Data_Choices.csv'))
    imp = pd.read_csv(os.path.join(S, 'Component_Importance.csv'))
    hs = pd.read_csv(os.path.join(T, 'Hazard_Stability_by_Year.csv'))
    short = {'H = 2026 only': 'Hazard: 2026 only', 'H = 2012-2026 mean': 'Hazard: 2012–2026 mean',
             'H = 2022 (census year)': 'Hazard: 2022 (census year)', 'H = Landsat 8/9, 2026 (30 m)': 'Hazard: Landsat 2026 (30 m)', 'E with NDBI (original indicator set)': 'Exposure with NDBI',
             'AC without NDVI': 'Capacity without NDVI', 'AC without NDVI and MNDWI': 'Capacity without NDVI, MNDWI', 'exclude low-observation units': 'Without low-observation units',
             'exclude water > 30 % units': 'Without units > 30 % water', 'exclude units < 1 km2': 'Without units < 1 km²',
             'exclude dense outdated polygons': 'Without dense outdated polygons',
             'normalise without the 30 RCC wards': 'Normalised without RCC wards'}
    nice = lambda m: m.replace('|', ', ').replace('equal', 'Equal').replace('entropy', 'Entropy')
    rows = [('Weighting × aggregation', None, None)]
    rows += [(nice(m), r, o) for m, r, o in zip(grid.model, grid.spearman, grid.top20_overlap)]
    rows += [('Data and indicator choices', None, None)]
    rows += [(short.get(t, t), r, o) for t, r, o in zip(rob.test, rob.spearman, rob.top20_overlap)]
    fig = plt.figure(figsize=(PAGE_W - 0.12, 4.6))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.05, 1], height_ratios=[1, 1], wspace=0.55, hspace=0.6,
                          left=0.30, right=0.94, top=0.90, bottom=0.10)
    ax = fig.add_subplot(gs[:, 0])
    y = np.arange(len(rows))[::-1]
    pts = [(yy, r) for yy, r in zip(y, rows) if r[1] is not None]
    ax.scatter([r[1] for _, r in pts], [yy for yy, _ in pts], s=16, color='#08519c', zorder=3, label='Spearman ρ with baseline')
    ax.scatter([r[2] for _, r in pts], [yy for yy, _ in pts], s=16, facecolor='white', edgecolor='#08519c', lw=0.9, zorder=3,
               label='Top-20 % overlap')
    for yy, r in zip(y, rows):
        if r[1] is None: ax.axhline(yy, color='#e0e0e0', lw=5, zorder=0)
    ax.set_yticks(y); ax.set_yticklabels([r[0] for r in rows], fontsize=SMALL)
    for t_, r in zip(ax.get_yticklabels(), rows):
        if r[1] is None: t_.set_fontweight('bold'); t_.set_color('#525252')
    ax.set_xlim(0.8, 1.01); ax.set_xticks([0.8, 0.9, 1.0]); ax.set_xlabel('Agreement with baseline ranking')
    ax.set_ylim(-0.7, len(rows) - 0.3)
    ax.legend(loc='lower left', bbox_to_anchor=(-0.72, 1.012), ncol=2, handletextpad=0.2, columnspacing=0.8, borderaxespad=0)
    fig.text(0.005, 0.975, 'a', fontsize=LETTER, fontweight='bold', ha='left', va='top')
    # b: component importance
    ax = fig.add_subplot(gs[0, 1])
    sets = list(imp.indicator_set.unique()); comp_col = {'H': '#d95f02', 'E': '#7570b3', 'V': '#1b9e77'}
    labels = ['Without NDBI\n(baseline)', 'With NDBI\nin E']
    for j, sname in enumerate(sets):
        left = 0
        for c in ['H', 'E', 'V']:
            v = imp[(imp.indicator_set == sname) & (imp.component == c)].share_var_logHR.iloc[0]
            ax.barh(j, v, left=left, color=comp_col[c], height=0.7, ec='white', lw=0.5)
            ax.text(left + v / 2, j, f'{c}\n{v * 100:.0f}%', ha='center', va='center', fontsize=SMALL, color='white',
                    linespacing=1.0)
            left += v
    ax.set_yticks(range(len(sets))); ax.set_yticklabels(labels, fontsize=SMALL); ax.invert_yaxis()
    ax.set_xlim(0, 1); ax.set_xticks([0, 0.5, 1]); ax.set_xticklabels(['0', '50 %', '100 %'])
    ax.set_xlabel('Share of variance of log HR')
    ax.set_title('Heat leads the ranking; V gains weight', pad=3)
    ax.text(-0.02, 1.13, 'b', transform=ax.transAxes, fontsize=LETTER, fontweight='bold', ha='right')
    # c: hazard stability
    ax = fig.add_subplot(gs[1, 1])
    o = hs[hs.year != 2026]
    ax.plot(o.year, o.rho_vs_2026, '-o', ms=3, lw=1, color='#d95f02', label='vs 2026')
    ax.plot(hs.year, hs.rho_vs_mean, '-o', ms=3, lw=1, color='#525252', label='vs 2012–2026 mean')
    ax.set_ylim(0.7, 1.0); ax.set_yticks([0.7, 0.8, 0.9, 1.0]); ax.set_xticks([2012, 2016, 2020, 2024]); ax.set_xlabel('Hot season (March–May)')
    ax.set_ylabel('Spearman ρ, LST rank')
    ax.legend(loc='lower right', handlelength=1.2, borderaxespad=0.3, ncol=1)
    ax.set_title('Hot unions recur year after year', pad=3)
    ax.text(-0.02, 1.13, 'c', transform=ax.transAxes, fontsize=LETTER, fontweight='bold', ha='right')
    return fig

# ------------------------------------------------------------------ Fig. 6 validation
def fig6(fc):
    T = os.path.join(fc, 'Data', 'Excel_Sheets', 'Results', 'Tables'); V = os.path.join(fc, 'Data', 'Excel_Sheets', 'Inputs', 'Validation')
    a = pd.read_csv(os.path.join(T, 'Validation_A_Poverty_Upazila.csv'))
    r = pd.read_csv(os.path.join(T, 'Risk_Index.csv')).merge(pd.read_csv(os.path.join(V, 'RWI_Meta_Union.csv'))[['GID_4', 'RWI_mean']], on='GID_4')
    c = pd.read_csv(os.path.join(T, 'Validation_C_ERA5_cells.csv'))
    d = pd.read_csv(os.path.join(T, 'Validation_D_BMD_Stations.csv'))
    fig, axs = plt.subplots(2, 2, figsize=(PAGE_W, 5.0), gridspec_kw=dict(wspace=0.35, hspace=0.55))
    def panel(ax, x, y, xl, yl, title, letter, s=10, alpha=0.6, corner='ur'):
        ax.scatter(x, y, s=s, color='#08519c', alpha=alpha, lw=0)
        rho, p = spearmanr(x, y); n = len(x)
        ptxt = 'p < 0.001' if p < 0.001 else f'p = {p:.3f}' if p < 0.01 else f'p = {p:.2f}'
        xa, ha = (0.02, 'left') if corner == 'ul' else (0.98, 'right')
        ya, va = (0.03, 'bottom') if corner == 'lr' else (0.97, 'top')
        ax.text(xa, ya, f'ρ = {rho:+.2f}, {ptxt}\nn = {n}', transform=ax.transAxes, ha=ha, va=va, fontsize=MID)
        ax.set_xlabel(xl); ax.set_ylabel(yl); ax.set_title(title, pad=3); ax.margins(0.05)
        ax.text(-0.02, 1.13, letter, transform=ax.transAxes, fontsize=LETTER, fontweight='bold', ha='right')
    panel(axs[0, 0], a.HCR_upper_2022_pct, a.V, 'Poverty rate 2022 (%, upper line)', 'Vulnerability V',
          'Poorer upazilas are more vulnerable', 'a', s=14, alpha=0.8, corner='ur')
    panel(axs[0, 1], r.RWI_mean, r.AC, 'Meta Relative Wealth Index', 'Adaptive capacity AC',
          'Wealthier unions have more capacity', 'b', s=6, alpha=0.4, corner='lr')
    panel(axs[1, 0], c.MAM_tmax, c.LST26, 'ERA5-Land mean Tmax, Mar–May 2026 (°C)', 'Midday LST 2026 (°C)',
          'Hotter air, hotter surfaces', 'c', s=10, alpha=0.6, corner='ul')
    ax = axs[1, 1]
    panel(ax, d.MAM_mean_tmax, d.LST_day_2026_C, 'BMD station mean Tmax, Mar–May 2026 (°C)', 'Host-upazila LST 2026 (°C)',
          'Station check (descriptive, n = 6)', 'd', s=18, alpha=0.9, corner='lr')
    for _, row in d.iterrows():
        ax.annotate(row.station, (row.MAM_mean_tmax, row.LST_day_2026_C), xytext=(4, 2), textcoords='offset points', fontsize=SMALL)
    return fig

def main(fc, project, basemap, admin_dir=None):
    M = os.path.join(fc, 'Maps_Figures'); F = os.path.join(fc, 'Maps_Figures')
    os.makedirs(M, exist_ok=True); os.makedirs(F, exist_ok=True)
    g, dist, upaz, div = load(fc, project)
    countries = gpd.read_file(basemap)
    admin_dir = admin_dir or os.path.join(project, 'Data', 'GIS', 'boundaries')
    bgd_adm = None
    if os.path.exists(os.path.join(admin_dir, 'gadm41_BGD_0.shp')):
        bgd_adm = [gpd.read_file(os.path.join(admin_dir, f'gadm41_BGD_{k}.shp')).to_crs(4326) for k in (0, 1)]
        bgd_adm = [x.assign(geometry=x.geometry.simplify(0.002)) for x in bgd_adm]
        print('Fig. 1 insets: Bangladesh from GADM 4.1', admin_dir)
    figs = {
        os.path.join(M, 'Fig01_Study_Area.png'): fig1(g, dist, upaz, div, countries, bgd_adm),
        os.path.join(M, 'Fig03_Heat_Risk_Components.png'): comp_maps(g, dist, div, ['H', 'E', 'V'],
            ['Hazard: midday surface heat (H)', 'Exposure: people and buildings (E)', 'Vulnerability, V = [S + (1 − AC)] / 2'], 'abcd'),
        os.path.join(M, 'Fig05_LISA_Clusters.png'): fig3(g, dist, div),
        os.path.join(M, 'Fig07_Hotspot_Certainty.png'): fig4(g, dist, div),
        os.path.join(F, 'Fig06_Sensitivity.png'): fig5(fc),
        os.path.join(F, 'Fig08_Validation.png'): fig6(fc),
        os.path.join(M, 'FigS1_Vulnerability_Subcomponents.png'): comp_maps(g, dist, div, ['S', 'AC'],
            ['Sensitivity (S)', 'Adaptive capacity (AC)'], 'ab', class_panel=False),
    }
    for path, fig in figs.items():
        fig.savefig(path); print('saved', path)
    return figs

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--root', default=ROOT); ap.add_argument('--project', default=ROOT)
    ap.add_argument('--basemap', default=None)
    ap.add_argument('--admin', default=None, help='folder with gadm41_BGD_0/1.shp (default: Data/GIS/boundaries)')
    a = ap.parse_args()
    bm = a.basemap or os.path.join(a.root, 'Data', 'GIS', 'NaturalEarth', 'ne_50m_admin_0_countries.geojson')
    main(a.root, a.project, bm, a.admin)
