"""Numerical check of the cost decrease in Theorem 2.

The straight corridor has an exact reference, so the assumptions of the theorem
hold. The nominal state starts away from the reference. The script evaluates

    V(t+1) - V(t) + stage cost(t) - sigma_f <= 0

along the closed loop for the anchor nu_f = nu_min with each of the seven
passage widths of the frontier figure, and for nu_f = nu_max without a narrow
passage.

Usage:  python check_stability.py        (about half a minute on 10 processes)
"""
import os
for v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ.setdefault(v, '1')
from multiprocessing import Pool, cpu_count

import numpy as np

import dtmpc as D

OFFSETS = [(0.0, 0.5, 0.0, 0.0), (-0.4, -0.3, 0.2, 0.0)]    # norm of the position part: 0.5 m
WIDE = 1.5                                                  # half-width without a passage (m)


def check(job):
    nu_f, h, offset = job
    P = D.setup_system('dyn', scenario='line', nu_f=nu_f, h_line=h)
    L = D.run(P, 3, keep=True, x0=P.Rtab[0] + np.array(offset))
    z = L.xbar0 - L.r
    v = L.u - L.ua - (L.x - L.xbar0) @ P.K.T                # nominal input, reference input is zero
    stage = (np.einsum('ij,jk,ik->i', z, P.Q, z) + np.einsum('ij,jk,ik->i', v, P.R, v)
             + P.q_nu * (L.nu0 - P.nu_max) ** 2)
    sigma_f = P.q_nu * (P.nu_max - nu_f) ** 2
    excess = L.V[1:] - L.V[:-1] + stage[:-1] - sigma_f
    dist = np.linalg.norm(z, axis=1)
    return (nu_f, h, offset, L.m['cert_rate'], sigma_f, excess.max(), dist[0], dist[50])


if __name__ == '__main__':
    P0 = D.setup_system('dyn', scenario='line')
    widths = P0.supp_n * (P0.s_lo + np.linspace(0.10, 0.90, 7) * (P0.s_hi - P0.s_lo))
    jobs = [(P0.nu_min, h, o) for h in widths for o in OFFSETS] + [(P0.nu_max, WIDE, o) for o in OFFSETS]
    with Pool(max(1, min(10, cpu_count() - 2))) as pool:
        rows = pool.map(check, jobs, chunksize=1)
    print('nu_f    h      offset                  feasible  sigma_f   max excess   |z(0)|   |z(5 s)|')
    for nu_f, h, o, cert, sf, ex, z0, z5 in rows:
        print(f'{nu_f:.1f}  {h:.3f}  {str(o):24s} {cert:7.2f}  {sf:7.3f}  {ex:11.2e}  {z0:7.3f}  {z5:9.1e}')
