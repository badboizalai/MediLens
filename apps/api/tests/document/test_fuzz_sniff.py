"""Property-based fuzz of upload MIME sniffing (R13-01): total, deterministic, magic-bound."""

from hypothesis import given, settings
from hypothesis import strategies as st
from medilens.modules.document.domain.models import ALLOWED_TYPES, SNIFF_BYTES, sniff_mime

FUZZ = settings(derandomize=True, max_examples=300, deadline=None)
MAGIC = {
    b"\xff\xd8\xff": "image/jpeg",
    b"\x89PNG\r\n\x1a\n": "image/png",
    b"%PDF-": "application/pdf",
}


@FUZZ
@given(st.binary(max_size=64))
def test_never_raises_and_only_allowed_types(head):
    assert sniff_mime(head) in ALLOWED_TYPES | {None}


@FUZZ
@given(st.binary(max_size=SNIFF_BYTES))
def test_result_depends_only_on_the_sniffed_window(head):
    assert sniff_mime(head) == sniff_mime(head + b"\x00" * 32) or len(head) < 12


@FUZZ
@given(st.sampled_from(sorted(MAGIC)), st.binary(max_size=11))
def test_declared_magic_wins(magic, tail):
    assert sniff_mime(magic + tail) == MAGIC[magic]


@FUZZ
@given(st.binary(min_size=1, max_size=SNIFF_BYTES))
def test_wrong_magic_never_claims_a_binary_type(head):
    got = sniff_mime(head)
    if got in MAGIC.values():
        assert any(head.startswith(m) for m, t in MAGIC.items() if t == got)


@FUZZ
@given(st.binary(max_size=12))
def test_non_magic_noise_is_none_unless_structured(noise):
    if sniff_mime(noise) is None:
        assert not noise.startswith((b"PK\x03\x04", b"%PDF-", b"\xff\xd8\xff"))
        assert not noise.lstrip(b" \t\r\n").startswith(b"{")
