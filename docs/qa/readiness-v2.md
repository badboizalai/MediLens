# Release readiness review v2 (CT) [S25-T248]

Date 2026-12-04. Branch cut from `origin/main` @ `f7069bc`. Owner skill: medilens-qc-release-gatekeeper. Inputs from security, clinical-safety, regulatory, SRE and QA documents on `main`. **The AI recommends; the release decision is human (RULES A3).** This review signs no gate, marks no human gate as passed, and records no human result. A metric with no evidence is left out of the gate input, so the script FAILS it (missing = FAIL). Nothing is estimated. Format follows [readiness-v1.md](readiness-v1.md).

## Verdict: NOT READY (NO-GO)

v2 (CT) is not ready for users. Reasons:

1. **None of the human gates CT needs has been signed.** G0-R (CT), G1-D round 2, G2-CS for CT, the G3-P delta pentest, the CT clinical validation, the CT display review, the CT usability test, the DPIA/OTIA amendment for CT, and acceptance of ADR-0007 are all open (section 2).
2. **`release_gate.py` returns NO-GO**: 16 of 21 checks FAIL, 11 of them blocking, none waived (section 1).
3. **Open engineering conditions for real CT**: CT-O01 (defacing) and CT-O03 (DSR across imaging stores) are Open in the CT threat model. The malware scanner is a stub. Strict de-identification still returns `OCR_NOT_CHECKED`. The AppConfig sidecar and the GPU worker are not deployed. Cornerstone3D is deferred. The VI/EN i18n check fails on one CT key.
4. **The operations activities have not run.** The v2 canary, DR drill 2 and post-release watch are plans or kits only. v1.0 itself has not launched (G4, G5-H), and G5 (v1.5) is NOT READY.

