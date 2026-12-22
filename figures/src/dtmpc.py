"""Python port of the MATLAB reference implementation of DTMPC-L1
(setup_system, scenario_map, solve_ocp, run_closedloop, disturbance_gen).

It uses the same arithmetic and the same Mersenne-Twister streams as the MATLAB
code (rng(seed)/rand equals numpy RandomState(seed).random_sample for seed > 0)
and solves the quadratic program with PIQP instead of quadprog.
"""
import numpy as np
import scipy.linalg as sla
import scipy.sparse as sp
from scipy.optimize import linprog
from scipy.signal import place_poles
import piqp


# ------------------------------------------------------------------ smoothing
def smooth_gauss(x, win):
    """MATLAB smoothdata(x,'gaussian',win): window 'centred about the current
    and previous element' for even win, sigma = win/5, truncated + renormalised
    at the end points."""
    x = np.asarray(x, float)
    n = x.size
    if win % 2 == 0:
        kb, kf = win // 2, win // 2 - 1
        c = -0.5
    else:
        kb = kf = (win - 1) // 2
        c = 0.0
    off = np.arange(-kb, kf + 1)
    sig = win / 5.0
    out = np.empty(n)
    for i in range(n):
        j = i + off
        ok = (j >= 0) & (j < n)
        w = np.exp(-0.5 * ((off[ok] - c) / sig) ** 2) if SMOOTH_SHIFT else np.exp(-0.5 * (off[ok] / sig) ** 2)
        out[i] = np.dot(w, x[j[ok]]) / w.sum()
    return out


SMOOTH_SHIFT = False


# ------------------------------------------------------------------- scenario
class Obj(dict):
    __getattr__ = dict.__getitem__
    __setattr__ = dict.__setitem__


def scenario_map(buf):
    M = Obj()
    M.slen, M.W_wide = 25.0, 2.0
    ck_s = [0, 1.8, 4.6, 6.8, 10.2, 11.9, 14.4, 15.9, 19.0, 20.4, 23.2, 25]
    ck_c = [0, -0.35, -0.35, 0.95, 0.95, 0, 0, -0.55, -0.55, 0.22, 0, 0]
    pas_s = np.array([3.2, 8.5, 13.0, 17.5, 21.8])
    pas_h = np.array([0.75, 0.45, 0.42, 0.40, 0.36])
    pas_L, pas_R = 1.30, 0.90
    ds = 0.05
    sg = np.arange(0, int(round(M.slen / ds)) + 1) * ds
    n = sg.size
    cen = np.interp(sg, ck_s, ck_c)
    cen = smooth_gauss(cen, int(round(0.5 / ds)))
    bnd = np.full(n, M.W_wide)
    for s0, h in zip(pas_s, pas_h):
        u = np.abs(sg - s0)
        w = np.where(u <= pas_L, h,
                     np.where(u <= pas_L + pas_R, h + (M.W_wide - h) * (u - pas_L) / pas_R, M.W_wide))
        bnd = np.minimum(bnd, w)
    lo = np.maximum(cen - bnd, -M.W_wide)
    hi = np.minimum(cen + bnd, M.W_wide)
    cen = smooth_gauss((lo + hi) / 2, int(round(0.3 / ds)))
    bnd = np.minimum(hi - cen, cen - lo)
    M.sg, M.cen, M.bnd = sg, cen, bnd
    M.pas_s, M.pas_h, M.pas_L, M.pas_R = pas_s, pas_h, pas_L, pas_R

    gap = 0.04
    wxr = 2 * (pas_L - buf)

    def pin_circ(s0, side, r):
        m = np.abs(sg - s0) <= r + buf
        dx = np.abs(sg[m] - s0)
        half = r * np.sqrt(np.maximum(0, 1 - (np.maximum(0, dx - buf) / r) ** 2))
        return (np.max(cen[m] + bnd[m] + half) + gap) if side > 0 else (np.min(cen[m] - bnd[m] - half) - gap)

    def pin_rect(s0, side, wx, h):
        m = np.abs(sg - s0) <= wx / 2 + buf
        return (np.max(cen[m] + bnd[m]) + gap + h / 2) if side > 0 else (np.min(cen[m] - bnd[m]) - gap - h / 2)

    C, R = [], []
    C.append((pas_s[0], pin_circ(pas_s[0], +1, .90), .90)); R.append((pas_s[0], pin_rect(pas_s[0], -1, wxr, 1.0), wxr, 1.0))
    C.append((pas_s[1], pin_circ(pas_s[1], -1, .75), .75)); R.append((pas_s[1], pin_rect(pas_s[1], +1, wxr, .9), wxr, .9))
    C.append((pas_s[2], pin_circ(pas_s[2], +1, .60), .60)); C.append((pas_s[2], pin_circ(pas_s[2], -1, .60), .60))
    R.append((pas_s[3], pin_rect(pas_s[3], +1, wxr, .8), wxr, .8)); C.append((pas_s[3], pin_circ(pas_s[3], -1, .65), .65))
    R.append((pas_s[4], pin_rect(pas_s[4], -1, wxr, 1.2), wxr, 1.2)); C.append((pas_s[4], pin_circ(pas_s[4], +1, .75), .75))
    C += [(5.0, 2.9, .55), (15.0, 3.0, .60), (23.5, -2.9, .55)]
    R += [(10.5, -3.0, 1.2, .8), (19.5, 3.0, 1.0, .7)]
    M.obs_circ, M.obs_rect = np.array(C), np.array(R)
    return M


