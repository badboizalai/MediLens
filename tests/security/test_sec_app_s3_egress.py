"""R16-05: app SG reaches S3 only through the gateway prefix list (SEC-AP-06), in the network module like worker_to_s3."""

import re
from collections.abc import Callable
from pathlib import Path

TF = Path(__file__).resolve().parents[2] / "infra" / "terraform"
NET = "modules/network/main.tf"


def test_app_sg_has_443_egress_to_s3_prefix_list_only(tf: Callable[[str, str], str]) -> None:
    body = tf(NET, 'resource "aws_vpc_security_group_egress_rule" "app_to_s3"')
    assert "security_group_id = aws_security_group.app.id" in body
    assert "prefix_list_id    = aws_vpc_endpoint.s3.prefix_list_id" in body
    assert 'ip_protocol       = "tcp"' in body
    assert re.search(r"from_port\s*=\s*443\b", body) and re.search(r"to_port\s*=\s*443\b", body)
    assert "cidr_ipv4" not in body and "cidr_ipv6" not in body


def test_app_sg_module_egress_rules_are_never_open(tf: Callable[[str, str], str]) -> None:
    rules = re.findall(
        r'resource "aws_vpc_security_group_egress_rule" "\w+" \{\n(.*?)\n\}\n',
        (TF / NET).read_text(),
        re.S,
    )
    app = [r for r in rules if "aws_security_group.app.id" in r]
    assert app  # parser sanity
    assert not [r for r in app if "cidr_" in r or "0.0.0.0/0" in r or '"-1"' in r]
    assert "egress" not in tf(NET, 'resource "aws_security_group" "app"')  # no inline allow-all
