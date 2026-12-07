"""S21-T206a: CT series ZIP intake. Malicious archives are built in memory; data is synthetic."""

import io
import stat
import struct
import zipfile

import pytest
from medilens_worker.intake import ct_zip
from medilens_worker.intake.ct_zip import CtZipRejected, extract_ct_zip

# synthetic DICOM-like bytes: 128-byte preamble + "DICM" + a fake patient name (no real data)
FAKE_DCM = b"\x00" * 128 + b"DICM" + b"PN Nguyen Van Test" + bytes(range(256)) * 4


@pytest.fixture(autouse=True)
def _ct_on(monkeypatch):
    monkeypatch.setenv("WORKER_CT_ENABLED", "true")
    monkeypatch.delenv("WORKER_REQUIRE_MALWARE_SCAN", raising=False)


def _zip(entries: dict[str, bytes], method: int = zipfile.ZIP_DEFLATED) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", method) as z:
        for name, data in entries.items():
            z.writestr(name, data)
    return buf.getvalue()


def _patch_first_entry(data: bytes, cd_offset: int, local_offset: int, fmt: str, value: int):
    """Overwrite a header field of the first entry in both central directory and local header."""
    out = bytearray(data)
    struct.pack_into(fmt, out, out.find(b"PK\x01\x02") + cd_offset, value)
    struct.pack_into(fmt, out, local_offset, value)
    return bytes(out)


def _reason(data: bytes, tmp_path) -> str:
    with pytest.raises(CtZipRejected) as e:
        extract_ct_zip(io.BytesIO(data), tmp_path)
    assert list(tmp_path.iterdir()) == []  # nothing left behind
    assert "Nguyen" not in str(e.value)  # reason code only, never content
    return e.value.reason


def test_happy_path_extracts_dicom_files(tmp_path):
    data = _zip({"series1/IM0001.dcm": FAKE_DCM, "series1/IM0002.dcm": FAKE_DCM})
    paths = extract_ct_zip(io.BytesIO(data), tmp_path)
    assert sorted(p.relative_to(tmp_path).as_posix() for p in paths) == [
        "series1/IM0001.dcm",
        "series1/IM0002.dcm",
    ]
    assert all(p.read_bytes() == FAKE_DCM for p in paths)


def test_accepts_a_path_and_skips_directory_entries(tmp_path):
    src = tmp_path / "upload.zip"
    src.write_bytes(_zip({"s/": b"", "s/a.dcm": FAKE_DCM}))
    out = tmp_path / "out"
    out.mkdir()
    assert [p.name for p in extract_ct_zip(src, out)] == ["a.dcm"]


def test_flag_off_refuses(tmp_path, monkeypatch):
    monkeypatch.delenv("WORKER_CT_ENABLED")
    assert _reason(_zip({"a.dcm": FAKE_DCM}), tmp_path) == "ct_disabled"


@pytest.mark.parametrize(
    "name", ["../evil.dcm", "a/../../evil.dcm", "/etc/evil.dcm", "C:/evil.dcm", "a\\..\\evil.dcm"]
)
def test_rejects_unsafe_names(tmp_path, name):
    assert _reason(_zip({name: FAKE_DCM}), tmp_path) == "ct_unsafe_path"


@pytest.mark.parametrize(
    "entries",
    [
        {"Nguyen/a": FAKE_DCM, "Nguyen/a/b.dcm": FAKE_DCM},  # file, then a child of that file
        {"Nguyen_" + "A" * 300 + ".dcm": FAKE_DCM},  # over NAME_MAX -> ENAMETOOLONG
    ],
)
def test_os_errors_on_hostile_layouts_are_terminal_rejections(tmp_path, entries):
    assert _reason(_zip(entries), tmp_path) == "ct_unsafe_path"


def test_rejects_duplicate_names(tmp_path):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z, pytest.warns(UserWarning):
        z.writestr("a.dcm", FAKE_DCM)
        z.writestr("a.dcm", FAKE_DCM)
    assert _reason(buf.getvalue(), tmp_path) == "ct_unsafe_path"


def test_rejects_symlink(tmp_path):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        info = zipfile.ZipInfo("link.dcm")
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        z.writestr(info, "/etc/passwd")
    assert _reason(buf.getvalue(), tmp_path) == "ct_symlink"


