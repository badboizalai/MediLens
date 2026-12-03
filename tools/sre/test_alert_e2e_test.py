"""Tests for tools/sre/alert_e2e_test.py using a fake client (no AWS, no boto3)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import alert_e2e_test as t  # noqa: E402


class Fake:
    def __init__(self, known=("medilens-dev-x",)):
        self.known, self.states = known, []

    def describe_alarms(self, AlarmNames, AlarmTypes):  # noqa: N803
        return {"MetricAlarms": [{"AlarmName": n} for n in AlarmNames if n in self.known]}

    def set_alarm_state(self, AlarmName, StateValue, StateReason):  # noqa: N803
        self.states.append(StateValue)


def test_dry_run_makes_no_calls():
    c, out = Fake(), []
    assert t.run(c, "medilens-dev-x", False, False, out.append) == 0
    assert c.states == [] and "DRY-RUN" in out[0]


def test_execute_alarm_then_ok():
    c = Fake()
    assert t.run(c, "medilens-dev-x", True, False, lambda _: None) == 0
    assert c.states == ["ALARM", "OK"]


def test_unknown_alarm_fails_without_setting_state():
    c = Fake()
    assert t.run(c, "nope", True, False, lambda _: None) == 1
    assert c.states == []


def test_prod_refused_unless_allowed():
    c = Fake(("medilens-prod-x",))
    assert t.run(c, "medilens-prod-x", True, False, lambda _: None) == 2
    assert c.states == []
    assert t.run(c, "medilens-prod-x", True, True, lambda _: None) == 0


def test_cli_dry_run_needs_no_boto3():
    assert t.main(["medilens-dev-x"]) == 0
    assert t.main(["medilens-prod-x", "--execute"]) == 2
