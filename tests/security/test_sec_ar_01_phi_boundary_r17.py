"""R17-06 SEC-AR-01 (static IaC): the PHI service's own identity is the only one with the PHI DB user.

Terraform text only, not applied. NOT covered (stays partial): api/worker also hold KMS on the PHI
CMK and a DB SG rule on the shared RDS (the phi SQL repository is still a stub, S4-T34b), so
"only the PHI service can reach the store" is true of the `medilens_phi` DB user and the service
SGs, not of the shared database network path or the CMK.
"""

import re
from pathlib import Path

import pytest

ENVS = Path(__file__).resolve().parents[2] / "infra" / "terraform" / "envs"
ENV_NAMES = ["staging", "prod"]


def _tf(env: str) -> str:
    return "\n".join(f.read_text() for f in sorted((ENVS / env).glob("*.tf")))


def _block(text: str, header: str) -> str:
    m = re.search(re.escape(header) + r" \{\n(.*?)\n\}\n", text, re.S)
    assert m, header
    return re.sub(r"^\s*#.*\n", "", m.group(1), flags=re.M)


@pytest.mark.parametrize("env", ENV_NAMES)
def test_phi_db_user_is_granted_only_to_the_phi_task_role(env):
    text = _tf(env)
    docs = re.findall(r'data "aws_iam_policy_document" "(\w+)" \{\n(.*?)\n\}\n', text, re.S)
    holders = [n for n, body in docs if "/medilens_phi" in body]
    assert holders == ["phi_task"]
    assert "policy_document.phi_task.json" in _block(text, 'module "phi_service"')
    others = [n for n, b in docs if n != "phi_task" and "rds-db:connect" in b]
    assert others  # parser sanity: api/worker have their own DB users
    assert all("/medilens_phi" not in b for n, b in docs if n in others)


@pytest.mark.parametrize("env", ENV_NAMES)
def test_phi_task_role_has_only_db_connect_and_phi_kms(env):
    body = _block(_tf(env), 'data "aws_iam_policy_document" "phi_task"')
    actions = set(re.findall(r'"([a-z0-9-]+:[A-Za-z*]+)"', body))
    assert actions == {"rds-db:connect", "kms:GenerateDataKey", "kms:Decrypt"}
    assert 'kms_key_arns["phi"]' in body and "s3:" not in body and '"*"' not in body


@pytest.mark.parametrize("env", ENV_NAMES)
def test_phi_service_sg_is_its_own_and_reachable_only_from_api_and_worker(env):
    text = _tf(env)
    assert 'security_group_ids = [aws_security_group.internal["phi-service"].id]' in _block(
        text, 'module "phi_service"'
    )
    callers = _block(text, "locals").split("callers", 1)[1].split("\n", 1)[0]
    assert re.findall(r"(\w+)\s*=\s*module\.network", callers) == ["api", "worker"]
    ingress = _block(text, 'resource "aws_vpc_security_group_ingress_rule" "internal_from_caller"')
    assert "referenced_security_group_id = local.callers[each.value.caller]" in ingress
    assert "cidr_" not in ingress
    # the DB gets a dedicated phi-service rule, referencing the SG (not a CIDR)
    db = _block(text, 'resource "aws_vpc_security_group_ingress_rule" "db_from_phi"')
    assert 'aws_security_group.internal["phi-service"].id' in db and "cidr_" not in db
