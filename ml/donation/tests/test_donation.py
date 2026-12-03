"""Synthetic only: every name, phone and id below is fictional."""

import csv
import json
from datetime import datetime, timezone

import pytest
from build_version import build, deidentify, main, pseudonym, write_version
from sample_check import draw_sample, scan

KEY = b"test-key-not-a-secret-0123456789"
NAMES = ["Nguyen Van Test", "Tran Thi Mau"]


def rec(profile, record, text="Ổn định.", **extra):
    return {
        "profile_id": profile,
        "record_id": record,
        "document_date": "2025-03-14",
        "region_code": "heart.lv",
        "code": "I21.0",
        "text": text,
        **extra,
    }


RECORDS = [rec(f"p{i}", f"r{i}") for i in range(6)]


def test_withdrawn_profile_in_v1_absent_from_v2(tmp_path):
    registry = tmp_path / "registry.csv"
    src = tmp_path / "records.jsonl"
    src.write_text("".join(json.dumps(r) + "\n" for r in RECORDS))
    t1 = datetime(2026, 11, 1, tzinfo=timezone.utc)
    t2 = datetime(2026, 12, 1, tzinfo=timezone.utc)
    all_ids = [f"p{i}" for i in range(6)]

    v1 = write_version(src, all_ids, t1, tmp_path / "v1.jsonl", registry, KEY)
    v2 = write_version(src, all_ids[1:], t2, tmp_path / "v2.jsonl", registry, KEY)  # p0 withdrew

    gone = pseudonym("p0", KEY)
    v1_pids = {json.loads(line)["pid"] for line in (tmp_path / "v1.jsonl").open()}
    v2_pids = {json.loads(line)["pid"] for line in (tmp_path / "v2.jsonl").open()}
    assert gone in v1_pids and gone not in v2_pids
    rows = list(csv.DictReader(registry.open()))
    assert [r["version_id"] for r in rows] == [v1["version_id"], v2["version_id"]]
    assert rows[1]["version_id"] == "donation@v2"
    assert rows[1]["consented_profiles"] == "5" and rows[1]["excluded_records"] == "1"
    # The registry holds counts and hashes only, never record content or raw ids.
    text = registry.read_text()
    assert "p0" not in text and "heart" not in text and gone not in text


def test_non_consented_dropped():
    out, stats = build(RECORDS, ["p1"], KEY, k=1)
    assert len(out) == 1 and stats["excluded_records"] == 5


def test_identifiers_removed_and_dates_to_year():
    r = rec(
        "p1",
        "r1",
        text="Bệnh nhân: Nguyen Van Test, SĐT 0912 345 678, email test@example.com, khám 14/03/2025.",
        full_name="Nguyen Van Test",
        phone="0912345678",
        address="12 Đường Giả, Quận 1",
        date_of_birth="1980-05-06",
    )
    out = deidentify(r, KEY, include_text=True)
    blob = json.dumps(out, ensure_ascii=False)
    for leaked in [
        "Nguyen Van Test",
        "0912",
        "test@example.com",
        "Đường Giả",
        '"p1"',
        '"r1"',
        "14/03",
        "05-06",
    ]:
        assert leaked not in blob
    assert out["document_date_year"] == 2025 and out["date_of_birth_year"] == 1980
    assert out["region_code"] == "heart.lv" and "2025" in out["text"]
    assert scan([out], NAMES) == []


def test_hmac_stable_per_key_and_differs_across_keys():
    assert pseudonym("p1", KEY) == pseudonym("p1", KEY)
    assert pseudonym("p1", KEY) != pseudonym("p1", b"another-test-key-0123456789abcdef")
    assert pseudonym("p1", KEY) != pseudonym("p2", KEY)


def test_short_key_rejected():
    with pytest.raises(ValueError):
        pseudonym("p1", b"short")


def test_small_cell_code_suppressed():
    rare = [*RECORDS, rec("p9", "r9", code="Q20.3")]
    out, stats = build(rare, [*(f"p{i}" for i in range(6)), "p9"], KEY, k=5)
    codes = [o["code"] for o in out]
    assert "Q20.3" not in codes and codes.count("I21.0") == 6
    assert stats["suppressed_cells"] == 1


def test_sample_deterministic_per_seed():
    rows = [{"i": i} for i in range(100)]
    assert draw_sample(rows, 10, seed=7) == draw_sample(rows, 10, seed=7)
    assert draw_sample(rows, 10, seed=7) != draw_sample(rows, 10, seed=8)
    assert len(draw_sample(rows, 500, seed=1)) == 100


