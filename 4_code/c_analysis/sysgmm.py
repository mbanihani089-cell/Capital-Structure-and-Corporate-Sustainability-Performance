"""Two-step system GMM (Blundell & Bond 1998) with collapsed instruments and Windmeijer (2005) corrected SEs."""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK = os.path.join(ROOT, 'work') + '/'
OUT = os.path.join(ROOT, '5_output') + '/'
import numpy as np, pandas as pd
from scipy.stats import norm, chi2

def sys_gmm(df, y, ylag, endo, predet, exog, gmm_lags=(2, 3), id='fid', t='year'):
    """df must contain y and all regressors; ylag is the name of y_{t-1}. endo/predet: lists of variables.
    Instruments (collapsed): differenced eq -> levels of y and endo lagged gmm_lags, predet lagged (1,2); levels eq -> lagged differences.
    exog variables and year dummies instrument themselves (differences in diff eq, levels in level eq)."""
    df = df.sort_values([id, t]).copy()
    years = sorted(df[t].unique())
    yd = [f'_y{v}' for v in years[2:]]
    for v in years[2:]: df[f'_y{v}'] = (df[t] == v).astype(float)
    X_names = [ylag] + endo + predet + exog + yd + ['_const']
    df['_const'] = 1.0
    gm = {v: gmm_lags for v in [y] + endo}; gm.update({v: (1, 2) for v in predet})
    rows_d, rows_l = [], []
    blocks = []
    for f, g in df.groupby(id):
        g = g.set_index(t)
        Xd, yd_, Zd, Xl, yl, Zl = [], [], [], [], [], []
        for tt in g.index:
            if tt - 1 not in g.index: continue
            cur, prv = g.loc[tt], g.loc[tt - 1]
            need = [y] + X_names[:-1]
            # levels equation
            if not cur[[y] + [c for c in X_names if c != '_const']].isna().any():
                zl = []
                for v, (a, b) in gm.items():
                    s = a - 1 if v not in predet else a - 1  # lagged difference at t-(a-1)
                    k = tt - s
                    zl.append((g.loc[k, v] - g.loc[k - 1, v]) if (k in g.index and k - 1 in g.index) and pd.notna(g.loc[k, v]) and pd.notna(g.loc[k - 1, v]) else 0.0)
                zl += [cur[e] for e in exog] + [cur[c] for c in yd] + [1.0]
                Xl.append(cur[X_names].values.astype(float)); yl.append(float(cur[y])); Zl.append(zl)
            # differenced equation
            if not (cur[[y] + [c for c in X_names if c != '_const']].isna().any() or prv[[y] + [c for c in X_names if c != '_const']].isna().any()):
                zd = []
                for v, (a, b) in gm.items():
                    for L in range(a, b + 1):
                        k = tt - L
                        zd.append(g.loc[k, v] if (k in g.index and pd.notna(g.loc[k, v])) else 0.0)
                zd += [cur[e] - prv[e] for e in exog] + [cur[c] - prv[c] for c in yd] + [0.0]
                Xd.append((cur[X_names] - prv[X_names]).values.astype(float)); yd_.append(float(cur[y] - prv[y])); Zd.append(zd)
        nzd = len(Zd)
        if nzd + len(Zl) == 0: continue
        nz_d = sum(b - a + 1 for a, b in gm.values()) + len(exog) + len(yd) + 1
        nz_l = len(gm) + len(exog) + len(yd) + 1
        Zi = np.zeros((nzd + len(Zl), nz_d + nz_l))
        if nzd: Zi[:nzd, :nz_d] = np.array(Zd)
        if len(Zl): Zi[nzd:, nz_d:] = np.array(Zl)
        Xi = np.vstack([np.array(Xd).reshape(-1, len(X_names)), np.array(Xl).reshape(-1, len(X_names))])
        yi = np.concatenate([np.array(yd_), np.array(yl)])
        H = np.eye(nzd + len(Zl))
        if nzd: H[:nzd, :nzd] = 2 * np.eye(nzd) - np.eye(nzd, k=1) - np.eye(nzd, k=-1)
        blocks.append((f, Xi, yi, Zi, H, nzd))
    # drop all-zero instrument columns and the duplicate constant in the diff block
    Zall = np.vstack([b[3] for b in blocks]); keep = np.abs(Zall).sum(0) > 0
    blocks = [(f, X, yy, Z[:, keep], H, nd) for f, X, yy, Z, H, nd in blocks]
    K = len(X_names); L = int(keep.sum()); N = len(blocks)
    ZX = sum(Z.T @ X for _, X, yy, Z, H, nd in blocks); Zy = sum(Z.T @ yy for _, X, yy, Z, H, nd in blocks)
    W1 = np.linalg.pinv(sum(Z.T @ H @ Z for _, X, yy, Z, H, nd in blocks))
    A1 = np.linalg.pinv(ZX.T @ W1 @ ZX); b1 = A1 @ ZX.T @ W1 @ Zy
    u1 = [yy - X @ b1 for _, X, yy, Z, H, nd in blocks]
    S = sum(Z.T @ np.outer(u, u) @ Z for (_, X, yy, Z, H, nd), u in zip(blocks, u1))
    W2 = np.linalg.pinv(S)
    A2 = np.linalg.pinv(ZX.T @ W2 @ ZX); b2 = A2 @ ZX.T @ W2 @ Zy
    u2 = [yy - X @ b2 for _, X, yy, Z, H, nd in blocks]
    # Windmeijer correction
    V1r = A1 @ ZX.T @ W1 @ S @ W1 @ ZX @ A1
    g2 = sum(Z.T @ u for (_, X, yy, Z, H, nd), u in zip(blocks, u2))
    D = np.zeros((K, K))
    for j in range(K):
        dS = -sum(Z.T @ (np.outer(X[:, j], u) + np.outer(u, X[:, j])) @ Z for (_, X, yy, Z, H, nd), u in zip(blocks, u1))
        D[:, j] = -A2 @ ZX.T @ W2 @ dS @ W2 @ g2
    Vc = A2 + D @ A2 + A2 @ D.T + D @ V1r @ D.T
    se = np.sqrt(np.clip(np.diag(Vc), 0, None)); z = b2 / se; p = 2 * (1 - norm.cdf(np.abs(z)))
    J = float(g2 @ W2 @ g2); dfJ = L - K
    # Arellano-Bond AR tests on differenced residuals
    def ar(m):
        num, den = 0.0, 0.0
        for (_, X, yy, Z, H, nd), u in zip(blocks, u2):
            e = u[:nd]
            if len(e) > m:
                w = float(e[m:] @ e[:-m]); num += w; den += w * w
        return num / np.sqrt(den) if den > 0 else np.nan
    a1, a2 = ar(1), ar(2)
    nobs = sum(len(yy) - nd for _, X, yy, Z, H, nd in blocks)
    tab = pd.DataFrame({'Variable': X_names, 'Coefficient': b2, 'Std. error (Windmeijer)': se, 'z': z, 'p-value': p})
    diag = dict(obs=nobs, groups=N, instruments=L, J=J, dfJ=dfJ, pJ=1 - chi2.cdf(J, dfJ) if dfJ > 0 else np.nan,
                AR1=a1, pAR1=2 * (1 - norm.cdf(abs(a1))), AR2=a2, pAR2=2 * (1 - norm.cdf(abs(a2))))
    return tab, diag
