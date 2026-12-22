"""Draw the data figures of the paper from data/*.csv.

Usage:  python make_figures.py       (writes ../*.pdf and ../eps/*.eps)

Figure widths are the column width (244.7 pt) and the text width (506.5 pt) of
the Wiley two-column layout, so the PDFs are included without scaling. The EPS
files are for the upload. As the author guidelines require, areas are hatched
instead of tinted, and every symbol is explained inside the figure.
"""
import csv
import io
import shutil
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, Patch, Rectangle

HERE = Path(__file__).resolve().parent
DATA, OUT = HERE / 'data', HERE.parent
COLUMN, FULL = 244.69 / 72.27, 506.46 / 72.27          # inches

PROPOSED, WC10, WC2 = '#257de0', '#f47230', '#00b894'  # one colour per controller
INK, INK2, AXIS, GRID = '#191919', '#666666', '#c2c2c2', '#e7e7e7'
VIOLATION = '#dc3c3d'
BLUES = LinearSegmentedColormap.from_list('blues', ['#9dc8f7', '#519ced', '#2370cd', '#0e3d7e'])

plt.rcParams.update({
    'font.family': 'STIXGeneral', 'mathtext.fontset': 'stix', 'font.size': 8,
    'axes.labelsize': 8, 'xtick.labelsize': 7.5, 'ytick.labelsize': 7.5, 'legend.fontsize': 7.5,
    'axes.linewidth': 0.5, 'axes.edgecolor': AXIS, 'axes.labelcolor': INK, 'text.color': INK,
    'xtick.color': AXIS, 'ytick.color': AXIS, 'xtick.labelcolor': INK, 'ytick.labelcolor': INK,
    'xtick.major.width': 0.5, 'ytick.major.width': 0.5, 'xtick.major.size': 2.5, 'ytick.major.size': 2.5,
    'grid.color': GRID, 'grid.linewidth': 0.5, 'axes.axisbelow': True,
    'lines.linewidth': 1.2, 'lines.solid_capstyle': 'round', 'legend.frameon': False,
    'legend.handlelength': 1.8, 'legend.borderaxespad': 0.2, 'legend.columnspacing': 1.2,
    'hatch.linewidth': 0.4, 'pdf.fonttype': 42, 'ps.fonttype': 42,
    'axes.spines.top': False, 'axes.spines.right': False,
})
OBSTACLE = dict(facecolor='white', edgecolor=INK2, hatch='/////', lw=0.6)
REGION = dict(facecolor='none', edgecolor='#a6a6a6', hatch='////', lw=0)


def load(name):
    with open(DATA / name, encoding='utf-8') as f:
        rows = list(csv.reader(f))
    a = np.array([[float(x) if x else np.nan for x in r] for r in rows[1:]])
    return {k: a[:, i] for i, k in enumerate(rows[0])}


def write_eps(eps, number):
    """EPS file for the upload, labelled with the lead author, the figure number, and its top edge."""
    head, end, body = eps.partition(b'%%EndComments')
    lines = [s for s in head.split(b'\n') if not s.startswith((b'%%Title', b'%%Creator', b'%%CreationDate'))]
    lines.insert(1, f'%%Title: Park, Figure {number} (top edge up)'.encode())
    (OUT / 'eps').mkdir(exist_ok=True)
    (OUT / 'eps' / f'Park_Figure{number}.eps').write_bytes(b'\n'.join(lines) + end + body)


def save(fig, name, number):
    fig.savefig(OUT / f'{name}.pdf', metadata={'CreationDate': None, 'Producer': None, 'Creator': None})
    buffer = io.BytesIO()
    fig.savefig(buffer, format='eps')
    write_eps(buffer.getvalue(), number)
    plt.close(fig)


def panel(ax, text):
    ax.set_title(text, loc='left', fontsize=8, pad=3)


# ------------------------------------------- Figure 1, drawn by architecture.tex
def architecture():
    tool = shutil.which('pdftops')                             # part of Poppler
    if tool is None:
        print('pdftops not found, eps/Park_Figure1.eps is unchanged')
        return
    r = subprocess.run([tool, '-eps', str(OUT / 'architecture.pdf'), '-'], check=True, capture_output=True)
    write_eps(r.stdout.replace(b'\r\n', b'\n'), 1)


