"""S22-T217: mesh quality + load budget on synthetic volumes (mask_to_glb, S22-T215).

BR-042: signed volume etc. are computed here in the TEST only, never in product code.
Web load time is a budget computed from GLB size, not a browser run.
"""

import json
import struct
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pytest
from medilens_worker.imaging.mesh import MAX_GLB_BYTES, MAX_TRIS_PER_REGION, mask_to_glb

BUDGET_SCRIPT = (
    Path(__file__).parents[2]
    / ".claude/skills/medilens-3d-medical-artist/scripts/glb_budget_check.py"
)
SPACING = (2.0, 2.0, 2.0)  # mm per voxel
ASSUMED_4G_BYTES_PER_S = 1_000_000  # assumption: ~8 Mbit/s effective 4G; revisit with RUM data
MAX_LOAD_S = 5.0
SMOKE_128_MAX_S = 60.0  # generous CI smoke bound, not a perf SLO
DEGENERATE_AREA_M2 = 1e-12
MAX_DEGENERATE_RATIO = 0.01
FORBIDDEN_NAMES = ("skin", "body", "outline", "silhouette")
N = 48
C = (N - 1) / 2  # shape centre in voxel index units


def _grid(n=N):
    return np.indices((n, n, n)).astype(float)


def sphere():
    z, y, x = _grid()
    return ((z - C) ** 2 + (y - C) ** 2 + (x - C) ** 2) <= 14**2


def torus():
    z, y, x = _grid()
    return np.hypot(np.hypot(y - C, x - C) - 12, z - C) <= 4


def two_blobs():
    z, y, x = _grid()

    def d(cx):
        return (z - C) ** 2 + (y - C) ** 2 + (x - cx) ** 2

    return (d(C - 12) <= 36) | (d(C + 12) <= 36)


def tube():
    z, y, x = _grid()
    return ((y - C) ** 2 + (x - C) ** 2 <= 2.0**2) & (abs(z - C) <= 18)


def spine():
    """One region, many per-vertebra labels."""
    z, y, x = _grid()
    return [
        (((y - C) ** 2 + (x - C) ** 2) <= 36) & (z >= lo) & (z < lo + 6) for lo in range(4, 44, 8)
    ]


CASES = {
    "sphere": {"organ_sphere": [sphere()]},
    "torus": {"organ_torus": [torus()]},
    "two_blobs": {"organ_blobs": [two_blobs()]},
    "thin_tube": {"vessel_tube": [tube()]},
    "multi_region": {"organ_sphere": [sphere()], "vessel_tube": [tube()], "spine": spine()},
}
CLOSED = ["sphere", "torus", "two_blobs", "thin_tube"]


def parse(glb):
    jlen = struct.unpack_from("<I", glb, 12)[0]
    gltf = json.loads(glb[20 : 20 + jlen])
    blob = glb[28 + jlen :]
    meshes = {}
    for node in gltf["nodes"]:
        p = gltf["meshes"][node["mesh"]]["primitives"][0]
        pa, ia = gltf["accessors"][p["attributes"]["POSITION"]], gltf["accessors"][p["indices"]]
        pv, iv = gltf["bufferViews"][pa["bufferView"]], gltf["bufferViews"][ia["bufferView"]]
        v = np.frombuffer(blob, "<f4", pa["count"] * 3, pv["byteOffset"]).reshape(-1, 3)
        f = np.frombuffer(blob, "<u4", ia["count"], iv["byteOffset"]).reshape(-1, 3)
        meshes[node["name"]] = (v.astype(np.float64), f.astype(np.int64))
    return gltf, meshes


def glb_for(name):
    return mask_to_glb(CASES[name], SPACING)


@pytest.mark.parametrize("name", CASES)
def test_budget_script_and_load_estimate(name, tmp_path):
    glb = glb_for(name)
    p = tmp_path / "m.glb"
    p.write_bytes(glb)
    r = subprocess.run([sys.executable, str(BUDGET_SCRIPT), str(p)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout
    _, meshes = parse(glb)
    assert all(len(f) <= MAX_TRIS_PER_REGION for _, f in meshes.values())
    assert len(glb) <= MAX_GLB_BYTES
    assert len(glb) / ASSUMED_4G_BYTES_PER_S < MAX_LOAD_S


@pytest.mark.parametrize("name", CLOSED)
def test_watertight_and_outward(name):
    _, meshes = parse(glb_for(name))
    for v, f in meshes.values():
        e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
        counts = np.unique(e, axis=0, return_counts=True)[1]
        assert (counts == 2).all(), f"non-2 edge ratio {(counts != 2).mean():.4f}"
        t = v[f]
        signed_vol = np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6
        assert signed_vol > 0  # CCW outward


@pytest.mark.parametrize("name", CASES)
def test_no_degenerate_triangles(name):
    _, meshes = parse(glb_for(name))
    for v, f in meshes.values():
        t = v[f]
        area = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2
        assert (area < DEGENERATE_AREA_M2).mean() <= MAX_DEGENERATE_RATIO


@pytest.mark.parametrize("name", ["sphere", "torus"])
def test_bbox_centred(name):
    _, meshes = parse(glb_for(name))
    v, _ = next(iter(meshes.values()))
    bbox_c = (v.min(0) + v.max(0)) / 2
    assert np.abs(bbox_c - C * SPACING[0] * 1e-3).max() <= 0.5 * SPACING[0] * 1e-3  # half voxel, m


@pytest.mark.parametrize("name", CASES)
def test_only_region_code_names_no_identifiers(name):
    glb = glb_for(name)
    gltf, _ = parse(glb)
    names = {n["name"] for n in gltf["nodes"]} | {m["name"] for m in gltf["meshes"]}
    assert names <= set(CASES[name])
    assert not any(bad in n for n in names for bad in FORBIDDEN_NAMES)
    assert all(n["extras"] == {"region_code": n["name"]} for n in gltf["nodes"])
    for needle in (b"1.2.840", b".dcm", b".npy", b"/tmp", b"PatientName", b"StudyInstanceUID"):
        assert needle not in glb


def test_128_cubed_smoke_time():
    z, y, x = _grid(128)
    vol = ((z - 63.5) ** 2 + (y - 63.5) ** 2 + (x - 63.5) ** 2) <= 50**2
    t0 = time.perf_counter()
    glb = mask_to_glb({"organ_sphere": [vol]}, (1.0, 1.0, 1.0))
    assert time.perf_counter() - t0 < SMOKE_128_MAX_S
    assert len(glb) <= MAX_GLB_BYTES


def test_path_input_leaks_no_filename_or_dir(tmp_path):
    """C-51: the only way an identifier can reach mask_to_glb is a .npy path."""
    f = tmp_path / "1.2.840.99999.7.npy"
    np.save(f, sphere())
    glb = mask_to_glb({"organ_sphere": [f]}, SPACING)
    for needle in (b"1.2.840", b"99999", b".npy", str(tmp_path).encode(), b"/tmp"):
        assert needle not in glb


def test_decimation_respects_budget(tmp_path):
    # Not asserted watertight: vertex clustering leaves ~2% non-manifold edges, fine for illustration.
    budget = 500
    glb = mask_to_glb({"organ_sphere": [sphere()]}, SPACING, max_tris=budget)
    p = tmp_path / "m.glb"
    p.write_bytes(glb)
    r = subprocess.run([sys.executable, str(BUDGET_SCRIPT), str(p)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout
    ((v, f),) = parse(glb)[1].values()
    assert 0 < len(f) <= budget
    t = v[f]
    area = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2
    assert (area < DEGENERATE_AREA_M2).mean() <= MAX_DEGENERATE_RATIO
