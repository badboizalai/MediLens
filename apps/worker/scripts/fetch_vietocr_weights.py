"""Fetch VietOCR vgg_transformer weights from a pinned HF mirror and verify SHA-256 (TLS verification stays on).

The upstream host (vocr.vn) serves an expired certificate, so CI uses this mirror; the hash is the trust anchor.
Usage: fetch_vietocr_weights.py DEST
"""

import hashlib
import sys
import urllib.request
from pathlib import Path

SHA256 = "380512193a8b6cbf6fad80deacdc9b6939d10d473d199892fc6408d13775ea59"  # same pin as apps/worker/Dockerfile
URL = "https://huggingface.co/doanhm/vgg_transformer/resolve/4de5b0429954fdac3dee3173978c062b3bc4d534/vgg_transformer.pth"


def verify(path: Path, expected: str = SHA256) -> None:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    if h.hexdigest() != expected:
        raise ValueError(f"sha256 mismatch for {path}: got {h.hexdigest()}")


def fetch(dest: Path) -> None:
    if dest.exists():
        try:
            return verify(dest)
        except ValueError:
            dest.unlink()
    tmp = dest.with_suffix(".part")
    urllib.request.urlretrieve(URL, tmp)  # noqa: S310 - fixed https URL
    try:
        verify(tmp)
    except ValueError:
        tmp.unlink()
        raise
    tmp.rename(dest)


if __name__ == "__main__":
    fetch(Path(sys.argv[1]))
