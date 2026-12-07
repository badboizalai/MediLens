"""Exact-output pins for redact(), added to kill the surviving mutants found by the R13-02 run
(docs/qa/mutation-2026-12.md). All values are synthetic."""

import pytest
from medilens_ai_gateway.redaction import redact


def test_non_str_input_is_rejected_with_a_clear_message():
    with pytest.raises(TypeError, match=r"^redact\(\) expects str$"):
        redact(b"0912345678")  # type: ignore[arg-type]


def test_same_label_counts_up_from_one():
    assert redact("Gọi 0912 345 678 hoặc 0987654321 ngay") == "Gọi [PHONE_1] hoặc [PHONE_2] ngay"


def test_counters_are_per_label_and_per_call():
    assert redact("0912345678 a@ex.vn 0987654321") == "[PHONE_1] [EMAIL_1] [PHONE_2]"
    assert redact("0912345678") == "[PHONE_1]"


@pytest.mark.parametrize(
    "text,expected",
    [
        # group-only labels keep the label text and swap only the captured value, even when
        # the match starts after offset 0 (kills offset arithmetic mutants)
        (
            "Khám hôm nay. Họ tên: Lê Văn Bình, 40 tuổi",
            "Khám hôm nay. Họ tên: [LABELLED_NAME_1], 40 tuổi",
        ),
        (
            "Bệnh nhân khám. Mã BN: ABC12345 siêu âm; MRN 99887766",
            "Bệnh nhân khám. Mã BN: [PATIENT_CODE_1] siêu âm; MRN [PATIENT_CODE_2]",
        ),
        (
            "Ghi chú Ông Nguyễn An và Bà Trần Mai",
            "Ghi chú Ông [HONORIFIC_NAME_1] và Bà [HONORIFIC_NAME_2]",
        ),
        ("Tái khám. Ngày sinh: 01/02/1980.", "Tái khám. Ngày sinh: [DOB_1]."),
    ],
)
def test_group_only_patterns_keep_the_label_prefix(text, expected):
    assert redact(text) == expected


def test_group_only_pattern_keeps_text_after_the_captured_value(monkeypatch):
    # R15-03: no shipped pattern has trailing text after its group, so inject one.
    import re

    from medilens_ai_gateway import redaction

    monkeypatch.setattr(redaction, "_PATTERNS", [("X", re.compile(r"id=(\d+)\s+end"), True)])
    assert redact("a id=123 end b") == "a id=[X_1] end b"
    assert redact("id=9 end") == "id=[X_1] end"


def test_non_group_only_pattern_replaces_the_whole_match_even_with_a_group(monkeypatch):
    import re

    from medilens_ai_gateway import redaction

    monkeypatch.setattr(redaction, "_PATTERNS", [("X", re.compile(r"id=(\d+)"), False)])
    assert redact("a id=123 b") == "a [X_1] b"
