import numpy as np
import pytest
from medilens_worker.imaging.register import (
    common_landmarks,
    fit_affine,
    fit_rigid,
    fit_tps,
    tre_mm,
)

N_CASES, N_PTS = 6, 16


def _case(seed: int, warp: bool):
    """Template -> personal: rotation, translation, scale, shear, noise, optional smooth warp."""
    rng = np.random.default_rng(seed)
    tpl = rng.uniform(-150, 150, (N_PTS, 3))
    ax = rng.normal(size=3)
    ax /= np.linalg.norm(ax)
    th = rng.uniform(-0.4, 0.4)
    kx = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    rot = np.eye(3) + np.sin(th) * kx + (1 - np.cos(th)) * kx @ kx
    lin = rot @ (np.eye(3) * rng.uniform(0.9, 1.1) + np.triu(rng.normal(0, 0.03, (3, 3)), 1))
    per = tpl @ lin.T + rng.uniform(-30, 30, 3) + rng.normal(0, 1.0, tpl.shape)
    if warp:
        per = per + 25 * np.sin(per[:, [1, 2, 0]] / 60)
    return per, tpl  # source=personal, target=template


def _loo(fit, src, dst):
    errs = []
    for i in range(len(src)):
        m = np.arange(len(src)) != i
        errs.append(tre_mm(fit(src[m], dst[m]), src[i : i + 1], dst[i : i + 1])[1])
    return float(np.mean(errs))


def test_rigid_recovers_exact_pose():
    _, tpl = _case(0, warp=False)
    q, _ = np.linalg.qr(np.random.default_rng(1).normal(size=(3, 3)))
    q *= np.sign(np.linalg.det(q))
    moved = tpl @ q.T * 1.2 + 5
    assert tre_mm(fit_rigid(tpl, moved, scale=True), tpl, moved)[2] < 1e-6
    moved = tpl @ q.T + 5
    assert tre_mm(fit_rigid(tpl, moved), tpl, moved)[2] < 1e-6


def test_synthetic_reference_set_loo_tre():
    fits = {"rigid": fit_rigid, "affine": fit_affine, "tps": fit_tps}
    print("\ncase warp rigid affine tps (LOO mean TRE mm)")
    for seed in range(N_CASES):
        warp = seed % 2 == 1
        src, dst = _case(seed, warp)
        r = {n: _loo(f, src, dst) for n, f in fits.items()}
        print(f"{seed:4d} {int(warp):4d} {r['rigid']:5.1f} {r['affine']:6.1f} {r['tps']:5.1f}")
        assert r["affine"] < 15 and r["tps"] < 15
        if warp:
            assert r["tps"] <= r["affine"]


def test_tps_interpolates_training_points():
    src, dst = _case(3, warp=True)
    assert tre_mm(fit_tps(src, dst), src, dst)[2] < 1e-6


def test_common_landmarks_matches_codes():
    a = {"liver": np.zeros(3), "spleen": np.ones(3), "x": np.ones(3)}
    keys, s, d = common_landmarks(a, {"spleen": np.ones(3) * 2, "liver": np.ones(3)})
    assert keys == ["liver", "spleen"] and s.shape == d.shape == (2, 3)


@pytest.mark.parametrize(("fit", "n"), [(fit_rigid, 2), (fit_affine, 3), (fit_tps, 4)])
def test_too_few_landmarks(fit, n):
    src, dst = _case(0, False)
    with pytest.raises(ValueError, match="needs"):
        fit(src[:n], dst[:n])


@pytest.mark.parametrize("fit", [fit_affine, fit_tps])
def test_coplanar_rejected(fit):
    src, dst = _case(0, False)
    src = src.copy()
    src[:, 2] = 7.0
    with pytest.raises(ValueError, match="degenerate"):
        fit(src, dst)
