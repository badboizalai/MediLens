import numpy as np
import pytest
from medilens_worker.imaging.landmarks import organ_landmarks

SP = (0.8, 0.8, 2.5)
ORG = (-100.0, 50.0, 10.0)


def _ball(shape, centre, r):
    g = np.indices(shape)
    return sum((g[a] - centre[a]) ** 2 for a in range(3)) <= r * r


def test_centroids_in_mm_within_one_voxel():
    shape = (60, 60, 40)
    cs = {"liver": (40, 20, 10), "heart": (15, 30, 25)}
    out = organ_landmarks({k: _ball(shape, c, 6) for k, c in cs.items()}, SP, ORG)
    for code, c in cs.items():
        want = np.array(ORG) + np.array(c) * np.array(SP)
        assert np.all(np.abs(out[code] - want) <= np.array(SP))


def test_empty_mask_absent_and_box_exact():
    m = np.zeros((10, 10, 10), bool)
    m[2:6, 4:8, 1:3] = True
    out = organ_landmarks({"kidney_left": m, "spleen": np.zeros_like(m)}, SP)
    assert set(out) == {"kidney_left"}
    assert np.allclose(out["kidney_left"], np.array([3.5, 5.5, 1.5]) * SP)


def test_bad_spacing():
    with pytest.raises(ValueError):
        organ_landmarks({}, (1, 0, 1))
