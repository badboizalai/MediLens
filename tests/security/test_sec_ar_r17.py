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


def phi_users(env: str) -> str:
    text = (TF / "envs" / env / "storage.tf").read_text()
    return re.search(r"phi_role_arns\s*=\s*\[(.*?)\]", text, re.S).group(1)


@pytest.mark.parametrize("env", ["dev", *ENVS])
def test_ar01_phi_key_users_are_pinned_to_phi_service_only(env):
    """ADR-0016: the PHI store CMK is used by the phi-service task role only."""
    users = phi_users(env).replace("module.", "")
    assert re.findall(r"api|worker|web|phi", users) == ["phi"]
    assert "phi_service" in users or "phi-service" in users


@pytest.mark.parametrize("env", ENVS)
def test_ar01_only_phi_service_reaches_phi_key_and_db(env):
    users = phi_users(env)
    assert "module.api" not in users and "module.worker" not in users
    t = env_text(env)
    phi_sg = re.search(r'resource "aws_security_group" "(phi_db)"', t).group(1)
    ref = f"aws_security_group.{phi_sg}.id"
    db_ingress = [b for b in blocks(t, "aws_vpc_security_group_ingress_rule") if ref in b]
    assert len(db_ingress) == 1 and 'internal["phi-service"]' in db_ingress[0]
    # api/worker (app/worker SGs and task roles) have no path to the PHI DB
    for b in blocks(t, "aws_vpc_security_group_ingress_rule") + blocks(
        t, "aws_vpc_security_group_egress_rule"
    ):
        if ref in b:
            assert "app_security_group_id" not in b and "worker_security_group_id" not in b, b
    assert 'module "rds_phi"' in t and f"[aws_security_group.{phi_sg}.id]" in t
    assert 'kms_key_arns["phi"]' in t.split('module "rds_phi"')[1].split("\n}\n")[0]
    # the shared app DB must not hold the phi-service ingress any more
    assert not [
        b
        for b in blocks(t, "aws_vpc_security_group_ingress_rule")
        if "aws_security_group.db.id" in b and "phi-service" in b
    ]
    # api/worker keep the documents-bucket key, not the PHI store key
    assert (
        'kms_key_arns["phi"]'
        not in t.split('data "aws_iam_policy_document" "api_task"')[1].split('module "api"')[0]
    )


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
