"""CT masks -> illustrative GLB (S22-T215). Needs the `imaging` extra (numpy, scikit-image).

BR-042: meshes are illustrations only. No volumes, sizes or measurements are computed,
stored in extras or returned. Node/mesh name == region_code. Output is metres; axis
mapping to the viewer template belongs to registration, not here.
"""

from __future__ import annotations

import json
import os
import struct
from collections.abc import Mapping, Sequence
from pathlib import Path

import numpy as np
from skimage.measure import marching_cubes

from medilens_worker.imaging.segment import CtDisabledError

MAX_TRIS_PER_REGION = 20_000  # "large organ" budget, asset-standards.md
MAX_GLB_BYTES = 5_000_000  # default body view budget


def _load(m: np.ndarray | str | Path) -> np.ndarray:
    # shortcut: .npy only; NIfTI loading arrives with the real segmenter output (T212 gap)
    return np.asarray(m if isinstance(m, np.ndarray) else np.load(m, allow_pickle=False)) > 0


def _smooth(v: np.ndarray, f: np.ndarray, iters: int = 5) -> np.ndarray:
    """Taubin (lambda/mu) smoothing: Laplacian without shrinkage."""
    n = len(v)
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    e = np.concatenate([e, e[:, ::-1]])
    deg = np.maximum(np.bincount(e[:, 0], minlength=n), 1)[:, None]
    for _ in range(iters):
        for k in (0.5, -0.53):
            s = np.zeros_like(v)
            np.add.at(s, e[:, 0], v[e[:, 1]])
            v = v + k * (s / deg - v)
    return v


def _decimate(v: np.ndarray, f: np.ndarray, budget: int) -> tuple[np.ndarray, np.ndarray]:
    """Vertex clustering; shrink the grid until under budget. Coarse but dependency-free."""
    if len(f) <= budget:
        return v, f
    lo, ext = v.min(0), max(float(np.ptp(v, axis=0).max()), 1e-9)
    cells = int(np.sqrt(budget)) * 2
    while True:
        q = np.minimum(((v - lo) / ext * cells).astype(np.int64), cells - 1)
        key = (q[:, 0] * cells + q[:, 1]) * cells + q[:, 2]
        uniq, inv = np.unique(key, return_inverse=True)
        nv = np.zeros((len(uniq), 3))
        np.add.at(nv, inv, v)
        nv /= np.bincount(inv)[:, None]
        nf = inv[f]
        nf = nf[(nf[:, 0] != nf[:, 1]) & (nf[:, 1] != nf[:, 2]) & (nf[:, 0] != nf[:, 2])]
        if len(nf) <= budget or cells <= 2:
            return nv, nf[:budget]
        cells = int(cells * 0.85)


def _region_mesh(masks, spacing, budget):
    vol = np.zeros(_load(masks[0]).shape, bool)
    for m in masks:
        vol |= _load(m)
    if not vol.any():
        return None
    # pad so surfaces at the volume border close
    verts, faces, _, _ = marching_cubes(np.pad(vol, 1).astype(np.float32), 0.5, spacing=spacing)
    verts = verts.astype(np.float64) - np.asarray(spacing)  # undo the 1-voxel pad shift
    faces = faces[:, ::-1].astype(np.int64)  # skimage winds inward; glTF wants CCW outward
    verts = _smooth(verts, faces)
    verts, faces = _decimate(verts, faces, budget)
    return (verts * 1e-3).astype(np.float32), faces.astype(np.uint32)  # mm -> m


def _pad4(b: bytes, fill: bytes) -> bytes:
    return b + fill * (-len(b) % 4)


def mask_to_glb(
    masks_by_region: Mapping[str, Sequence[np.ndarray | str | Path]],
    spacing: tuple[float, float, float],
    max_tris: int = MAX_TRIS_PER_REGION,
) -> bytes:
    """Masks per region_code -> GLB 2.0 bytes. `spacing` is mm per voxel along array axes."""
    if os.environ.get("WORKER_CT_ENABLED", "false").lower() != "true":
        raise CtDisabledError("CT pipeline disabled (WORKER_CT_ENABLED)")
    blob, views, accs, meshes, nodes = b"", [], [], [], []
    for code, masks in masks_by_region.items():
        if not masks:
            continue
        res = _region_mesh(list(masks), spacing, max_tris)
        if res is None:
            continue  # empty region skipped
        v, f = res
        base = len(accs)
        for data, target in ((v.tobytes(), 34962), (f.tobytes(), 34963)):
            views.append(
                {"buffer": 0, "byteOffset": len(blob), "byteLength": len(data), "target": target}
            )
            blob += data
        accs.append(
            {
                "bufferView": len(views) - 2,
                "componentType": 5126,
                "count": len(v),
                "type": "VEC3",
                "min": v.min(0).tolist(),
                "max": v.max(0).tolist(),
            }
        )
        accs.append(
            {"bufferView": len(views) - 1, "componentType": 5125, "count": f.size, "type": "SCALAR"}
        )
        meshes.append(
            {
                "name": code,
                "primitives": [{"attributes": {"POSITION": base}, "indices": base + 1, "mode": 4}],
            }
        )
        nodes.append({"name": code, "mesh": len(meshes) - 1, "extras": {"region_code": code}})
    if not nodes:
        raise ValueError("no non-empty region masks; refusing to write an empty GLB")
    gltf = {
        "asset": {"version": "2.0", "generator": "medilens-worker-mesh"},
        "scene": 0,
        "scenes": [{"nodes": list(range(len(nodes)))}],
        "nodes": nodes,
        "meshes": meshes,
        "accessors": accs,
        "bufferViews": views,
        "buffers": [{"byteLength": len(blob)}],
    }
    js = _pad4(json.dumps(gltf, separators=(",", ":")).encode(), b" ")
    bn = _pad4(blob, b"\0")
    out = struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(js) + 8 + len(bn))
    out += struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(bn), b"BIN\0") + bn
    if len(out) > MAX_GLB_BYTES:
        raise ValueError("GLB exceeds size budget")
    return out
