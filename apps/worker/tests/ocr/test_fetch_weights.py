import hashlib
import importlib.util
from pathlib import Path

import pytest

_p = Path(__file__).parents[2] / "scripts" / "fetch_vietocr_weights.py"
_s = importlib.util.spec_from_file_location("fetch_vietocr_weights", _p)
fw = importlib.util.module_from_spec(_s)
_s.loader.exec_module(fw)


def test_verify_accepts_match_and_rejects_mismatch(tmp_path):
    f = tmp_path / "w.pth"
    f.write_bytes(b"synthetic")
    fw.verify(f, hashlib.sha256(b"synthetic").hexdigest())
    with pytest.raises(ValueError, match="sha256 mismatch"):
        fw.verify(f, "0" * 64)
