"""Static Terraform checks (R13-04): read the .tf text, no AWS, no terraform binary.

These prove the security settings are written in code; they do not prove the account has them
(that needs `terraform apply` + AWS Config, human-only: docs/security/evidence-pack.md section 4).
"""

import re
from collections.abc import Callable
from pathlib import Path

import pytest

TF = Path(__file__).resolve().parents[2] / "infra" / "terraform"


@pytest.fixture
def tf() -> Callable[[str, str], str]:
    """tf("modules/storage/main.tf", 'resource "aws_kms_key" "this"') -> that block's body."""

    def block(rel: str, header: str) -> str:
        text = (TF / rel).read_text()
        m = re.search(re.escape(header) + r" \{\n(.*?)\n\}\n", text, re.S)
        assert m, f"{header} not found in {rel}"
        return re.sub(r"^\s*#.*\n", "", m.group(1), flags=re.M)  # comments never count as config

    return block
