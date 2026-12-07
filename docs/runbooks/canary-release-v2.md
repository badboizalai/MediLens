# Runbook: v2 (CT) canary release plan

| Field | Value |
| --- | --- |
| Applies to | v2 CT release (`medilens-prod-api`, worker, web, GPU worker). Delta on top of `canary-release-v1.md` and `canary-release-v1.5.md`; deploy mechanics are not repeated |
| Owner role | medilens-sre-operations (executes); medilens-medical-imaging-engineer (`ct_enabled`); medilens-frontend-engineer (`ct_viewer_enabled`); medilens-qc-release-gatekeeper (GO evidence); medilens-product-manager (cohorts) |
| Release manager | `<release-manager>` (blank) |
| On-call SRE | `<oncall-sre>` (blank) |
| Approver (GO/NO-GO) | `<approver>` (blank; a human decides, see `docs/gates/go-no-go-v1.md` for the v1 form) |
| Rollback | `docs/runbooks/rollback.md`; flag-off first (below) |
| Status | **DRAFT. PLAN ONLY.** Nothing here records a result or says any gate is passed. GO/NO-GO is a human decision |

## 1. Preconditions: ALL are blocking and NONE is done today
No stage starts until a human has signed every row. AI prepares evidence and never signs (RULES A3). Statuses are taken from the gate packs on `main`, which stay the source of truth.

| # | Precondition | Evidence pack | Signer (human) | State today |
| --- | --- | --- | --- | --- |
| 1 | G0-R (CT): RDR-002 approved, BR-042 confirmed | `docs/gates/G0-R-CT.md` | REG + CSO | BLOCKING: not signed (pack says NOT READY) |
| 2 | G1-D re-run (r2) covering CT datasets and licences | `docs/gates/G1-D.md` | Data curator + REG | BLOCKING: not signed for CT |
| 3 | G2-CS for CT: Clinical Safety Case incl. CT hazards, display review | `docs/gates/G2-CS.md`, `safety/reviews/ct-display-review-kit.md` | CSO | BLOCKING: not signed for CT |
| 4 | CT clinical validation with clinicians (protocol and kit) | `safety/validation/` (kit for v1 content; no CT protocol on main, planned) | CSO + clinicians | BLOCKING: not run |
| 5 | G3-P delta pentest: scope v2 executed, criticals/highs closed | `docs/gates/G3-P.md`, `docs/security/pentest-scope-v2.md`, `docs/security/threat-model-ct.md` | Security + external tester | BLOCKING: not run / not signed |
| 6 | GPU module enabled in prod through CI with approval (not from a laptop) | `infra/terraform/modules/gpu-worker`, `docs/mlops/gpu-serving.md` | Cloud-devops + approver | BLOCKING: module not applied in prod |
| 7 | ADR-0007 (imaging storage) accepted | `docs/architecture/adr/0007-imaging-storage.md` | Architect + human | BLOCKING if still Proposed |
| 8 | DR drill 2 evidence reviewed | `docs/runbooks/dr-drill-2.md` | SRE | Kit only; no drill result recorded |
| 9 | GPU load test run on staging | `tests/load/gpu-pipeline/README.md` (SLO values there are placeholders) | SRE + mlops | Not run; confirm the p95 SLO (section 4) |
| 10 | CT purge plan written and rehearsed | planned: `docs/runbooks/ct-purge.md` (does not exist yet) | Privacy officer + SRE | BLOCKING: not written |
| 11 | CT alarms exist (GPU queue age, ct_intake rejects, GPU cost) with runbook links | planned; see section 4 gaps | Cloud-devops | BLOCKING: not built |

## 2. Flags and order
Flags exist in `infra/terraform/envs/prod/appconfig.tf`, both default **off**: `ct_enabled` (owner imaging engineer; API `ct_enabled`, worker `WORKER_CT_ENABLED`) and `ct_viewer_enabled` (owner frontend; web reads it at runtime via `GET /v1/flags`). The API reads AppConfig via `medilens.core.flags.flag_enabled` (60 s cache, error means settings default, i.e. off). See `docs/operations/feature-flags.md` and `infra/terraform/modules/appconfig/README.md`. The viewer is toggled by flipping the AppConfig flag; no redeploy, allow the API cache TTL (60 s) to pass.

Order, one flag per step, never during a CodeDeploy canary:
1. Worker (`WORKER_CT_ENABLED` via `ct_enabled`): intake and GPU pipeline run; nothing user-visible.
2. API (`ct_enabled`): upload and status endpoints open for cohort users.
3. Viewer (`ct_viewer_enabled`): users see slices and the mesh.

Turn off in the reverse order (viewer, api, worker). Each flip is an AppConfig deployment (`medilens-prod-linear-10m`), then 30 min hold.

## 3. Cohorts and stages
Population is opted-in beta users only (invite-only stays on, `beta_invite_only`). Percentages are of that cohort. Synthetic/test accounts only in stage 0.

| Stage | Cohort | Min hold | Advance when |
| --- | --- | --- | --- |
| 0 | Internal staff, synthetic series only | 48 h | All section 4 thresholds clean; imaging engineer and CSO see no safety issue |
| 1 | 1% of opted-in beta | 72 h | Same, and at least `<N>` real series processed (N set by approver) |
| 2 | 5% | 72 h | Same |
| 3 | 25% | 7 days | Same, plus cost per study within budget |
| 4 | 100% of opted-in beta | 7 days watch, then hand to `launch-watch-48h.md` pattern | Approver records GO for wider availability separately |