def test_scan_catches_planted_phone_email_name_id():
    rows = [
        {"text": "Gọi 0987.654.321"},
        {"text": "mail: an.test@example.org"},
        {"text": "tran thi mau tái khám"},
        {"text": "CCCD 001234567890"},
        {"text": "Huyết áp 120/80, [PHONE_1] đã che, năm 2025."},
    ]
    assert set(scan(rows, NAMES)) == {(0, "PHONE"), (1, "EMAIL"), (2, "NAME"), (3, "ID")}


# --- R8-F4: security review v1.5, V15-02 (KEEP strings) and V15-03 (dates, names, free text) ---


def test_keep_string_with_free_text_is_dropped():
    r = rec("p1", "r1", value="Nguyen Van Test, 0900000000", unit="1900-01-01", kind="lab")
    out = deidentify(r, KEY)
    blob = json.dumps(out, ensure_ascii=False)
    assert "Nguyen" not in blob and "0900000000" not in blob and "1900" not in blob
    assert "value" not in out and "unit" not in out
    assert out["kind"] == "lab" and out["code"] == "I21.0"


def test_keep_numeric_and_coded_values_pass():
    r = rec("p1", "r1", value=5.6, unit="mmol/L", code_system="http://loinc.org")
    out = deidentify(r, KEY)
    assert out["value"] == 5.6 and out["unit"] == "mmol/L"
    assert out["code_system"] == "http://loinc.org"
    assert deidentify(rec("p1", "r1", value="<0.1"), KEY)["value"] == "<0.1"


def test_free_text_dropped_by_default():
    out = deidentify(rec("p1", "r1", text="Nguyen Van Test tái khám."), KEY)
    assert "text" not in out
    out, _ = build([rec("p1", "r1", text="Nguyen Van Test")], ["p1"], KEY, k=1)
    assert "text" not in out[0]


DATES = [
    "1900-01-01",
    "1900/01/01",
    "01/01/1900",
    "ngày 1 tháng 1 năm 1900",
    "Ngày 01 tháng 01 năm 1900",
]


@pytest.mark.parametrize("date_text", DATES)
def test_free_text_dates_reduced_to_year_when_enabled(date_text):
    r = rec("p1", "r1", text=f"Khám {date_text}, gọi 0900000000.")
    out = deidentify(r, KEY, include_text=True)
    assert out["text"].startswith("Khám 1900,")
    assert "0900000000" not in out["text"] and "01" not in out["text"]
    assert scan([out], NAMES) == []


@pytest.mark.parametrize("planted", [*DATES, "0900000000"])
def test_scan_catches_iso_word_dates_and_phone(planted):
    assert scan([{"text": f"x {planted} y"}], []) != []


def test_from_db_needs_url_and_records_needs_consented(tmp_path, monkeypatch):
    monkeypatch.setenv("DONATION_HMAC_KEY", KEY.decode())
    monkeypatch.delenv("DONATION_DATABASE_URL", raising=False)
    assert main(["--from-db", "--out", str(tmp_path / "v.jsonl")]) == 2
    with pytest.raises(SystemExit):
        main(["--records", "r.jsonl", "--out", str(tmp_path / "v.jsonl")])
    with pytest.raises(SystemExit):  # one input mode only
        main(["--from-db", "--records", "r.jsonl", "--out", str(tmp_path / "v.jsonl")])


def test_from_db_derives_consented_from_the_same_snapshot(tmp_path, monkeypatch):
    rows = [{**rec("p0", "r0"), "text": None}, {**rec("p1", "r1"), "text": None}]
    monkeypatch.setenv("DONATION_HMAC_KEY", KEY.decode())
    monkeypatch.setenv("DONATION_DATABASE_URL", "postgresql+psycopg://synthetic")
    monkeypatch.setattr("build_version.read_snapshot", lambda url, as_of: rows)
    registry = tmp_path / "reg.csv"
    args = ["--from-db", "--out", str(tmp_path / "v.jsonl"), "--registry", str(registry)]
    assert main([*args, "--as-of", "2026-01-01T00:00:00+00:00"]) == 0
    row = next(csv.DictReader(registry.open()))
    assert (row["consented_profiles"], row["output_records"]) == ("2", "2")
    assert row["as_of"] == "2026-01-01T00:00:00+00:00"
