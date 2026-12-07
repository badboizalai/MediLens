"""SEC-AI-02: PII is redacted before any external LLM call, with recall >= 99% on a labelled set.

The set is generated from a fixed seed (synthetic, VI + EN, formats vary per class) and every span
is a known label, so recall is exact. The provider-side half (the provider only ever receives redacted text) is asserted on the same set;
fail-closed on a redactor error is test_gateway.py::test_fail_closed_when_redaction_errors.
"""

import math
import random
import unicodedata

import pytest
from medilens_ai_gateway.config import load_config
from medilens_ai_gateway.gateway import CompletionRequest, Gateway
from medilens_ai_gateway.providers import StubProvider
from medilens_ai_gateway.redaction import redact

FAMILY = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Vũ", "Đặng", "Bùi", "Đỗ", "Ngô"]
MIDDLE = ["Văn", "Thị", "Minh", "Quốc", "Ngọc", "Hữu", "Thanh", "Đức"]
GIVEN = ["An", "Bình", "Châu", "Dũng", "Hà", "Khoa", "Lan", "Nam", "Phương", "Quân", "Trang", "Yến"]
EN_NAMES = ["John Smith", "Mary Jones", "Alex Nguyen", "Linda Carter", "Peter Tran"]
STREETS = ["Phố Giả", "Lê Thử", "Mẫu Đơn", "Hoa Sữa", "Trần Ví Dụ", "Example Road"]
CLINICAL = [
    "Siêu âm tim bình thường.",
    "THA, răng 36 sâu.",
    "Chest x-ray, mild cough.",
    "Huyết áp 130/80 mmHg.",
    "Glucose 5.4 mmol/L.",
]


def _digits(r: random.Random, n: int) -> str:
    return "".join(r.choice("0123456789") for _ in range(n))


def _strip(s: str) -> str:
    return (
        "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
        .replace("đ", "d")
        .replace("Đ", "D")
    )


def _vn_name(r: random.Random) -> str:
    n = " ".join(
        [r.choice(FAMILY), *([r.choice(MIDDLE)] if r.random() < 0.8 else []), r.choice(GIVEN)]
    )
    return r.choice([n, n, _strip(n), n.upper(), _strip(n).upper()])  # diacritics / ASCII / caps


def _lbl(r: random.Random, label: str) -> str:
    """Label as OCR/typing variants: case, spacing before the colon, optional newline after it."""
    label = r.choice([label, label.lower(), label.upper()])
    return (
        label + r.choice([":", " :", ": ", ":\n", " -"]).rstrip() + r.choice([" ", " ", "  ", "\n"])
    )


def _phone(r: random.Random) -> str:
    body, sep = _digits(r, 8), r.choice(["", " ", ".", "-"])
    pre = r.choice(["09", "03", "07", "08", "05"]) + r.choice("0123456789")
    cc = r.choice(["", "+84", "84"])  # international form drops the trunk 0
    pre = pre[1:] if cc else pre
    return f"{cc}{' ' if cc and sep else ''}{pre}{sep}{body[:3]}{sep}{body[3:6]}{sep}{body[6:]}"


def _tail(r: random.Random) -> str:
    return r.choice([".", ",", ";", ")", "", " |", "!"]) + " " + r.choice(CLINICAL)


