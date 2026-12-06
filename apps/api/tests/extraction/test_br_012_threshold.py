"""BR-012: a field below 0.7 confidence must be confirmed; 0.69 is flagged, 0.70 is not."""

from uuid import uuid4

import pytest
from medilens.modules.extraction.domain.models import FieldView


def _field(confidence):
    return FieldView(uuid4(), "primary.site", "x", None, confidence, 1, None, None)


@pytest.mark.parametrize(
    ("confidence", "flagged"),
    [(0.0, True), (0.69, True), (0.7, False), (1.0, False), (None, False)],
)
def test_br_012_confirm_threshold_boundary(confidence, flagged):
    assert _field(confidence).needs_confirmation is flagged