# --------------------------------------------------------------- offline design
def max_admissible_set(Hc, bc, Ak):
    H, b, Aj = Hc.copy(), bc.copy(), Ak.copy()
    for _ in range(200):
        Hn = Hc @ Aj
        ok = True
        for i in range(Hn.shape[0]):
            r = linprog(-Hn[i], A_ub=H, b_ub=b, bounds=[(None, None)] * Hn.shape[1], method='highs')
            if r.status != 0 or -r.fun > bc[i] + 1e-9:
                ok = False
                break
        if ok:
            return H, b
        H = np.vstack([H, Hn]); b = np.concatenate([b, bc]); Aj = Ak @ Aj
    raise RuntimeError('MAS not determined')


def setup_system(variant='dyn', nu_fix=None, scenario='strip', h_line=None, fixed_no_margin=False, N=30, dnu=0.025, nu_f=None):
    P = Obj(variant=variant, scenario=scenario, nu_fix=nu_fix, Ts=0.1, N=N, nx=4, nu=2)
    Ts = P.Ts
    P.A = np.array([[1, 0, Ts, 0], [0, 1, 0, Ts], [0, 0, 1, 0], [0, 0, 0, 1.]])
    P.B = np.array([[Ts**2/2, 0], [0, Ts**2/2], [Ts, 0], [0, Ts]])
    A2 = np.array([[1, Ts], [0, 1]]); B2 = np.array([[Ts**2/2], [Ts]])
    K2 = -place_poles(A2, B2, [0.5, 0.8]).gain_matrix.ravel()
    P.K = np.zeros((2, 4)); P.K[0, [0, 2]] = K2; P.K[1, [1, 3]] = K2
    P.AK = P.A + P.B @ P.K
    ev, V2 = np.linalg.eig(A2 + B2 @ K2[None, :])
    T2 = np.linalg.inv(V2.real)
    T2 = T2 / np.linalg.norm(T2, axis=1, keepdims=True)
    T = np.zeros((4, 4)); T[np.ix_([0, 2], [0, 2])] = T2; T[np.ix_([1, 3], [1, 3])] = T2
    P.T, P.Tinv = T, np.linalg.inv(T)
    P.lam = np.linalg.norm(T @ P.AK @ P.Tinv, np.inf)
    P.supp = lambda h: np.abs(np.linalg.solve(P.T.T, np.asarray(h, float))).sum()
    P.supp_y = P.supp([0, 1, 0, 0]); P.supp_x = P.supp([1, 0, 0, 0])
    P.suppK = np.array([P.supp(P.K[0]), P.supp(P.K[1])])
    P.kappaS = np.max(np.linalg.norm(P.T @ P.B, axis=1))

    P.d_max, P.Lw, P.d_fast = 2.0, 0.5, 0.08
    P.delta = P.Lw * Ts + 2 * P.d_fast
    P.mu_est = P.delta; P.a = P.delta / Ts
    P.om_min, P.om_max = 2.0, 10.0
    P.nu_min, P.nu_max, P.dnu = 0.1, 0.5, dnu
    P.nu_f = 0.1 if nu_f is None else nu_f
    P.sigma = lambda nu: P.delta / (np.exp(Ts / np.asarray(nu)) - 1)
    P.betabar = np.exp(-P.om_min * Ts)
    P.Lam = P.sigma(P.nu_max) - P.sigma(P.nu_max - P.dnu)
    P.gamma_sw = P.betabar * P.Lam / (1 - P.betabar)
    g_dyn = P.mu_est + P.gamma_sw
    P.gamma0 = g_dyn if not (variant == 'fixed' and fixed_no_margin) else P.mu_est
    P.mu_w = lambda nu: P.gamma0 + P.a * nu
    if variant in ('dyn', 'fixed', 'naive'):
        P.c0, P.c1, P.ua_max = P.kappaS * P.gamma0, P.kappaS * P.a, P.d_max
    else:
        P.c0, P.c1, P.ua_max = P.kappaS * P.d_max, 0.0, 0.0
    P.s_ss = lambda nu: (P.c0 + P.c1 * nu) / (1 - P.lam)
    P.alpha_f = 1.05 * P.s_ss(nu_fix if variant == 'fixed' else P.nu_f)
    P.u_max, P.vr = 12.0, 1.0
    c0p, c1p = P.kappaS * g_dyn, P.kappaS * P.a
    P.s_lo = (c0p + c1p * P.nu_min) / (1 - P.lam); P.s_hi = (c0p + c1p * P.nu_max) / (1 - P.lam)
    P.corr_buf = 1.05 * P.supp_x * P.s_hi
    if scenario == 'strip':
        M = scenario_map(P.corr_buf); P.map = M; P.cn = np.array([0., 1.])
        P.Tsim = np.ceil((M.slen / P.vr + 2) / Ts) * Ts
        P.nsim = int(round(P.Tsim / Ts))
        nt = P.nsim + P.N + 2
        s = np.minimum(P.vr * np.arange(nt) * Ts, M.slen)
        P.ccen = np.interp(s, M.sg, M.cen); P.cbnd = np.interp(s, M.sg, M.bnd)
        P.h_min = P.cbnd.min()
        P.ref = lambda k: strip_ref(M, P.vr, k * Ts)
    else:
        P.Tsim, P.nsim, P.cn = 20.0, 200, np.array([0., 1.])
        P.x_corr = (8.0, 12.0)
        P.h_half = P.supp_y * (P.s_lo + 0.40 * (P.s_hi - P.s_lo)) if h_line is None else h_line
        nt = P.nsim + P.N + 2
        rx = P.vr * np.arange(nt) * Ts
        P.ccen = np.zeros(nt); P.cbnd = np.full(nt, 1.5)
        P.cbnd[(rx >= P.x_corr[0] - P.corr_buf) & (rx <= P.x_corr[1] + P.corr_buf)] = P.h_half
        P.h_min = P.h_half
        P.ref = lambda k: np.array([P.vr * k * Ts, 0, P.vr, 0])
    P.supp_n = P.supp([P.cn[0], P.cn[1], 0, 0])
    P.Q = np.diag([5., 5, 1, 1]); P.R = 0.1 * np.eye(2)
    P.q_nu, P.q_dnu = 5.0, 20.0
    P.Pf = sla.solve_discrete_lyapunov(P.AK.T, P.Q + P.K.T @ P.R @ P.K)
    cn = np.concatenate([P.cn, [0, 0]])
    Hc = np.vstack([cn, -cn, P.K[0], -P.K[0], P.K[1], -P.K[1]])
    bc = np.array([P.h_min - P.alpha_f * P.supp_n] * 2
                  + [P.u_max - P.alpha_f * P.suppK[0] - P.ua_max] * 2
                  + [P.u_max - P.alpha_f * P.suppK[1] - P.ua_max] * 2)
    if np.any(bc <= 1e-9) or variant == 'naive':
        P.Hf, P.bf, P.has_terminal = np.zeros((0, 4)), np.zeros(0), False
    else:
        P.Hf, P.bf = max_admissible_set(Hc, bc, P.AK); P.has_terminal = True
    nref = P.nsim + P.N + 5
    P.Rtab = np.array([P.ref(k) for k in range(nref)])
    return P


