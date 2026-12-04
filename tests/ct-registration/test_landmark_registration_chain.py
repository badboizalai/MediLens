"""S23-T228: landmarks -> common_landmarks -> affine/TPS -> TRE on synthetic label volumes (no real data)."""

import numpy as np
import pytest
from medilens_worker.imaging.landmarks import organ_landmarks
from medilens_worker.imaging.register import common_landmarks, fit_affine, fit_tps, tre_mm

SPACING = (4.0, 4.0, 5.0)  # anisotropic mm per voxel
SHAPE = (110, 110, 130)
RADIUS = 14.0
# Template organ centres (mm); keys are region_codes from data/terminology/region-tree.v1.yaml.
TEMPLATE = {
    "brain": (200, 200, 560),
    "heart": (215, 190, 400),
    "lung_r": (160, 190, 420),
    "lung_l": (250, 190, 420),
    "liver": (160, 200, 320),
    "stomach": (240, 195, 330),
    "spleen": (275, 215, 320),
    "pancreas": (205, 215, 290),
    "kidney_r": (170, 235, 270),
    "kidney_l": (240, 235, 270),
}


def _volume(centres: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    ii, jj, kk = np.indices(SHAPE)
    pts = np.stack([ii * SPACING[0], jj * SPACING[1], kk * SPACING[2]], -1)
    return {c: np.linalg.norm(pts - np.asarray(p), axis=-1) <= RADIUS for c, p in centres.items()}


def _personal(warp: bool) -> dict[str, np.ndarray]:
    rng = np.random.default_rng(228)
    a = np.deg2rad(8)
    rot = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    centre = np.array([200.0, 200.0, 350.0])
    out = {}
    for code, p in TEMPLATE.items():
        q = 1.08 * rot @ (np.asarray(p, float) - centre) + centre + (12.0, -10.0, 15.0)
        if warp:
            q = q + 10.0 * np.sin(q[::-1] / 60.0) + rng.normal(0, 1.0, 3)
        out[code] = q
    return out


def _chain(warp: bool, drop: tuple[str, ...] = ()):
    tpl = organ_landmarks(_volume({c: np.array(p, float) for c, p in TEMPLATE.items()}), SPACING)
    pers = {c: p for c, p in _personal(warp).items() if c not in drop}
    return common_landmarks(tpl, organ_landmarks(_volume(pers), SPACING))


def _loo(fit, src, dst):
    """Mean TRE (mm) on each landmark held out of its own fit."""
    errs = []
    for i in range(len(src)):
        m = np.arange(len(src)) != i
        errs.append(tre_mm(fit(src[m], dst[m]), src[i : i + 1], dst[i : i + 1])[1])
    return float(np.mean(errs))


@pytest.mark.parametrize("warp", [False, True])
def test_affine_and_tps_under_15mm(warp):
    keys, src, dst = _chain(warp)
    assert len(keys) == len(TEMPLATE)
    aff_mean = _loo(fit_affine, src, dst)
    tps_mean = _loo(fit_tps, src, dst)
    print(f"LOO warp={warp} affine={aff_mean:.2f} tps={tps_mean:.2f}")  # held-out mm
    assert aff_mean < 15 and tps_mean < 15


def test_tps_strictly_better_on_warped_case():
    _, src, dst = _chain(True)
    # LOO on exactly-affine data favours affine (TPS interpolates centroid quantisation noise), so only the warped case is compared.
    assert _loo(fit_tps, src, dst) < _loo(fit_affine, src, dst)


def test_deterministic():
    a, b = _chain(True), _chain(True)
    assert a[0] == b[0]
    assert np.array_equal(a[1], b[1]) and np.array_equal(a[2], b[2])


def test_missing_organs_still_register_above_minimum():
    keys, src, dst = _chain(True, drop=("spleen", "pancreas", "stomach"))
    assert len(keys) == 7 and "spleen" not in keys
    assert _loo(fit_tps, src, dst) < 15


def test_below_minimum_raises():
    keep = ("brain", "heart", "liver", "kidney_l")  # 4 common: affine ok, TPS needs 5
    keys, src, dst = _chain(True, drop=tuple(set(TEMPLATE) - set(keep)))
    assert len(keys) == 4
    fit_affine(src, dst)
    with pytest.raises(ValueError, match="tps needs"):
        fit_tps(src, dst)
    _, src, dst = _chain(True, drop=tuple(set(TEMPLATE) - set(keep[:3])))
    with pytest.raises(ValueError, match="affine needs"):
        fit_affine(src, dst)
