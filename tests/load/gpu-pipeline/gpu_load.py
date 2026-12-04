"""Deterministic load model of the CT GPU path (queue -> segmentation worker -> mesh).

Local stub only: a fake scale-to-zero worker pool, no GPU, no DICOM. Each job is
just an id and a time. See README.md for running against staging.
"""

import argparse
import json
import random
import sys
from dataclasses import dataclass

# shortcut: SLO numbers are assumptions; gpu-serving.md only states cold start 3-8 min
# and "asynchronous, non-urgent". Confirm with SRE/mlops, then edit here or pass flags.
DEFAULT_SLO = {"p95_s": 1800.0, "max_cold_start_s": 480.0, "max_queue_depth": 50}


@dataclass
class Result:
    p50_s: float
    p95_s: float
    max_queue_depth: int
    cold_starts: int
    jobs: int


def percentile(sorted_vals: list[float], q: float) -> float:
    """Nearest-rank percentile."""
    k = max(0, -(-len(sorted_vals) * q // 100) - 1)  # ceil(n*q/100) - 1
    return sorted_vals[int(k)]


def simulate(
    jobs: int,
    rate_per_min: float,
    service_s: float,
    cold_start_s: float,
    idle_s: float = 600.0,
    workers: int = 1,
    seed: int = 0,
) -> Result:
    rng = random.Random(seed)
    t, arrivals = 0.0, []
    for _ in range(jobs):
        t += rng.expovariate(rate_per_min / 60.0)
        arrivals.append(t)
    free_at: list[float | None] = [None] * workers  # None = never booted (scaled to zero)
    latencies, starts, cold = [], [], 0
    for a in arrivals:
        w = min(range(workers), key=lambda i: -1.0 if free_at[i] is None else free_at[i])
        prev = free_at[w]
        if prev is None or a > prev + idle_s:
            cold += 1
            start = a + cold_start_s
        else:
            start = max(a, prev)
        end = start + service_s * rng.uniform(0.8, 1.2)
        free_at[w] = end
        starts.append(start)
        latencies.append(end - a)
    # queue depth = jobs arrived but not yet started
    events = sorted(
        [(a, 1) for a in arrivals] + [(s, -1) for s in starts], key=lambda e: (e[0], e[1])
    )
    depth = peak = 0
    for _, d in events:
        depth += d
        peak = max(peak, depth)
    lat = sorted(latencies)
    return Result(percentile(lat, 50), percentile(lat, 95), peak, cold, jobs)


def check_slo(r: Result, cold_start_s: float, slo: dict) -> list[str]:
    fails = []
    if r.p95_s > slo["p95_s"]:
        fails.append(f"p95 {r.p95_s:.0f}s > {slo['p95_s']:.0f}s")
    if cold_start_s > slo["max_cold_start_s"]:
        fails.append(f"cold start {cold_start_s:.0f}s > {slo['max_cold_start_s']:.0f}s")
    if r.max_queue_depth > slo["max_queue_depth"]:
        fails.append(f"max queue depth {r.max_queue_depth} > {slo['max_queue_depth']}")
    return fails


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--jobs", type=int, default=50)
    p.add_argument("--rate-per-min", type=float, default=2.0)
    p.add_argument("--service-s", type=float, default=240.0)
    p.add_argument("--cold-start-s", type=float, default=300.0)
    p.add_argument("--idle-s", type=float, default=600.0)
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--slo-p95-s", type=float, default=DEFAULT_SLO["p95_s"])
    p.add_argument("--slo-cold-start-s", type=float, default=DEFAULT_SLO["max_cold_start_s"])
    p.add_argument("--slo-queue-depth", type=int, default=DEFAULT_SLO["max_queue_depth"])
    a = p.parse_args(argv)
    r = simulate(a.jobs, a.rate_per_min, a.service_s, a.cold_start_s, a.idle_s, a.workers, a.seed)
    slo = {
        "p95_s": a.slo_p95_s,
        "max_cold_start_s": a.slo_cold_start_s,
        "max_queue_depth": a.slo_queue_depth,
    }
    fails = check_slo(r, a.cold_start_s, slo)
    print(json.dumps({**r.__dict__, "slo": slo, "pass": not fails, "failures": fails}, indent=2))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