def strip_ref(M, vr, t):
    s = vr * t
    if s < M.slen:
        o = np.interp(s, M.sg, M.cen)
        ds = M.sg[1] - M.sg[0]
        sp_ = min(s + ds, M.slen)
        dods = (np.interp(sp_, M.sg, M.cen) - o) / (sp_ - s + np.finfo(float).eps)
        return np.array([s, o, vr, vr * dods])
    return np.array([M.slen, np.interp(M.slen, M.sg, M.cen), 0, 0])


# ------------------------------------------------------------------ disturbance
def disturbance(P, seed):
    amps = np.array([0.68, 0.39, 0.21]) * (P.d_max / 2)
    freqs = 2 * np.pi * np.array([0.012, 0.03, 0.05])
    ph = 2 * np.pi * np.random.RandomState(seed).random_sample(6).reshape(2, 3, order='F')
    cache = {}

    def d(t):
        env = min(1.0, max(t, 0) / 10)
        ds = env * np.array([np.sum(amps * np.sin(freqs * t + ph[0])), np.sum(amps * np.sin(freqs * t + ph[1]))])
        k = int(np.floor(t / P.Ts)); b = k // 25
        if b not in cache:
            cache[b] = 2 * np.pi * np.random.RandomState(int(1e6 * seed + b)).random_sample()
        th = cache[b]
        return ds + P.d_fast * (-1.0) ** k * np.array([np.cos(th), np.sin(th)])
    return d


