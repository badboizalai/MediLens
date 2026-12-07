"""Tests for tools/web/bundle_size.py using a fake .next directory."""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "web"))

import bundle_size as b  # noqa: E402


def _fake_next(tmp_path: Path) -> Path:
    chunks = tmp_path / "static" / "chunks"
    (chunks / "app").mkdir(parents=True)
    sizes = {"shared.js": 1000, "app/layout.js": 200, "app/page.js": 300, "lazy.js": 5000}
    for name, n in sizes.items():
        (chunks / name).write_text("a" * n)
    c = "static/chunks/"
    manifest = {
        "pages": {
            "/layout": [c + "shared.js", c + "app/layout.js", "static/css/x.css"],
            "/x/page": [c + "shared.js", c + "app/page.js"],
        }
    }
    (tmp_path / "app-build-manifest.json").write_text(json.dumps(manifest))
    return tmp_path


def test_measure_routes_and_lazy(tmp_path):
    res = b.measure(_fake_next(tmp_path))
    assert res["routes"]["/x"]["raw"] == 1500  # shared counted once, css excluded
    lazy = {c["file"] for c in res["chunks"] if c["lazy"]}
    assert lazy == {"static/chunks/lazy.js"}
    assert res["chunks"][0]["file"] == "static/chunks/lazy.js"


def test_gate_exit_codes(tmp_path):
    d = str(_fake_next(tmp_path))
    assert b.main(["--next-dir", d, "--max-first-load-kb", "100"]) == 0
    assert b.main(["--next-dir", d, "--max-first-load-kb", "0.01"]) == 1
    assert b.main(["--next-dir", str(tmp_path / "missing")]) == 2


def test_lazy_cap_and_allowlisted_group(tmp_path):
    d = _fake_next(tmp_path)
    # random bytes barely compress: ~3 KB gzip; lazy.js ("a" * 5000) stays far below 1 KB
    (d / "static" / "chunks" / "cornerstone.abc.js").write_bytes(os.urandom(3000))
    gate = ["--next-dir", str(d), "--max-lazy-kb", "1"]
    assert b.main(gate) == 1  # big lazy chunk, no exception
    assert b.main(gate + ["--lazy-allow", "static/chunks/cornerstone*=5"]) == 0
    assert b.main(gate + ["--lazy-allow", "static/chunks/cornerstone*=2"]) == 1  # group over
    assert b.main(["--next-dir", str(d), "--max-lazy-kb", "5"]) == 0
