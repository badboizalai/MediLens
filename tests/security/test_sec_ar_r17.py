"""R17-06 static IaC: SEC-AR-01 target boundary (strict xfail) and SEC-AP-06 env egress (text only, not applied).

Sibling files cover the rest: test_sec_ar_01_phi_boundary_r17.py, test_sec_ar_03_ap_06_r17.py."""

import re
from pathlib import Path

import pytest

TF = Path(__file__).resolve().parents[2] / "infra" / "terraform"
ENVS = ["staging", "prod"]


def env_text(env: str) -> str:
    return "\n".join(p.read_text() for p in sorted((TF / "envs" / env).glob("*.tf")))


def blocks(text: str, rtype: str) -> list[str]:
    return re.findall(rf'resource "{rtype}" "\w+" \{{\n(.*?)\n\}}\n', text, re.S)


# ---------- SEC-AR-01 ----------


@pytest.mark.parametrize("env", ["dev", *ENVS])
def test_ar01_current_phi_key_users_are_pinned_to_api_and_worker(env):
    """Pins today's reality so it cannot widen (e.g. web tier). The target is the next test."""
    text = (TF / "envs" / env / "storage.tf").read_text()
    users = re.search(r"phi_role_arns\s*=\s*\[(.*?)\]", text, re.S).group(1)
    assert re.findall(r"api|worker|web|phi", users.replace("module.", "")) == ["api", "worker"]


@pytest.mark.xfail(
    strict=True, reason="SEC-AR-01 gap: api and worker task roles hold the PHI key and DB ingress"
)
@pytest.mark.parametrize("env", ENVS)
def test_ar01_only_phi_service_reaches_phi_key_and_db(env):
    users = re.search(
        r"phi_role_arns\s*=\s*\[(.*?)\]", (TF / "envs" / env / "storage.tf").read_text(), re.S
    ).group(1)
    assert "module.api" not in users and "module.worker" not in users
    t = env_text(env)
    db_ingress = [
        b
        for b in blocks(t, "aws_vpc_security_group_ingress_rule")
        if "aws_security_group.db.id" in b
    ]
    assert len(db_ingress) == 1 and 'internal["phi-service"]' in db_ingress[0]


# ---------- SEC-AP-06 ----------


@pytest.mark.parametrize("env", ENVS)
def test_ap06_env_egress_rules_covering_worker_sg_use_sg_references_only(env):
    """Env rules that loop over {app, worker} or caller SGs must reference an SG, never a CIDR."""
    hits = 0
    for b in blocks(env_text(env), "aws_vpc_security_group_egress_rule"):
        if "worker_security_group_id" in b or "local.callers" in b:
            hits += 1
            assert "referenced_security_group_id" in b and "cidr_ipv4" not in b, b
    assert hits >= 2  # client_to_db, caller_to_internal


@pytest.mark.parametrize("env", ENVS)
def test_ap06_cidr_egress_in_env_never_targets_worker_sg(env):
    for b in blocks(env_text(env), "aws_vpc_security_group_egress_rule"):
        if "cidr_ipv4" in b:
            assert "worker" not in b and "callers" not in b, b