# ------------------------------------------------------- Lemma 1 validation
def bound_validation():
    d = load('bound.csv')
    fig, (a, b) = plt.subplots(2, 1, figsize=(COLUMN, 2.95), sharex=True,
                               gridspec_kw=dict(height_ratios=[1.9, 1], hspace=0.28,
                                                left=0.145, right=0.985, top=0.905, bottom=0.125))
    v = d['pointwise_violated'] > 0
    a.plot(d['t'], d['lemma_bound'], color=PROPOSED, label='Lemma 1')
    a.plot(d['t'], d['pointwise_bound'], color=INK2, ls=(0, (4, 1.6)), label='pointwise bound')
    a.plot(d['t'], d['error'], color=INK, lw=0.9, label='filter error')
    a.plot(d['t'][v], d['error'][v], 'o', ms=3.4, mfc=VIOLATION, mec='white', mew=0.4, zorder=5)
    k = np.flatnonzero(v)[3]
    a.annotate('pointwise\nbound\nexceeded', (d['t'][k], d['error'][k]), xytext=(10.35, 0.66), fontsize=7.5,
               va='center', linespacing=1.0, arrowprops=dict(arrowstyle='-', color=INK2, lw=0.5, shrinkA=1, shrinkB=2))
    a.set_ylim(0, 1.3); a.set_ylabel('magnitude (m/s$^2$)'); a.grid(axis='y')
    a.legend(loc='lower left', bbox_to_anchor=(-0.02, 1.0), ncol=3)
    b.step(d['t'], d['omega_c'], where='post', color=PROPOSED)
    b.set_ylim(0, 11); b.set_yticks([2, 6, 10]); b.set_ylabel(r'$\omega_{c,t}$ (rad/s)'); b.grid(axis='y')
    b.set_xlim(0, 24); b.set_xlabel('time (s)')
    fig.align_ylabels([a, b])
    save(fig, 'bound_validation', 3)


# ------------------------------------------------------------ strip maps
def draw_strip(ax):
    for y in (-2, 2):
        ax.plot([0, 25], [y, y], color=INK2, lw=0.6, ls=(0, (1, 2)))
    c, r = load('obstacles_circle.csv'), load('obstacles_rect.csv')
    for x, y, q in zip(c['x'], c['y'], c['radius']):
        ax.add_patch(Circle((x, y), q, zorder=4, **OBSTACLE))
    for x, y, w, h in zip(r['x'], r['y'], r['width'], r['height']):
        ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, zorder=4, **OBSTACLE))
    ax.set_aspect('equal'); ax.set_xlim(-0.6, 25.95); ax.set_ylim(-3.7, 3.7)
    ax.set_yticks([-2, 0, 2]); ax.set_ylabel('$p_y$ (m)')


def draw_tube(ax, d, supp, edge):
    """Outline of the union of the position cross-sections (rectangles) of the certified tube."""
    for z, kw in ((2, dict(facecolor='none', edgecolor=edge, lw=1.3)), (3, dict(facecolor='white', edgecolor='none'))):
        for x, y, s in zip(d['px_nom'], d['py_nom'], supp * d['alpha']):
            ax.add_patch(Rectangle((x - s, y - s), 2 * s, 2 * s, zorder=z, **kw))


