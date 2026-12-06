"""Property-based fuzz of CT ZIP extraction (R13-01): fail closed, never write outside dest.

Synthetic bytes only. Deterministic: derandomize=True, modest max_examples.
"""

import io
import stat
import tempfile
import zipfile
from contextlib import contextmanager
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from medilens_worker.intake import ct_zip
from medilens_worker.intake.ct_zip import CtZipRejected, extract_ct_zip

FUZZ = settings(derandomize=True, max_examples=150, deadline=None)


@pytest.fixture(autouse=True)
def _on(monkeypatch):
    monkeypatch.setenv("WORKER_CT_ENABLED", "true")


@contextmanager
def sandbox():
    """base/dest is the extraction dir; base/outside holds a sentinel that must stay untouched."""
    with tempfile.TemporaryDirectory() as t:
        base = Path(t)
        (base / "dest").mkdir()
        (base / "outside").mkdir()
        (base / "outside" / "sentinel").write_bytes(b"keep")
        yield base


def snapshot_outside(base: Path) -> dict[str, bytes]:
    return {
        str(p.relative_to(base)): p.read_bytes()
        for p in sorted(base.rglob("*"))
        if p.is_file() and (base / "dest") not in p.parents
    }


def run(base: Path, data: bytes) -> list[Path] | CtZipRejected:
    before = snapshot_outside(base)
    try:
        paths = extract_ct_zip(io.BytesIO(data), base / "dest")
    except CtZipRejected as e:
        assert not any((base / "dest").iterdir()), "half-extracted files left behind"
        out: list[Path] | CtZipRejected = e
    else:
        dest = (base / "dest").resolve()
        assert all(p.resolve().is_relative_to(dest) for p in paths)
        out = paths
    assert snapshot_outside(base) == before, "write outside dest"
    return out


def build(entries: list[tuple[str, bytes]], attr: dict[str, int] | None = None) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in entries:
            info = zipfile.ZipInfo(name)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (attr or {}).get(name, 0o100644 << 16)
            z.writestr(info, data)
    return buf.getvalue()


GOOD = build([("a/1.dcm", b"DICM" * 50), ("a/2.dcm", b"x" * 300)])


@FUZZ
@given(st.binary(max_size=2048))
def test_random_bytes_fail_closed(data):
    with sandbox() as base:
        run(base, data)


@FUZZ
@given(st.binary(max_size=64), st.integers(0, len(GOOD)))
def test_random_prefix_plus_truncation_fail_closed(prefix, cut):
    with sandbox() as base:
        run(base, (prefix + GOOD)[:cut])
    with sandbox() as base:
        run(base, GOOD[:cut])


@pytest.mark.xfail(raises=ValueError, reason="R13-D11: fixed in its own PR; drop once merged")
@FUZZ
@given(
    st.lists(st.tuples(st.integers(0, len(GOOD) - 1), st.integers(0, 255)), min_size=1, max_size=8)
)
def test_bit_flipped_zip_fails_closed(flips):
    data = bytearray(GOOD)
    for i, v in flips:
        data[i] = v
    with sandbox() as base:
        run(base, bytes(data))


NAMES = st.one_of(
    st.text(max_size=40),
    st.builds(
        "/".join,
        st.lists(st.sampled_from(["..", ".", "a", "b", "", "\\", "C:", "~", "%2e%2e"]), max_size=6),
    ),
    st.sampled_from(
        ["../x", "/etc/x", "a/../../x", "..\\x", "\\\\h\\s\\x", "C:/x", "a\x00b", "a/", "x/.."]
    ),
)


@FUZZ
@given(st.lists(NAMES.filter(bool), min_size=1, max_size=4))
def test_hostile_entry_names_never_escape_dest(names):
    with sandbox() as base:
        try:
            data = build([(n, b"payload") for n in names])
        except (ValueError, UnicodeError):  # the writer itself refuses it: nothing to extract
            return
        run(base, data)


@FUZZ
@given(st.sampled_from(["../escape", "/abs/escape", "a/../../escape", "..\\escape", "C:/escape"]))
def test_traversal_and_absolute_names_are_rejected_not_written(name):
    with sandbox() as base:
        result = run(base, build([(name, b"payload")]))
        assert isinstance(result, CtZipRejected)
        assert result.reason in {"ct_unsafe_path", "ct_zip_invalid"}


@FUZZ
@given(st.text(alphabet="abc/", min_size=1, max_size=12).filter(lambda s: not s.endswith("/")))
def test_symlink_entries_rejected(target):
    link_attr = (stat.S_IFLNK | 0o777) << 16
    with sandbox() as base:
        data = build([("link", target.encode())], attr={"link": link_attr})
        result = run(base, data)
        assert isinstance(result, CtZipRejected) and result.reason == "ct_symlink"


@FUZZ
@given(st.integers(ct_zip.MAX_COMPRESSION_RATIO + 50, 4000), st.binary(min_size=1, max_size=1))
def test_high_ratio_entry_is_zip_bomb(kib, fill):
    with sandbox() as base:
        result = run(base, build([("bomb.dcm", fill * (kib * 1024))]))
        assert isinstance(result, CtZipRejected) and result.reason == "ct_zip_bomb"


@settings(derandomize=True, max_examples=3, deadline=None)
@given(st.integers(1, 20))
def test_entry_count_over_cap_rejected(extra):
    with sandbox() as base:
        data = build([(f"s/{i}.dcm", b"") for i in range(ct_zip.MAX_ENTRIES + extra)])
        result = run(base, data)
        assert isinstance(result, CtZipRejected) and result.reason == "ct_too_many_entries"


@FUZZ
@given(st.lists(st.binary(min_size=1, max_size=200), min_size=1, max_size=5))
def test_valid_series_extracts_inside_dest(blobs):
    with sandbox() as base:
        entries = [(f"series/{i}.dcm", b) for i, b in enumerate(blobs)]
        result = run(base, build(entries))
        if isinstance(result, CtZipRejected):  # only a nested-archive magic or ratio may reject
            assert result.reason in {"ct_nested_archive", "ct_zip_bomb"}
        else:
            assert sorted(p.read_bytes() for p in result) == sorted(b for _, b in entries)


@FUZZ
@given(
    st.sampled_from([b"PK\x03\x04", b"\x1f\x8b", b"BZh", b"7z\xbc\xaf\x27\x1c"]),
    st.binary(max_size=50),
)
def test_nested_archive_payload_rejected(magic, tail):
    with sandbox() as base:
        result = run(base, build([("inner.dcm", magic + tail)]))
        assert isinstance(result, CtZipRejected) and result.reason == "ct_nested_archive"