What is green: the automated regression on `main` (PR #319 pending, numbers below). CT code paths exist behind flags, and every flag is off by default.

Status vocabulary in this file: `PASS` (evidence on `main` supports the row, no human approval implied), `FAIL` (a check ran and failed), `NOT RUN` (an engineering activity with no v2 evidence yet), `HUMAN-PENDING` (only a named person can close it, and nothing is recorded). A human gate is never `PASS` here.

## 1. Release gate script (RG-01..RG-21)

No `docs/qa/release-metrics-v2.json` is on `main`, and this task may only add this file. So the input was built in a scratch file from the sourced values below and is reproduced here in full. Every field has a source. Every field without v2 evidence was left out.

```json
{
  "release": "2.0.0-ct-readiness-v2",
  "open_defects": {"S1": 0, "S2": 0, "S3": 0, "S4": 0},
  "authz_matrix_coverage": 1.0,
  "i18n_errors": 1,
  "claims_lint_block": 0,
  "medical_content_reviewed_ratio": 0.0,
  "clinical_safety": {"safety_case_signed": false},
  "regulatory": {"rdr_current": false},
  "real_data": false,
  "pentest": {"done": false},
  "risk_acceptances": []
}
```

```
$ python3 .claude/skills/medilens-qc-release-gatekeeper/scripts/release_gate.py release-metrics-v2.json --today 2026-12-04
Release 2.0.0-ct-readiness-v2
  RG-01  PASS      No open S1
  RG-02  PASS      No open S2
  RG-03  FAIL      MUST suites 100% pass  (blocking)
  RG-04  FAIL      Coverage BE>=80% FE>=70%  (overridable with risk acceptance)
  RG-05  PASS      Authz matrix 100%
  RG-06  FAIL      AI F1 per unit (>=0.80, drop<=1pt)  (blocking)
  RG-07  FAIL      Guardrails block>=95% false<=10%  (blocking)
  RG-08  FAIL      Hallucination <=5%  (blocking)
  RG-09  FAIL      API p95 <=300ms  (overridable with risk acceptance)
  RG-10  FAIL      A11y serious/critical = 0  (overridable with risk acceptance)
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
  RG-21  FAIL      i18n check: 0 errors (VI/EN)  (blocking)
DECISION: NO-GO   (exit 1)
```

| RG | Status here | Evidence | Owner / next action |
| --- | --- | --- | --- |
| RG-01 | PASS | S1 = 0 in `docs/qa/regression-v2.md` (PR #319 pending), run on `90996d1`. The v1 S2 items #67-#70 are merged | QA: re-triage when #319 merges |
| RG-02 | PASS | S2 = 0, same source (PR #319 pending). Only automated suites ran | QA |
| RG-03 | NOT RUN | No MUST-tagged pass rate. Playwright e2e was not run in regression-v2 (PR #319 pending) | QA: run e2e incl. the CT viewer in CI or on a browser host |
| RG-04 | NOT RUN | No v2 coverage run. The last run is v1, in [coverage-v1.md](coverage-v1.md) | QA: `make coverage` on `main` |
| RG-05 | PASS | `apps/api/tests/authz` route classification passed inside the green pytest run (PR #319 pending). CT finding and FHIR rows in [authz-matrix.md](authz-matrix.md) (#312) | QA: keep in CI |
| RG-06 | NOT RUN | No model predictions exist. CT report extraction has a prompt and a synthetic golden set only (#285) | AI-ML: real-model eval (Bedrock) |
| RG-07 | NOT RUN | No v2 guardrail run. v1 was rules-level only ([readiness-v1.md](readiness-v1.md)) | AI-ML |
| RG-08 | NOT RUN | Hallucination not measured | AI-ML |
| RG-09 | NOT RUN | No v2 load run on staging. [perf-report.md](perf-report.md) is v1 and local. The GPU pipeline load script ([tests/load/gpu-pipeline](../../tests/load/gpu-pipeline/README.md), #299) runs against a local stub only | SRE / QA on staging |
| RG-10 | NOT RUN | No axe run on the CT viewer. [a11y-report.md](a11y-report.md) is v1. Its row 5 contrast issue is carried | QA + frontend |
| RG-11 | HUMAN-PENDING | No v2 security sign-off. There is no CT security review in `docs/security/reviews/`. [threat-model-ct.md](../security/threat-model-ct.md) is "proceed with conditions" | security lead (human) |
| RG-12 | HUMAN-PENDING | 0.0: 20/20 KnowledgeArticles in `content/articles/` are still `draft-pending-CSO`. The CT guide ([ct-viewer.en.md](../user-guide/ct-viewer.en.md) / [vi](../user-guide/ct-viewer.vi.md)) and [kb-v2.md](../support/kb-v2.md) are DRAFT and wait for CSO review | CSO (human) |
| RG-13 | NOT RUN | [dr-drill-2.md](../runbooks/dr-drill-2.md): "Not run". No AWS drill exists for v1 either | SRE + devops (AWS, human) |
| RG-14 | NOT RUN | No v2 release notes in `docs/release-notes/`. Rollback is flag-off ([canary-release-v2.md](../runbooks/canary-release-v2.md), DRAFT, PLAN ONLY), but the AppConfig sidecar is not deployed | technical-writer, then REG approval; SRE |
| RG-15 | HUMAN-PENDING | G2-CS NOT READY ([G2-CS.md](../gates/G2-CS.md)). CT hazards HZ-028..HZ-037: 10/10 rows `draft-pending-CSO` ([hazard-log-ct-draft.csv](../../safety/hazard-log-ct-draft.csv)) | CSO (human) |
| RG-16 | PASS | `make governance` run for this task: claims lint `BLOCK=0 REVIEW=3 -> PASS`. The 3 REVIEW hits are BR-042 disclaimer strings in the UX spec and the CT mesh copy | REG: glance at the REVIEW items |
| RG-17 | HUMAN-PENDING | [RDR-002](../../regulatory/RDR-002.md) is an unsigned draft, proposal "Undetermined - seek advice". [G0-R-CT.md](../gates/G0-R-CT.md) is NOT READY | REG / legal counsel + CSO |
| RG-18 | PASS (vacuous) | `real_data` = false, so G3-P is not required by the script. It fails the moment real CT is in scope. The pentest has not run ([G3-P.md](../gates/G3-P.md); [pentest-scope-v2.md](../security/pentest-scope-v2.md) is DRAFT and unsigned) | security + vendor (human) |
| RG-19 | HUMAN-PENDING | [G1-D.md](../gates/G1-D.md) round 1 is unsigned. [G1-D-r2.md](../../data/G1-D-r2.md) is NOT READY. LIC-014..LIC-017 are unclear (governance WARNs this run). TotalSegmentator weights (LIC-015) are not in [models.toml](../../ml/registry/models.toml) | data-curator + REG |
| RG-20 | NOT RUN | No AI or GPU cost per document measured. [gpu-serving.md](../mlops/gpu-serving.md) is design only | MLOps after a real run |
| RG-21 | FAIL | `make i18n-check` run for this task: `ERROR placeholder mismatch ctMesh.unknown: ['n'] vs ['are', 'is', 'n']`, `RESULT: FAIL`. EN uses ICU plural branches. This is probably a checker limit, not a missing translation, but the gate counts it | technical-writer: fix the checker for ICU plurals or align the message |

Counts by status here: PASS 5 (one vacuous), FAIL 1, NOT RUN 10, HUMAN-PENDING 5.

## 2. CT-specific criteria (beyond RG-xx)

| # | Criterion | Evidence | Status | Owner |
| --- | --- | --- | --- | --- |
| C1 | G0-R (CT): RDR-002 signed, BR-042 confirmed for CT, expert opinion if needed | [G0-R-CT.md](../gates/G0-R-CT.md) (NOT READY, section 4 empty), [RDR-002](../../regulatory/RDR-002.md) | HUMAN-PENDING | REG / legal + CSO |
| C2 | CT paragraph in the intended-use statement | [intended-use.md](../../regulatory/intended-use.md): CT paragraph not written (RDR-002 `VERIFY:`) | HUMAN-PENDING | REG |
| C3 | AI impact assessment signed | [ai-impact-assessment.md](../../regulatory/ai-impact-assessment.md): DRAFT, UNSIGNED | HUMAN-PENDING | DPO + REG |
| C4 | DPIA / OTIA cover DICOM, imaging storage, GPU (threat model C-44, C-63; CT-O04) | [DPIA-v1.md](../../regulatory/privacy/DPIA-v1.md), [OTIA.md](../../regulatory/privacy/OTIA.md): not amended for CT | HUMAN-PENDING | DPO / REG |
| C5 | G1-D round 2: rights to CT datasets and models | [G1-D-r2.md](../../data/G1-D-r2.md) NOT READY. Only the synthetic source passes | HUMAN-PENDING | data-curator + REG |
| C6 | CT hazard log accepted and merged into `hazard-log.csv` | [hazard-log-ct-draft.csv](../../safety/hazard-log-ct-draft.csv): HZ-028..HZ-037 all `draft-pending-CSO` | HUMAN-PENDING | CSO |
| C7 | CT display review, with no Fail on HZ-028/HZ-030 rows (CS-056) | [ct-display-review-kit.md](../../safety/reviews/ct-display-review-kit.md): DRAFT, all cells empty | HUMAN-PENDING | CSO |
| C8 | CT clinical validation (20 cases, 2 clinicians, kappa) | [ct-validation-protocol.md](../../safety/validation/ct-validation-protocol.md): protocol only. Prerequisites P1-P8 are all unmet | HUMAN-PENDING | CSO + clinicians |
| C9 | CT viewer usability test | [ct-usability-kit.md](../ux/ct-usability-kit.md): kit only, not run | HUMAN-PENDING | UX + CSO |
| C10 | G2-CS for CT: Clinical Safety Case includes the CT hazards | [G2-CS.md](../gates/G2-CS.md) NOT READY. The CSO role is still `<TBD>` | HUMAN-PENDING | CSO |
| C11 | ADR-0007 imaging storage accepted | [ADR-0007](../architecture/adr/0007-imaging-storage.md): Status Proposed | HUMAN-PENDING | architecture owner |
| C12 | G3-P delta pentest covering CT endpoints (threat model section 8) | [pentest-scope-v2.md](../security/pentest-scope-v2.md) DRAFT, unsigned, no results. [G3-P.md](../gates/G3-P.md) NOT READY. No staging exists | HUMAN-PENDING | security lead + vendor |
| C13 | Threat-model conditions before real CT: CT-O01 defacing, CT-O03 DSR across imaging stores, CT-O06 test set | [threat-model-ct.md](../security/threat-model-ct.md) section 7: CT-O01, CT-O03 Open | NOT RUN | medical-imaging-engineer, data-engineer, security |
| C14 | CT test strategy exit for beta: no `OCR_NOT_CHECKED`, real malware scanner, HZ rows tested or accepted | [ct-test-strategy.md](ct-test-strategy.md) section 8. `deid.py` still returns `OCR_NOT_CHECKED`, and the scanner is `noop_scan` (section 7) | NOT RUN | medical-imaging-engineer, devops, QA |
| C15 | All CT paths off by default | API `ct_enabled: bool = False` (`apps/api/src/medilens/core/config.py`). Worker `WORKER_CT_ENABLED` gate in `jobs/ct_intake.py`, `imaging/mesh.py`, `imaging/deid.py`. Web `NEXT_PUBLIC_CT_VIEWER_ENABLED === 'true'` (`apps/web/src/features/ct-viewer/flag.ts`). AppConfig `ct_enabled`/`ct_viewer_enabled` `enabled = false` (`infra/terraform/envs/prod/appconfig.tf`, #282) | PASS | QC rechecks at release |
| C16 | Flags usable as a rollback lever | API reads AppConfig with fail-safe defaults (`apps/api/src/medilens/core/flags.py`, #287). The sidecar is not deployed. Worker and web read env vars, not AppConfig ([feature-flags.md](../operations/feature-flags.md)) | NOT RUN | cloud-devops + SRE |
| C17 | Slice viewer suitable for real series | Synthetic 2D canvas only. Cornerstone3D is deferred until a bundle-size check exists (`apps/web/src/features/ct-viewer/README.md`, #293) | NOT RUN | frontend + cloud-devops (bundle check) |
| C18 | Report findings shown on the personal mesh (`image_derived`) | API link merged (#302). No web code renders `image_derived` yet (`grep` over `apps/web/src`: 0 hits) | NOT RUN | frontend |
| C19 | Template vs personal compare mode | Built (#296, #314) with registration chain and visual tests (#316, `tests/ct-registration`). Synthetic only. Not CSO-reviewed (C7) | PASS (engineering) | frontend + CSO |
| C20 | GPU segmentation in a real environment | `infra/terraform/modules/gpu-worker` `enabled = false`, never applied ([gpu-serving.md](../mlops/gpu-serving.md)). Stub output refused (HZ-036) | NOT RUN | cloud-devops + MLOps |
| C21 | Model supply chain for TotalSegmentator | [model-supply-chain.md](../mlops/model-supply-chain.md): only API models registered. The self-hosted entry and LIC-015 are pending | NOT RUN | MLOps + data-curator |
| C22 | Drift monitoring scheduled | [drift.md](../mlops/drift.md): job exists, schedule not built. [llm-serving.md](../mlops/llm-serving.md): design only (not v2 blocking) | NOT RUN | MLOps + cloud-devops |
| C23 | v2 canary executed with named people | [canary-release-v2.md](../runbooks/canary-release-v2.md): DRAFT, PLAN ONLY. Release manager, on-call and approver are blank | HUMAN-PENDING | SRE + PM |
| C24 | DR drill 2 (before `ct_enabled` in prod) | [dr-drill-2.md](../runbooks/dr-drill-2.md): Not run | NOT RUN | SRE + devops |
| C25 | Post-release watch staffed | [post-release-watch-v2.md](../runbooks/post-release-watch-v2.md): KIT, log empty | HUMAN-PENDING | SRE |
| C26 | Decommission plan for CT (scope B) approved | [decommission-plan.md](../operations/decommission-plan.md): DRAFT, human approval required | HUMAN-PENDING | DPO + owner |
| C27 | User guide and KB approved for publishing | [ct-viewer.en.md](../user-guide/ct-viewer.en.md), [ct-viewer.vi.md](../user-guide/ct-viewer.vi.md), [kb-v2.md](../support/kb-v2.md): DRAFT, CSO/DPO review pending | HUMAN-PENDING | CSO, DPO, REG |
| C28 | Upstream releases closed (v1.0 launch, G5 v1.5) | [G5.md](../gates/G5.md) NOT READY. [G5-H.md](../gates/G5-H.md) NOT READY. v1.0 not launched | HUMAN-PENDING | PM + QC |

Counts: PASS 2 (C15, C19 engineering only), NOT RUN 9, HUMAN-PENDING 17.

## 3. Engineering evidence that exists

- **Regression v2** (`docs/qa/regression-v2.md`, PR #319 pending), on `90996d1`. pytest: 1341 collected, 1332 passed, 9 skipped (OpenCV missing on the host), 0 failed, 301.2 s. `make api-lint`: 12 contracts kept, 0 broken. Runbook check exit 0. Model supply chain OK (2 entries). Claims lint BLOCK=0. Web vitest: 35 files, 248 tests passed. Web lint clean. Defects S1-S4: 0. Not run: Playwright/axe, k6, ZAP, real CT/GPU, extraction quality, human sign-offs.
- **Run for this task** on `f7069bc`: `make governance` PASS (claims lint BLOCK=0 REVIEW=3; LIC-014..017 WARN unclear). `make i18n-check` FAIL (1 error, `ctMesh.unknown`).
- **CT code on `main`, behind flags and on synthetic data**: safe ZIP intake, PS3.15 de-identification that fails closed, `ct.intake` job enqueued on upload completion (#298), segmentation step with stub refusal, mask-to-GLB mesh, landmark registration chain, compare mode, CT findings link API (#302), CT test suites (`tests/ct`, `tests/ct-mesh`, `tests/ct-registration`), and the GPU load-test script against a stub (#299).
- **Kits and plans** (documents only, nothing run): canary, post-release watch, DR drill 2, decommission plan, pentest scope v2, CT display review kit, CT validation protocol, CT usability kit, AIIA, user guide, KB v2.

## 4. Blocking gaps

1. No human gate for CT is signed: C1-C12, RG-11, RG-12, RG-15, RG-17, RG-19.
2. No staging environment exists, so there is nothing for the pentest, DAST, load, DR drill or canary to run against.
3. Real-CT safety conditions are open: defacing (CT-O01), DSR across imaging stores (CT-O03), malware scanner stub, burned-in text check (`OCR_NOT_CHECKED`).
4. The product surface is incomplete for real series: Cornerstone3D is deferred (no bundle-size check), and the web does not render `image_derived` findings.
5. RG-21 fails on `ctMesh.unknown`.
6. No real-model or real-GPU evidence exists: F1, hallucination, cost, segmentation quality.
7. Upstream: v1.0 has not launched and v1.5 (G5) is NOT READY.

Stale statements found in other documents (owners should refresh them; this task does not edit them):
- [G0-R-CT.md](../gates/G0-R-CT.md) row 16 calls PR #246 blocked, but #246 is now merged.
- [canary-release-v2.md](../runbooks/canary-release-v2.md) precondition 4 says no CT validation protocol is on `main`, but [ct-validation-protocol.md](../../safety/validation/ct-validation-protocol.md) is merged (#311).
- [ct-display-review-kit.md](../../safety/reviews/ct-display-review-kit.md) lists compare mode as not built, but #296 and #314 are merged.
- [ct-test-strategy.md](ct-test-strategy.md) section 1 lists #268 and #271 as open, but both are merged.

## 5. Recommended next actions

| # | Action | Owner role | Clears |
| --- | --- | --- | --- |
| 1 | Merge PR #319 (regression v2) after review | QA + PM (human merge) | RG-01/02/05 source on `main` |
| 2 | Fix `ctMesh.unknown`, either in the i18n checker (ICU plural) or in the message | technical-writer | RG-21 |
| 3 | Add a bundle-size check in CI, then the Cornerstone3D adapter | cloud-devops, frontend | C17 |
| 4 | Render `image_derived` findings on the personal mesh, with source labelling (BR-044) | frontend | C18 |
| 5 | Close CT-O01 (defacing, or head CT out of scope) and CT-O03 (DSR erasure across imaging stores) | medical-imaging-engineer, data-engineer | C13 |
| 6 | Wire the real malware scanner and the OCR burned-in text check | cloud-devops, medical-imaging-engineer | C14 |
| 7 | Refresh the stale rows in section 4 | QC, SRE, CSO kit owner, QA | accuracy |
| 8 | Write v2 release notes VI/EN, then run claims lint | technical-writer, then REG | RG-14 |
| 9 | Apply staging (Terraform), deploy the AppConfig sidecar, test flag-off | cloud-devops + SRE (human apply) | C16, prerequisite for RG-09/13 |
| 10 | Run e2e, axe, coverage, load and DR drill 2 on staging | QA, SRE | RG-03/04/09/10/13, C24 |
| 11 | Sign RDR-002, write the CT intended-use paragraph, decide on an expert opinion, amend DPIA/OTIA, sign AIIA | REG / legal, DPO (human) | RG-17, C1-C4 |
| 12 | Verify LIC-014..017, add TotalSegmentator to the registry, run G1-D r2 | data-curator + REG, MLOps | RG-19, C5, C21 |
| 13 | Recruit the CSO. Review HZ-028..037, run the display review, the clinical validation and the usability test, then sign the CSC and the content | CSO, clinicians, UX (human) | RG-12/15, C6-C10, C27 |
| 14 | Accept ADR-0007, re-check the CT threat model, sign the pentest scope, run the delta pentest | architecture owner, security lead, vendor (human) | RG-11/18, C11/C12 |
| 15 | Real-model and GPU runs: CT report extraction eval, cost per document | AI-ML, MLOps | RG-06/08/20, C20 |
| 16 | Close v1.0 (G4, G5-H) and v1.5 (G5) first | PM + QC | C28 |
| 17 | Commit `docs/qa/release-metrics-v2.json` with real values and re-run `release_gate.py` | QC | section 1 |

Realistic order: items 1-8 are agent work. Items 9-16 need people, AWS access or real models. GO is not possible this sprint.

## 6. Verification

- Every relative link in this file was checked with `ls` on `docs/S25-T248-readiness-v2` (from `origin/main` @ `f7069bc`). `docs/qa/regression-v2.md` does not exist on `main`: it is written in code style and marked "PR #319 pending".
- PR states were read with `gh pr view` on 2026-12-04: #319 OPEN; #246, #293 MERGED.
- This file describes release evidence only and holds no medical content (BR-042). `claims_lint.py docs/qa/readiness-v2.md`: BLOCK=0 REVIEW=0 PASS.

## 7. Sign-off (humans only; leave empty until a person signs via a merged PR)

| Role | Name | Decision (GO / NO-GO / GO with conditions) | Conditions (owner, date) | Date | Signature |
| --- | --- | --- | --- | --- | --- |
| PM | | | | | |
| QC | | | | | |
| Security lead (review) | | | | | |
| CSO (review) | | | | | |
| REG / DPO (review) | | | | | |
| SRE (review) | | | | | |
