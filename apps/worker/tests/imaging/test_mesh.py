import json
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from medilens_worker.imaging.mesh import MAX_GLB_BYTES, mask_to_glb
from medilens_worker.imaging.segment import CtDisabledError

CHECK = (
    Path(__file__).resolve().parents[4]
    / ".claude/skills/medilens-3d-medical-artist/scripts/glb_budget_check.py"
)
SP = (1.0, 1.0, 1.0)


@pytest.fixture(autouse=True)
def ct_on(monkeypatch):
    monkeypatch.setenv("WORKER_CT_ENABLED", "true")


def ball(shape, c, r):
    z, y, x = np.indices(shape)
    return ((z - c[0]) ** 2 + (y - c[1]) ** 2 + (x - c[2]) ** 2) <= r * r


def parse(b):
    magic, ver, total = struct.unpack("<4sII", b[:12])
    assert (magic, ver, total) == (b"glTF", 2, len(b))
    jl, jt = struct.unpack("<I4s", b[12:20])
    assert jt == b"JSON" and jl % 4 == 0
    gltf = json.loads(b[20 : 20 + jl])
    bl, bt = struct.unpack("<I4s", b[20 + jl : 28 + jl])
    assert bt == b"BIN\0" and bl % 4 == 0 and 28 + jl + bl == len(b)
    return gltf


def test_sphere_valid_glb():
    g = parse(mask_to_glb({"lung_r_upper": [ball((40, 40, 40), (20, 20, 20), 12)]}, SP))
    assert [n["name"] for n in g["nodes"]] == ["lung_r_upper"]
    assert g["nodes"][0]["extras"] == {"region_code": "lung_r_upper"}
    acc = g["accessors"][g["meshes"][0]["primitives"][0]["attributes"]["POSITION"]]
    assert len(acc["min"]) == len(acc["max"]) == 3
    assert max(acc["max"]) < 0.05  # metres, not mm
    assert "volume" not in json.dumps(g).lower()


def test_union_and_empty_region_skipped():
    a, b = ball((40, 40, 60), (20, 20, 15), 8), ball((40, 40, 60), (20, 20, 45), 8)
    g = parse(mask_to_glb({"liver": [a, b], "spleen": [np.zeros((5, 5, 5), bool)]}, SP))
    assert [m["name"] for m in g["meshes"]] == ["liver"]
    acc = g["accessors"][0]
    assert acc["max"][2] - acc["min"][2] > 0.03  # both blobs present


def test_budget_and_size_and_checker(tmp_path):
    out = mask_to_glb({"liver": [ball((60, 60, 60), (30, 30, 30), 25)]}, SP, max_tris=500)
    g = parse(out)
    assert g["accessors"][1]["count"] // 3 <= 500
    assert len(out) <= MAX_GLB_BYTES
    p = tmp_path / "m.glb"
    p.write_bytes(out)
    r = subprocess.run([sys.executable, str(CHECK), str(p)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout


def test_flag_off_refused(monkeypatch):
    monkeypatch.delenv("WORKER_CT_ENABLED")
    with pytest.raises(CtDisabledError):
        mask_to_glb({"liver": [np.ones((3, 3, 3), bool)]}, SP)


def _mesh(g, b):
    jl = struct.unpack("<I", b[12:16])[0]
    bin0 = 28 + jl
    p = g["meshes"][0]["primitives"][0]
    av, ai = g["accessors"][p["attributes"]["POSITION"]], g["accessors"][p["indices"]]
    vb, ib = g["bufferViews"][av["bufferView"]], g["bufferViews"][ai["bufferView"]]
    v = np.frombuffer(b, "<f4", av["count"] * 3, bin0 + vb["byteOffset"]).reshape(-1, 3)
    f = np.frombuffer(b, "<u4", ai["count"], bin0 + ib["byteOffset"]).reshape(-1, 3)
    return v.astype(np.float64), f


def test_faces_ccw_outward():
    b = mask_to_glb({"liver": [ball((40, 40, 40), (20, 20, 20), 12)]}, SP)
    v, f = _mesh(parse(b), b)
    vol = np.einsum("ij,ij->i", v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])).sum() / 6
    assert vol > 0  # test-only check; the module never computes volume (BR-042)


def test_no_padding_offset():
    sp = (2.0, 2.0, 2.0)
    b = mask_to_glb({"liver": [ball((30, 30, 30), (10, 10, 10), 6)]}, sp)
    v, _ = _mesh(parse(b), b)
    centre_mm = (v.min(0) + v.max(0)) / 2 * 1e3
    assert np.allclose(centre_mm, 20.0, atol=1.0)  # centre voxel 10 * 2 mm, +-half voxel


def test_all_regions_empty_raises():
    with pytest.raises(ValueError, match="no non-empty"):
        mask_to_glb({"liver": [np.zeros((5, 5, 5), bool)], "x": []}, SP)
