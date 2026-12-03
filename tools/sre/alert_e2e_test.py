#!/usr/bin/env python3
"""Prove an alarm reaches the on-call phone: force ALARM, then OK (docs/operations/oncall.md).

Dry-run by default; --execute is required to call AWS. Refuses prod unless --allow-prod.
Needs boto3 (not a repo dependency) only when --execute is used; credentials come from the
standard AWS environment/profile and are never printed.
"""

import argparse
import sys

REASON = "MediLens on-call end-to-end alert test (synthetic, no real incident)"


def is_prod(name: str) -> bool:
    return "prod" in name.lower().split("-")


def run(client, name: str, execute: bool, allow_prod: bool, out=print) -> int:
    if is_prod(name) and not allow_prod:
        out(f"refused: '{name}' looks like prod; pass --allow-prod to override")
        return 2
    plan = [
        f"describe-alarms --alarm-names {name}",
        f"set-alarm-state --alarm-name {name} --state-value ALARM",
        f"set-alarm-state --alarm-name {name} --state-value OK",
    ]
    if not execute:
        out("DRY-RUN (no AWS calls). Planned:")
        for p in plan:
            out(f"  aws cloudwatch {p}")
        out("Re-run with --execute to send; then confirm the phone alert (human step).")
        return 0
    if not client.describe_alarms(AlarmNames=[name], AlarmTypes=["MetricAlarm"])["MetricAlarms"]:
        out(f"unknown alarm: {name}")
        return 1
    try:
        client.set_alarm_state(AlarmName=name, StateValue="ALARM", StateReason=REASON)
        out(f"{name}: set to ALARM; check the phone/SMS now")
    finally:  # always restore, even if the first call raised
        client.set_alarm_state(AlarmName=name, StateValue="OK", StateReason=REASON)
        out(f"{name}: set back to OK")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("alarm", help="exact alarm name, e.g. medilens-dev-jobs-dlq-not-empty")
    ap.add_argument("--execute", action="store_true", help="really call AWS (default: dry-run)")
    ap.add_argument("--allow-prod", action="store_true")
    ap.add_argument("--region", default=None)
    a = ap.parse_args(argv)
    client = None
    if a.execute and not (is_prod(a.alarm) and not a.allow_prod):
        import boto3  # noqa: PLC0415 - optional, only needed with --execute

        client = boto3.client("cloudwatch", region_name=a.region)
    return run(client, a.alarm, a.execute, a.allow_prod)


if __name__ == "__main__":
    sys.exit(main())
