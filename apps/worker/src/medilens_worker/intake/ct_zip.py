"""CT series ZIP intake (S21-T206a): extract an uploaded DICOM series into an empty temp dir.

Behind WORKER_CT_ENABLED (default off). Stdlib zipfile only; never `extractall`. Fails closed on
zip bombs, nested archives, unsafe names, symlinks and encrypted entries, and counts the bytes
actually inflated instead of trusting header sizes. Rejections carry a stable reason code;
content and entry names are never logged or put in the error.
"""

import os
import shutil
import stat
import zipfile
import zlib
from collections.abc import Callable
from pathlib import Path
from typing import BinaryIO, Literal

from medilens_worker.pipeline.state import NonRetryable

MAX_ZIP_BYTES = 1024 * 1024 * 1024  # 1 GiB compressed upload (S21-T206a)
# assumption: a CT series is ~100-3000 slices of ~0.5 MiB; caps leave room for thin-slice series
MAX_ENTRIES = 5000
MAX_ENTRY_BYTES = 256 * 1024 * 1024  # an enhanced multi-frame object can be one large file
MAX_TOTAL_BYTES = 4 * 1024 * 1024 * 1024
MAX_COMPRESSION_RATIO = 100  # per entry; DICOM pixel data deflates far below this
CHUNK_BYTES = 1024 * 1024
_ARCHIVE_SUFFIXES = (".zip", ".tar", ".gz", ".tgz", ".bz2", ".xz", ".7z", ".rar", ".zst")
_ARCHIVE_MAGIC = (b"PK\x03\x04", b"PK\x05\x06", b"\x1f\x8b", b"BZh", b"\xfd7zXZ\x00")
_ARCHIVE_MAGIC += (b"7z\xbc\xaf\x27\x1c", b"Rar!\x1a\x07", b"\x28\xb5\x2f\xfd")
_ZIP_ERRORS = (
    zipfile.BadZipFile,
    zlib.error,
    RuntimeError,
    NotImplementedError,
    EOFError,
    ValueError,
)  # ValueError: bad offsets (R13-D11)

Verdict = Literal["clean", "infected", "unscanned"]
Scanner = Callable[[Path | BinaryIO], Verdict]


class CtZipRejected(NonRetryable):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def noop_scan(source: object) -> Verdict:
    """Dev stub: scans nothing and says so. Never report "clean" without a real scanner.

    shortcut: no malware engine in the worker; before CT leaves the flag, plug in GuardDuty
    Malware Protection for S3 (verdict tag on the upload) or a ClamAV sidecar here.
    """
    return "unscanned"


def _unsafe_name(name: str) -> bool:
    return (
        name.startswith("/") or "\\" in name or ":" in name or "\x00" in name
    ) or ".." in name.split("/")


def _is_archive(head: bytes) -> bool:
    return head.startswith(_ARCHIVE_MAGIC) or head[257:262] == b"ustar"


def _source_size(source: Path | BinaryIO) -> int:
    if isinstance(source, Path):
        return source.stat().st_size
    size = source.seek(0, os.SEEK_END)
    source.seek(0)
    return size


def _check_headers(infos: list[zipfile.ZipInfo]) -> None:
    if len(infos) > MAX_ENTRIES:
        raise CtZipRejected("ct_too_many_entries")
    names = [i.filename for i in infos]
    if len(set(names)) != len(names) or any(_unsafe_name(n) for n in names):
        raise CtZipRejected("ct_unsafe_path")
    total = 0
    for i in infos:
        if stat.S_ISLNK(i.external_attr >> 16):
            raise CtZipRejected("ct_symlink")
        if i.flag_bits & 0x1:
            raise CtZipRejected("ct_encrypted")
        if i.filename.lower().endswith(_ARCHIVE_SUFFIXES):
            raise CtZipRejected("ct_nested_archive")
        if i.file_size > MAX_ENTRY_BYTES:
            raise CtZipRejected("ct_entry_too_large")
        if i.file_size > MAX_COMPRESSION_RATIO * max(i.compress_size, 1):
            raise CtZipRejected("ct_zip_bomb")
        total += i.file_size
    if total > MAX_TOTAL_BYTES:
        raise CtZipRejected("ct_total_too_large")


def _extract(z: zipfile.ZipFile, info: zipfile.ZipInfo, root: Path, total: int) -> tuple[Path, int]:
    target = (root / info.filename).resolve()
    if not target.is_relative_to(root):
        raise CtZipRejected("ct_unsafe_path")
    written = 0
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        out = target.open("xb")  # never overwrite (case-insensitive FS collisions included)
    except OSError:
        # file-vs-dir clashes, over-long names: deterministic, so terminal; `from None` keeps
        # the entry path (may be a patient name) out of chained tracebacks
        raise CtZipRejected("ct_unsafe_path") from None
    with out, z.open(info) as src:
        while chunk := src.read(CHUNK_BYTES):
            if written == 0 and _is_archive(chunk):
                raise CtZipRejected("ct_nested_archive")
            written += len(chunk)
            total += len(chunk)
            # re-check on real bytes: header sizes are attacker-controlled
            if written > MAX_ENTRY_BYTES:
                raise CtZipRejected("ct_entry_too_large")
            if total > MAX_TOTAL_BYTES:
                raise CtZipRejected("ct_total_too_large")
            if written > MAX_COMPRESSION_RATIO * max(info.compress_size, 1):
                raise CtZipRejected("ct_zip_bomb")
            out.write(chunk)
    if written != info.file_size:
        raise CtZipRejected("ct_size_mismatch")
    return target, total


def extract_ct_zip(
    source: Path | BinaryIO,
    dest: Path,
    scan: Scanner = noop_scan,
    require_scan: bool | None = None,
) -> list[Path]:
    """Extract the series into the empty dir `dest`; return the file paths for a DICOM reader.

    On any rejection or error `dest` is emptied again, so nothing half-extracted survives.
    """
    if os.environ.get("WORKER_CT_ENABLED") != "true":
        raise CtZipRejected("ct_disabled")
    root = dest.resolve()
    if any(root.iterdir()):
        raise ValueError("dest must be an empty directory")
    if require_scan is None:
        require_scan = os.environ.get("WORKER_REQUIRE_MALWARE_SCAN") == "true"
    if _source_size(source) > MAX_ZIP_BYTES:
        raise CtZipRejected("ct_zip_too_large")
    verdict = scan(source)
    if verdict == "infected":
        raise CtZipRejected("ct_malware_detected")
    # shortcut: terminal while the only scanner is the sync stub; once GuardDuty's async S3 tag
    # is wired, "pending" must become retryable like validate.py ScanPending
    if verdict != "clean" and require_scan:
        raise CtZipRejected("ct_malware_unscanned")

    paths: list[Path] = []
    try:
        with zipfile.ZipFile(source) as z:
            infos = z.infolist()
            _check_headers(infos)
            total = 0
            for info in infos:
                if info.is_dir():
                    continue
                path, total = _extract(z, info, root, total)
                paths.append(path)
    except _ZIP_ERRORS as e:
        _empty(root)
        raise CtZipRejected("ct_zip_invalid") from e
    except BaseException:
        _empty(root)
        raise
    return paths


def _empty(root: Path) -> None:
    for child in root.iterdir():
        if child.is_dir() and not child.is_symlink():
            shutil.rmtree(child)
        else:
            child.unlink()