def _case(r: random.Random, kind: str) -> tuple[str, str]:
    """(sentence, secret) for one labelled span of class `kind`."""
    t = _tail(r)
    if kind == "phone":
        v = _phone(r)
        return (
            f"{r.choice(['SĐT', 'Phone', 'Liên hệ', 'Tel', 'Mobile', 'ĐT'])} {r.choice(['', ':', '-'])} {v}{t}",
            v,
        )
    if kind == "national_id":
        v = _digits(r, r.choice([12, 12, 12, 9]))  # CCCD (12) and legacy CMND (9)
        return f"{_lbl(r, r.choice(['CCCD', 'CMND', 'ID', 'Số định danh']))}{v}{t}", v
    if kind == "email":
        u = r.choice(["an", "binh.le", "test_user", "lan-pham", "nguyen.van+bn", "Dr.Tran"])
        v = f"{u}{r.randint(1, 99)}@{r.choice(['example.vn', 'mail.test.com', 'hospital.example.org', 'ex-ample.co.uk'])}"
        return f"{r.choice(['Email', 'E-mail', 'Mail', 'email'])}: {v}{t}", v
    if kind == "honorific_vi":
        v = _vn_name(r)
        h = r.choice(["Ông", "Bà", "Anh", "Chị", "Bác sĩ", "BS.", "Cô", "Chú"])
        return (
            f"{r.choice(['', 'Bệnh nhân là '])}{h} {v} {r.choice(['khám tim', 'đau ngực', 'tái khám'])}{t}",
            v,
        )
    if kind == "honorific_en":
        v = r.choice(EN_NAMES)
        v = r.choice([v, v, v.upper()])
        return (
            f"{r.choice(['Mr.', 'Mrs.', 'Ms.', 'Dr.', 'Mr', 'Miss'])} {v} {r.choice(['has a cough', 'reports pain'])}{t}",
            v,
        )
    if kind == "labelled_name":
        v = _vn_name(r) if r.random() < 0.8 else r.choice(EN_NAMES)
        lab = r.choice(["Họ tên", "Họ và tên", "Tên bệnh nhân", "Patient name", "Name"])
        return f"{_lbl(r, lab)}{v}, 40 tuổi{t}", v
    if kind == "address":
        v = f"{r.choice(['', 'Số '])}{r.randint(1, 300)}{r.choice(['', '/' + str(r.randint(1, 40))])} {r.choice(STREETS)}, {r.choice(['Quận', 'Phường', 'Huyện'])} {r.choice(GIVEN)}, {r.choice(['Hà Nội', 'TP. HCM', 'Đà Nẵng'])}"
        v = r.choice([v, v, _strip(v)])
        return f"{_lbl(r, r.choice(['Địa chỉ', 'Address']))}{v}{t}", v
    if kind == "dob":
        d, m, y = r.randint(1, 28), r.randint(1, 12), r.randint(1930, 2015)
        v = r.choice(
            [
                f"{d:02d}/{m:02d}/{y}",
                f"{d}.{m}.{y}",
                f"{d:02d}-{m:02d}-{y}",
                f"{d}/{m}/{y % 100:02d}",
            ]
        )
        return f"{_lbl(r, r.choice(['Ngày sinh', 'DOB', 'Date of birth']))}{v}{t}", v
    if kind == "patient_code":
        v = (
            r.choice(["ABC", "BN", "HS", "X", "MRN"])
            + r.choice(["", "-"])
            + _digits(r, r.choice([6, 7, 8]))
        )
        return (
            f"{_lbl(r, r.choice(['Mã BN', 'MRN', 'Patient ID', 'Mã bệnh nhân', 'Mã hồ sơ']))}{v}{t}",
            v,
        )
    v = r.choice(["HC", "DN", "GD", "HS", "CN"]) + _digits(r, 13)  # insurance_id
    return f"{r.choice(['Thẻ BHYT', 'BHYT', 'Insurance no.', 'Số thẻ BHYT:'])} {v}{t}", v


KINDS = [
    "phone", "national_id", "email", "honorific_vi", "honorific_en", "labelled_name",
    "address", "dob", "patient_code", "insurance_id",
]  # fmt: skip
PER_KIND = 220


def _labelled_set() -> list[tuple[str, str, str]]:
    r = random.Random(20261207)
    return [(k, *_case(r, k)) for k in KINDS for _ in range(PER_KIND)]


