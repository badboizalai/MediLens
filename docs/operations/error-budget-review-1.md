# Error-budget review 1 (pre-launch)

> **LOCAL / SYNTHETIC — NOT PRODUCTION.** The only numbers here are one local k6 run from
> `docs/qa/perf-report.md` (2026-12-02, WSL2, single uvicorn process, synthetic data). No production
> traffic exists yet, so no SLO in `docs/operations/slo.md` can be measured for real. Nothing below
> is an SLO result.

| Field | Value |
| --- | --- |
| Task | S17-T169 |
| Review date | 2026-12-03 |
| Owner | medilens-sre-operations |
| SLO source | `docs/operations/slo.md` (30-day rolling window, policy in "Error budget policy") |
| Measurement source | `docs/qa/perf-report.md` (local k6, not production) |
| Script | `.claude/skills/medilens-sre-operations/scripts/error_budget.py` |

## How the inputs were derived

Only values present in the k6 output were used. No number was invented.

| Script input | SLO | Derivation from `perf-report.md` |
| --- | --- | --- |
| `--good 6000 --total 6000` | api-availability 99.5% | Read run 50 req/s, 2 min: `http_req_failed 0.00% 0 out of 6000`. |
| `--good 49231 --total 49231` | api-availability 99.5% | Read run 200 req/s, 5 min: `http_req_failed 0.00% 0 out of 49231`. |
| `--good 5940 --total 6000` | api-latency 95% good (<= 300 ms) | Lower bound, not a count. `p(99)=13.71 ms` for the 50 req/s run means at least 99% of requests were under 300 ms, so at least 5940 of 6000. The true good count is not reported. |
| `--burn --bad-rate 0` | api-availability | 0 failed of 6000 (50 req/s run). |

Not used as SLO inputs:
- Upload run (`TERMINAL=uploaded`): it covers only the API stage. It is not document-processing (NFR-04), so it is not an SLI for that SLO.
- 200 req/s run throughput failure (164 req/s served, 10 770 dropped iterations): this is an NFR-03 capacity result, not an SLO error. It is recorded below.

## Commands and real output

### 1. api-availability, read path 50 req/s (local/synthetic)
```
$ python3 .claude/skills/medilens-sre-operations/scripts/error_budget.py --slo 0.995 --good 6000 --total 6000
SLI: 1.00000  target: 0.995
error budget: 30 bad events allowed; used 0 (0.0%); remaining 30
policy: normal delivery
```

### 2. api-availability, read path 200 req/s peak, 5 min (local/synthetic)
```
$ python3 .claude/skills/medilens-sre-operations/scripts/error_budget.py --slo 0.995 --good 49231 --total 49231
SLI: 1.00000  target: 0.995
error budget: 246 bad events allowed; used 0 (0.0%); remaining 246
policy: normal delivery
```

### 3. api-latency, lower bound from p99 (local/synthetic)
```
$ python3 .claude/skills/medilens-sre-operations/scripts/error_budget.py --slo 0.95 --good 5940 --total 6000
SLI: 0.99000  target: 0.95
error budget: 300 bad events allowed; used 60 (20.0%); remaining 240
policy: normal delivery
```
The 60 "bad" events here are an artefact of using a lower bound. Read this as "at most 20% used", not as a measurement.

### 4. Burn rate, short window with no errors (local/synthetic)
```
$ python3 .claude/skills/medilens-sre-operations/scripts/error_budget.py --slo 0.995 --burn --bad-rate 0
burn rate: 0.0x  (allowed error ratio 0.0050)
at this rate the 30-day budget is gone in inf h
ok
```

Not run: `--elapsed-days`. A single 2-minute local run is not a 30-day window, so a projection would be meaningless.

## Not measured (no data, so no number)

| SLO | Status | Why |
| --- | --- | --- |
| api-availability (production) | No data | No production traffic. The ALB metrics do not exist yet. |
| api-latency (production) | No data | Local latency only; no ALB `TargetResponseTime`. |
| document-processing (NFR-04) | Not measured | OCR, worker, SQS and Bedrock are not run locally. |
| pipeline-durability (NFR-06) | Not measured | No DLQ in local stack. |
| worker-capacity | Not measured | No ECS tasks locally. |

Other gaps: the NFR-03 peak target (200 req/s) was not served locally (164 req/s, one uvicorn process, shared CPU with the k6 generator). This is capacity, not an SLO breach, and the perf report says it does not show the deployed limit.

## Decision

**Policy status: cannot be applied.** The error budget policy in `slo.md` needs a real 30-day
production SLI. The script's `policy: normal delivery` lines above are outputs for the synthetic
inputs and are **not** a decision for production.

- Decision recorded: **no budget freeze, no reliability reprioritisation is triggered by this review**, because there is no production budget to exhaust. Delivery continues on the normal plan.
- Budgets for all five SLOs are **unknown** until production data exists.
- First real review: **launch + 7 days** (then weekly, see template). The first monthly report uses `.claude/skills/medilens-sre-operations/assets/monthly-ops-report.md`.
- Pre-condition for the first real review: ALB, SQS and ECS metrics are flowing from the staging or prod stack, and the `slo.md` alarms exist (they are in `infra/terraform/modules/observability`).
- Staging k6 runs listed as "Pending" in `perf-report.md` are needed before any pre-launch capacity claim. They are not SLO evidence.

## Template for future weekly reviews

Copy this table each week. Use production values only. Use the script command shown in the last column.

| Week ending | SLO | Window (days) | Good | Total | SLI | Budget used | Remaining | Policy (script) | Decision and action | Command |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| YYYY-MM-DD | api-availability | | | | | | | | | `error_budget.py --slo 0.995 --good <G> --total <T> --elapsed-days <E>` |
| YYYY-MM-DD | api-latency | | | | | | | | | `error_budget.py --slo 0.95 --good <G> --total <T> --elapsed-days <E>` |
| YYYY-MM-DD | document-processing | | | | | | | | | `error_budget.py --slo 0.95 --good <G> --total <T> --elapsed-days <E>` |
| YYYY-MM-DD | pipeline-durability | | | | | | | | | `error_budget.py --slo 1.0 --good <G> --total <T>` (0 loss target: any DLQ message is a ticket, not a budget) |
| YYYY-MM-DD | worker-capacity | | | | | | | | | `error_budget.py --slo 0.995 --good <G> --total <T> --elapsed-days <E>` |

Rules for filling it in:
- `--slo 1.0` gives a zero budget. The script then reports `used 0%` and `policy: normal delivery` even when bad events exist, and `--burn` raises `ZeroDivisionError`. For pipeline-durability, record the DLQ count and open a ticket instead; do not use the script for it.
- Policy in the table comes from the `slo.md` error budget policy: `< 50% used` normal delivery, `50-100%` reliability first, `>= 100%` freeze normal changes and record it in the weekly status.
- Burn rate (`--burn --bad-rate <r>`) is recorded only when a burn alarm fires. Page at 14.4x (1 h/5 min) or 6x (6 h/30 min), ticket at 1x.
- Never put PHI, user ids or document content into this table. Use counts and ratios only.
