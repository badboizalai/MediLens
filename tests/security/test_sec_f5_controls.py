"""R15-01 / finding F5: static evidence for SEC-DP-07, SEC-AR-03, SEC-AP-06 (text of .tf/.json only)."""

import json
import re
from collections.abc import Callable
from pathlib import Path

TF = Path(__file__).resolve().parents[2] / "infra" / "terraform"
NET = "modules/network/main.tf"


SCP = "org/scp/deny-disable-security-services.json"


def test_dp07_snapshot_sharing_denied_in_existing_scp() -> None:
    doc = json.loads((TF / SCP).read_text())
    (stmt,) = [s for s in doc["Statement"] if s["Sid"] == "DenySnapshotAndImageSharing"]
    assert stmt["Effect"] == "Deny" and stmt["Resource"] == "*"
    assert {
        "rds:ModifyDBSnapshotAttribute",
        "rds:ModifyDBClusterSnapshotAttribute",
        "ec2:ModifySnapshotAttribute",
        "ec2:ModifyImageAttribute",
        "backup:StartCopyJob",
    } <= set(stmt["Action"])


def test_dp07_scp_count_within_ou_quota() -> None:
    text = (TF / "org/main.tf").read_text()
    assert not (TF / "org/scp/deny-snapshot-sharing.json").exists()
    block = re.search(r"scp_ids\s*=\s*\{(.*?)\n\s*\}", text, re.S).group(1)
    # AWS quota is 5 SCPs per OU including FullAWSAccess
    assert len(re.findall(r"=\s*aws_organizations_policy\.", block)) <= 4


def test_ar03_worker_route_table_has_no_default_route(tf: Callable[[str, str], str]) -> None:
    assert "route {" not in tf(
        NET, 'resource "aws_route_table" "worker"'
    )  # inline routes would hide one
    routes = re.findall(r'resource "aws_route" "\w+" \{\n(.*?)\n\}\n', (TF / NET).read_text(), re.S)
    assert routes  # parser sanity: public/app routes exist
    assert not [r for r in routes if "aws_route_table.worker" in r]


def test_ap06_worker_sg_egress_never_uses_cidr(tf: Callable[[str, str], str]) -> None:
    worker_refs = ("aws_security_group.worker.id", "worker_security_group_id")
    checked = 0
    for f in TF.rglob("*.tf"):
        rules = re.findall(
            r'resource "aws_vpc_security_group_egress_rule" "\w+" \{\n(.*?)\n\}\n',
            f.read_text(),
            re.S,
        )
        for r in rules:
            if any(w in r for w in worker_refs):
                checked += 1
                assert "cidr_ipv4" not in r and "cidr_ipv6" not in r, f
    assert checked >= 2  # parser sanity: module rules (vpce + S3) found
    net = (TF / NET).read_text()
    worker = [
        r
        for r in re.findall(
            r'resource "aws_vpc_security_group_egress_rule" "\w+" \{\n(.*?)\n\}\n', net, re.S
        )
        if "aws_security_group.worker.id" in r
    ]
    assert any("aws_security_group.vpce.id" in r for r in worker)
    assert any("aws_vpc_endpoint.s3.prefix_list_id" in r for r in worker)
    assert "egress" not in tf(NET, 'resource "aws_security_group" "worker"')  # no inline allow-all
