"""GLB meshes must be named by region_code (optional `__lod1` suffix) and fit the size budget.

Run: uv run --with pytest --with pyyaml pytest -q tests/assets
"""

import json
import struct
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
GLB = ROOT / "packages/anatomy-assets/glb"
TREE = ROOT / "data/terminology/region-tree.v1.yaml"
BUDGET = {"body.glb": 1_500_000, "heart.glb": 1_000_000}
TEMPLATES = ROOT / "packages/anatomy-assets/templates"
TEMPLATE_IDS = ("male", "female", "child")
DEVICE_TYPES = {
    "pacemaker_icd", "stent", "joint_replacement", "dental_implant", "plate_screw", "other_implant",
}  # fmt: skip


def base_region(name):
    """`kidney_l__variant_x__lod1` -> `kidney_l`."""
    return name.removesuffix("__lod1").split("__variant_")[0]


HEART_REQUIRED = {
    "heart_ra", "heart_la", "heart_rv", "heart_lv", "heart_septum_ias", "heart_septum_ivs",
    "valve_aortic", "valve_mitral", "valve_tricuspid", "valve_pulmonary",
    "cor_rca", "cor_lmca", "cor_lad", "cor_lcx", "aorta", "pulmonary_trunk",
}  # fmt: skip


def mesh_names(path):
    data = path.read_bytes()
    magic, version, length = struct.unpack_from("<4sII", data)
    assert (magic, version, length) == (b"glTF", 2, len(data))
    clen, ctype = struct.unpack_from("<I4s", data, 12)
    assert ctype == b"JSON"
    return [m["name"] for m in json.loads(data[20 : 20 + clen])["meshes"]]


def test_glb_meshes_are_region_codes_with_lod_and_budget():
    codes = {r["region_code"] for r in yaml.safe_load(TREE.read_text(encoding="utf-8"))}
    for fname, limit in BUDGET.items():
        path = GLB / fname
        assert path.stat().st_size <= limit, f"{fname} over budget"
        names = mesh_names(path)
        assert len(names) == len(set(names)), f"duplicate mesh names in {fname}"
        base = {n.removesuffix("__lod1") for n in names}
        assert base <= codes, f"{fname}: unknown {base - codes}"
        no_lod = sorted(b for b in base if b not in names or b + "__lod1" not in names)
        assert not no_lod, f"{fname}: missing LOD level {no_lod}"
        if fname == "heart.glb":
            assert HEART_REQUIRED <= base, f"missing {HEART_REQUIRED - base}"
        else:
            assert {
                "body",
                "heart",
                "lung_l",
                "lung_r",
                "liver",
                "kidney_l",
                "kidney_r",
                "brain",
                "lung_r_upper",
                "lung_r_middle",
                "lung_r_lower",
                "lung_l_upper",
                "lung_l_lower",
                "ureter_r",
                "ureter_l",
            } <= base


def test_templates_share_body_names_and_budget():
    ref = set(mesh_names(GLB / "body.glb"))
    for tid in TEMPLATE_IDS:
        path = TEMPLATES / tid / "body.glb"
        assert path.stat().st_size <= BUDGET["body.glb"], f"{tid} over budget"
        assert set(mesh_names(path)) == ref, f"{tid}: mesh names differ from body.glb"


def test_device_glyphs_and_variant_names():
    names = mesh_names(GLB / "devices.glb")
    assert (GLB / "devices.glb").stat().st_size <= 100_000
    assert len(names) == len(set(names))
    assert {n.removesuffix("__lod1") for n in names} == {f"aux_device_{t}" for t in DEVICE_TYPES}
    assert base_region("kidney_l__variant_horseshoe_kidney__lod1") == "kidney_l"