def strip():
    supp = load('design.csv')['supp_n'][0]
    p, f10, f2 = (load(f'closed_loop_{n}.csv') for n in ('proposed', 'fixed_wc10', 'fixed_wc2'))
    pas = load('passages.csv')
    fig, (a, b) = plt.subplots(2, 1, figsize=(FULL, 4.05), sharex=True,
                               gridspec_kw=dict(hspace=0.16, left=0.052, right=0.925, top=0.955, bottom=0.085))
    draw_strip(a)
    draw_tube(a, p, supp, INK2)
    q = np.column_stack([p['px'], p['py']])
    lc = LineCollection(np.stack([q[:-1], q[1:]], axis=1), cmap=BLUES, norm=plt.Normalize(2, 10),
                        lw=2.0, capstyle='round', zorder=6)
    lc.set_array(p['omega_c'][:-1]); a.add_collection(lc)
    a.text(pas['center'][0] - 0.55, 3.08, 'passage', ha='right', va='center', fontsize=7.5)
    for i, s in enumerate(pas['center']):
        a.text(s, 3.08, str(i + 1), ha='center', va='center', fontsize=8,
               bbox=dict(boxstyle='circle,pad=0.18', fc='white', ec=INK2, lw=0.5), zorder=7)
    pos = a.get_position()
    cax = fig.add_axes([0.940, pos.y0 + 0.03, 0.011, pos.height - 0.06])
    cb = fig.colorbar(lc, cax=cax, ticks=[2, 4, 6, 8, 10]); cb.outline.set_visible(False)
    cb.solids.set(rasterized=False, edgecolor='face', linewidth=0.2)      # vector graphics, no 100 dpi image
    cb.ax.tick_params(size=2); cb.set_label(r'applied cutoff $\omega_{c,t}$ (rad/s)', labelpad=3)
    a.legend(handles=[Line2D([], [], color=PROPOSED, lw=2.0, label='trajectory'),
                      Patch(facecolor='white', edgecolor=INK2, lw=0.8, label='certified tube'),
                      Patch(label='obstacle', **OBSTACLE),
                      Line2D([], [], color=INK2, lw=0.6, ls=(0, (1, 2)), label='strip limit')],
             loc='lower right', bbox_to_anchor=(1.0, 0.985), ncol=4)
    panel(a, r'(a) DTMPC-$\mathcal{L}_1$')
    draw_strip(b)
    draw_tube(b, f10, supp, WC10)
    draw_tube(b, f2, supp, WC2)
    h10, = b.plot(f10['px'], f10['py'], color=WC10, lw=1.4, zorder=5)
    h2, = b.plot(f2['px'], f2['py'], color=WC2, lw=1.4, zorder=6)
    b.plot(f2['px'][-1], f2['py'][-1], 'X', ms=7, mfc=WC2, mec='white', mew=0.7, zorder=8)
    b.annotate(f"stops at $p_x={f2['px'][-1]:.1f}$ m", (f2['px'][-1], f2['py'][-1] - 0.25),
               xytext=(4.0, -2.95), ha='left', va='center', fontsize=7.5,
               arrowprops=dict(arrowstyle='-', color=INK2, lw=0.5, shrinkB=1))
    b.legend([h10, h2], [r'$\omega_c=10$ rad/s', r'$\omega_c=2$ rad/s'], loc='lower right',
             bbox_to_anchor=(1.0, 0.985), ncol=2)
    b.set_xlabel('$p_x$ (m)')
    panel(b, '(b) Fixed-cutoff designs')
    save(fig, 'strip_navigation', 2)


# ------------------------------- cutoff, tube, and compensation over time
def time_series():
    d, f10 = load('closed_loop_proposed.csv'), load('closed_loop_fixed_wc10.csv')
    pas, des = load('passages.csv'), load('design.csv')
    supp, a2, a10 = des['supp_n'][0], des['alpha_ss_2'][0], des['alpha_ss_10'][0]
    fig, (a, b, c) = plt.subplots(3, 1, figsize=(COLUMN, 4.75), sharex=True,
                                  gridspec_kw=dict(hspace=0.40, left=0.135, right=0.985, top=0.945, bottom=0.075))
    for ax in (a, b, c):
        for s, l in zip(pas['center'], pas['half_length']):
            for x in (s - l, s + l):
                ax.axvline(x, color=INK2, lw=0.5, ls=(0, (1, 1.6)), zorder=0)
        ax.grid(axis='y')
    top = dict(loc='lower right', bbox_to_anchor=(1.01, 0.985), columnspacing=0.8, handletextpad=0.4, handlelength=1.5)

    for i, (s, l, w) in enumerate(zip(pas['center'], pas['half_length'], pas['omega_c_required'])):
        hi, = a.plot([s - l, s + l], [11.0, 11.0], color=INK2, lw=0.6, marker='|', ms=5, mew=0.6)
        a.text(s, 10.95, str(i + 1), ha='center', va='center', fontsize=7.5,
               bbox=dict(boxstyle='square,pad=0.12', fc='white', ec='none'))
        if np.isfinite(w):
            hr, = a.plot([s - l, s + l], [w, w], color=INK, lw=1.6, solid_capstyle='butt', zorder=4)
    hp, = a.plot(d['t'], d['omega_c_planned_at_entry'], color=INK2, lw=0.9, ls=(0, (3, 1.5)))
    ha, = a.step(d['t'], d['omega_c'], where='post', color=PROPOSED, lw=1.4)
    a.set_ylim(0, 11.9); a.set_yticks([0, 2, 4, 6, 8, 10]); a.set_ylabel('cutoff (rad/s)')
    a.legend([ha, hp, hr, hi], ['applied', 'planned at entry', 'required', 'passage'], ncol=4, numpoints=2,
             **{**top, 'columnspacing': 0.7})
    panel(a, '(a)')

    hb, = b.plot(d['t'], d['band_halfwidth'], color=INK, lw=1.1)
    hc, = b.plot(d['t'], supp * d['alpha'], color=PROPOSED, lw=1.4)
    hf = Line2D([], [], color=INK2, lw=0.9, ls=(0, (5, 2)))
    b.axhline(supp * a2, color=WC2, lw=0.9, ls=(0, (5, 2)), zorder=1)
    b.axhline(supp * a10, color=WC10, lw=0.9, ls=(0, (5, 2)), zorder=1)
    b.text(26.9, supp * a2 + 0.02, r'$\omega_c=2$', ha='right', va='bottom', fontsize=7.5)
    b.text(26.9, supp * a10 - 0.03, r'$\omega_c=10$', ha='right', va='top', fontsize=7.5)
    b.set_ylim(0, 1.02); b.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0]); b.set_ylabel('half-width (m)')
    b.legend([hc, hb, hf], ['certified tube', 'free band $b_t$', 'steady, fixed $\\omega_c$'], ncol=3, **top)
    panel(b, '(b)')

    h10, = c.plot(f10['t'], f10['compensation_rate'], color=WC10, lw=0.8)
    hd, = c.plot(d['t'], d['compensation_rate'], color=PROPOSED, lw=0.9)
    c.set_ylim(0, 1.2); c.set_yticks([0, 0.3, 0.6, 0.9, 1.2]); c.set_ylabel(r'rate (m/s$^3$)')
    c.set_xlim(0, 27); c.set_xlabel('time (s)')
    c.legend([hd, h10], [r'DTMPC-$\mathcal{L}_1$', r'fixed $\omega_c=10$'], ncol=2, **top)
    panel(c, '(c)')
    fig.align_ylabels([a, b, c])
    save(fig, 'bandwidth_schedule', 4)


