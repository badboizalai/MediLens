"""R19-02: the PHI RDS instance (ADR-0016) has the same CloudWatch alarms as the app DB; staging runs it smaller.

Static .tf text only; not applied (human-only)."""

import re
from collections.abc import Callable
from pathlib import Path

import pytest

TF = Path(__file__).resolve().parents[2] / "infra" / "terraform"


@pytest.mark.parametrize("env", ["staging", "prod"])
def test_env_passes_phi_identifier_matching_rds_phi(
    env: str, tf: Callable[[str, str], str]
) -> None:
    obs = tf(f"envs/{env}/observability.tf", 'module "observability"')
    rds = tf(f"envs/{env}/services-phi-ai.tf", 'module "rds_phi"')
    assert re.search(r'rds_phi_identifier\s*=\s*"\$\{local\.name\}-phi"', obs)
    assert re.search(r'\bname\s*=\s*"\$\{local\.name\}-phi"', rds)


def test_module_has_phi_alarm_for_every_app_db_alarm() -> None:
    text = (TF / "modules/observability/main.tf").read_text()
    app = set(re.findall(r"^    (rds-[a-z-]+) = \{", text, re.M))
    phi = set(re.findall(r"^    (rds-phi-[a-z-]+) = merge", text, re.M))
    assert app
    assert phi == {a.replace("rds-", "rds-phi-", 1) for a in app}
    assert (
        "merge(local.alarms, local.rds_phi_alarms)" in text
    )  # one alarm resource, so the same SNS topic


def test_staging_phi_class_is_smaller_than_prod(tf: Callable[[str, str], str]) -> None:
    assert "var.rds_phi_instance_class" in tf("envs/staging/services-phi-ai.tf", 'module "rds_phi"')
    assert 'default     = "db.t4g.medium"' in tf(
        "envs/staging/variables.tf", 'variable "rds_phi_instance_class"'
    )
    assert 'default = "db.r6g.large"' in tf(
        "envs/prod/variables.tf", 'variable "rds_instance_class"'
    )
