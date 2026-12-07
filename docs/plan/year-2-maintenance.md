# Year-2 maintenance plan (S26-T256)

| Field | Value |
| --- | --- |
| Status | DRAFT for owner review. Documents only; nothing here is scheduled, applied or signed |
| Owner | medilens-product-manager with medilens-sre-operations |
| Basis | Plan section 20 (`project-plan.en.md`), generic calendar `.claude/skills/medilens-sre-operations/references/maintenance-calendar.md`, SLOs `docs/operations/slo.md`, change rules `.claude/skills/medilens-sre-operations/references/change-management.md` |
| Companion | [Year-2 roadmap draft](year-2-roadmap.md) |

## 0. Reality check
The system has not run in production: Terraform was never planned or applied, and no beta, launch or hypercare took place (handover in `docs/operations/autopilot-state.md`, Run 7 and 8 "Honest gaps"). Every recurring task below is therefore a **plan to start when the matching component goes live**, not a record of work done. Anything with a cost or a number that nobody measured is marked **VERIFY**.

Solo-owner caveat (risk R03, `docs/project/risk-register.md`): the owner holds most roles. The calendar is deliberately small; if time is short, cut from the bottom of each section, never the daily alarms or backup verification.

## 1. Calendar
"Evidence" is where a reviewer would look to confirm the task happened.

### 1.1 Daily
| Task | Role | Mode | Evidence |
| --- | --- | --- | --- |
| Backup verification result, cron heartbeats, cost anomaly check | sre | automatic, alarm on failure | Alarms green; `docs/runbooks/ai-cost-daily-budget.md` for the cost alarm |
| Nightly AI eval on the golden set | ai-ml | automatic | CI/eval artefact (F1 for golden-v2/v3 is still a gap: needs real predictions) |
| Data quality run | data | automatic | dbt test results (`data/dbt`) |
| SLO dashboard, new Sentry issues, DLQ, GuardDuty findings (10 min) | sre | manual | Daily note; `docs/runbooks/dlq-not-empty.md` |
| Audit-log integrity job | sre / security | automatic | `docs/runbooks/audit-integrity.md` |

### 1.2 Weekly
| Task | Role | Evidence |
| --- | --- | --- |
| Merge Renovate dependency PRs (patch/minor, CI green); major upgrades go to section 1.5 | devops | Changelog |
| Bug triage and support-ticket review | qa / support | Backlog |
| Weekly AI drift job and correction-rate review | mlops / ai-ml | `docs/mlops/drift.md`, `ml/drift/` |
| Cost review (AWS, AI per document, GPU if enabled) | devops / mlops | `docs/mlops/cost-dashboard.md` |
| Maintenance block, 2 h: small tech debt, runbook updates | all | Tickets |

### 1.3 Monthly
| Task | Role | Evidence |
| --- | --- | --- |
| Rebuild and patch base images; Trivy scan | devops | Image digests, scan report |
| Rotate secrets that do not rotate automatically (include `MARTS_PSEUDO_SALT` and `DONATION_HMAC_KEY` once deployed) | security | Rotation log |
| IAM Access Analyzer review | security | Findings list |
| Retention cleanup report | data | Report |
| SLO and error-budget report; freeze decision if a budget is exhausted | sre | Monthly ops report (format of `docs/operations/error-budget-review-1.md`) |
| Capacity check (RDS storage, queue depth, Fargate sizing) | sre | Monthly ops report |
| Medical content due for re-review | qc / CSO | Review list (20 KnowledgeArticles still await CSO approval) |
| Model supply-chain check of registered models (source, hash, licence) | mlops / security | `docs/mlops/model-supply-chain.md`, `tools/model_supply_chain.py` |
| Support and safety-report trend; any S1/S2 goes to the CSO | support / CSO | Triage log |

### 1.4 Quarterly
| Task | Role | Evidence |
| --- | --- | --- |
| DR drill: RDS point-in-time restore and S3 restore into an isolated account; record real RPO/RTO | sre | `docs/runbooks/dr-drill.md`; `docs/operations/dr-drill-1.md` is the template for the next record |
| Access review (IAM, break-glass grants, annotator access) | security | Review record |
| Incident tabletop | sre / security | `docs/security/tabletop-public-phi-bucket.md` as the pattern |
| Model and provider bake-off on the golden sets, with cost per document | ai-ml / mlops | Bake-off harness not merged yet (S24-T234); attach its report once it exists |
| Self-host vs API break-even refresh with measured inputs | mlops | `docs/mlops/break-even.md`, `tools/finops/` |
| Licence and dataset review: licence register, DUA expiry, consent-withdrawal queue | data-curator / regulatory | `data/license-register.csv`, `docs/gates/G1-D.md` |
| Staging load test and capacity review | sre / qa | k6 report (never run so far) |
| Threat-model refresh, including CT | security | `docs/security/threat-model.md`, `docs/security/threat-model-ct.md` |
| Well-Architected review | architect | Report in `docs/architecture` |
| Cost review against the budget lines in section 4 | devops / pm | Quarterly note |
| Risk register review | pm | `docs/project/risk-register.md` |

