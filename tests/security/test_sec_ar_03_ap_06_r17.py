"""R17-06 SEC-AR-03 / SEC-AP-06: tighten the static worker-isolation checks (Terraform text, not applied).

Stays "partial" by the vocabulary: static IaC only; no apply, no runtime reachability, no
domain-level egress proxy (ADR-0010). Gaps closed here: subnet association, public-IP flags,
shared-route-table leaks, route mutation from env stacks, and ECS tasks never getting a public IP.
"""

import re
from collections.abc import Callable
from pathlib import Path

TF = Path(__file__).resolve().parents[2] / "infra" / "terraform"
NET = "modules/network/main.tf"


def test_worker_subnets_associate_only_with_the_worker_route_table(tf: Callable[[str, str], str]):
    assoc = re.findall(
        r'resource "aws_route_table_association" "(\w+)" \{\n(.*?)\n\}\n',
        (TF / NET).read_text(),
        re.S,
    )
    by_subnet = {n: b for n, b in assoc}
    assert "aws_subnet.worker[" in by_subnet["worker"]
    assert "aws_route_table.worker.id" in by_subnet["worker"]
    # no other association (public/app) may point at worker subnets or the worker table
    assert [
        n for n, b in assoc if n != "worker" and ("subnet.worker" in b or "table.worker" in b)
    ] == []


def test_worker_table_is_not_the_vpc_main_table_and_has_no_propagation():
    text = "\n".join(f.read_text() for f in TF.rglob("*.tf"))
    assert "aws_main_route_table_association" not in text
    assert "aws_default_route_table" not in text
    assert "propagating_vgws" not in text and "aws_vpn_gateway" not in text


def test_no_stack_adds_routes_to_the_worker_route_table():
    routes = [
        (f, r)
        for f in TF.rglob("*.tf")
        for r in re.findall(r'resource "aws_route" "\w+" \{\n(.*?)\n\}\n', f.read_text(), re.S)
    ]
    assert routes  # parser sanity
    assert [f for f, r in routes if "worker" in r] == []
    # nothing outside the network module may add routes at all (it could target a worker table id)
    assert {f.relative_to(TF).parts[1] for f, _ in routes} == {"network"}


def test_worker_subnets_never_assign_public_ips(tf: Callable[[str, str], str]):
    assert "map_public_ip_on_launch = true" not in tf(NET, 'resource "aws_subnet" "worker"')
    text = "\n".join(f.read_text() for f in TF.rglob("*.tf"))
    assert (
        "assign_public_ip = true" not in text and "associate_public_ip_address = true" not in text
    )


def test_nat_and_igw_are_not_in_worker_subnets(tf: Callable[[str, str], str]):
    nat = tf(NET, 'resource "aws_nat_gateway" "this"')
    assert "aws_subnet.public" in nat and "worker" not in nat
    eip = tf(NET, 'resource "aws_eip" "nat"')
    assert "worker" not in eip


def test_worker_sg_has_no_inline_rules_and_only_two_egress_targets():
    text = (TF / NET).read_text()
    sg = re.search(r'resource "aws_security_group" "worker" \{\n(.*?)\n\}\n', text, re.S).group(1)
    assert "egress" not in sg and "ingress" not in sg
    rules = re.findall(
        r'resource "aws_vpc_security_group_egress_rule" "\w+" \{\n(.*?)\n\}\n', text, re.S
    )
    worker = [r for r in rules if "aws_security_group.worker.id" in r]
    # one to the VPC endpoints SG, one to the S3 prefix list; both 443, no -1 protocol
    assert len(worker) == 2
    assert (
        sum("referenced_security_group_id = aws_security_group.vpce.id" in r for r in worker) == 1
    )
    assert sum("prefix_list_id" in r for r in worker) == 1
    assert all(re.search(r"from_port\s*=\s*443\b", r) and '"-1"' not in r for r in worker)
    ingress = re.findall(
        r'resource "aws_vpc_security_group_ingress_rule" "\w+" \{\n(.*?)\n\}\n', text, re.S
    )
    assert [
        r
        for r in ingress
        if re.search(r"^\s*security_group_id\s*=\s*aws_security_group.worker.id", r, re.M)
    ] == []
