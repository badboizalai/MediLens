"""region_code registry: data/terminology/region-tree.v1.yaml, the contract with assets and viewer.

Same location and override (MEDILENS_TERMINOLOGY_DIR) as clinical/infra/location_ner.py.
shortcut: group nodes (body, organs, ...) are accepted as codes; tighten if the viewer needs it.
"""

import os
from functools import lru_cache
from pathlib import Path

import yaml

_DIR = Path(
    os.environ.get(
        "MEDILENS_TERMINOLOGY_DIR", Path(__file__).resolve().parents[7] / "data" / "terminology"
    )
)


@lru_cache(maxsize=1)
def region_codes() -> frozenset[str]:
    rows = yaml.safe_load((_DIR / "region-tree.v1.yaml").read_text("utf-8"))
    return frozenset(r["region_code"] for r in rows)
