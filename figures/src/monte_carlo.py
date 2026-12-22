"""Recompute Table 2 with the Python port and add two designs that are not in it.

Usage:  python monte_carlo.py        (about 80 seconds on 10 processes)

The first five rows are the controllers of Table 2. The last two rows support
the decision marked in Section 6.4 of the manuscript:
  * a constant cutoff tuned to the narrowest passage and certified without the
    switching margin, which Lemma 1 allows for a cutoff that never changes;
  * DTMPC-L1 with a smaller slew limit and a less aggressive terminal anchor.
"""
import os
for v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ.setdefault(v, '1')
from multiprocessing import Pool, cpu_count

import numpy as np

import dtmpc as D

RUNS = 30
DESIGNS = [
    ('DTMPC-L1 (proposed)', dict(variant='dyn')),
    ('TMPC-L1, 10 rad/s', dict(variant='fixed', nu_fix=1 / 10)),
    ('TMPC-L1, 2 rad/s', dict(variant='fixed', nu_fix=1 / 2)),
    ('TMPC without compensation', dict(variant='noL1')),
    ('Pointwise tube law', dict(variant='naive')),
    ('Constant 4.2 rad/s, no margin', dict(variant='fixed', nu_fix=1 / 4.2, fixed_no_margin=True)),
    ('DTMPC-L1, slew 0.015 s, nu_f 1/7 s', dict(variant='dyn', dnu=0.015, nu_f=1 / 7)),
]
COLUMNS = ['J_track', 'J_u', 'J_du', 'J_ua', 'J_dua', 'J_L1', 'cert_rate', 'pass']


def job(a):
    i, seeds = a
    P = D.setup_system(**DESIGNS[i][1])
    runs = [D.run(P, s) for s in seeds]
    return i, [[m[c] for c in COLUMNS] for m in runs]


if __name__ == '__main__':
    seeds = np.array_split(np.arange(1, RUNS + 1), 6)
    jobs = [(i, s.tolist()) for i in range(len(DESIGNS)) for s in seeds]
    results = {i: [] for i in range(len(DESIGNS))}
    with Pool(max(1, min(10, cpu_count() - 2))) as pool:
        for i, rows in pool.imap_unordered(job, jobs):
            results[i] += rows
    print(f"{'':36s}" + ''.join(f'{c:>17s}' for c in COLUMNS))
    for i, (name, _) in enumerate(DESIGNS):
        a = np.array(results[i])
        cells = [f'{m:.3f} ({s:.3f})' for m, s in zip(a.mean(axis=0), a.std(axis=0, ddof=1))]
        print(f'{name:36s}' + ''.join(f'{c:>17s}' for c in cells))
