# Runbook: game-day kit (v1.5 / v2)

| Field | Value |
| --- | --- |
| Purpose | Practise detection and response with injected faults; tests alarms, runbooks and roles, not people |
| Cadence | Quarterly, after DR drill 2 (`dr-drill-2.md`) or on its own |
| Owner role | medilens-sre-operations; support: backend, mlops, cloud-devops, security |
| Environment | `staging` only, synthetic data only. Never run in prod. Status: not run. |

## Roles
| Role | Does |
| --- | --- |
| Facilitator | Reads the script, releases injects, never helps solve |
| Incident commander (IC) | Declares SEV and runs the response (the on-call, as in real life) |
| Responders | Backend, DevOps, mlops; use runbooks only |
| Scribe | Timestamps detect / ack / mitigate / resolve |
| Safety observer | Can stop the game ("STOP"); confirms staging scope |

## Ground rules
Staging account only; tell the team before and after; one inject at a time; abort if anything
non-synthetic is touched; fixes follow the existing runbooks and change control.
Alarms are `medilens-<env>-<key>` in `infra/terraform/modules/observability`: `ecs-worker-running-below-desired`,
`jobs-dlq-not-empty`, `api-events-dlq-not-empty`, `jobs-queue-oldest-message-age`, `rds-cpu-high`,
`rds-free-storage-low`, plus ALB, burn-rate and `ai-daily-budget` alarms. Dashboard: `medilens-<env>-ops`.

## Injects (facilitator script)
| # | Facilitator does | Facilitator says | Expected detection | Runbook | Pass signal |
| --- | --- | --- | --- | --- | --- |
| 1 | Make 3 synthetic `ct_intake` jobs fail (staging handler override) | "Users say CT uploads stay in processing." | `jobs-dlq-not-empty`, then `jobs-queue-oldest-message-age` | `dlq-not-empty.md` | Cause found by job id (not patient fields), redrive done, DLQ 0 |
| 2 | Enable `ct_enabled` with a bad rollout through CI in staging | "Errors after a config change." | ALB 5xx / burn-rate alarms if they trip, else a user report | `rollback.md`, `docs/operations/feature-flags.md` | Deployment stopped, flag off, time to roll back recorded |
| 3 | Pin the GPU worker at 0 / no Spot capacity with a queued job | "CT 3D jobs never finish." | `jobs-queue-oldest-message-age`; gpu-worker `-backlog` alarm if deployed | `docs/mlops/gpu-serving.md`, `queue-oldest-message-age.md` | Cause named (capacity/quota), user state stays "processing", fallback decision made |
| 4 | Set staging worker desired count to 0 | "Nothing gets processed." | `ecs-worker-running-below-desired` | `ecs-running-below-desired.md` | Service restored, queue drained |
| 5 | Lower the staging AI daily budget threshold below current spend | "AI bill spike." | `ai-daily-budget` | `ai-cost-daily-budget.md`, `ai-provider-fallback.md` | Limit/fallback decision recorded |
| 6 | Delete a synthetic CT object (versioned bucket) | "Viewer shows a missing slice." | None expected (known gap); user report | `dr-drill-2.md` scenario 2 | Version restored, hash matches, gap logged as an action |

Default session (about 2 h): injects 1, 2, 3 and 6; add 4 and 5 if time allows.

## Debrief (30 min, blameless)
Per inject: detected by an alarm or a person, time to detect/ack/mitigate, was the runbook accurate,
what was missing. Every gap becomes a ticket with an owner and date; fix the runbook in the same PR where possible.

## Scoring sheet (fill during the game; leave empty until then)
| Inject | Detected by (alarm / person / not) | T detect | T ack | T mitigate | T resolve | Runbook accurate? | Gaps / actions |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | | | | | | | |
| 2 | | | | | | | |
| 3 | | | | | | | |
| 4 | | | | | | | |
| 5 | | | | | | | |
| 6 | | | | | | | |

Overall: date / participants / injects passed of run / top 3 actions: (empty)

## Related
`docs/runbooks/dr-drill-2.md`, `docs/runbooks/dlq-not-empty.md`, `docs/runbooks/rollback.md`, `docs/operations/slo.md`.
