# Release readiness report v1 [S14-T139]

Date 2026-12-03, **re-run 2026-12-03 (R7-F7)** with coverage and i18n evidence from COV #189 (`docs/qa/coverage-v1.md`); gate run with `--today 2026-12-03`. Owner skill: medilens-qc-release-gatekeeper. Plan D139. **The AI recommends; the release decision is human (RULES A3).** Input: `docs/qa/release-metrics-v1.json`. Every value comes from a committed report or a command run for this task; a metric with no evidence is left out, so the script FAILS it (missing = FAIL). Nothing is estimated.

## Recommendation: NO-GO

`release_gate.py` returns NO-GO (exit 1): 12 of 21 checks FAIL (was 14), 10 of them blocking (was 11), none waived (`risk_acceptances` is empty). Still NO-GO: every blocking FAIL left needs a human, AWS or a real model (CSO, security, regulatory, UAT, Bedrock); no human gate was marked passed by this re-run. The failures are mostly missing evidence that only people, AWS or a real model can produce, not regressions.

## Gate output (exact)

```
$ python3 .claude/skills/medilens-qc-release-gatekeeper/scripts/release_gate.py docs/qa/release-metrics-v1.json --today 2026-12-03
Release 1.0.0-readiness-v1
  RG-01  PASS      No open S1
  RG-02  FAIL      No open S2  (blocking)
  RG-03  FAIL      MUST suites 100% pass  (blocking)
  RG-04  PASS      Coverage BE>=80% FE>=70%
  RG-05  PASS      Authz matrix 100%
  RG-06  FAIL      AI F1 per unit (>=0.80, drop<=1pt)  (blocking)
  RG-07  PASS      Guardrails block>=95% false<=10%
  RG-08  FAIL      Hallucination <=5%  (blocking)
  RG-09  PASS      API p95 <=300ms
  RG-10  PASS      A11y serious/critical = 0
  RG-11  FAIL      Security sign-off GO  (blocking)
  RG-12  FAIL      Medical content reviewed 100%  (blocking)
  RG-13  FAIL      DR drill <=120 days  (overridable with risk acceptance)
  RG-14  FAIL      Release notes + rollback plan  (blocking)
  RG-15  FAIL      Clinical Safety Case signed, 0 unacceptable residual risks (G2-CS)  (blocking)
  RG-16  PASS      Claims lint: 0 BLOCK findings
  RG-17  FAIL      Regulatory Decision Record current for this scope (G0-R)  (blocking)
  RG-18  PASS      External pentest clean when real data is in scope (G3-P)
  RG-19  FAIL      Data licence gate PASS for datasets/models in release (G1-D)  (blocking)
  RG-20  FAIL      AI cost within budget and escalation <=15%  (overridable with risk acceptance)
  RG-21  PASS      i18n check: 0 errors (VI/EN)
DECISION: NO-GO
```

## Summary table

PASS 9 / FAIL 12 (re-run; first run was 7 / 14). Merged-PR evidence is cited by path; evidence that exists only in an open PR is marked (open PR) and counts as unverified on main.

