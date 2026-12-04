"""Landmark points from CT label masks (S23-T221). Needs the `imaging` extra (numpy).

BR-042: these points exist only to align the illustration with the template during
registration. They are never shown, stored as findings or reported as measurements.
Deterministic geometry only (no ML). Array axes (i, j, k) map to (x, y, z) in mm.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

import numpy as np


def organ_landmarks(
    masks: Mapping[str, np.ndarray],
    spacing: Sequence[float],
    origin: Sequence[float] = (0.0, 0.0, 0.0),
) -> dict[str, np.ndarray]:
    """region_code -> centroid (x, y, z) in patient mm; empty masks are omitted.

    shortcut: axis-aligned grids only (no direction cosines), add them with real NIfTI loading.
    """
    sp, org = np.asarray(spacing, float), np.asarray(origin, float)
    if sp.shape != (3,) or org.shape != (3,) or (sp <= 0).any():
        raise ValueError("spacing and origin need 3 values, spacing > 0")
    out: dict[str, np.ndarray] = {}
    for code, mask in masks.items():
        idx = np.argwhere(np.asarray(mask) > 0)
        if len(idx):
            out[code] = org + idx.mean(axis=0) * sp
    return out