# --------------------------------------------------- feasibility frontier
CONSTANT_CUTOFF_CURVE = False   # True adds the requirement of a cutoff that never changes (no switching margin)


def frontier():
    d, des = load('frontier.csv'), load('design.csv')
    supp, a2, a10 = des['supp_n'][0], des['alpha_ss_2'][0], des['alpha_ss_10'][0]
    c1 = (a2 - a10) / 0.4                                      # alpha_ss is affine in 1/omega_c
    h = np.linspace(supp * a10, supp * a2, 200)
    req = 1 / (0.1 + (h / supp - a10) / c1)
    fig, a = plt.subplots(figsize=(COLUMN, 2.25), gridspec_kw=dict(
        left=0.115, right=0.985, top=0.80 if CONSTANT_CUTOFF_CURVE else 0.885, bottom=0.165))
    a.fill_between(h, 0, req, zorder=0, **REGION)
    hr, = a.plot(h, req, color=INK, lw=1.2)
    he, = a.plot(d['half_width'], d['omega_c_fixed_min'], 'o', ms=6, mfc='none', mec=INK, mew=1.0, zorder=6)
    hm, = a.plot(d['half_width'], d['proposed_mean_omega_c'], 's-', ms=3.6, color=PROPOSED, mew=0, lw=1.2, zorder=5)
    handles, labels = [hr, he, hm], ['required', 'fixed, smallest feasible', r'DTMPC-$\mathcal{L}_1$, mean']
    if CONSTANT_CUTOFF_CURVE:
        rho_kappa = c1 * supp / 2.1                            # tightening per unit of residual bound, a = 2.1 m/s^3
        hc, = a.plot(h, np.clip(2.1 / (h / rho_kappa - 0.21), 2, None), color=INK2, lw=1.0, ls=(0, (4, 1.6)))
        handles.append(hc); labels.append('required without margin')
    a.text(0.345, 0.75, 'fixed cutoff infeasible (same tube function)', fontsize=7.5, color=INK, va='center',
           bbox=dict(boxstyle='square,pad=0.15', fc='white', ec='none'))
    a.set_xlim(0.30, 0.71); a.set_ylim(0, 11); a.set_yticks([0, 2, 4, 6, 8, 10]); a.grid(axis='y')
    a.set_xlabel('passage half-width $h$ (m)'); a.set_ylabel('cutoff (rad/s)')
    a.legend(handles, labels, loc='lower left', bbox_to_anchor=(-0.02, 1.0), ncol=2 if len(handles) == 4 else 3,
             columnspacing=0.9, handletextpad=0.4, handlelength=1.5)
    save(fig, 'feasibility_frontier', 5)


if __name__ == '__main__':
    architecture(); bound_validation(); strip(); time_series(); frontier()