| RG | Status | Evidence (source of the value in the JSON) | Owner / next action |
| --- | --- | --- | --- |
| RG-01 | PASS | S1 open = 0, `docs/qa/regression-S11.md` (2026-10-24, stale: re-triage) | QA: refresh the defect count |
| RG-02 | FAIL | S2 open = 2 (upload polyglot hardening #67/#69; staging pipeline deploy gaps #68/#70), `regression-S11.md`. S3 7, S4 2 same source | backend (sandboxed decode); devops (Terraform apply is human) |
| RG-03 | FAIL | Not measured: unit suites green in S11 (API 221, worker 240+8 skipped, gateway 76, phi 16, web 108) but E2E chromium did not run (missing system libs), no MUST-tagged suite rate exists | QA: run E2E on a host with browser deps or CI; produce a MUST pass rate |
| RG-04 | PASS | Re-run: API line coverage 96% (2736 stmts, 119 missed, `uv run pytest apps/api --cov=medilens`, run for this task; 95% in coverage-v1); web 76.08% lines cited from `docs/qa/coverage-v1.md` (vitest v8, 113 tests, 2026-12-03, not re-run here). JSON: backend 0.96, frontend 0.7608. Caveat: API excludes top-level `tests/`; web total includes 0% config files | QA: keep `make coverage` in CI |
| RG-05 | PASS | 1.0: `apps/api/tests/authz` classifies every route (`test_every_route_is_classified`), `docs/qa/authz-matrix.md`; 0 gaps in S11 | QA: keep in CI |
| RG-06 | FAIL | No model F1 exists: `docs/ai/eval-report-v1.md` ("No LLM was called", F1 n/m). Mapper-only region accuracy 1.000 is not field F1 | AI-ML: real-model eval (needs Bedrock) |
| RG-07 | PASS (weak) | block 100/100, false block 0/30, rules level, synthetic: `tests/redteam/REPORT.md`, eval-report-v1. No live LLM | AI-ML: re-run with live model |
| RG-08 | FAIL | Hallucination not measured (eval-report-v1 row "out of scope") | AI-ML: RAG faithfulness eval |
| RG-09 | PASS (weak) | p95 162.82 ms = worst local run (200 req/s peak), 9.42 ms at 50 req/s: `docs/qa/perf-report.md` (#181, open PR). Local, one worker; says nothing about AWS | SRE/QA: rerun on staging |
| RG-10 | PASS | 0 serious/critical on 22 axe runs: `docs/qa/a11y-report.md` (#174). Open moderate: 1.4.11 contrast of `severity.mild` 2.87:1 and `reference` 2.80:1 | frontend + CSO/UX (token decision) |
| RG-11 | FAIL | No security GO. `docs/security/evidence-pack.md` is evidence only; DAST/fuzz `2026-12-dast-fuzz.md`: 0 High on local API only, Low findings fixed in #183 (open PR) | security-engineer sign-off (human) after staging DAST |
| RG-12 | FAIL | 0.0: all 20 KnowledgeArticles are `draft-pending-CSO` (`docs/gates/G2-CS.md` row 8) | CSO (human) |
| RG-13 | FAIL | `docs/operations/dr-drill-1.md` is a LOCAL rehearsal; no AWS drill run, so no days-ago value | SRE + devops (AWS, human) |
| RG-14 | FAIL | Rollback plan exists: `docs/runbooks/rollback.md` (+ `canary-release-v1.md`, KIT; rollback test NOT RUN) so `rollback_plan_ready` = true. User-facing v1.0 release-note drafts exist: `docs/release-notes/v1.0.vi.md` and `docs/release-notes/v1.0.en.md` (#209). Both are DRAFT, claims approval pending (regulatory), so `release_notes_ready` is left out; the gate needs approved notes | regulatory: claims approval of the v1.0 drafts; technical-writer: then mark notes ready |
| RG-15 | FAIL | G2-CS evidence pack says NOT READY (`docs/gates/G2-CS.md`: met 3, partial 10, human-only 12, not met 1); CSC is draft, unsigned | CSO (human) |
| RG-16 | PASS | `make governance` run for this task: BLOCK=0 REVIEW=0 PASS (LIC-012/013 WARNs only) | regulatory |
| RG-17 | FAIL | RDR-001 exists, but no current-for-this-scope confirmation recorded (`docs/gates/G0-R.md`); left out | regulatory (human) |
| RG-18 | PASS (vacuous) | `real_data` = false, so G3-P is not required. Pentest not run (`docs/security/pentest-RoE.md` UNSIGNED): recorded as `done:false`. Flips to FAIL the moment real data is in scope | security + human (vendor) |
| RG-19 | FAIL | No G1-D PASS recorded (`docs/gates/G1-D.md`); licence register has unclear rows LIC-012/013 | data-curator + regulatory |
| RG-20 | FAIL | No AI cost per document measured (no model run) | mlops after real-model run |
| RG-21 | PASS | `make i18n-check` run for this task: 325 keys VI/EN, RESULT: PASS, 2 WARN (placeholder-only strings `upload.size`, `viewer.item`); `i18n_errors` = 0. `docs/qa/coverage-v1.md` | technical-writer: keep in CI |

## Other evidence read (not a gate field)

- Load (#181, open PR, local): NFR-02 PASS; NFR-03 sustained 50 req/s PASS; **NFR-03 peak 200 req/s FAIL** (164 req/s served, 0 errors); **NFR-04 NOT MEASURED** (API stage only, no worker/OCR/LLM).
- DAST/fuzz: 0 High; Low contract drift and CORP header, fixes in #183 (open).
- Fairness report: synthetic only.

## Open defects

| Defect | Severity (QA proposal) | State |
| --- | --- | --- |
| PDF active-content regex evadable, polyglot JPEG+ZIP / %PDF+HTML pass validation (#67, #69) | S2 | open |
| Staging cannot run the pipeline end to end (#68, #70) | S2 | open, human deploy action |
| 7 S3 and 2 S4 items | S3/S4 | open, list in `regression-S11.md` |
| a11y 1.4.11 contrast (mild, reference) | moderate | open, CSO/UX decision |
| BUG-17 (Medium, in progress per task brief) | not in repo docs | unverified here: no tracker entry found in `docs/` or `gh issue list`; the JSON counts do not include it |

The defect counts date from 2026-10-24 and later fixes were not re-triaged, so they may be overstated. Acceptance "0 S1/S2" is not met.

## Human-only blockers

1. G2-CS: CSO sign-off of the Clinical Safety Case and hazard log, clinical validation with kappa (D122), usability N>=15 (D123), KnowledgeArticle approval, CSO not yet recruited.
2. G3-P: external pentest (RoE unsigned, not run). Required before any real data.
3. UAT (D135): kit only, not run; pass rate >= 90% needs 3-5 users (`docs/qa/uat.md`).
4. Real-model evaluation: F1 per unit, hallucination, ECE, cost per document (needs Bedrock access).
5. AWS: deploy to staging (Terraform apply), staging DAST and load, the AWS DR drill, security sign-off.
6. Regulatory: confirm RDR-001 current for this scope, G1-D licence decision.

## Shortest path to GO

1. Agent work: land #181 and #183; wire coverage and an i18n check into CI (tooling done in #189, CI wiring not verified); get regulatory claims approval for the v1.0 release-note drafts (rollback plan done); fix S2 upload hardening; re-triage defects; run E2E where browsers work (clears RG-03/04/14/21 and RG-02 part).
2. Human/AWS: staging deploy, then DAST, load (NFR-03 peak, NFR-04), DR drill (RG-09/13, S2 deploy gap).
3. Real-model eval on the golden set (RG-06/08/20).
4. CSO: sign CSC and content (RG-12/15); regulatory: RDR and G1-D (RG-17/19).
5. Security sign-off and pentest (RG-11/18), then UAT. Then re-run this script on real values.

Realistic order: items 2-5 are blocked on people and AWS access, so GO is not possible in this sprint.