Each advance is a separate human GO recorded in section 8. Pause at any stage is allowed without a reason.

## 4. Metrics and abort thresholds (per stage)
Existing alarms are from v1 and v1.5 runbooks. Thresholds marked PROPOSED are placeholders to confirm with SRE and mlops. Stage 0 and 1 use the stricter column because volume is low (rates are noisy, so also use absolute counts).

| Signal | Source | Stages 0-1 abort | Stages 2-4 abort | Action |
| --- | --- | --- | --- | --- |
| API error rate and latency | `medilens-prod-alb-5xx-rate`, `-latency-p95`, `-api-availability-burn-fast/-slow` | any ALARM | any ALARM | flag off, then `rollback.md` |
| Worker job failures | `medilens-prod-jobs-dlq-not-empty`, `-queue-oldest-message-age` | any CT message in DLQ | DLQ not empty over 30 min | `ct_enabled` off; `dlq-not-empty.md` |
| `ct_intake` rejection mix (reason codes `ct_*`, `deid_*`, `raw_key_missing`, `ct_invalid_series`) | worker logs (reason codes only). Dedicated metric/alarm: planned | rejects above 50% of uploads, or any unexpected new reason code (PROPOSED) | rejects above 30% over 24 h, or a single reason above 20% (PROPOSED) | pause stage; imaging engineer triages. Note: burned-in OCR may reject all slices until an engine is wired (`ct_intake.py` shortcut), so a high `deid_*` share is expected at stage 0 and must be understood before stage 1 |
| GPU queue age p95 vs SLO | segmentation queue age; SLO **not defined**: placeholder p95 end-to-end 30 min, cold start 8 min, depth 50 (`tests/load/gpu-pipeline/README.md`). Alarm: planned | above SLO for 2 consecutive hours (PROPOSED) | above SLO for 1 hour | `ct_viewer_enabled` and `ct_enabled` off in reverse order; check Spot interruption |
| GPU and AI cost per day | `GpuSeconds` EMF (`MediLens/GpuWorker`), Cost Explorer by module tag, `medilens-prod-ai-daily-budget` | above `<budget-USD/day>` (blank, approver sets) | same | `ct_enabled` off; `ai-cost-daily-budget.md`. GPU spend alarm is a follow-up per `gpu-serving.md` |
| Safety reports tied to CT (wrong position, misleading colour, diagnosis-like reading) | `docs/support/safety-feedback-triage.md`, in-app report | any one | any one | CSO decides; default is viewer off and stage paused. Any suggestion that MediLens detected or measured something is a BR-042 breach: treat as SEV2 |
| Privacy signals (raw DICOM in quarantine over 24 h, PHI in logs, unexpected access) | `docs/security/threat-model-ct.md` (C-07), IR plan `docs/security/IR-plan.md` | any | any | `ct_enabled` off, IR plan, purge plan (section 5) |
| AI drift (segmentation/extraction) | `docs/mlops/drift.md` weekly job | review at each stage end | same | mlops decides; no auto action |

Gaps to close before stage 0 (Normal change, cloud-devops with SRE): alarms for the CT rejection rate, GPU queue age and GPU daily cost, each with a runbook link checked by `tools/check_runbooks.py`.

## 5. Rollback
1. Symptom tied to CT: flip flags off in reverse order (viewer, api, worker) via AppConfig `stop-deployment` while running, or deploy the previous version. Verify within 5 min (API cache is 60 s).
2. Not fixed or not flag-bound: `docs/runbooks/rollback.md`. No Alembic downgrade on prod; schema is expand-only, the previous app ignores CT columns.
3. Flag off does not delete data. Run the CT purge plan (planned: `docs/runbooks/ct-purge.md`, plus quarantine lifecycle in `threat-model-ct.md` C-07) when a privacy signal is raised or a user asks for deletion; DSR path stays on and is not flagged.
4. Scale the GPU service to 0 (ASG min 0) if jobs are stuck; drain or DLQ-redrive only after the cause is known.
5. Open an incident; notes carry deployment and job ids only (no PHI, no DICOM tags).

## 6. Comms
- Internal: `<release-channel>` announces each stage start, GO, pause and rollback; on-call and support get the flag state table.
- Users: beta cohort gets a short notice that CT views are illustrative and not a diagnosis (BR-042 wording from the technical writer and CSO). No clinical claims, no accuracy claims.
- Support: `docs/support/safety-feedback-triage.md` for safety, privacy and deletion reports; support-success owns macros.
- Status page or wider announcement only after stage 4 and a separate human decision.

## 7. Success: "no rollback"
Per stage: no CodeDeploy rollback, no `rollback.md` run, no flag reverted for a defect, no SEV1/SEV2 tied to CT, no abort alarm in ALARM, no safety report left open, no raw DICOM kept past 24 h. Any failure is recorded as "rolled back".

## 8. Record (left empty; fill during the real release)
| Date | Release id / image tag | Stage / flag | Decision (GO / NO-GO / pause) | Decided by | Alarm states | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| | | | | | | |