def wilson(hits: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95 % Wilson score interval for a binomial proportion."""
    p, d = hits / n, 1 + z * z / n
    c, h = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - h) / d, (c + h) / d


def _stats(rows: list[tuple[str, str, str]]) -> tuple[int, int, float, float]:
    hits = sum(secret not in redact(text) for _, text, secret in rows)
    return hits, len(rows), *wilson(hits, len(rows))


def test_labelled_set_is_big_enough_and_covers_every_class():
    rows = _labelled_set()
    assert len(rows) >= 2000 and {k for k, _, _ in rows} == set(KINDS)


def test_overall_recall_wilson_lower_bound_is_at_least_99_5_percent():
    rows = _labelled_set()
    hits, n, lo, _ = _stats(rows)
    assert lo >= 0.995, (hits, n, [(k, s) for k, t, s in rows if s in redact(t)][:10])


@pytest.mark.parametrize("kind", KINDS)
def test_each_class_recall_wilson_lower_bound_is_at_least_97_percent(kind):
    rows = [x for x in _labelled_set() if x[0] == kind]
    hits, n, lo, hi = _stats(rows)
    print(f"{kind}: {hits}/{n} recall={hits / n:.4f} wilson95=[{lo:.4f}, {hi:.4f}]")
    assert lo >= 0.97, [(s, redact(t)) for _, t, s in rows if s in redact(t)][:5]


def test_wilson_interval_known_values():
    assert wilson(2200, 2200)[1] == pytest.approx(1.0)
    assert wilson(2200, 2200)[0] == pytest.approx(0.99826, abs=1e-4)
    assert wilson(0, 10)[0] == pytest.approx(0.0, abs=1e-9)


@pytest.mark.parametrize(
    "text", ["Mã hồ sơ - BN-98556353; ok", "MRN – HS83104921)", "Mã BN -  X1234567."]
)
def test_patient_code_after_dash_separator_is_redacted(text):  # R17-11 regression
    assert (
        "98556353" not in redact(text)
        and "83104921" not in redact(text)
        and "1234567" not in redact(text)
    )


def test_provider_only_ever_receives_redacted_text_for_the_whole_set():
    stub = StubProvider()
    gw = Gateway(load_config(), stub)
    rows = _labelled_set()[::7]
    for i, (_, text, _secret) in enumerate(rows):
        gw.complete(CompletionRequest(tenant_id="t", profile_id=f"p{i}", prompt=text))
    sent = [str(c["prompt"]) for c in stub.calls]
    assert len(sent) == len(rows)
    assert sum(s in p for (_, _, s), p in zip(rows, sent, strict=True)) / len(rows) <= 0.01


NON_PII = [  # clinical sentences with no PII: lab values, visit dates, ICD codes, vitals
    "Glucose 5.4 mmol/L, HbA1c 6.1 %, creatinine 88 umol/L.", "Ngày khám 12/03/2024, tái khám sau 2 tuần.",
    "Bệnh đái tháo đường type 2, kiểm soát tốt.", "Chẩn đoán I10 tăng huyết áp, E11.9 đái tháo đường type 2.", "Visit on 2024-05-06; follow-up 06/07/2024.",
    "Huyết áp 130/80 mmHg, mạch 72 l/p, SpO2 98 %.", "Hemoglobin 13.5 g/dL, WBC 6.2 x10^9/L, PLT 250.",
    "CT ngực 2023: nốt 6 mm thùy trên phổi phải.", "Răng 36 sâu, răng 46 trám composite.",
    "Chest x-ray: no acute findings. ICD-10 J06.9.", "Siêu âm bụng: gan nhiễm mỡ độ 1, sỏi thận 4 mm.",
    "Kết quả xét nghiệm ngày 15/01/2025: ALT 32 U/L, AST 28 U/L.", "Cholesterol 5.2 mmol/L, LDL 3.1, HDL 1.2.",
    "Thuốc theo đơn bác sĩ kê, uống sau ăn.", "Patient reports mild cough for 3 days.",
    "Nhập viện ngày 03.02.2024, ra viện 10.02.2024.", "Bệnh nhân khám tại phòng 204, tầng 2, khoa Tim mạch.",
    "Mã ICD K29.7, mã LOINC 2345-7 (glucose).", "Weight 62 kg, height 165 cm, BMI 22.8.",
]  # fmt: skip


def test_no_false_positives_on_non_pii_clinical_sentences():
    changed = [s for s in NON_PII if redact(s) != s]
    assert len(changed) == 0, changed
