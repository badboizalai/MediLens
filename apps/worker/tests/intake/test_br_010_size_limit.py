"""BR-010: files are at most 20 MB, in the worker as well as the API."""

from medilens_worker.intake.validate import MAX_BYTES


def test_br_010_worker_size_limit_is_20_mib():
    assert MAX_BYTES == 20 * 1024 * 1024


def test_br_010_api_and_worker_limits_agree():
    from medilens.modules.document.domain.models import MAX_BYTES as API_MAX

    assert API_MAX == MAX_BYTES
