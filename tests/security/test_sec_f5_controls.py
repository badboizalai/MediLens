"""R15-01 / finding F5: static evidence for SEC-DP-07, SEC-AR-03, SEC-AP-06 (text of .tf/.json only)."""

import json
import re
from collections.abc import Callable
from pathlib import Path

TF = Path(__file__).resolve().parents[2] / "infra" / "terraform"
NET = "modules/network/main.tf"


def test_dp07_snapshot_sharing_scp_denies_sharing_actions() -> None:
    doc = json.loads((TF / "org/scp/deny-snapshot-sharing.json").read_text())
    (stmt,) = doc["Statement"]
    assert stmt["Effect"] == "Deny" and stmt["Resource"] == "*"
    assert {
        "rds:ModifyDBSnapshotAttribute",
        "rds:ModifyDBClusterSnapshotAttribute",
        "ec2:ModifySnapshotAttribute",
        "ec2:ModifyImageAttribute",
    } <= set(stmt["Action"])


def test_dp07_snapshot_sharing_scp_is_wired_and_attached() -> None:
    text = (TF / "org/main.tf").read_text()
    assert "scp/deny-snapshot-sharing.json" in text
    assert re.search(
        r"deny_snapshot_sharing\s*=\s*aws_organizations_policy\.deny_snapshot_sharing\.id", text
    )


def test_ar03_worker_route_table_has_no_default_route(tf: Callable[[str, str], str]) -> None:
    assert "route {" not in tf(
        NET, 'resource "aws_route_table" "worker"'
    )  # inline routes would hide one
    routes = re.findall(r'resource "aws_route" "\w+" \{\n(.*?)\n\}\n', (TF / NET).read_text(), re.S)
    assert routes  # parser sanity: public/app routes exist
    assert not [r for r in routes if "aws_route_table.worker" in r]


def test_ap06_worker_sg_egress_is_443_to_endpoints_only(tf: Callable[[str, str], str]) -> None:
    text = (TF / NET).read_text()
    rules = re.findall(
        r'resource "aws_vpc_security_group_egress_rule" "\w+" \{\n(.*?)\n\}\n', text, re.S
    )
    worker = [r for r in rules if "aws_security_group.worker.id" in r]
    assert len(worker) == 2  # vpce SG + S3 prefix list
    for r in worker:
        assert re.search(r"from_port\s*=\s*443", r) and re.search(r"to_port\s*=\s*443", r)
        assert "cidr_ipv4" not in r and "cidr_ipv6" not in r
        assert "referenced_security_group_id" in r or "prefix_list_id" in r
    assert any("aws_security_group.vpce.id" in r for r in worker)
    assert any("aws_vpc_endpoint.s3.prefix_list_id" in r for r in worker)
    assert "egress" not in tf(NET, 'resource "aws_security_group" "worker"')  # no inline allow-all