# --------------------------------------------------------------------------- QP
class OCP:
    """z = [X(0..N) U(0..N-1) NU(0..N-1) AL(0..N)]  (hard constraints only;
    soft=True appends the exact-penalty slacks XI(0..N))."""

    def __init__(s, P, soft=False):
        s.P, s.soft = P, soft
        N, nx, nu = P.N, P.nx, P.nu
        s.nX, s.nU = nx * (N + 1), nu * N
        s.iX = lambda k: np.arange(k * nx, k * nx + nx)
        s.iU = lambda k: s.nX + np.arange(k * nu, k * nu + nu)
        s.iNu = lambda k: s.nX + s.nU + k
        s.iAl = lambda k: s.nX + s.nU + N + k
        s.iXi = lambda k: s.nX + s.nU + N + N + 1 + k
        s.nz = s.nX + s.nU + N + (N + 1) + ((N + 1) if soft else 0)
        H = np.zeros((s.nz, s.nz)); s.f0 = np.zeros(s.nz)
        for k in range(N):
            H[np.ix_(s.iX(k), s.iX(k))] += P.Q
            H[np.ix_(s.iU(k), s.iU(k))] += P.R
            H[s.iNu(k), s.iNu(k)] += P.q_nu
            s.f0[s.iNu(k)] -= 2 * P.q_nu * P.nu_max
            if k > 0:
                a, b = s.iNu(k), s.iNu(k - 1)
                H[a, a] += P.q_dnu; H[b, b] += P.q_dnu; H[a, b] -= P.q_dnu; H[b, a] -= P.q_dnu
        H[np.ix_(s.iX(N), s.iX(N))] += P.Pf
        if soft:
            for k in range(N + 1):
                H[s.iXi(k), s.iXi(k)] += 1e4; s.f0[s.iXi(k)] += 1e4
        s.H = sp.csc_matrix(2 * H)
        naive = P.variant == 'naive'
        E, e = [], []
        for k in range(N):
            for r in range(nx):
                row = np.zeros(s.nz); row[s.iX(k + 1)[r]] = 1
                row[s.iX(k)] -= P.A[r]; row[s.iU(k)] -= P.B[r]
                E.append(row); e.append(0.)
        if naive:
            for k in range(N + 1):
                row = np.zeros(s.nz); row[s.iAl(k)] = 1; row[s.iNu(min(k, N - 1))] = -P.c1 / (1 - P.lam)
                E.append(row); e.append(P.c0 / (1 - P.lam))
        s.E, s.e = sp.csc_matrix(np.array(E)), np.array(e)
        G, h, s.tag = [], [], []
        if not naive:
            for k in range(N):
                row = np.zeros(s.nz); row[s.iAl(k)] = P.lam; row[s.iNu(k)] = P.c1; row[s.iAl(k + 1)] = -1
                G.append(row); h.append(-P.c0)
        s.r_corr = len(G)
        for k in range(N + 1):
            for sg in (1, -1):
                row = np.zeros(s.nz); row[s.iX(k)[:2]] = sg * P.cn; row[s.iAl(k)] = P.supp_n
                if soft:
                    row[s.iXi(k)] = -1
                G.append(row); h.append(0.)
        for k in range(N):
            for i in range(nu):
                for sg in (1, -1):
                    row = np.zeros(s.nz); row[s.iU(k)[i]] = sg; row[s.iAl(k)] = P.suppK[i]
                    G.append(row); h.append(P.u_max - P.ua_max)
        s.r_slew = len(G)
        if not naive:
            for sg in (1, -1):
                row = np.zeros(s.nz); row[s.iNu(0)] = sg; G.append(row); h.append(0.)
            for k in range(1, N):
                for sg in (1, -1):
                    row = np.zeros(s.nz); row[s.iNu(k)] = sg; row[s.iNu(k - 1)] = -sg
                    G.append(row); h.append(P.dnu)
        s.r_term = len(G)
        for r in range(P.Hf.shape[0]):
            row = np.zeros(s.nz); row[s.iX(N)] = P.Hf[r]; G.append(row); h.append(0.)
        s.G, s.h0 = sp.csc_matrix(np.array(G)), np.array(h)
        lb, ub = np.full(s.nz, -np.inf), np.full(s.nz, np.inf)
        for k in range(N):
            lb[s.iNu(k)], ub[s.iNu(k)] = P.nu_min, P.nu_max
        if P.variant == 'dyn':
            lb[s.iNu(N - 1)] = ub[s.iNu(N - 1)] = P.nu_f
        elif P.variant == 'fixed':
            for k in range(N):
                lb[s.iNu(k)] = ub[s.iNu(k)] = P.nu_fix
        elif P.variant == 'noL1':
            for k in range(N):
                lb[s.iNu(k)] = ub[s.iNu(k)] = P.nu_max
        for k in range(N + 1):
            lb[s.iAl(k)] = 0
        if P.has_terminal and not naive:
            ub[s.iAl(N)] = P.alpha_f
        if soft:
            for k in range(N + 1):
                lb[s.iXi(k)] = 0
        s.lb, s.ub = lb, ub
        s.pattern = None

    def reduced(s, fix):
        """Matrices without the pinned variables. The pinned variables are the
        same at every step, so the matrices are built only once."""
        if s.pattern is None or not np.array_equal(fix, s.pattern.fix):
            fr = ~fix
            G = s.G[:, fr].tocsr()
            keep = np.diff(G.indptr) > 0
            s.pattern = Obj(fix=fix, fr=fr, H=s.H[fr][:, fr], Hfix=s.H[fr][:, fix], E=s.E[:, fr], Efix=s.E[:, fix],
                            G=G[keep].tocsc(), Gfix=s.G[:, fix], keep=keep)
        return s.pattern

    def solve(s, t, nu_prev, xbar0, al0=None):
        P, N = s.P, s.P.N
        f = s.f0.copy()
        Rf = P.Rtab[np.minimum(np.arange(t, t + N + 1), len(P.Rtab) - 1)]
        f[:s.nX].reshape(N + 1, P.nx)[:N] -= 2 * Rf[:N] @ P.Q
        f[s.iX(N)] -= 2 * P.Pf @ Rf[N]
        h = s.h0.copy()
        idx = np.minimum(t + np.arange(N + 1), len(P.cbnd) - 1)
        h[s.r_corr:s.r_corr + 2 * (N + 1):2] = P.cbnd[idx] + P.ccen[idx]
        h[s.r_corr + 1:s.r_corr + 2 * (N + 1):2] = P.cbnd[idx] - P.ccen[idx]
        if P.variant != 'naive':
            h[s.r_slew], h[s.r_slew + 1] = P.dnu + nu_prev, P.dnu - nu_prev
        if P.has_terminal:
            h[s.r_term:] = P.bf + P.Hf @ Rf[N]
        lb, ub = s.lb.copy(), s.ub.copy()
        # pinned variables are eliminated (keeps the interior non-empty)
        lb[s.iX(0)] = ub[s.iX(0)] = xbar0
        if al0 is not None:
            lb[s.iAl(0)] = ub[s.iAl(0)] = al0
        fix = lb == ub
        q = s.reduced(fix)
        fr = q.fr
        zf = np.where(fix, lb, 0.0)
        ff = f[fr] + q.Hfix @ zf[fix]
        ee = s.e - q.Efix @ zf[fix]
        hh = h - q.Gfix @ zf[fix]
        if np.any(hh[~q.keep] < -1e-7):
            return None
        hh = hh[q.keep]
        sol = piqp.SparseSolver()
        sol.settings.eps_abs = 1e-10; sol.settings.eps_rel = 1e-11
        sol.settings.eps_duality_gap_abs = 1e-9; sol.settings.eps_duality_gap_rel = 1e-10
        sol.settings.max_iter = 200
        lo = np.full(hh.size, -np.inf)
        sol.setup(q.H, ff, q.E, ee, q.G, lo, hh, lb[fr], ub[fr])
        st = sol.solve()
        if st != piqp.PIQP_SOLVED:
            return None
        z = zf.copy(); z[fr] = sol.result.x
        r = Obj(X=z[:s.nX].reshape(N + 1, P.nx), U=z[s.nX:s.nX + s.nU].reshape(N, P.nu),
                nu=z[s.nX + s.nU:s.nX + s.nU + N], al=z[s.nX + s.nU + N:s.nX + s.nU + 2 * N + 1],
                xi=z[s.nX + s.nU + 2 * N + 1:] if s.soft else np.zeros(N + 1), z=z,
                cost=float(0.5 * z @ (s.H @ z) + f @ z))
        # tracking/bandwidth cost including the constant terms dropped by the QP
        r.V = r.cost + sum(q @ P.Q @ q for q in Rf[:N]) + Rf[N] @ P.Pf @ Rf[N] + N * P.q_nu * P.nu_max ** 2
        return r


