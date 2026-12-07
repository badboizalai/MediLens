#!/usr/bin/env python3
"""Deterministic SYNTHETIC double-labelled set (no patient text): python data/annotation-pilot/generate_synthetic.py"""

import random
from pathlib import Path

r = random.Random(194)  # noqa: S311 (synthetic data, not crypto)
POOLS = {
    "page_class": (
        [
            "discharge_summary",
            "outpatient_form",
            "lab_result",
            "pathology_report",
            "imaging_report",
            "dental_record",
            "prescription",
            "order_form",
            "other",
        ],
        0.04,
    ),
    "region_code": (
        [
            "organs",
            "lung_r",
            "lung_l",
            "kidney_r",
            "kidney_l",
            "liver",
            "breast_l",
            "cor_lad",
            "coronary_arteries",
            "tooth_36",
            "tooth_48",
            "bone_sites",
        ],
        0.10,
    ),
    "laterality": (["left", "right", "bilateral", "midline", "unknown"], 0.12),
}
rows = ["item_id,label_type,annotator_a,annotator_b"]
for i in range(1, 101):
    for name, (pool, p_disagree) in POOLS.items():
        a = r.choice(pool)
        b = r.choice([x for x in pool if x != a]) if r.random() < p_disagree else a
        if r.random() < 0.03:
            b = ""  # only annotator A labelled this item
        rows.append(f"SYN-{i:03d},{name},{a},{b}")
Path(__file__).with_name("synthetic-double-labelled.csv").write_text("\n".join(rows) + "\n")
