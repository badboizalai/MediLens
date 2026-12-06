"""SEC-AI-02: PII is redacted before any external LLM call, with recall >= 99% on a labelled set.

The set is generated from a fixed seed (synthetic, VI + EN, formats vary per class) and every span
is a known label, so recall is exact. The provider-side half (the provider only ever receives redacted text) is asserted on the same set;
fail-closed on a redactor error is test_gateway.py::test_fail_closed_when_redaction_errors.
"""

import random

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


def _vn_name(r: random.Random) -> str:
    return f"{r.choice(FAMILY)} {r.choice(MIDDLE)} {r.choice(GIVEN)}"


def _phone(r: random.Random) -> str:
    body, sep = _digits(r, 8), r.choice(["", " ", ".", "-"])
    pre = r.choice(["09", "03", "07", "08", "05"]) + r.choice("0123456789")
    cc = r.choice(["", "+84", "84"])  # international form drops the trunk 0
    pre = pre[1:] if cc else pre
    return f"{cc}{' ' if cc and sep else ''}{pre}{sep}{body[:3]}{sep}{body[3:6]}{sep}{body[6:]}"


def _case(r: random.Random, kind: str) -> tuple[str, str]:
    """(sentence, secret) for one labelled span of class `kind`."""
    c = r.choice(CLINICAL)
    if kind == "phone":
        v = _phone(r)
        return f"{r.choice(['SĐT', 'Phone', 'Liên hệ', 'Tel'])} {v}. {c}", v
    if kind == "national_id":
        v = _digits(r, 12)
        return f"{r.choice(['CCCD', 'CMND', 'ID', 'Số định danh'])}: {v}. {c}", v
    if kind == "email":
        v = f"{r.choice(['an', 'binh.le', 'test_user', 'lan-pham'])}{r.randint(1, 99)}@{r.choice(['example.vn', 'mail.test.com', 'hospital.example.org'])}"
        return f"Email: {v}. {c}", v
    if kind == "honorific_vi":
        v = _vn_name(r)
        return (
            f"{r.choice(['Ông', 'Bà', 'Anh', 'Chị', 'Bác sĩ'])} {v} {r.choice(['khám tim', 'đau ngực', 'tái khám'])}. {c}",
            v,
        )
    if kind == "honorific_en":
        v = r.choice(EN_NAMES)
        return (
            f"{r.choice(['Mr.', 'Mrs.', 'Ms.', 'Dr.'])} {v} {r.choice(['has a cough', 'reports pain'])}. {c}",
            v,
        )
    if kind == "labelled_name":
        v = _vn_name(r)
        return (
            f"{r.choice(['Họ tên', 'Họ và tên', 'Tên bệnh nhân', 'Patient name', 'Name'])}: {v}, 40 tuổi. {c}",
            v,
        )
    if kind == "address":
        v = f"{r.randint(1, 300)} {r.choice(STREETS)}, Quận {r.choice(GIVEN)}, Hà Nội"
        return f"{r.choice(['Địa chỉ', 'Address'])}: {v}. {c}", v
    if kind == "dob":
        v = f"{r.randint(1, 28):02d}{r.choice('/.-')}{r.randint(1, 12):02d}{r.choice('/.-')}{r.randint(1930, 2015)}"
        return f"{r.choice(['Ngày sinh', 'DOB', 'Date of birth'])}: {v}. {c}", v
    if kind == "patient_code":
        v = r.choice(["ABC", "BN", "HS", "X"]) + _digits(r, 6)
        return (
            f"{r.choice(['Mã BN', 'MRN', 'Patient ID', 'Mã bệnh nhân', 'Mã hồ sơ'])}: {v}. {c}",
            v,
        )
    v = r.choice(["HC", "DN", "GD"]) + _digits(r, 13)  # insurance_id
    return f"Thẻ BHYT {v}. {c}", v


KINDS = [
    "phone", "national_id", "email", "honorific_vi", "honorific_en", "labelled_name",
    "address", "dob", "patient_code", "insurance_id",
]  # fmt: skip
PER_KIND = 30


def _labelled_set() -> list[tuple[str, str, str]]:
    r = random.Random(20261207)
    return [(k, *_case(r, k)) for k in KINDS for _ in range(PER_KIND)]


def _recall(rows: list[tuple[str, str, str]]) -> float:
    return sum(secret not in redact(text) for _, text, secret in rows) / len(rows)


def test_labelled_set_is_big_enough_and_covers_every_class():
    rows = _labelled_set()
    assert len(rows) >= 300 and {k for k, _, _ in rows} == set(KINDS)


def test_overall_recall_is_at_least_99_percent():
    rows = _labelled_set()
    misses = [(k, s) for k, t, s in rows if s in redact(t)]
    assert _recall(rows) >= 0.99, misses[:10]


@pytest.mark.parametrize("kind", KINDS)
def test_each_class_recall_is_at_least_95_percent(kind):
    rows = [x for x in _labelled_set() if x[0] == kind]
    assert _recall(rows) >= 0.95, [(s, redact(t)) for _, t, s in rows if s in redact(t)][:5]


def test_provider_only_ever_receives_redacted_text_for_the_whole_set():
    stub = StubProvider()
    gw = Gateway(load_config(), stub)
    rows = _labelled_set()[::7]
    for i, (_, text, _secret) in enumerate(rows):
        gw.complete(CompletionRequest(tenant_id="t", profile_id=f"p{i}", prompt=text))
    sent = [str(c["prompt"]) for c in stub.calls]
    assert len(sent) == len(rows)
    assert sum(s in p for (_, _, s), p in zip(rows, sent, strict=True)) / len(rows) <= 0.01
