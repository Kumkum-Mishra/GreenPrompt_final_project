"""Small, dependency-light MCDM toolkit for P2-2 (and reused after P2-5 on measured data).

Conventions: X is an (n_alternatives x m_criteria) array of RAW values; `benefit` is a boolean array of length m
(True = higher is better). Weights W are (k x m) with rows summing to 1. Every scorer returns (k x n) scores where
HIGHER IS BETTER, so ranks are always argsort of -score. Ties are broken by alternative index (stable sort), which
callers can pre-order (e.g. by name) to reproduce a production tie-break.
"""
from __future__ import annotations

import numpy as np


# ------------------------------------------------------------------ normalisations (to 0..1, higher better)
def norm_minmax(X, benefit):
    X = np.asarray(X, float)
    lo, hi = X.min(0), X.max(0)
    span = np.where(hi > lo, hi - lo, 1.0)
    Z = (X - lo) / span
    Z = np.where(benefit, Z, 1 - Z)
    return np.where(hi > lo, Z, 1.0)


def norm_log_minmax(X, benefit, eps=1e-9):
    return norm_minmax(np.log10(np.maximum(np.asarray(X, float), eps)), benefit)


def norm_rank(X, benefit):
    X = np.asarray(X, float)
    n = X.shape[0]
    Z = np.empty_like(X)
    for j in range(X.shape[1]):
        col = X[:, j] if benefit[j] else -X[:, j]
        order = col.argsort(kind="stable")
        r = np.empty(n)
        r[order] = np.arange(n)
        # average ranks for ties
        vals = col[order]
        i = 0
        while i < n:
            k = i
            while k + 1 < n and vals[k + 1] == vals[i]:
                k += 1
            r[order[i:k + 1]] = (i + k) / 2
            i = k + 1
        Z[:, j] = r / (n - 1) if n > 1 else 1.0
    return Z


NORMS = {"minmax": norm_minmax, "logminmax": norm_log_minmax, "rank": norm_rank}


# ------------------------------------------------------------------ methods
def saw(X, benefit, W, norm="minmax", Z=None):
    Z = NORMS[norm](X, benefit) if Z is None else Z
    return np.atleast_2d(W) @ Z.T


def topsis(X, benefit, W):
    X = np.asarray(X, float)
    V = X / np.where(np.linalg.norm(X, axis=0) > 0, np.linalg.norm(X, axis=0), 1.0)
    best = np.where(benefit, V.max(0), V.min(0))
    worst = np.where(benefit, V.min(0), V.max(0))
    W = np.atleast_2d(W)
    dp = np.sqrt((W ** 2) @ ((V - best) ** 2).T)
    dm = np.sqrt((W ** 2) @ ((V - worst) ** 2).T)
    return dm / np.where(dp + dm > 0, dp + dm, 1.0)


def vikor(X, benefit, W, v=0.5):
    """Returns -Q (so higher is better). Q in [0,1], lower is better."""
    X = np.asarray(X, float)
    fbest = np.where(benefit, X.max(0), X.min(0))
    fworst = np.where(benefit, X.min(0), X.max(0))
    span = np.where(fbest != fworst, fbest - fworst, 1.0)
    D = (fbest - X) / span  # 0 best .. 1 worst, (n x m)
    W = np.atleast_2d(W)
    S = W @ D.T
    R = (W[:, None, :] * D[None, :, :]).max(2)
    def scale(A):
        lo, hi = A.min(1, keepdims=True), A.max(1, keepdims=True)
        return (A - lo) / np.where(hi > lo, hi - lo, 1.0)
    Q = v * scale(S) + (1 - v) * scale(R)
    return -Q


def ranks_from_scores(S):
    """S (k x n) higher better -> rank positions (k x n), 0 = best; stable by index on ties."""
    order = np.argsort(-S, axis=1, kind="stable")
    R = np.empty_like(order)
    rows = np.arange(S.shape[0])[:, None]
    R[rows, order] = np.arange(S.shape[1])[None, :]
    return R


# ------------------------------------------------------------------ SMAA-2
def dirichlet_weights(m, k, seed=42):
    return np.random.default_rng(seed).dirichlet(np.ones(m), size=k)


def smaa(score_fn, W):
    """Rank acceptability: b[i, r] = share of weight samples where alternative i takes rank r (0 = first)."""
    R = ranks_from_scores(score_fn(W))
    n = R.shape[1]
    b = np.zeros((n, n))
    for r in range(n):
        b[:, r] = (R == r).mean(0)
    expected_rank = (R + 1).mean(0)
    return b, expected_rank


# ------------------------------------------------------------------ weight-stability intervals (one criterion varied,
# the others rescaled in proportion to their base weights), for the identity of the top alternative
def stability_interval(score_fn, w0, j, grid=np.linspace(0, 1, 1001)):
    w0 = np.asarray(w0, float)
    rest = np.delete(w0, j)
    rest = rest / rest.sum() if rest.sum() > 0 else np.full_like(rest, 1 / len(rest))
    W = np.array([np.insert(rest * (1 - g), j, g) for g in grid])
    top = np.argmax(score_fn(W), axis=1)
    top0 = np.argmax(score_fn(w0[None, :]), axis=1)[0]
    i0 = int(np.argmin(np.abs(grid - w0[j])))
    lo = i0
    while lo > 0 and top[lo - 1] == top0:
        lo -= 1
    hi = i0
    while hi < len(grid) - 1 and top[hi + 1] == top0:
        hi += 1
    return float(grid[lo]), float(grid[hi])