def test_rejects_encrypted_entry(tmp_path):
    data = _patch_first_entry(_zip({"a.dcm": FAKE_DCM}), 8, 6, "<H", 0x1)
    assert _reason(data, tmp_path) == "ct_encrypted"


def test_rejects_high_ratio_bomb(tmp_path):
    assert _reason(_zip({"a.dcm": b"\x00" * (4 * 1024 * 1024)}), tmp_path) == "ct_zip_bomb"


def test_rejects_too_many_entries(tmp_path, monkeypatch):
    monkeypatch.setattr(ct_zip, "MAX_ENTRIES", 3)
    data = _zip({f"IM{i}.dcm": FAKE_DCM for i in range(4)})
    assert _reason(data, tmp_path) == "ct_too_many_entries"


def test_rejects_entry_over_cap(tmp_path, monkeypatch):
    monkeypatch.setattr(ct_zip, "MAX_ENTRY_BYTES", len(FAKE_DCM) - 1)
    assert _reason(_zip({"a.dcm": FAKE_DCM}), tmp_path) == "ct_entry_too_large"


def test_rejects_total_over_cap(tmp_path, monkeypatch):
    monkeypatch.setattr(ct_zip, "MAX_TOTAL_BYTES", 2 * len(FAKE_DCM) - 1)
    data = _zip({"a.dcm": FAKE_DCM, "b.dcm": FAKE_DCM})
    assert _reason(data, tmp_path) == "ct_total_too_large"


def test_rejects_archive_over_compressed_cap(tmp_path, monkeypatch):
    monkeypatch.setattr(ct_zip, "MAX_ZIP_BYTES", 10)
    assert _reason(_zip({"a.dcm": FAKE_DCM}), tmp_path) == "ct_zip_too_large"


@pytest.mark.parametrize("name", ["inner.zip", "x.tar", "x.tgz", "x.gz", "X.ZIP"])
def test_rejects_nested_archive_by_name(tmp_path, name):
    assert _reason(_zip({name: FAKE_DCM}), tmp_path) == "ct_nested_archive"


def test_rejects_nested_archive_by_magic(tmp_path):
    inner = _zip({"a.dcm": FAKE_DCM})
    assert _reason(_zip({"IM0001.dcm": inner}), tmp_path) == "ct_nested_archive"


def test_header_claims_fewer_bytes_than_stream(tmp_path):
    # header says 10 bytes; stdlib stops there and the CRC check fails: rejected, not truncated
    data = _patch_first_entry(_zip({"a.dcm": FAKE_DCM}, zipfile.ZIP_STORED), 24, 22, "<I", 10)
    assert _reason(data, tmp_path) == "ct_zip_invalid"


def test_header_claims_more_bytes_than_stream(tmp_path):
    lie = len(FAKE_DCM) + 100
    data = _patch_first_entry(_zip({"a.dcm": FAKE_DCM}, zipfile.ZIP_STORED), 24, 22, "<I", lie)
    assert _reason(data, tmp_path) == "ct_size_mismatch"


def test_rejects_not_a_zip(tmp_path):
    assert _reason(b"not a zip at all", tmp_path) == "ct_zip_invalid"


def test_malware_verdict_rejects(tmp_path):
    data = _zip({"a.dcm": FAKE_DCM})
    with pytest.raises(CtZipRejected) as e:
        extract_ct_zip(io.BytesIO(data), tmp_path, scan=lambda _: "infected")
    assert e.value.reason == "ct_malware_detected"


def test_dev_stub_scan_is_unscanned_and_rejected_when_scan_required(tmp_path, monkeypatch):
    assert ct_zip.noop_scan(b"") == "unscanned"
    monkeypatch.setenv("WORKER_REQUIRE_MALWARE_SCAN", "true")
    assert _reason(_zip({"a.dcm": FAKE_DCM}), tmp_path) == "ct_malware_unscanned"


def test_corrupt_central_directory_offset_is_zip_invalid(tmp_path):
    # R13-D11: an end-of-central-directory offset past the real one made zipfile raise a bare
    # ValueError("negative seek") on open, which escaped as a retryable crash
    data = bytearray(_zip({"a/1.dcm": FAKE_DCM, "a/2.dcm": FAKE_DCM}))
    struct.pack_into("<I", data, data.rfind(b"PK\x05\x06") + 16, 0x1000)
    assert _reason(bytes(data), tmp_path) == "ct_zip_invalid"
