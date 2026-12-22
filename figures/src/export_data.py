"""Simulate the cases shown in the figures and write them to data/*.csv.

Usage:  python export_data.py        (about half a minute on 10 processes)
"""
import os
for v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ.setdefault(v, '1')
import csv
from multiprocessing import Pool, cpu_count
from pathlib import Path

import numpy as np

import dtmpc as D

OUT = Path(__file__).resolve().parent / 'data'
FRONTIER_FRACTIONS = np.linspace(0.10, 0.90, 7)


def write(name, header, columns):
    OUT.mkdir(exist_ok=True)
    with open(OUT / name, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        for row in zip(*columns):
            w.writerow([f'{x:.6g}' if isinstance(x, (float, np.floating)) else x for x in row])


def required_omega(P, h):
    """Smallest cutoff whose steady tube fits the half-width h (None: any)."""
    nu = ((h / P.supp_n) * (1 - P.lam) - P.c0) / P.c1
    return None if nu >= P.nu_max else 1 / max(nu, P.nu_min)


def closed_loop(job):
    name, kw = job
    P = D.setup_system(**kw)
    L = D.run(P, 1, keep=True)
    n = len(L.x)
    # cutoff planned, at time t, for the first step inside the next passage
    inside = P.cbnd <= P.map.pas_h.max() + 0.05
    entry = np.full(n, np.nan)
    for t in range(n):
        k = np.flatnonzero(inside[t:t + P.N + 1])
        if k.size and k[0] < P.N:
            entry[t] = 1 / L.nuplan[t, k[0]]
    stop = np.flatnonzero(L.stopped)
    n_valid = stop[0] + 1 if stop.size else n
    t = np.arange(n) * P.Ts
    rate = np.linalg.norm(np.diff(L.ua, axis=0, prepend=np.zeros((1, 2))), axis=1) / P.Ts
    c = [t, L.x[:, 0], L.x[:, 1], L.xbar0[:, 0], L.xbar0[:, 1], L.al0, 1 / L.nu0, entry,
         P.ccen[:n], P.cbnd[:n], L.resid, P.mu_w(L.nu0), rate]
    write(f'closed_loop_{name}.csv',
          ['t', 'px', 'py', 'px_nom', 'py_nom', 'alpha', 'omega_c', 'omega_c_planned_at_entry',
           'band_center', 'band_halfwidth', 'residual', 'residual_bound', 'compensation_rate'], [x[:n_valid] for x in c])
    return name, n_valid, {k: float(v) for k, v in L.m.items()}


def frontier(job):
    i, nu = job
    P0 = D.setup_system('dyn', scenario='line')
    h = P0.supp_n * (P0.s_lo + FRONTIER_FRACTIONS[i] * (P0.s_hi - P0.s_lo))
    P = D.setup_system('dyn' if nu is None else 'fixed', nu, 'line', h_line=h)
    L = D.run(P, 1, keep=True)
    viol = np.max(np.abs(L.x[:, 1] - P.ccen[:len(L.x)]) - P.cbnd[:len(L.x)])
    ok = L.m['cert_rate'] == 1 and viol < 1e-3
    return i, nu, h, required_omega(P0, h), ok, np.mean(1 / L.nu0), np.max(1 / L.nu0)


def bound():
    P = D.setup_system('dyn')
    n = 240
    nus, nu = np.zeros(n), P.nu_max
    for k in range(n):
        t = k * P.Ts
        target = P.nu_min if 8 <= t < 14 else P.nu_max
        nu += np.clip(target - nu, -P.dnu, P.dnu)
        nus[k] = nu
    dh, v, s = np.zeros(n), 0.0, 1           # sawtooth: every increment has size delta
    for k in range(1, n):
        v += s * P.delta
        if abs(v) >= 0.95 * P.d_max:
            s = -s
            v += 2 * s * P.delta
        dh[k] = v
    f, e = 0.0, np.zeros(n)
    for k in range(n):
        b = np.exp(-P.Ts / nus[k])
        f = b * f + (1 - b) * dh[k]
        e[k] = abs(dh[k] - f)
    ss = P.sigma(nus)
    viol = (e > ss + 1e-12).astype(int)
    assert np.all(e <= ss + P.gamma_sw + 1e-9)
    write('bound.csv', ['t', 'omega_c', 'error', 'pointwise_bound', 'lemma_bound', 'pointwise_violated'],
          [np.arange(n) * P.Ts, 1 / nus, e, ss, ss + P.gamma_sw, viol])
    print(f'bound: pointwise bound exceeded at {viol.sum()}/{n} steps, peak excess {(e - ss).max():.4f}')


def scenario():
    P = D.setup_system('dyn')
    M = P.map
    write('obstacles_circle.csv', ['x', 'y', 'radius'], M.obs_circ.T)
    write('obstacles_rect.csv', ['x', 'y', 'width', 'height'], M.obs_rect.T)
    n = np.arange(P.nsim) * P.Ts * P.vr
    hmin = [P.cbnd[:P.nsim][np.abs(n - s) <= M.pas_L].min() for s in M.pas_s]
    req = [required_omega(P, h) for h in M.pas_h]
    write('passages.csv', ['center', 'half_length', 'half_width', 'min_half_width', 'omega_c_required'],
          [M.pas_s, [M.pas_L] * 5, M.pas_h, hmin, ['' if r is None else f'{r:.4f}' for r in req]])
    write('design.csv', ['supp_n', 'supp_x', 'alpha_ss_10', 'alpha_ss_2'],
          [[P.supp_n], [P.supp_x], [P.s_lo], [P.s_hi]])


if __name__ == '__main__':
    P = D.setup_system('dyn')
    grid = np.linspace(P.nu_min, P.nu_max, 9)
    jobs = [(i, nu) for i in range(len(FRONTIER_FRACTIONS)) for nu in [*grid, None]]
    with Pool(max(1, min(10, cpu_count() - 2))) as pool:
        loops = pool.map_async(closed_loop, [('proposed', dict(variant='dyn')),
                                             ('fixed_wc10', dict(variant='fixed', nu_fix=0.1)),
                                             ('fixed_wc2', dict(variant='fixed', nu_fix=0.5))])
        rows = pool.map(frontier, jobs, chunksize=1)
        for name, n, m in loops.get():
            print(f"{name}: {n} steps, " + ', '.join(f'{k}={v:.4g}' for k, v in m.items()))
    F = []
    for i in range(len(FRONTIER_FRACTIONS)):
        sel = [r for r in rows if r[0] == i]
        ok = [1 / r[1] for r in sel if r[1] is not None and r[4]]
        dyn = [r for r in sel if r[1] is None][0]
        F.append([dyn[2], dyn[3], min(ok), int(dyn[4]), dyn[5], dyn[6]])
    write('frontier.csv', ['half_width', 'omega_c_required', 'omega_c_fixed_min', 'proposed_feasible',
                           'proposed_mean_omega_c', 'proposed_max_omega_c'], zip(*F))
    bound()
    scenario()
