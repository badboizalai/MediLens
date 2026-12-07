"""BR-010: a PDF has at most 30 pages; the worker enforces it as well as the web client."""

import pytest
from medilens_worker.pipeline.state import NonRetryable

from .test_validate import PDF, mem, msg, pdf, validate_upload


def test_br_010_pdf_with_30_pages_is_accepted() -> None:
    s = mem(pdf(30))
    validate_upload("d1", msg(PDF), s)
    assert s.raw_pages("d1") == [pdf(30)]


def test_br_010_pdf_with_31_pages_is_rejected() -> None:
    with pytest.raises(NonRetryable) as e:
        validate_upload("d1", msg(PDF), mem(pdf(31)))
    assert e.value.reason == "too_many_pages"
