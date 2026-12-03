"""Synthetic only: every name, phone and id below is fictional."""

import csv
import json
from datetime import datetime, timezone

import pytest
from build_version import build, deidentify, main, pseudonym, write_version
from sample_check import draw_sample, scan
from sample_check import main as check_main

KEY = b"test-key-not-a-secret-0123456789"
NAMES = ["Nguyen Van Test", "Tran Thi Mau"]


def rec(profile, record, text="Ổn định.", **extra):
    return {
        "profile_id": profile,
        "record_id": record,
        "document_date": "2025-03-14",
        "region_code": "heart_lv",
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
    assert out["region_code"] == "heart_lv" and "2025" in out["text"]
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
    r = rec("p1", "r1", value="Nguyen Van Test, 0900000000", unit="1900-01-01", kind="observation")
    out = deidentify(r, KEY)
    blob = json.dumps(out, ensure_ascii=False)
    assert "Nguyen" not in blob and "0900000000" not in blob and "1900" not in blob
    assert "value" not in out and "unit" not in out
    assert out["kind"] == "observation" and out["code"] == "I21.0"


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


# --- R8-F6: residual KEEP gaps (review of #260) and the data-curator half of V15-03 ---


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("code", "19000101"),  # 8-digit YYYYMMDD date
        ("value", "19000101"),
        ("value", 19000101),  # a date stored as a number is still a date
        ("unit", "001234567890"),  # CCCD without separators
        ("value", "0900000000"),  # phone without separators
        ("code", 1),  # number in a non-numeric field
        ("region_code", 900000000),
        ("value", True),
        ("kind", "Test"),  # one-word name: fails the allow pattern
        ("unit", "Nguyen"),
        ("unit", "Test"),
        ("unit", "nguyen"),
        ("laterality", "Mau"),
        ("code", "Nguyen"),
        ("code_system", "Nguyen"),
        ("region_code", "Nguyen"),
        ("value", "Test"),
        ("value", "１９０００１０１"),  # fullwidth digits (review of #270)
        ("value", "٢٠٢٠٠٣٠٥"),  # Arabic-Indic digits
        ("code", "１２３４５６７-８"),
        ("value", 123456789),  # a number goes through the string check: max 8 digits
        ("value", 900000000),  # phone 0900000000 stored as int
        ("value", -900000000),
        ("value", float("nan")),
        ("value", float("inf")),
        ("value", "positive"),  # text answers are not kept
        ("value", "âm tính"),
        ("unit", "THI"),  # short all-caps name: not a known unit
        ("unit", "TEST"),
        ("unit", "LAN"),
        ("unit", "Van.Test"),
        ("unit", "TRAN/MAI"),
        ("unit", "mau/test"),
        ("region_code", "nguyen"),  # region-code shaped, not in the region tree
        ("region_code", "van.test"),
    ],
)
def test_keep_value_outside_allow_pattern_dropped(field, value):
    assert field not in deidentify(rec("p1", "r1", **{field: value}), KEY)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("value", 12345678),
        ("value", 5.6),
        ("value", "5.6"),  # the DB snapshot hands numbers over as strings
        ("value", "<0.1"),
        ("value", ">=10"),
        ("code", "I21.0"),
        ("code", "E11"),
        ("code", "2345-7"),  # LOINC
        ("code", "36"),  # FDI tooth
        ("code_system", "ICD-10"),
        ("code_system", "LOINC"),
        ("code_system", "FDI"),
        ("region_code", "lung_l_upper"),
        ("region_code", "tooth_36"),
        ("laterality", "left"),
        ("kind", "body_finding"),
        ("unit", "mmol/L"),
        ("unit", "mg/dL"),
        ("unit", "10*3/uL"),
        ("unit", "mm[Hg]"),
        ("unit", "mmHg"),
        ("unit", "%"),
        ("unit", "U/L"),
        ("unit", "/min"),
        ("unit", "mm"),
    ],
)
def test_keep_value_matching_allow_pattern_kept(field, value):
    assert deidentify(rec("p1", "r1", **{field: value}), KEY)[field] == value


def test_free_text_yyyymmdd_reduced_to_year():
    out = deidentify(rec("p1", "r1", text="Khám 19000101."), KEY, include_text=True)
    assert out["text"] == "Khám 1900."


@pytest.mark.parametrize("planted", ["19000101", "0012345678901"])
def test_scan_catches_compact_date_and_long_digit_run(planted):
    assert scan([{"value": planted}], []) != []


def test_sample_check_requires_names_or_reason(tmp_path):
    src = tmp_path / "v.jsonl"
    src.write_text(json.dumps({"pid": "x", "code": "I21.0"}) + "\n")
    base = ["--in", str(src), "--seed", "1"]
    with pytest.raises(SystemExit):
        check_main(base)
    with pytest.raises(SystemExit):
        check_main([*base, "--no-names", "  "])
    with pytest.raises(SystemExit):
        check_main([*base, "--names", "n.txt", "--no-names", "why"])


def test_sample_check_records_name_recall(tmp_path, capsys):
    src = tmp_path / "v.jsonl"
    rows = [{"pid": "a", "code": "I21.0"}, {"pid": "b", "note": "nguyen van test"}]
    src.write_text("".join(json.dumps(r) + "\n" for r in rows))
    names = tmp_path / "names.txt"
    names.write_text("Nguyen Van Test\nTran Thi Mau\n\n")
    assert check_main(["--in", str(src), "--seed", "1", "--names", str(names)]) == 1
    out = capsys.readouterr().out
    assert "name_recall=0.50 (1/2 names absent)" in out and "Nguyen" not in out
    reason = "synthetic smoke run, no donor names"
    assert check_main(["--in", str(src), "--seed", "1", "--no-names", reason]) == 0
    assert f"name_recall=n/a (no names list: {reason})" in capsys.readouterr().out
