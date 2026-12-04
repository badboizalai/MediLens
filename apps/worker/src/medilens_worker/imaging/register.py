"""Landmark registration of a personal anatomy to the template (S23-T222).

Rigid (+uniform scale, Umeyama), affine and 3D thin-plate-spline (r kernel), numpy only.
BR-042: a transform only PLACES an illustration. TRE values are internal QA and must
never be shown to users as measurements.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping

import numpy as np

Transform = Callable[[np.ndarray], np.ndarray]
MIN_POINTS = {"rigid": 3, "affine": 4, "tps": 5}


def common_landmarks(
    src: Mapping[str, np.ndarray], dst: Mapping[str, np.ndarray]
) -> tuple[list[str], np.ndarray, np.ndarray]:
    """Match two {region_code: xyz mm} dicts on shared codes (sorted)."""
    keys = sorted(set(src) & set(dst))
    return keys, np.array([src[k] for k in keys], float), np.array([dst[k] for k in keys], float)


def _check(src: np.ndarray, dst: np.ndarray, kind: str) -> tuple[np.ndarray, np.ndarray]:
    src, dst = np.asarray(src, float), np.asarray(dst, float)
    if src.shape != dst.shape or src.ndim != 2 or src.shape[1] != 3:
        raise ValueError("src and dst must both be Nx3")
    if len(src) < MIN_POINTS[kind]:
        raise ValueError(f"{kind} needs >= {MIN_POINTS[kind]} common landmarks, got {len(src)}")
    rank = np.linalg.matrix_rank(src - src.mean(0), tol=1e-6 * max(1.0, np.ptp(src)))
    if rank < (2 if kind == "rigid" else 3):
        raise ValueError("degenerate landmark configuration (collinear/coplanar)")
    return src, dst


def fit_rigid(src: np.ndarray, dst: np.ndarray, scale: bool = False) -> Transform:
    """Kabsch (scale=False) or Umeyama (scale=True) fit; never reflects."""
    src, dst = _check(src, dst, "rigid")
    mu_s, mu_d = src.mean(0), dst.mean(0)
    a, b = src - mu_s, dst - mu_d
    u, s, vt = np.linalg.svd(b.T @ a)
    d = np.diag([1, 1, np.sign(np.linalg.det(u @ vt))])
    r = u @ d @ vt
    k = (s * np.diag(d)).sum() / (a**2).sum() if scale else 1.0
    t = mu_d - k * r @ mu_s
    return lambda p: k * np.asarray(p, float) @ r.T + t


def fit_affine(src: np.ndarray, dst: np.ndarray) -> Transform:
    src, dst = _check(src, dst, "affine")
    coef, *_ = np.linalg.lstsq(np.c_[src, np.ones(len(src))], dst, rcond=None)
    return lambda p: np.c_[np.asarray(p, float), np.ones(len(p))] @ coef


def fit_tps(src: np.ndarray, dst: np.ndarray) -> Transform:
    """Exact-interpolating TPS, kernel U(r)=r (3D biharmonic), affine part unregularised."""
    src, dst = _check(src, dst, "tps")
    n = len(src)
    p = np.c_[np.ones(n), src]
    k = np.linalg.norm(src[:, None] - src[None], axis=2)
    m = np.zeros((n + 4, n + 4))
    m[:n, :n], m[:n, n:], m[n:, :n] = k, p, p.T
    sol = np.linalg.solve(m, np.r_[dst, np.zeros((4, 3))])
    w, a = sol[:n], sol[n:]

    def tf(q: np.ndarray) -> np.ndarray:
        q = np.asarray(q, float)
        return np.linalg.norm(q[:, None] - src[None], axis=2) @ w + np.c_[np.ones(len(q)), q] @ a

    return tf


def tre_mm(
    transform: Transform, src: np.ndarray, dst: np.ndarray
) -> tuple[np.ndarray, float, float]:
    """Per-point error, mean, max (mm) of transform(src) vs dst. Internal QA only."""
    err = np.linalg.norm(transform(np.asarray(src, float)) - np.asarray(dst, float), axis=1)
    return err, float(err.mean()), float(err.max())