# ------------------------------------------------------------------ closed loop
def run(P, seed, keep=False, dfun=None, nsim=None, x0=None):
    n = nsim or P.nsim
    d = dfun or disturbance(P, seed)
    naive, fixed, noL1 = P.variant == 'naive', P.variant == 'fixed', P.variant == 'noL1'
    ocp = OCP(P); osoft = None
    x = P.Rtab[0].copy() if x0 is None else np.array(x0, float)
    df = np.zeros(2); nu_prev = P.nu_fix if fixed else P.nu_max
    xp, up = x.copy(), np.zeros(2)
    anchor = x.copy(); xb, al = x.copy(), 0.0
    stopped = False; prev = None; xh = x.copy()
    L = Obj({k: [] for k in 'x r xbar0 u ua d dhat dhatf al0 nu0 eps gauge resid infeas stopped nuplan alplan xplan V'.split()})
    Bp = np.linalg.pinv(P.B)
    N = P.N

    def hold():
        return Obj(X=np.tile(xh, (N + 1, 1)), U=np.zeros((N, 2)), nu=np.full(N, nu_prev), al=np.zeros(N + 1), xi=np.zeros(N + 1), V=np.nan)

    for t in range(n):
        dh = np.zeros(2) if t == 0 else Bp @ (x - P.A @ xp - P.B @ up)
        s = None
        if not stopped:
            s = ocp.solve(t, nu_prev, anchor) if naive else ocp.solve(t, nu_prev, xb, al)
        inf = s is None
        if inf:
            if naive and prev is not None:
                s = Obj(X=np.vstack([prev.X[1:], P.AK @ prev.X[-1]]), U=np.vstack([prev.U[1:], P.K @ (prev.X[-1] - P.Rtab[0])]),
                        nu=np.append(prev.nu[1:], P.nu_min), al=np.append(prev.al[1:], P.lam * prev.al[-1] + P.c0 + P.c1 * P.nu_min), xi=np.zeros(N + 1), V=np.nan)
            elif not stopped:
                if osoft is None:
                    osoft = OCP(P, soft=True)
                q = osoft.solve(t, nu_prev, xb, al)
                if q is not None and q.xi[:4].max() < 1e-6:
                    s = q
                else:
                    xh = np.array([xb[0], xb[1], 0, 0]); stopped = True; s = hold()
            else:
                s = hold()
        prev = s
        nu_t = s.nu[0]
        be = np.exp(-P.Ts / nu_t)
        df = be * df + (1 - be) * dh
        ua = np.zeros(2) if noL1 else -df
        e = x - s.X[0]
        u = np.clip(s.U[0] + ua + P.K @ e, -P.u_max, P.u_max)
        dt = d(t * P.Ts)
        for k, v in dict(x=x, r=P.Rtab[t], xbar0=s.X[0], u=u, ua=ua, d=dt, dhat=dh, dhatf=df.copy(), al0=s.al[0], nu0=nu_t,
                         eps=np.linalg.norm(dh - df), gauge=np.abs(P.T @ e).max(), resid=np.linalg.norm(dt - df),
                         infeas=inf, stopped=stopped, nuplan=s.nu, alplan=s.al, xplan=s.X, V=s.V).items():
            L[k].append(v)
        xp, up = x, u
        x = P.A @ x + P.B @ (u + dt); nu_prev = nu_t
        if naive:
            anchor = s.X[1]
        elif not stopped:
            xb = s.X[1]; al = P.lam * al + P.c0 + P.c1 * nu_t
    for k in L:
        L[k] = np.array(L[k])
    ep = L.x[:, :2] - L.r[:, :2]; du = np.diff(L.u, axis=0); dua = np.diff(L.ua, axis=0)
    r = 0.1
    L.m = dict(J_track=(ep ** 2).sum(), J_u=r * (L.u ** 2).sum(), J_du=(du ** 2).sum(), J_dua=(dua ** 2).sum(),
               contain_rate=np.mean(L.gauge <= L.al0 + 1e-6), cert_rate=np.mean(~L.infeas), mean_alpha=L.al0.mean(),
               infeas_cnt=L.infeas.sum(),
               **{'pass': float(np.linalg.norm(L.x[-1, :2] - P.ref(P.nsim)[:2]) < 0.3)},
               J_ua=r * (L.ua ** 2).sum(), J_L1=r * (L.ua ** 2).sum() + r * (dua ** 2).sum() / P.Ts ** 2)
    if not keep:
        return L.m
    return L