### 1.5 Every 6 months and yearly
| Cadence | Task | Role |
| --- | --- | --- |
| 6 months | Self-run pentest against ASVS L2 (scope for CT and import in `docs/security/pentest-scope-v2.md`) | security |
| 6 months | DPIA, overseas-transfer assessment and privacy-notice review | regulatory / DPO |
| Yearly | Major upgrades (PostgreSQL, Python, Node, Next.js) as ADR plus Normal change | all |
| Yearly | KMS rotation check, domain and certificate renewal check | devops / security |
| Yearly | Architecture and roadmap review; AI Impact Assessment review (`regulatory/ai-impact-assessment.md`) | architect / pm / regulatory |
| Yearly | Re-run the regulatory decision when intended use changes (CT: `regulatory/RDR-002.md`) | regulatory |

## 2. Ownership by role
Skill names are in `docs/agents/skill-catalog.md`. A human signs anything in the last column.

| Area | Accountable | Support | Human gate |
| --- | --- | --- | --- |
| Alarms, SLO review, on-call, incidents | sre-operations | devops | on-call owner (`docs/operations/oncall.md`) |
| Patching, images, Terraform, deploys | cloud-devops | sre, security | approval on CI deploy |
| Backup and DR drills | sre-operations | devops, backend | owner reviews drill record |
| Dependency and vulnerability triage | security | devops | owner for any exception |
| Model and prompt changes, bake-off, drift | mlops / ai-ml | data-curator, CSO | CSO and ML owner for promotion |
| Licence, dataset, donation consent review | data-curator | regulatory | DPO, REG |
| Medical content review | qc | clinical-safety | CSO |
| Access review, pentest, threat model | security | architect | owner |
| Cost review | cloud-devops | mlops, pm | owner |
| Support SLA, feedback to backlog | support-success | pm | none |
| Roadmap and risk register | product-manager | all | owner |

## 3. SLOs and their review
Targets come from `docs/operations/slo.md` (30-day window): api-availability 99.5%, api-latency p95 <= 300 ms, document-processing 95% within 2 min, pipeline-durability zero loss, worker-capacity 99.5%. The generic catalog adds AI gateway availability, AI cost guardrail and CT processing (v2). AI gateway availability and AI cost guardrail are alarmed in Terraform, not applied (R17-20, `docs/operations/slo.md`); CT processing is not alarmed yet.

- **Monthly:** error-budget report. If a budget is exhausted, freeze Normal changes (plan 20.2) until it recovers.
- **Quarterly:** ask whether each target still fits the real user count. Targets change by PR and a decision-log entry, only with measured data. This plan changes no target.
- **Metrics without data:** the app-side metrics (EMF) and the `viewer.opened` consumer are not verified in a deployed environment. Verify in staging first, or the first reviews will have nothing to read.

## 4. Budget lines
No figure here is a quote or a measurement. Each cell is VERIFY until the first real invoice, or a dated provider price page, is attached. Reference only: the plan's own targets (NFR-15: at most 100 USD per month at 100 MAU; AI at most 0.10 USD per document; LLM about 5 to 30 USD per month).

| Line | Basis | Amount | Note |
| --- | --- | --- | --- |
| AWS base (ECS, RDS, ALB, NAT or endpoints, S3, logs) | NFR-15, plan section 15 | VERIFY | Terraform never applied; the first plan gives a real estimate |
| LLM tokens (Bedrock) | `docs/mlops/cost-dashboard.md`, daily budget alarm | VERIFY | Daily budget default in Terraform is a placeholder |
| OCR providers | plan section 15 | VERIFY | Depends on tier mix |
| GPU for segmentation (CT) | `docs/mlops/gpu-serving.md` | VERIFY | Module is `enabled=false`; ap-southeast-1 price and availability unconfirmed |
| Self-hosted LLM | `docs/mlops/break-even.md` | VERIFY | Only if the refreshed break-even supports it |
| Observability (Sentry, log retention) | plan section 20 | VERIFY | |
| External pentest or review | `docs/security/pentest-scope-v2.md` | VERIFY | Self-run is the default; external is an owner decision |
| Annotators and clinical reviewers (stipend) | `data/annotation-guide.md` | VERIFY | Depends on partner and legal terms |
| Domain, certificates, tooling licences | none | VERIFY | |
| Contingency | plan buffer | VERIFY | Owner sets the percentage |

AWS Budgets alerts at 50/80/100% and daily Cost Anomaly Detection are specified in plan section 20; deploying them is an owner action.

## 5. Change and emergency rules
Unchanged from plan 20.2: Standard (Renovate patch, CI-passed feature), Normal (migration, model or prompt change, new Unit, IAM change; short RFC in the PR), Emergency (critical vulnerability, SEV1; RFC within 24 h). CT features and any new flag stay OFF in production until the matching gate is signed. A model or prompt promotion also follows the shadow and canary steps in `docs/runbooks/canary-release-v1.5.md` and needs a CSO check on wording.

## 6. Open dependencies before this calendar can run
1. Terraform plan and apply for the first environment (human, CI with approval).
2. Deployed EMF metrics, AppConfig reader and agent, alarm routing to the SNS topic.
3. On-call owner named and an alert test done (`docs/operations/oncall.md`).
4. Renovate and the Trivy image scan enabled in CI (workflow files are owner-only).
5. A decision on Object Lock retention for the audit anchor bucket (irreversible; 400 days was proposed).
