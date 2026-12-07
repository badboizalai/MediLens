import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import gpu_load as g  # noqa: E402

ARGS = dict(
    jobs=10, rate_per_min=6.0, service_s=60.0, cold_start_s=300.0, idle_s=600.0, workers=1, seed=7
)
CLI = ["--jobs", "10", "--rate-per-min", "6", "--service-s", "60", "--seed", "7"]


def test_deterministic_and_cold_start_once():
    a, b = g.simulate(**ARGS), g.simulate(**ARGS)
    assert a == b
    assert a.cold_starts == 1  # one worker, arrivals every ~10s, never idle
    assert a.p50_s >= 60 * 0.8  # at least one service time
    assert a.p95_s >= a.p50_s
    assert a.max_queue_depth >= 5  # backlog builds during the 300 s boot


def test_idle_gap_causes_second_cold_start():
    r = g.simulate(
        jobs=2, rate_per_min=0.01, service_s=10, cold_start_s=100, idle_s=5, workers=1, seed=1
    )
    assert r.cold_starts == 2


def test_percentile_nearest_rank():
    assert g.percentile([1, 2, 3, 4], 50) == 2
    assert g.percentile([1, 2, 3, 4], 95) == 4


def test_slo_pass_and_fail(capsys):
    assert g.main(CLI) == 0
    assert json.loads(capsys.readouterr().out)["pass"] is True
    assert g.main([*CLI, "--slo-p95-s", "10"]) == 1
    out = json.loads(capsys.readouterr().out)
    assert out["pass"] is False and "p95" in out["failures"][0]
