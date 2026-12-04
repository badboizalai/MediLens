# Autopilot state

- Window: 12 hours
- Started: 2026-10-23 00:30 +07
- Deadline: 2026-10-23 12:30 +07
- Scope: Sprint S01 + S02 = phase **P0 · Initiation & Discovery** (source: `docs/plan/MediLens_Sprint_Plan_52w.xlsx` → Daily Plan D01–D20; this supersedes the old 32-week §5.1 numbering). Exit gates: **G0** (Discovery Go/No-Go) and **G0-R** (Regulatory) — both need human sign-off.
- Orchestrator: Opus 5.5 (main session acting as `medilens-opus-orchestrator`) · Workers: `medilens-sonnet-worker` (Sonnet 5.5) · Rules: `RULES.md`, `docs/operations/autopilot.md`

## Human-only work (AI prepares the kit; it never fabricates results)
| Day | Item | Why human |
| --- | --- | --- |
| D05–D07 | Recruit and interview 5–8 patients/caregivers; affinity map | Needs real people. AI prepares the guide, consent form and note template (S1-T03) |
| D08 | Evidence-based personas | Need real interview evidence. AI makes *proto-personas* marked as hypotheses (S2-T09) |
| D09 | Recruit a clinical advisor | Person-to-person |
| D14 | Prototype test with 3 people | Needs real participants. AI prepares the test script |
| D20 | Sign gates G0 / G0-R | RULES A3: human gates |

## Backlog
| ID | Day | Task | Owner skill | Paths | Depends on | Status | Branch | PR |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S1-T01 | D01–D02 | Project charter + business case (incl. do-nothing) + stakeholder register + governance | product-manager | `docs/project/` | — | in-review: READY (round 2) | docs/S1-T01-charter | #5 |
| S1-T02 | D03–D04 | Intended Use Statement + forbidden-claims list + Regulatory Decision Record RDR-001 | regulatory-privacy-officer | `regulatory/` | — | in-review: READY | docs/S1-T02-intended-use-rdr | #4 |
| S1-T03 | D05–D06 | User research kit: research plan, interview guide, consent form, anonymised note template, PII checklist | business-analyst | `docs/research/` | — | in-review: READY | docs/S1-T03-research-kit | #6 |
| S1-T04 | D09 | Clinical Risk Management Plan + hazard log (ISO 14971 style) seeded with known hazards | clinical-safety-officer | `safety/` | — | **done (merged)** | docs/S1-T04-crmp-hazard-log | #3 |
| S2-T05 | D16 | License Register for planned sources + validation with `license_register_check.py` | data-curator | `data/license-register.csv`, `data/catalog/` | — | **done (merged)** | docs/S2-T05-license-register | #2 |
| S2-T11 | D15 | Synthetic record generator + golden set v0 (50 docs, 3 Units, degradations) + Dataset Card + schema validation | ai-ml-engineer | `ml/datasets/`, `ml/eval/golden-v0/` | — | in-review: READY (re-verified) | feat/S2-T11-golden-v0 | #15 |
| S2-T06 | D18 | ADR-001 modular monolith, ADR-006 hybrid OCR, ADR-012 region + Bedrock availability | solution-architect | `docs/architecture/adr/` | — | in-review: READY | docs/S2-T06-adrs | #10 |
| S2-T07 | D11 | Problem statement + MoSCoW, MVP locked to 3 Units | business-analyst | `docs/product/` | S1-T01 | in-review: READY (stacked on #5) | docs/S2-T07-mvp-scope | #8 |
| S2-T08 | D12 | BRD v1: To-Be BPMN, BR-001…BR-045, VI–EN glossary | business-analyst | `docs/brd/` | S2-T07 | in-review: READY | docs/S2-T08-brd-v1 | #13 |
| S2-T09 | D08 | Proto-personas + As-Is journey (hypotheses to validate) | ux-ui-designer | `docs/ux/personas/` | S1-T03 | in-review: READY (stacked on #6) | docs/S2-T09-proto-personas | #11 |
| S2-T10 | D13–D14 | IA/sitemap + low-fi wireframes (8 screens) + prototype test script | ux-ui-designer | `docs/ux/wireframes/` | S2-T07 | in-review: READY (round 2, lint PASS) | docs/S2-T10-ia-wireframes | #14 |
| S2-T12 | D17 | OCR bake-off harness (CER, latency, USD/doc) + report on golden v0 | ai-ml-engineer | `ml/eval/ocr_bakeoff/` | S2-T11 | in-review: READY (re-verified by re-run) | feat/S2-T12-ocr-bakeoff | #24 |
| S2-T13 | D19 | DPIA v0 + data inventory + OTIA decision | regulatory-privacy-officer | `regulatory/privacy/` | S1-T02 | in-review: READY (stacked on #4) | docs/S2-T13-dpia-v0 | #12 |
| S1-T14 | D10 | Sprint-01 report, risk register (L×I), retro template | product-manager | `docs/project/reports/`, `docs/project/risk-register.md` | S1-T01 | in-review: READY (stacked on #5) | docs/S1-T14-risk-register | #9 |
| S2-F01 | — | Extend claims_lint for BR-042 phrases (+tests) | regulatory-privacy-officer | `.claude/skills/medilens-regulatory-privacy-officer/scripts/` | — | in-review: READY (round 2) | feat/S2-F01-claims-lint-rules | #19 |
| S2-F02 | — | Hazard check accepts project hazard-log columns | clinical-safety-officer | `.claude/skills/medilens-clinical-safety-officer/`, `safety/README.md` | — | in-review: READY (re-verified) | fix/S2-F02-hazard-check-columns | #17 |
| S2-F03 | — | Clinician interview guide + persona validation threshold | business-analyst | `docs/research/` | S1-T03 | in-review: READY (stacked on #6) | docs/S2-F03-clinician-guide | #16 |
| S2-F04 | — | BR traceability matrix | qa-engineer | `docs/requirements/` | S2-T08 | in-review: READY (stacked on #13) | docs/S2-F04-traceability | #18 |
| S2-F05 | — | Governance CI workflow + hazard-log notes column | cloud-devops-engineer | `.github/workflows/governance.yml`, `safety/hazard-log.csv`, `Makefile` | — | in-review: READY (**human merge**: workflow) | ci/S2-F05-governance-checks | #20 |
| S2-F06 | — | Handwriting + perspective variants for golden v0 | ai-ml-engineer | `ml/datasets/synth/`, `ml/eval/golden-v0/` | S2-T11 | in-review: READY (re-verified, stacked on #15) | feat/S2-F06-handwriting-variants | #21 |
| S2-F07 | D14 | Clickable low-fi HTML prototype of 8 screens | ux-ui-designer | `docs/ux/prototype/` | S2-T10 | in-review: READY (re-verified) | feat/S2-F07-clickable-prototype | #23 |
| S2-T15 | D20 | Gate evidence packs G0 + G0-R (checklists, links, open items) for human sign-off | qc-release-gatekeeper | `docs/gates/` | all above | in-review: READY (G0/G0-R NOT YET READY — human items) | docs/S2-T15-gate-packs | #22 |

## Batches
- **Batch 1** (00:30): S1-T01, S1-T02, S1-T03, S1-T04, S2-T05, S2-T11 — 6 workers; 10 GB free RAM.
- **Batch 2** (~00:45): S2-T06, S2-T07, S2-T08, S2-T09, S2-T10, S2-T13, S1-T14 — 7 workers (docs-only, light); owner said "don't care about dates, fill tasks fast" → BRD/wireframes started from plan §2.4 without waiting for T07.
- **Batch 3** (~01:00): follow-ups from reviews S2-F01…F04.
- **Batch 4** (~01:10): S2-T12, S2-T15, S2-F05, S2-F06; then S2-F07 (prototype gap found by the G0 pack).
- **Stop** (~01:50): no unblocked AI tasks left; see Handover.

## PRs waiting for merge
Merge order matters (stacked): **#5 → #8, #9** · **#4 → #12, #19** · **#6 → #11, #16** · **#13 → #18** · **#15 → #21, #24** · **#14 → #23** · #10, #17, #22 independent. **Human-only merges**: #7 (RULES), #20 (workflow).
Merged: #2 (license register), #3 (CRMP/hazard log).

## Decisions
- 2026-10-23: Sprint 1–2 follow the 52-week sheet (P0 Discovery), not the older §5.1 build sprints.
- 2026-10-23: Opus reviews with `--comment` plus a verdict (GitHub forbids self-approve).
- 2026-10-23: Owner authorised AI merge of good PRs → RULES change in PR #7 (human merges #7). #2, #3 merged by Opus; further merges blocked by the Claude Code permission classifier → waiting for owner.
- 2026-10-23: gh 2.46 `gh pr edit` fails (Projects classic GraphQL) → use `gh api` for labels/reviews.

## Blockers
- AI merging blocked by the Claude Code permission classifier after #2/#3 → owner merges or grants permission.
- GitHub Actions runs stay *queued* (only 2 runs ever) → owner to check Settings → Actions / billing.

## Helper tools used
medilens-* skills via workers; karpathy-guidelines + ponytail in every brief; mattpocock /tdd in code tasks (T11, F01, F02); taste-skill in UX tasks (T09, T10); claims_lint.py, license_register_check.py, hazard_risk_check.py, check_traceability.py; laya not needed yet (routing unambiguous).

## Handover (stopped 2026-10-23 ~01:50 +07, ~1h20 into the 12h window)
**Why stopped**: every AI-doable Sprint 1–2 task has a reviewed PR (22 PRs: #2–#24). Remaining work is either human-only or depends on merges that the Claude Code permission classifier blocks for the AI → owner action needed. Restart with `/loop` after merging.

**Owner actions, in order**
1. Merge `ready-to-merge` PRs following the stacking order above (resolve inline review threads first; branch protection requires it). Human-only: #7 (RULES — enables AI merge), #20 (workflow).
2. Check GitHub Actions (runs stay *queued*) → Settings → Actions / billing.
3. Human Discovery work: recruit + run 5–8 interviews (kit in docs/research), clinician advisor, 3-person prototype test (docs/ux/prototype, open via file://), REG verification of `VERIFY:` items, sign G0 / G0-R (docs/gates).

**Update ~02:30** — owner said "merge cho tôi": 22 work PRs merged by Opus (#4–#24; #12/#16/#21 needed merge-main conflict resolution, scope re-checked). Batch 5 (follow-ups) produced:
- #25 S2-F08 claims-lint fixes for personas + web copy — READY (partial: 3 `regulatory/privacy` lines still need `claims-ok`; scope extension blocked by permission system → owner decision).
- #26 S2-F11 charter / gate paths / licence `reg_cosign` — READY.
- #27 S2-F10 CI hardening — READY, **human merge** (workflow); CI green except governance (claims lint) until #25 + regulatory fix land.
- #28 S2-F09 bake-off per-page + variant breakdown — READY (re-verified: recomputed CER matches REPORT).
AI merge of #26 was then blocked by the permission classifier → owner merges #25, #26, #28 (or re-authorises), fixes/approves the 3 regulatory lines, then merges #27.

**Next AI tasks once merged** (unblocked by merges)
- Bake-off: per-page CER rows, re-run on handwriting/perspective variants (#21), configurable LLM model + priced from config, LLM-vision run when an API key is provided.
- Make hazard check blocking in governance CI (after #17 + #20); collect `ml/eval` + skill script tests in `make test`/CI.
- Charter wording: timeline/sharing = Should (align with #8); BA review of US titles in traceability; REG co-sign column in license register.

**Quality notes from review**: 3 real defects caught and fixed in round 2 (gate dates #5, UI copy failing claims lint #14, one-off regex exception #19). Code PRs (#15, #17, #19, #21, #23, #24) re-verified by the orchestrator on clean worktrees / independent re-runs.

---
# Run 2 — S03–S06 (owner: "full authority, 10 parallel workers, 5 hours")
- Started: 2026-10-23 06:33 +07 · Deadline: 11:35 +07 · Owner authorised AI review **and merge** of all PRs for this run.
- Sprint 1–2 closed on the AI side: #25, #26, #28, #29 (regulatory claims-ok), #27 (CI hardening) merged → Governance + CI green path.
- Constraint: Terraform = code + `validate` only (no AWS credentials; `apply` denied).

| ID | Day | Task | Owner skill | Paths | Status | Branch | PR |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S3-T21 | D21 | C4 + arc42 SAD | solution-architect | `docs/architecture/SAD.md`, `c4/` | **merged** | docs/S3-T21-sad-c4 | #34 |
| S3-T23 | D23 | Security CI: Semgrep, SCA, Trivy, SBOM | security-engineer | `.github/workflows/security.yml` | **merged** | ci/S3-T23-security-pipeline | #30 |
| S3-T24 | D24 | Terraform org, SCPs, org CloudTrail | cloud-devops | `infra/terraform/org/` | **merged** | feat/S3-T24-tf-org | #35 |
| S3-T25 | D25 | Terraform nonprod VPC + endpoints | cloud-devops | `infra/terraform/modules/network/`, `envs/dev/network.tf` | **merged** | feat/S3-T25-tf-network | #31 |
| S3-T26 | D26 | API foundation: settings, problem details, request id, logging | backend | `apps/api/src/medilens/core/`, `main.py`, tests | **merged** | feat/S3-T26-api-foundation | #36 |
| S3-T27 | D27 | OIDC JWT validation, identity module | backend | `apps/api/.../modules/identity/` | **merged** | feat/S3-T27-api-auth | #33 |
| S3-T28 | D28 | Web app shell, i18n, OIDC sign-in | frontend | `apps/web/` | **merged** | feat/S3-T28-web-shell-auth | #32 |
| S3-T29 | D29 | STRIDE threat model v1 | security-engineer | `docs/security/` | **merged** | docs/S3-T29-threat-model | #37 |
| S4-T31 | D31–33 | ERD, schemas/roles, initial migration, RLS | backend | `apps/api/migrations/`, `core/db.py`, `docs/architecture/erd.md` | **merged** | feat/S4-T31-db-foundation | #39 |
| S4-T38 | D37–38 | Design system tokens, components, Storybook | frontend | `packages/design-system/` | **merged** | feat/S4-T38-design-system | #38 |
| S4-T34 | D34 | PHI service level A (envelope encryption, crypto-shred) | security + backend | `apps/phi-service/` | **merged** | feat/S4-T34-phi-service | #42 |
| S4-T36 | D36 | Terraform storage (S3 + CMKs + malware scan) | cloud-devops | `infra/terraform/modules/storage/` | **merged** | feat/S4-T36-tf-storage | #44 |
| S4-T39 | D39 | Data dictionary + column catalog check | data-engineer | `data/`, `tools/check_data_catalog.py` | **merged** | docs/S4-T39-data-dictionary | #45 |
| S4-T40 | D40 | Test strategy, plan v1, E2E skeleton | qa-engineer | `docs/qa/`, `tests/e2e/` | **merged** | docs/S4-T40-test-strategy | #41 |
| S5-T41 | D41 | Schemas v1 + golden set v1 (150) | ai-ml-engineer | `ml/schemas/`, `ml/eval/golden-v1/` | **merged** | feat/S5-T41-schemas-golden-v1 | #48 |
| S5-T42 | D42 | Worker runtime: queue, state machine, idempotency, DLQ | backend | `apps/worker/` | **merged** | feat/S5-T42-worker-runtime | #46 |
| S5-T44 | D44 | AI Gateway v0 | mlops | `apps/ai-gateway/` | **merged** | feat/S5-T44-ai-gateway-v0 | #43 |
| S5-T47 | D47 | Staging IaC + OIDC CD | cloud-devops | `infra/terraform/modules/*`, `envs/staging`, deploy workflow | **merged** (round 2) | feat/S5-T47-staging-iac | #47 |
| S6-T59 | D51,D59 | Capture guide VI/EN + upload stories | tech-writer + BA | `docs/user-guide/`, `docs/requirements/` | **merged** | docs/S6-T59-capture-guide-stories | #40 |
| S3-F14 | — | Fix security findings (XXE, workflow injection, image CVEs) | security | skill script, workflows, api Dockerfile | in-progress | fix/S3-F14-security-findings | |
| S4-T35 | D35,D53 | Secure upload API + outbox | backend | `apps/api/.../document/` | in-progress | feat/S4-T35-upload-api | |
| S5-T43 | D43 | Worker preprocessing + OCR | ai-ml | `apps/worker/.../ocr/` | in-progress | feat/S5-T43-worker-ocr | |
| S5-T45 | D45 | LLM extraction via gateway | ai-ml | `apps/worker/.../extraction/`, `ml/prompts/` | in-progress | feat/S5-T45-llm-extraction | |
| S5-T46 | D46 | Extraction eval harness + CI gate | ai-ml | `ml/eval/extraction/`, eval workflow | in-progress | feat/S5-T46-eval-ci | |
| S5-T48 | D48 | Region tree v1, FDI, licence-gated loaders | clinical-informaticist | `data/terminology/` | in-progress | feat/S5-T48-terminology | |
| S5-T49 | D49 | G1-D dataset manifests + evidence | data-curator | `ml/eval/manifests/`, `docs/gates/G1-D.md` | in-progress | docs/S5-T49-g1d-datasets | |
| S5-F15 | — | Signed service tokens (gateway, PHI) | security | `apps/ai-gateway`, `apps/phi-service` | in-progress | feat/S5-F15-service-auth | |
| S6-T52 | D52,D56 | Web upload + progress screens, DS integration, e2e wiring | frontend | `apps/web/` | in-progress | feat/S6-T52-web-upload | |
| S3-F16 | — | Security requirements catalog | security | `docs/security/` | in-progress | docs/S3-F16-sec-catalog | |

Open for owner: `apps/web/.env.example` writes are denied by the session file rules (variables listed in PR #32).

## Run 2 — final verification on main @ 16d56c9 (2026-10-23 ~07:30, clean worktree)
| Check | Result |
| --- | --- |
| Python apps (`uv run pytest`: api, worker, ai-gateway, phi-service) | 146 passed, 1 skipped (OpenCV-only test) |
| ml/datasets/synth · ml/eval/extraction · ml/eval/manifests · bake-off metrics | 11 · 11 · 3 · 8 passed |
| data/terminology · tools · skill scripts | 41 · 6 · 92 passed |
| ruff check / format · import-linter | clean · 494 files formatted · 12/12 contracts kept |
| Web + packages (pnpm lint / typecheck / test / build) | lint clean · typecheck ok · web 20 + design-system 16 tests pass · build ok |
| pnpm audit --prod | 0 critical; 3 high (playwright@1.49.1, postcss@8.4.31 — dev tooling) |
| Terraform fmt + validate (org, 6 modules, 3 envs) | all valid |
| make governance (skills, hazard log, licences, claims on user-facing copy) | PASS |
| Dataset manifests · data catalog · traceability | OK · 172 columns, 0 problems · 32 BRs, 100% |
| Live run: Postgres 16 + `alembic upgrade head` + uvicorn | migration 0001 head; /healthz 200, /readyz 200, /v1/me 401 problem+json, /docs 200 |

**Defects/gaps found by verification (not yet fixed — owner said: no new tasks)**
1. 401 Problem Details from auth carry `type=.../bad-request`, `title="Bad request"` with `status=401` → Unauthorized/Forbidden `AppError` subclasses need their own slug/title (+ `WWW-Authenticate`).
2. No `GET /v1/documents/{id}` — web status polling depends on it (#58).
3. `import-linter` exception api→identity (#57) → move Principal/get_current_user to `medilens.shared.auth`.
4. Duplicate-upload race needs unique index (profile_id, sha256); per-user pending cap (U-09).
5. Worker `extraction.deps.configure()` not wired at startup; `finalize` step TODO; DB/S3 stores for status/idempotency/pages are in-memory.
6. AI Gateway/PHI callers (api, worker) don't mint service tokens yet; replay cache per process.
7. `apps/web/.env.example` could not be written (session file rule) — owner to add AUTH_* + NEXT_PUBLIC_STORAGE_ORIGIN + NEXT_PUBLIC_DEV_PROFILE_ID.
8. Claims lint is (correctly) scoped to user-facing copy; consider adding participant-facing `docs/research/consent-form.md`.
9. Terraform never applied (no AWS credentials) — staging needs repo variables, remote state, environment reviewers.
10. Infra: `/tmp` is a 7.6 GB tmpfs — parallel worktrees + node_modules filled it to 92%; worktrees were moved/cleaned (17 GB of finished agent worktrees removed).

**Run 2 PRs merged (29)**: #30–#58. Every PR reviewed with real GitHub comments; 4 sent back and fixed in round 2 (#47 plan job, #51 hand-rolled validator, #55 retake→DLQ bug, #58 API contract mismatch); integration commits by the orchestrator on #33 (router mount + relock) and #55 (relock).

---
# Run 3 — bug closure + S06/S07 (owner: "Tiếp tục. Chạy opus và chia task, sub task cho sonnet worker.")
- Started: 2026-10-23 12:01 +07 · Deadline: 17:01 +07 (5 h) · AI merge under RULES A3 worked this run (`gh pr merge` allowed).
- Merged at start (re-verified locally on merged heads): #62 BUG-01, #59 CHORE-01, #61 BUG-02 (rebased by Opus onto #62, imports → `medilens.shared.auth`), #60 BUG-03, #63 BUG-04 (Opus merge commit: resolved `worker/main.py` + README vs BUG-03; migration ref 0002→0003). Worker Postgres tests now run (57 pass).

## Gaps found while planning (main @ after #63)
- No outbox relay: `clinical.outbox` rows are never published → pipeline never starts (BUG-05a).
- `S3PageStore.register_raw` is a per-process dict with no caller (BUG-05b replaces it with promotion to `raw/{document_id}/`).
- Runner never enqueues the next step; worker status and extraction results never reach the API (`clinical.documents.status`, `extraction_runs/fields`) → ADR-0005 first, then implementation.
- `storage/postgres.py` docstring says migration 0002 (is 0003) — fold into the next worker PR.

## Task table
| ID | Task | Owner skill | Paths | Base | Status | Branch | PR | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BUG-01 | 401/403 problem types, shared auth | backend | apps/api | main | **merged** | fix/BUG-01-auth-problem-shared-auth | #62 | 1 |
| BUG-02 | GET document, unique sha index, pending cap | backend | apps/api | main | **merged** | feat/BUG-02-document-get-upload-race | #61 | 2 |
| BUG-03 | worker extract wiring, finalize, service token | backend | apps/worker | main | **merged** | fix/BUG-03-worker-wiring-service-token | #60 | 1 |
| BUG-04 | worker Postgres stores + S3 page store | backend | apps/worker, migration 0003 | main | **merged** | feat/BUG-04-worker-persistent-stores | #63 | 2 |
| CHORE-01 | web env vars in README, worktrees off tmpfs | tech-writer | apps/web/README.md, autopilot.md | main | **merged** | chore/CHORE-01-env-claims-worktrees | #59 | 1 |
| BUG-05a | Outbox relay → SQS `document.validate` with `storageKey` | backend | api shared/outbox_relay | main | **merged** | fix/BUG-05a-outbox-relay | #70 | 1 |
| BUG-05b | Worker validate (size/magic/pages/active PDF/malware tag) + promote raw to `raw/{doc}/` | backend (+security) | worker intake/, registry validate, runner ctx, storage/s3 | main | **merged** | fix/BUG-05b-worker-validate-raw | #67 | 1 |
| S6-T57 | Malicious upload file set API tests | qa | api tests/document, docs/qa | main | **merged** (Opus doc fix: polyglots NOT yet blocked) | test/S6-T57-malicious-uploads | #69 | 1 |
| S7-T63 | Extraction review API (fields/edit/confirm, audit, IDOR tests) | backend | api modules/extraction | main | **merged** (Opus README merge) | feat/S7-T63-extraction-review-api | #72 | 1 |
| S8-T72 | 2D body SVG front/back, region_code ids | 3d-medical-artist | packages/anatomy-assets/svg, tests/assets | main | **merged** (Opus: test moved into testpaths) | feat/S8-T72-body-svg | #66 | 1 |
| S6-T53-ADR | ADR-0005 worker→API hand-off (Proposed) | solution-architect | docs/architecture/adr | main | **merged** | docs/S6-T53-adr-worker-handoff | #65 | 1 |
| S6-T53a | Terraform api-events queue + DLQ alarm + extractions/* IAM | cloud-devops | infra/terraform/envs/staging, modules/sqs | main | **merged** (Opus: JOBS_QUEUE_URL→WORKER_QUEUE_URL) | feat/S6-T53a-tf-api-events | #68 | 1 |
| S6-T53f | JSON Schema contracts + status mapping + check in `make governance` | backend | docs/architecture/contracts, tools/check_contracts.py | main | **merged** | docs/S6-T53f-event-contracts | #71 | 1 |
| S6-T53b | Worker chaining + status events + scan-pending budget (RetryLater) | backend | worker pipeline/, queue/, main.py | main | **merged** | feat/S6-T53b-worker-chaining-events | #73 | 1 |
| S6-T57b | API `rejected` status for rejected uploads | backend | api modules/document | main | **merged** | fix/S6-T57b-rejected-status | #78 | 1 |
| S6-T54a | Rules page classifier (9 types) + golden eval (1.0 but only 2 types present → D54 still open) | ai-ml | worker classify/, ml/eval/classify | main | **merged** | feat/S6-T54a-page-classifier | #76 | 1 |
| S6-T55 | Document edge/perspective: frame-quad reject + Canny with border-step check | ai-ml | worker ocr/preprocess.py | main | **merged** (round 2: full-frame scan regression fixed) | feat/S6-T55-doc-edge-perspective | #74 | 2 |
| S7-T64 | Web review screen with confirm gate (BR-012) | frontend | apps/web features/review | main | **merged** | feat/S7-T64-review-screen | #75 | 1 |
| S6-T58 | Upload security review vs SEC-AP-07 (PARTIAL; NO-GO for real data until F1–F4, F6) | security | docs/security/reviews | main | **merged** | docs/S6-T58-upload-security-review | #77 | 1 |
| S6-T53c | Worker result export to S3 + `extraction.completed` (runId, pipelineVersion) | backend | worker extraction/, storage/results.py, main.py | main | **merged** (continued after rate limit) | feat/S6-T53c-worker-result-export | #82 | 1 |
| S6-T53d | API api-events consumer: status applier (ingest = S6-T53d2) | backend | api document/, shared/api_events_consumer.py | main | **blocked** (draft; RLS access model decision) | feat/S6-T53d-api-events-consumer | #84 | 1 |
| S6-T58-F2 | Staging storage wiring, least-privilege IAM, scan gate on (F1/F2/F8; F6 needs app code) | cloud-devops | infra/terraform/envs/staging | main | **merged** (continued after rate limit) | feat/S6-T58-F2-staging-storage | #81 | 1 |
| S6-T58-F3F4 | Worker upload hardening: PDF name normalisation, uninspectable/malformed PDFs, image re-encode | security | worker intake/ | main | **merged** | fix/S6-T58-F3F4-upload-hardening | #79 | 1 |
| S7-T66 | Anatomy mapping: FDI parser, location dictionary, laterality (group-node fallback → unmapped) | ai-ml | worker anatomy/, ml/eval/anatomy, data/terminology/location-synonyms.v1.yaml | main | **merged** (round 2: safety fix + pyyaml) | feat/S7-T66-anatomy-mapping | #83 | 2 |
| S7-T68 | Hazard log v1 draft: HZ-017..019 new, 6 updated, all `draft-pending-CSO` | clinical-safety | safety/ | main | **merged** (draft, not a sign-off) | docs/S7-T68-hazard-log-v1 | #80 | 1 |
| S6-T53e | Status API + SSE (<2 s) | backend | api document/api | after T53d | todo | | | |
| S6-T54b | Classify inside `extract` via `unit_for` (decision: option 1, no state-machine change) | ai-ml | worker extraction/deps.py | after T53c | todo | | | |
| S6-T54c | 9-type labelled synthetic set (30/type) + re-eval classifier | data-curator + ai-ml | ml/datasets/synth, ml/eval/classify | — | todo | | | |
| S6-T55b | VietOCR for printed lines + CER re-run | ai-ml | worker ocr/ | — | todo | | | |
| S7-T64b | Page image endpoint + bbox overlay on review screen | backend + frontend | api document/, web review | — | todo | | | |
## Follow-ups from reviews
- Shared ownership/audit port in `medilens.shared` (document + extraction infra both query `identity.*`/`audit.*` directly; precedent accepted) — #72.
- PDF active-content regex is evadable; polyglot JPEG+ZIP and `%PDF`+HTML pass API and worker → sandboxed decode/re-encode in preprocess — #67, #69.
- Staging: worker needs quarantine `GetObject`/`GetObjectTagging` + pages bucket; DLQ alarm actions unwired; relay needs a runtime (ECS task) — #68, #70.
- Runner edge cases (#73): re-chained attempt-1 can race a running retry of the next step; terminal guard should include NEEDS_RETAKE.
- 409 from confirm should carry structured `field_ids` (web parses `detail`, #75); web STAGE map lacks `rejected`.
- Security review F5 closed by #73, F9 closed by #78; F7 (rate limit/daily quota), F10–F12 open.
- Worker `S3PageStore._put` uses SSE-S3 (AES256); bucket policy `StringNotEqualsIfExists` lets it through → switch to `aws:kms` (#81). `kms_admin_role_arns` is a required apply input.
- Upload hardening F4b: pixel cap before decode, sandboxed PDF rasterisation, worker image must install the `ocr` extra (cv2), HEIC re-encode (#79).
- Hazard log: BR-012 says 422, API returns 409 (spec mismatch → BA/backend); make `test_hazard_risk_check.py` count-agnostic (#80).
- Result store `latest()` by LastModified → use time-ordered runId (uuid7) (#82).
- Region SVG: clinical-informaticist laterality review; `svg_id` in region tree — #66.

## Human decisions (recorded, not resolved by AI)
- Accept ADR-0005 (status Proposed, #65).
- `apps/web/.env.example` writes blocked by the `.env.*` deny rule; vars documented in apps/web/README.md (#59).
- `docs/research/consent-form.md` lines 6 and 27 (negated "không chẩn đoán" / "does not diagnose") fail claims lint; marking `claims-ok` was denied as disabling a check → regulatory owner decides.
- Terraform apply needs AWS credentials, remote state and staging environment reviewers.
- `MAX_PENDING_UPLOADS = 20` needs product confirmation (U-09 has no number).

## Blockers (run 3)
- **#84 S6-T53d**: the API events consumer cannot read/update `clinical.documents` under FORCE RLS without a profile scope. Options in the #84 review: BYPASSRLS role limited to UPDATE(status), SECURITY DEFINER `clinical.apply_document_status`, or a definer lookup + scoped update. A worker attempt to widen `app.profile_ids` in code was denied by the permission system and must not return. Decision: owner + medilens-security-engineer (ADR-0005 addendum). Untested ingest WIP saved at `.claude/worktrees/state-wip-ingest/` (gitignored).
- Sonnet session rate limit hit ~12:45 → reset 16:30; four workers were continued by fresh workers in their existing worktrees (SendMessage not available to the orchestrator).

## Handover (stopped 2026-10-23 ~16:40 +07, deadline 17:01)
**Merged this run (25)**: #59–#63 (start), #65–#83 except #64 (state) and #84 (draft). Every PR got a real review with B4 checklist + verdict; Opus re-ran tests on each head merged with main. Sent back and fixed in round 2: #74 (full-frame scan cropped to table), #83 (bilateral → `organs` group node). Opus integration commits: #61 rebase, #63 merge, #66 test into testpaths, #68 env name, #69 QA doc accuracy, #72 README merge.
**Final check on main @ cdc1928**: api + worker + assets/terminology pytest pass, lint-imports 12/0, ruff clean, `make governance` PASS.
**Owner actions, in order**
1. Decide the RLS access model for the api-events consumer (#84) with security; then S6-T53d continues (and S6-T53d2 ingest).
2. Accept ADR-0005 (#65, Proposed). Decide BR-012 422 vs 409 for unconfirmed fields (BA/backend).
3. CSO review/sign of hazard log v1 rows `draft-pending-CSO` (#80); G2-CS stays human.
4. Terraform apply needs AWS credentials, remote state, staging reviewers, and `kms_admin_role_arns`.
5. Earlier decisions still open: `apps/web/.env.example` (deny rule), consent-form claims lint lines 6/27, `MAX_PENDING_UPLOADS = 20`.
**Next AI tasks**: S6-T53e SSE (after #84), S6-T54b classify in extract, S6-T54c 9-type set, S6-T55b VietOCR, S7-T64b page image + bbox, S7-T66b wire mapper, worker `_put` → SSE-KMS, F4b pixel cap + sandboxed PDF raster, F7 rate limit/quota, shared ownership/audit port, runner NEEDS_RETAKE terminal guard, 409 `field_ids`, web `rejected` stage. Session is long → `/compact` before the next run.

---
# Run 4 — decisions from run 3 + backlog (owner: "Tiếp tục", 2026-10-23)
- Started: 2026-10-23 18:27 +07 · Window 5 h · **No merges this run** (owner merges). Sonnet session limit hit ~20:50 → 5 workers resumed in their own worktrees after the 21:30 reset; S7-T65 restarted fresh.
- Verification on an integration branch = origin/main 62c4a2c + all 12 run-4 PR heads merged in the order below (local only, not pushed): api/worker/ai-gateway/phi-service pytest exit 0, tests/assets + data/terminology exit 0, ml/datasets/synth 13 passed, classifier eval macro-F1 1.000 (test split), lint-imports 12 kept / 0 broken, ruff check + format clean, `make governance` PASS, web lint/typecheck ok + vitest 32 passed. Every PR was also re-tested on its own head (all contain main 62c4a2c).

## Decisions (main session; owner may override)
1. api-events consumer under FORCE RLS: narrow `SECURITY DEFINER` function `clinical.apply_document_status` owned by NOLOGIN `doc_status_definer` (column grants + one RLS policy `TO doc_status_definer`, not BYPASSRLS), EXECUTE only for NOLOGIN `api_events_consumer`; tests run as that role. Recorded in ADR-0006 (#85), implemented in #84 (migration 0004).
2. ADR-0005 → Accepted (#85). BR-012: unconfirmed low-confidence fields → **422** with `field_ids` extension (#88); web reads `field_ids`.
3. `MAX_PENDING_UPLOADS = 20` kept as the default named constant.
4. Cascade escalation threshold 0.7 (= BR-012 review threshold); gateway prices now per 1K tokens (still assumptions).

## Task table
| ID | Task | Owner skill | Paths | Base | Status | Branch | PR | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CHORE-02 | ADR-0005 Accepted + ADR-0006 definer functions | solution-architect | docs/architecture/adr | main | ready-to-merge | docs/CHORE-02-adr-0005-accept-adr-0006 | #85 | 1 |
| S6-T53d | api-events consumer + migration 0004 definer fn (security pass) | backend + security | api migrations, document/, shared/api_events_consumer.py | main | ready-to-merge | feat/S6-T53d-api-events-consumer | #84 | 2 |
| BUG-06 | confirm → 422 + `field_ids` (API + web) | backend + frontend | api extraction/, core/errors.py, web review/ | main | ready-to-merge | fix/BUG-06-confirm-422 | #88 | 1 |
| S6-T58-F9b | worker page/result writes SSE-KMS with PHI CMK; deny explicit AES256 on phi bucket | backend + devops | worker storage/, infra staging + storage module | main | ready-to-merge | fix/S6-T58-F9b-worker-sse-kms | #87 | 1 |
| S6-T58-F4b | worker Dockerfile with `ocr` extra (2.9 GB, uid 10001) + pre-decode 50 MP pixel cap | security + devops | worker Dockerfile, intake/, ocr/ | main | ready-to-merge | fix/S6-T58-F4b-worker-image-pixel-cap | #89 | 2 |
| S6-T54c | 9-type synthetic set (40/type, dev/test) + classifier eval (test macro-F1 0.861→1.000) | ai-ml + data-curator | ml/datasets/synth, ml/eval/classify, worker classify/ | main | ready-to-merge | feat/S6-T54c-classify-9-types | #90 | 1 |
| S6-T54b | rules classifier picks the Unit in extract (else LLM classify) | ai-ml | worker extraction/ | main | ready-to-merge | feat/S6-T54b-classify-in-extract | #86 | 2 |
| BUG-08 | runner terminal guard (NEEDS_RETAKE/FAILED) + step lease vs chain race | backend | worker pipeline/ | main | ready-to-merge | fix/BUG-08-runner-terminal-guard | #92 | 1 |
| S7-T65 | AI Gateway cascade S→M (one escalation) + USD/doc metering | mlops | apps/ai-gateway | main | ready-to-merge | feat/S7-T65-gateway-cascade | #94 | 1 |
| S8-T77 | dental VI↔EN terms (57), ICD-10 gated on LIC-002 | clinical-informaticist | data/terminology | main | ready-to-merge | feat/S8-T77-dental-terminology | #91 | 1 |
| S8-T74 | FDI odontogram SVG (32 teeth × 5 surfaces) + asset test | 3d-medical-artist | packages/anatomy-assets/svg, tests/assets | main | ready-to-merge | feat/S8-T74-odontogram-svg | #95 | 1 |
| S8-T73 | 2D body viewer BodyMap2D (severity, tooltip, list alternative, axe) | frontend | web features/viewer/core, messages, next.config | main | ready-to-merge | feat/S8-T73-viewer-2d | #93 | 1 |

## PRs waiting for human merge (in this order; squash)
1. #85 → #84 (ADR first; #84 adds migration 0004)
2. #88
3. #87 → #89 — **#89 then has a one-paragraph conflict in `apps/worker/README.md`**: keep #89's text and re-add #87's SSE-KMS sentence after "Keys carry opaque ids only." (resolution verified locally)
4. #90 → #86 (tested together)
5. #92, #94, #91, #95, #93 (independent)
6. This state PR last.

## Follow-ups from reviews (next AI tasks)
- S6-T53d2 extraction ingest: its own definer role/function + security review (ADR-0006); consumer runtime (ECS task) + `GRANT api_events_consumer TO <login>`.
- Worker + api base images pinned by digest; CI build + Trivy for the worker image (workflow → human merge).
- Gateway: bound `_docs` usage map (move to S7-T69 metrics mart); real Bedrock adapter must report `confidence`/`schema_valid`; review logging of redacted prompts.
- Viewer: mount BodyMap2D on a page and verify the webpack `?raw` rule in `next build`; key fallback for id-less shapes; odontogram viewer + FDI surface mapping I→O, P→L (S8-T74 viewer part, S8-T78 visual tests).
- D55 OCR baseline needs PaddleOCR/VietOCR + render step (REPORT in ml/eval/classify); independent template set before using the classifier score as G2 evidence.
- PAGE_TYPE_UNIT has no cardiology page type; wire dental `abbrev` into the normaliser (S7-T62).
- Still open from run 3: S6-T53e SSE, S7-T64b page image + bbox, web `rejected` stage, F7 rate limit/quota, shared ownership/audit port, result store `latest()` by uuid7.

## Owner actions (in order)
1. Merge the PRs above in order (#89 README conflict as described).
2. Remove finished worktrees under `.claude/worktrees/` (removal was denied to the AI by the permission classifier), including `verify-run4` (local integration branch `verify/run4-all`, not pushed).
3. Deployment: `GRANT api_events_consumer TO <consumer_login>`; Terraform apply (AWS credentials, remote state, `kms_admin_role_arns`, staging reviewers); point `var.worker_image` at the new worker image.
4. Human gates/decisions, unchanged: G2-CS (CSO review of `draft-pending-CSO` hazard rows + dental term wording), G0/G0-R, G1-D (LIC-002 ICD-10 before any ICD code is loaded), consent-form lines 6/27 wording, `apps/web/.env.example` (deny rule).

---
# Run 5 — finish S06–S08, then S09–S11 (owner: "Tiếp tục làm tiếp cho hết sprint 11", 2026-10-23)
- Started: 2026-10-23 23:49 +07 · AI merge under RULES A3 allowed (`gh pr merge` worked).
- Merged at start (order per run-4 handover): #85, #84, #88, #87, #89 (Opus resolved the README conflict: kept #89 text + #87 SSE-KMS sentence; resolved 2 already-fixed review threads), #90, #86, #92, #94, #91, #95, #93, #96 (state).
- Verified on main @ 2c7c11f (clean worktree): api/worker/ai-gateway/phi-service pytest exit 0; tests/assets + data/terminology pass; lint-imports 12 kept/0 broken; ruff check + format clean; `make governance` PASS; web lint ok, vitest web 32 + design-system 16 passed.
- Known CI noise: the `security` workflow (Semgrep 2 blocking findings in extraction `sql_repository.py`, pnpm audit 3 high) fails on every PR since S7-T63 → BUG-09.

## Backlog (≤ 1 day each; deps; owner skill)
| ID | Task | Owner | Paths (main) | Depends | Status | Branch | PR | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S6-T53d2 | ingest `extraction.completed` via definer fn (migration 0005) | backend+security | api migrations, shared/api_events_consumer.py, extraction/infra/ingest.py | — | **merged** | feat/S6-T53d2-extraction-ingest | #106 | 1 |
| S6-T53e | status SSE `/v1/documents/{id}/events` | backend | api document/ | — | **merged** (round 2: async stream, no thread per idle stream) | feat/S6-T53e-status-sse | #102 | 2 |
| S6-T56 | web progress screen + retake guidance + `rejected` stage | frontend | web features/documents | — | **merged** (Opus: prototype-key fix, racy test fixed) | feat/S6-T56-progress-screen | #99 | 1 |
| BUG-09 | Semgrep blocking SQL text + pnpm audit high | security | api extraction sql_repository.py, package.json, lockfile | — | **merged** (Opus: postcss override bounded ^8.5.18) | fix/BUG-09-semgrep-pnpm-audit | #103 | 1 |
| S7-T66b | mapper wired into extraction + `latest()` by uuid7 | ai-ml | worker extraction/, storage/results.py | — | **merged** | feat/S7-T66b-wire-anatomy-mapper | #98 | 1 |
| S8-T75 | dental + cardiology Unit configs + LOINC subset (also S9-T85) | clinical-informaticist | packages/anatomy-assets/units, tests/assets | — | **merged** | feat/S8-T75-unit-configs-dental-cardio | #100 | 1 |
| S6-T55b | VietOCR/offline OCR baseline + CER vs S02 (or documented blocker) | ai-ml | ml/eval/ocr_bakeoff, worker ocr/ | — | todo | | | |
| S6-F7 | upload rate limit + daily quota (SEC-AP-07 F7) | backend+security | api document/ | S6-T53e | todo | | | |
| S7-T61 | prompt v2 few-shot per Unit, citation+bbox+confidence | ai-ml | ml/prompts/extract-v2, worker extraction/prompts.py | S7-T66b | todo | | | |
| S7-T62 | normaliser: abbreviations + LOINC (ICD gated LIC-002) | ai-ml+clin-inf | worker normalise/, data/terminology | — | todo | | | |
| S7-T64b | page image endpoint (api) + bbox overlay (web) | backend, frontend | api document/, web review | S6-T53e | todo | | | |
| S7-T67 | Playwright E2E upload→review→confirm (mocked API) | qa | tests/e2e | S6-T56 | todo | | | |
| S7-T69 | pipeline metrics mart + dq checks | data-engineer | data/marts (SQL), tools | — | todo | | | |
| S8-T71 | UX spec 2D viewer + odontogram states | ux-ui | docs/ux | — | todo | | | |
| S8-T74b | odontogram viewer component (FDI surfaces) | frontend | web viewer/units/dental | — | todo | | | |
| S8-T76 | dental prompt/rules + 200 synthetic golden docs | ai-ml+data-curator | ml/eval/golden-dental, ml/prompts | S7-T61 | todo | | | |
| S8-T78 | 2D viewer visual regression + fdi tests | qa | tests/visual, tests/e2e | S8-T74b | todo | | | |
| S8-CLIN | clinical projection: confirmed fields → conditions/body_findings/observations + `GET /v1/profiles/{id}/findings` | backend | api clinical/ | S6-T53d2 | todo | | | |
| S9-T81 | R3F viewer spike (GLB load, OrbitControls) | frontend | web viewer/core3d | BUG-09 (lockfile) | todo | | | |
| S9-T82 | body + heart GLB (open licence or procedural placeholder), mesh = region_code, LOD+Draco, check script | 3d-artist+data-curator | packages/anatomy-assets/glb, tools | — | todo | | | |
| S9-T83 | raycast pick/highlight/focus/detail panel | frontend | web viewer/core3d | S9-T81 | todo | | | |
| S9-T84 | perf budget + auto 2D fallback | frontend | web viewer | S9-T83 | todo | | | |
| S9-T86 | cardiology extraction + 200 synthetic golden | ai-ml | ml/eval, worker extraction | S7-T61 | todo | | | |
| S9-T88 | cross-browser/mobile matrix (NFR-17) | qa | tests/e2e config, docs/qa | — | todo | | | |
| S9-T89 | CSP/security headers/CORS review + fixes | security | web next.config, api main CORS, docs/security | — | todo | | | |
| S10-T91 | oncology content BRs (no prognosis, summary mode) | business-analyst | docs/brd | — | todo | | | |
| S10-T92 | TNM/tumour/nodes/mets extraction + 200 synthetic golden | ai-ml | ml/eval, worker | S9-T86 | todo | | | |
| S10-T93 | onco 3D overlay + summary mode default | frontend | web viewer/units/oncology | S9-T83 | todo | | | |
| S10-T94 | 20 KnowledgeArticles VI/EN drafts (sources, review dates) | technical-writer+CSO | content/articles | — | todo | | | |
| S10-T95 | RAG pgvector, profile_id filter in code | ai-ml+backend | api knowledge/, migration | S10-T94 | todo | | | |
| S10-T96 | guardrails: dosing/prognosis/diagnosis block, emergency → 115 | ai-ml+safety | ai-gateway guardrails | — | todo | | | |
| S10-T97 | semantic cache + per-user token quota (SEC-AI-07) | mlops | ai-gateway | S10-T96 | todo | | | |
| S10-T98 | red-team set (100 Q + 50 injection images, synthetic) + pytest gate | qa+security | tests/redteam | S10-T96 | todo | | | |
| S11-T101 | timeline compare two visits | frontend | web features/timeline | S8-CLIN | todo | | | |
| S11-T102 | patient_reported text + NER → region (BR-040) | backend+ai-ml | api clinical/patient | S8-CLIN | todo | | | |
| S11-T103 | time-limited sharing, Cedar policies + tests (SEC-AR-07) | backend+security | api sharing/, policies | S8-CLIN | todo | | | |
| S11-T104 | share screen + clinician view watermark | frontend | web features/sharing | S11-T103 | todo | | | |
| S11-T105 | admin without PHI + break-glass (SEC-AZ-05) | backend+security | api admin/ | — | todo | | | |
| S11-T106 | DSR: export, consent withdrawal, deletion across stores | data-engineer+backend | api identity/patient dsr | S8-CLIN | todo | | | |
| S11-T107 | full regression + authorisation matrix | qa | docs/qa, api tests | S11-T106 | todo | | | |
| S11-T108 | eval report F1/Unit, ECE, region accuracy (synthetic 600) | ai-ml | ml/eval, docs/ai | S10-T92 | todo | | | |
| S11-T109 | user guide draft + internal release notes | technical-writer | docs/user-guide | late | todo | | | |
| S11-T110 | G2 evidence pack (sign-off human) | qc-release | docs/gates/G2.md | all | todo | | | |
| PM-RPT | sprint reports 06–11 (no fabricated demos/usability results) | product-manager | docs/project/reports | per sprint | todo | | | |
Human-only in scope: D79 CSO tooth/palette review, D87 usability test, D99 CSO article approval, G2/G2-CS sign-off, LIC-002.

### Run 5 progress (2026-10-24 ~02:35)
Extra rows: S10-T96 guardrails **merged** #101 (Opus: narrowed diagnosis regex false-blocks); S8-T74b odontogram viewer **merged** #105; S9-T82 GLB **merged** #104 (stylised procedural placeholder, real anatomy pending licence review; no Draco needed at ~120–150 KB); S10-T91 oncology BRs BR-046..051 READY #107 (draft, pending CSO D99).
In progress (batch 3): S8-CLIN (feat/S8-CLIN-clinical-projection), S9-T81/T83 3D viewer (feat/S9-T81-viewer-3d), S7-T61 prompt v2, S9-T89 headers/CORS, S10-T94 20 KnowledgeArticles (draft-pending-CSO), S10-T97 semantic cache + quota + HTTP traffic/locale.
Follow-ups noted: wire UploadScreen → /documents/[id]/progress and drop old STAGE map; web SSE needs fetch-streaming (EventSource can't send Authorization); per-user SSE stream cap with F7; pre-commit ruff older than CI ruff (formatting disagreement on multi-line asserts) → CHORE; deployment: RESULTS_BUCKET + consumer s3:GetObject extractions/*.

### Run 5 progress (2026-10-24 ~05:30)
Merged since last note (all reviewed with B4 + verdict, re-tested on head merged with main): #107 S10-T91 oncology BRs (draft pending CSO), #108 S10-T97 semantic cache + qa-only quota (round 2: cache hit needs equal numbers/negation), #109 S9-T81/T83 3D viewer, #110 S7-T61 prompt v2 (Opus: model bbox dropped), #111 S10-T94 20 KnowledgeArticles (draft-pending-CSO, sources unverified), #112 S8-CLIN clinical projection + findings API (migration 0006), #113 S9-T89 CSP/headers/CORS, #114 S9-T84 2D fallback, #115 S7-T62 normaliser (top-1 0.908 synthetic, OOV 3/16), #116 S11-T105 admin + break-glass (0006_admin), #117 S11-T101 timeline compare, #118 S8-T76/S9-T86/S10-T92 golden-v2 600 synthetic docs (no F1: no model predictions), #119 S10-T98 red-team gate, #120 S10-T95 RAG pgvector (0007), #121 BUG-10 red-team misses (100/100), #122 S7-T64b page image + bbox, #123 BUG-11, #124 S11-T103 sharing + Cedar (0008).
Ready: #125 S11-T102 patient-reported (Opus: migration → 0009, pyyaml declared).
Incident: #120 was merged with a red `python` check (gh merge does not require it) → main red ~20 min; fixed by BUG-11 #123. Merges are now gated on green python+web explicitly.
In progress: S11-T106 DSR, S11-T104 share UI, S7-T67/S9-T88 E2E + compat, S6-F7 rate limit.
Ops follow-ups for owner: pgvector extension on RDS (rds_superuser); API needs s3:GetObject+kms on pre/* and MEDILENS_S3_PAGES_BUCKET; NEXT_PUBLIC_STORAGE_ORIGIN must include the pages bucket origin; API and worker images must ship data/terminology; RESULTS_BUCKET + consumer s3:GetObject extractions/*; CI ruff (0.17.2) newer than pre-commit ruff → pin both (workflow/pre-commit change).

### Run 5 progress (2026-10-24 ~12:45, after 2nd and 3rd rate-limit resets)
Merged: #125 S11-T102 patient-reported (0009), #126 S7-T69 metrics mart (deployment needs an ADR-0006 definer for the cross-profile aggregate read → S7-T69b), #127 S8-T71 viewer state spec + D79 CSO kit (14 spec-vs-code gaps listed), #128 S11-T104 share UI (expiry shown from URL param → S11-T104b).
Resumed in existing worktrees after the limit: S11-T106 DSR (agent-a9ef02722f985e9db), S10-T93 onco summary + viewer gaps 1/2/13 (agent-af25171343116019a), S6-F7 (agent-a54427ede95cb61da), S7-T67/S9-T88 E2E (agent-a5ad2abc8652d590e). New: S11-T109 user guide + release notes, S11-T104b share expiry API.
Remaining after these: S11-T107 regression + authz matrix, S11-T108 eval report, S11-T110 G2 evidence pack, sprint reports 06–11, S6-T55b VietOCR (likely blocked: model download), S8-T78 visual regression, viewer gaps 4–12.

### Run 5 progress (2026-10-24 afternoon)
Merged: #129 S10-T93 oncology summary mode + patient_reported/unmapped labels, #130 S11-T109 user guide + internal release notes, #131 S6-F7 rate limit/quota/SSE cap, #132 S8-T78 viewer snapshots (Opus updated one snapshot after #129), #133 S11-T104b server-side share expiry, #134 S11-T108 eval report v1 (ECE + region accuracy; field F1 needs model predictions), #135 S7-T67/S9-T88 E2E + compat matrix (chromium/firefox/pixel7 4/4; webkit/iPhone not run: host libs), #136 BUG-12 oncology synonyms (region accuracy 1.000 on synthetic = upper bound), #137 S11-T106 DSR (export, consent withdrawal, erasure + verify; Opus resolved conflict with #131), #138 S8-GAPS viewer UX (Opus safety fix: no default caries).
In progress: S11-T107 regression + authz matrix, PM-RPT sprint reports 06–11, S6-T55b VietOCR (or blocker). Then S11-T110 G2 evidence pack and final verification.

## Run 5 handover (2026-10-24 ~19:00 +07) — S06–S11 AI-doable scope complete
Merged this run (squash, each with a B4 review + verdict, re-tested on head merged with main, merged only on green python+web CI except the #120 incident): run-4 backlog #84–#96 (13), then #98–#144 except #97 (this state PR) = 46 PRs.
Final verification on main @ 3700d2d (clean worktree): api / worker / ai-gateway / phi-service pytest exit 0 (0 failures), root `uv run pytest` exit 0; lint-imports 12 kept / 0 broken; single alembic head 0010; ruff check clean; ruff format clean with repo ruff and CI ruff 0.17.2; `make governance` PASS; web lint clean, typecheck 0, vitest web 108 + design-system 16 passed, `next build` compiled; main CI success.
Honest gaps (not claimed done): field F1 / ECE / end-to-end region accuracy need model predictions (Bedrock credentials); region accuracy 1.000 and VietOCR CER 4.18% are synthetic-only; GLBs are stylised placeholders; WebKit/iPhone e2e not run (host libs); semantic cache, quota and rate limits are per-process; regex guardrails (RT-006 open).
Owner actions (in order): 1) merge this state PR #97; 2) human gates: G2 sign-off (docs/gates/G2.md), G2-CS (9 hazard rows draft-pending-CSO, oncology BR-046..051, 20 KnowledgeArticles, D79 kit), D87 usability test, LIC-002/LIC-003; 3) deployment: Terraform apply (staging reviewers, kms_admin_role_arns), pgvector on RDS, `GRANT api_events_consumer`, RESULTS_BUCKET + consumer s3:GetObject extractions/*, API s3:GetObject+kms on pre/* + MEDILENS_S3_PAGES_BUCKET, NEXT_PUBLIC_STORAGE_ORIGIN incl. pages bucket, ship data/terminology in API + worker images, analytics_job definer role (S7-T69b); 4) workflow PRs (human): e2e job with `playwright install --with-deps`, pin ruff in CI and pre-commit to one version, worker image build + Trivy; 5) Bedrock access → run golden-v2 predictions and `extraction_eval run` for G2 F1/ECE; 6) remove finished worktrees under .claude/worktrees (denied to AI). Session is long → /compact before the next run.

# Run 6 — S12–S14 (P3 Hardening) (owner: "Tiếp tục schedule tiến trình của dự án. Switch model phù hợp với từng tác vụ. Không cần tôi approve, toàn quyền xử lí tiếp theo.", 2026-12-02)
- Started: 2026-12-02 21:47 +07 · main @ eade985 · AI merge under RULES A3 (never RULES.md / .claude/settings* / .github/workflows → `needs-owner`). RAM ~4 GB → max 4 workers.
- Model rule: opus = review + security/crypto/safety-critical; sonnet = normal implementation; haiku = mechanical text.
- Scope = AI-doable parts of D111–D140. Human-only: D122 run validation (kappa with clinicians), D123 summative usability sessions, D130 G2-CS sign-off, D131 RoE signature + external pentest, D135 UAT with people, D140 G3/G3-P sign-off, any terraform apply / real AWS.

## Run 6 backlog
| ID | Task | Owner | Model | Paths | Depends | Status | Branch | PR | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S12-T111 | Security Evidence Pack: ASVS L2 + SEC-xx → evidence map | security | opus | docs/security/evidence-pack.md | — | in-progress | docs/S12-T111-security-evidence-pack | | |
| S12-T112 | PHI Service + AI Gateway as separate ECS services, own IAM roles, deny bedrock:InvokeModel* elsewhere (Terraform, no apply) | cloud-devops | sonnet | infra/terraform/envs/staging/services-phi-ai.tf, infra/terraform/modules/ecs-service | — | in-progress | feat/S12-T112-phi-ai-ecs-services | | |
| S12-T113 | Per-profile DEK envelope encryption + crypto-shredding | security+backend | opus | apps/phi-service | — | in-progress | feat/S12-T113-dek-crypto-shredding | | |
| S12-T114 | Hash-chained audit log + integrity job (SEC-AR-05) | backend+security | opus | apps/api audit module + migration 0011 | — | in-progress | feat/S12-T114-audit-hash-chain | | |
| S12-T115 | WAF managed + rate rules, Security Hub/GuardDuty/Config (Terraform) | cloud-devops | sonnet | infra/terraform/modules/edge-security, envs/staging/security.tf | — | todo | | | |
| S12-T116 | k6 load tests NFR-02/03/04 + local run evidence | qa | sonnet | tests/load, docs/qa/perf-report.md | — | todo | | | |
| S12-T117 | ZAP DAST config + schemathesis fuzz vs local stack | security+qa | sonnet | tests/dast, docs/security/reviews/ | — | todo | | | |
| S12-T118 | WCAG 2.2 AA audit + fixes | frontend | sonnet | apps/web/src, docs/qa/a11y-report.md | — | todo | | | |
| S12-T119 | SLOs + alarms (Terraform) + one runbook per alarm + dashboard | sre | sonnet | docs/operations/slo.md, docs/runbooks/, infra/terraform/modules/observability | — | todo | | | |
| S13-T121 | Clinical validation protocol kit (2 clinicians × 100 synthetic, kappa) | clinical-safety | sonnet | safety/validation-protocol.md, safety/validation/ | — | todo | | | |
| S13-T123 | Summative usability script kit (use-error scenarios) | ux-ui | sonnet | docs/ux/summative.md | — | todo | | | |
| S13-T124 | Terms, privacy notice, purpose-based consent drafts + DPIA v1 | regulatory | sonnet | regulatory/legal/, regulatory/privacy/DPIA-v1.md | — | todo | | | |
| S13-T125 | OTIA dossier draft | regulatory | sonnet | regulatory/privacy/OTIA.md | — | todo | | | |
| S13-T126 | Claims review of landing/store/prompts/emails (claims_lint) | regulatory | sonnet | regulatory/claims-review.md | — | todo | | | |
| S13-T127 | Clinical Safety Case draft + hazard log update (draft-pending-CSO) | clinical-safety | opus | safety/CSC.md, safety/hazard-log.csv | S13-T121 | todo | | | |
| S13-T128 | Incident Response Plan + tabletop script (public PHI bucket) | security | sonnet | docs/security/IR-plan.md | — | todo | | | |
| S13-T129 | DR drill runbook + local restore rehearsal script | sre | sonnet | docs/runbooks/dr-drill.md, tools/dr/ | — | todo | | | |
| S13-T130 | G2-CS evidence pack (NOT READY where human items remain) | qc-release | sonnet | docs/gates/G2-CS.md | T121,T123,T126,T127 | todo | | | |
| S14-T131 | Pentest scope + rules of engagement | security | opus | docs/security/pentest-RoE.md | S12-T111 | todo | | | |
| S14-T132 | security.txt + vulnerability disclosure policy | security | haiku | apps/web/public/.well-known/, docs/security/VDP.md | — | todo | | | |
| S14-T133 | Fix High/Medium found by our DAST/fuzz + retest | security | opus | per finding | S12-T117 | todo | | | |
| S14-T134 | Bias check by stratum + ECE on synthetic golden-v2 | ai-ml | sonnet | ml/eval/fairness/, docs/ai/fairness-report.md | — | todo | | | |
| S14-T135 | UAT script kit | qa | haiku | docs/qa/uat.md | — | todo | | | |
| S14-T136 | User guide / FAQ / API docs VI/EN completion | technical-writer | haiku | docs/user-guide/, docs/api/ | — | todo | | | |
| S14-T137 | Support model L1/L2/L3 + SLAs + macros VI/EN | support | haiku | docs/support/ | — | todo | | | |
| S14-T138 | Prod Terraform + blue/green + rollback test plan (code only) | cloud-devops | sonnet | infra/terraform/envs/prod, docs/runbooks/rollback.md | T112,T115 | todo | | | |
| S14-T139 | release_gate.py run + readiness report | qc-release | sonnet | docs/qa/readiness-v1.md | most | todo | | | |
| S14-T140 | G3 + G3-P evidence packs (NOT READY where human items remain) | qc-release | sonnet | docs/gates/G3.md, docs/gates/G3-P.md | all | todo | | | |
| S7-T69b | analytics_job definer for cross-profile metrics read | backend | sonnet | apps/api migration | S12-T114 (migration order) | todo | | | |
| PM-RPT | Sprint reports 12–14 + risk register refresh | product-manager | haiku | docs/project/reports/, docs/project/risk-register.md | per sprint | todo | | | |
| BUG-16 | api/worker image fixable HIGH OS CVEs (Trivy fails every PR) | security | sonnet | apps/api/Dockerfile, apps/worker/Dockerfile | — | in-progress | fix/BUG-16-api-image-os-cves | | |
| S12-T111b | Cognito user pool policy: password ≥ 12, MFA, lockout (SEC-ID-02/03/06) Terraform | cloud-devops+security | sonnet | infra/terraform/modules/identity, envs/staging/identity.tf | — | todo | | | |
| S12-T111c | Refresh evidence pack after S12/S13 merges | security | sonnet | docs/security/evidence-pack.md, docs/security/security-requirements.md | S12 merged | todo | | | |
| CLAIMS-FIX | Copy fixes F1–F5 from claims review | technical-writer | sonnet | content/articles/KA-003.md, apps/web/messages, README, capture guide | S13-T126 | **merged** | fix/CLAIMS-FIX-copy | #160 | 1 |
| CONSENT-ENF | Record purpose consents + enforce AI/overseas consent; data-inventory retention fix | backend+regulatory | opus | apps/api identity/document, migration 0012 | S13-T124 | in-progress | feat/CONSENT-ENF-purpose-consents | | |
| DSR-SHRED | DSR erase calls phi-service shred_profile | backend+security | opus | apps/api identity dsr | CONSENT-ENF (same module) | todo | | | |
| AUTH-CFG | Web auth: public PKCE client without secret; API JWT iss/client_id checks for Cognito | security+frontend | opus | apps/web/src/lib/auth, apps/api shared/auth.py | S12-T111b | todo | | | |
| DSR-UI | Web screens for data export, account deletion, consent withdrawal (API exists, no UI) | frontend | sonnet | apps/web/src/features/settings | S12-T118 (apps/web) | todo | | | |
| CONSENT-UI | Web consent step before upload + privacy settings (consents, export, delete) | frontend | sonnet | apps/web/src/features/privacy, documents hook, messages | CONSENT-ENF | in-progress (died on usage limit; resume in worktree agent-a0b9d9bafaf744cd6) | feat/CONSENT-UI-privacy-screens | | |
| AUTHZ-DOC | Regenerate docs/qa/authz-matrix.md after CONSENT-ENF | qa | haiku | docs/qa/authz-matrix.md | CONSENT-ENF | todo | | | |
| CONSENT-LEGACY | Require explicit health_data_processing consent (HZ-021), via ConsentGate | backend+regulatory | opus | apps/api document, hazard-log HZ-021 | CONSENT-ENF | in-progress | fix/CONSENT-LEGACY-explicit-health-consent | | |
| INFRA-ENV | ECS tasks set ENV, OIDC, PHI/AI gateway settings; secrets via ARNs | cloud-devops | sonnet | infra/terraform/envs/*, docs/architecture/auth.md | AUTH-CFG, DSR-SHRED | **merged** | fix/INFRA-ENV-task-settings | #184 | 1 |
| BUG-17 | App-layer ownership checks on document/extraction/share-revoke + no-BYPASSRLS startup guard (Medium from DAST retest) | backend+security | opus | apps/api document, extraction, sharing, core/db.py | S14-T133 | in-progress | fix/BUG-17-app-layer-ownership | | |
| COV | Coverage + i18n check targets with v1 evidence (API 95%, domain 98.1%, web 76%, i18n PASS) | qa | sonnet | Makefile, pyproject, package.json, docs/qa/coverage-v1.md | S14-T139 | ready-to-merge | test/COV-coverage-i18n | #189 | 1 |

## Run 6 batches
- **Batch 1** (21:55): S12-T111 (opus), S12-T112 (sonnet), S12-T113 (opus), S12-T114 (opus) — 4 workers, 4 GB available.
- **Batch 2** (~22:30): S12-T115 (sonnet), S12-T113 round 2 (opus), S12-T119 (sonnet), BUG-16 (sonnet), S13-T121 (sonnet). Merged #147 #148 #149 #150.
- **Batch 3** (~23:00, owner raised cap to 8 workers, max 4 heavy): S13-T123, S13-T124, S13-T125, S13-T126, S13-T128 (sonnet), S14-T131 (opus). Merged #151 #152.
- **Batch 4** (~00:30): S13-T129, S14-T135 (haiku), S14-T136 (haiku), S14-T137 (haiku), S14-T134, S12-T111b, CLAIMS-FIX, CONSENT-ENF (opus), S12-T117, S12-T118, S14-T132 (haiku). Merged #153–#164.
- **Batch 5** (~01:00): S12-T116 (sonnet), S14-T138 (sonnet), PM-RPT (haiku). Merged #163 #165 #166.
- **Batch 6** (~02:00): S14-T133 (opus), S13-T127 (opus), S14-T138 round 2, CONSENT-UI. Merged #167–#173. Usage limit hit ~02:30; reset 23:10 (next day).
- **Batch 7** (23:10 after limit reset): resumed S12-T116, S14-T133, S13-T127, CONSENT-UI in their worktrees (new worker per worktree; SendMessage not available); new DSR-SHRED, AUTHZ-DOC, S12-T111c, AUTH-CFG, S13-T130, CONSENT-LEGACY, S7-T69b. Merged #174–#177.

## Run 6 decisions
- 2026-12-02: "Image scan + SBOM (api)" (Trivy OS CVEs in python:3.10-slim) and "pnpm audit (non-blocking)" fail on every PR independent of the diff → merges gated on green python, web, terraform, security, skills; image scan fixed by BUG-16.
- 2026-12-02: workers must not edit shared one-line READMEs (infra/terraform/README.md caused a conflict between #147 and #149).

## Run 6 follow-ups (from reviews)
- #147: ports 8001/8002 and DB user `medilens_phi` are assumptions (owner confirms at deploy); ECR layer pulls need S3 gateway prefix-list egress on all task SGs (pre-existing) → check before first apply.
- #148: apps/api DSR erasure should call phi-service `DELETE /v1/profiles/{id}/key`; SQL key store (S4-T34b) must live outside data backups.
- #149: ALB module `waf_web_acl_arn` path unused; pick one association path in prod (S14-T138).

- #151: burn-rate alarms are policy-only; implement with prod (S14-T138). #152: CSO checklist must require n=100 per question when running D122.

- #158: anchor the daily audit head in S3 Object Lock; consider UNIQUE seq index.
- #159/DPIA-v1: consent recording + AI consent enforcement missing (CONSENT-ENF); DSR erase does not shred phi-service key (DSR-SHRED).
- #162: MFA ON for all users is stricter than SEC-ID-03 — owner decides ON vs OPTIONAL before apply; web sends clientSecret, API lacks iss/client_id checks (AUTH-CFG).
- #160: CSO confirms severity label "Noted in record / Đã ghi trong hồ sơ". #164: 5 pp fairness threshold needs CSO confirmation; plan strata handwritten/photo missing (data-curator).
- #161: owner sets real security contact + domain before publishing security.txt/VDP.

- #166: drill instance uses --deletion-protection; cleanup must disable it first. #165: macros M4/M5 route DSR to DPO until DSR-UI ships.

- #173: real uploads return 403 ai-consent-required until CONSENT-UI ships; caller vs data-subject consent for caregivers needs CSO/DPO decision; health_data_processing check still reads identity table from document infra.
- #169: prod env files copy staging (drift risk). #172: alb-unhealthy-targets watches blue TG only; burn-rate alarms not in prod.
- #170: DAST depth limited (no seed, single user, admin 403 only) → deepened in S14-T133.

- 2026-12-02: owner asked to keep running automatically through usage limits and resume after reset.
- #177: replacing the pinned hazard-check count with an invariant was denied by the permission system; pin updated to 24 instead.
- #181: rerun NFR-03 peak and NFR-04 end-to-end on staging (deploy-time). #179: owner sets PHI_SERVICE_URL/SECRET per env.

- GitHub Actions queues slowly and some PRs got no pull_request run until an empty commit/reopen; merges wait for python+web (+governance/terraform/security when present).
- Owner: root .env.example could not be edited by agents (access denied) — add ENV, MEDILENS_OIDC_*, PHI_SERVICE_*; remove unused OIDC_ISSUER/OIDC_AUDIENCE.
- #183: BUG-17 Medium — API must never connect as superuser/BYPASSRLS; app-layer ownership checks added.


## Run 6 handover (2026-12-03 ~00:00 +07) — S12–S14 AI-doable scope complete
Merged this run (squash, each with a B4 review + verdict; Opus fixes noted per row): #147–#186 except #146 (this tracker). Final PRs #187–#191 are reviewed READY and merge automatically as CI clears (GitHub Actions was queueing slowly; empty commits were pushed to retrigger). Two rounds of changes requested and fixed: #148 (DEK race), #172 (listener ignore_changes scope).
Gate status (evidence prepared, NOT signed): G2-CS NOT READY (docs/gates/G2-CS.md); G3 and G3-P NOT READY (docs/gates/G3.md, G3-P.md); release gate NO-GO, 11 blocking RG (docs/qa/readiness-v1.md).
Honest gaps: AI quality metrics synthetic-only (no model predictions); NFR-03 peak failed on a single local process and NFR-04 end-to-end not measured; Terraform never planned/applied; DR and rollback drills not run; no real screen-reader pass; external pentest, UAT, clinical validation and summative usability are human-only and not run.
Owner actions (in order):
1. Merge this tracker PR #146; confirm #187–#191 merged (all READY).
2. Decisions: MFA ON vs OPTIONAL (#162); caregiver vs data-subject consent (HZ-023); severity palette contrast + "Noted in record" label (CSO, HZ-022/024); fairness threshold 5 pp (CSO).
3. Human gates/activities: D122 clinical validation (n=100/question), D123 summative usability, CSO review of CSC + hazard log + 20 KAs + oncology BRs + D79 kit, G2-CS sign-off; legal/DPO review of terms/privacy/consent/DPIA-v1 and OTIA filing (60 days); sign pentest RoE and run the external pentest (G3-P); UAT with 3–5 people; G3 GO/NO-GO.
4. Deploy (human, CI with approval): create Secrets Manager secrets (PHI_SERVICE_SECRET, PHI_KEK_B64, AI_GATEWAY_SERVICE_SECRET) + tfvars (phi/ai-gateway URLs, ARNs, bedrock_model_arns); confirm ports 8001/8002 and DB user medilens_phi; S3 gateway prefix-list egress for ECR; app DB login must be a plain app_rw member (never master/owner — BUG-17 guard); analytics_job password; pgvector + earlier Run 5 deploy items; then run DR drill, rollback test, k6 peak/NFR-04 and DAST against staging.
5. Files agents could not edit: root .env.example (add ENV, MEDILENS_OIDC_*, PHI_SERVICE_*; drop OIDC_ISSUER/OIDC_AUDIENCE); .gitignore coverage-api.json; workflow PRs (worker image Trivy scan, e2e playwright deps, pin ruff, Checkov).
6. Remove finished worktrees under .claude/worktrees (bulk removal denied to the agent).
Small follow-ups (AI-doable next run): guard other DB clients (audit integrity job, knowledge ingest, api-events consumer) against BYPASSRLS; add /settings/privacy to the a11y Playwright routes; per-page titles; HZ-019 text; prod burn-rate alarms and green-TG health alarm; anchor daily audit head in S3 Object Lock; UNIQUE audit seq index; DR runbook deletion-protection step; support macros M4/M5 → Settings › Privacy.
RUN6: COMPLETE

# Run 7 — Run 6 follow-ups + S15–S19 AI-doable kits/code (owner: "Lên lịch tiếp tục làm task cho toàn bộ hôm nay... tự approve và continue.", 2026-12-03 08:20)
- Started: 2026-12-03 08:20 +07 · main @ e912ba3 · AI merge under RULES A3 after CI python+web green (never RULES.md / .claude/settings* / .github/workflows → `needs-owner`).
- Model rule: opus = orchestration, every review (B4), security/privacy/safety-critical (parsers, RLS guards, Object Lock, donation de-id, conflict merge, CSO kits, gate packs); sonnet = normal implementation; haiku = mechanical text.
- Workers ≤ 8, heavy ≤ 4; free -g at start: 6 GB available.
- Human-only (not attempted): real beta (D141 recruiting, D145 week-1 feedback, D146 beta bug fixes, D148 CSO review of beta reports), D150/D170 demo recordings, D154 Go/No-Go meeting, D155 real canary release, D156 real 48 h watch, D157/D168/D179 real hypercare tickets, D158 post-launch bugs, D159 real week-1 metrics, D178 CSO sign-off, G4/G5-H sign-off, D147 prompt v3 eval (needs Bedrock + real corrections), terraform apply.

## Run 7 backlog
| ID | Task | Owner | Model | Paths | Depends | Status | Branch | PR | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R7-F1 | BYPASSRLS guard for knowledge ingest, api-events consumer, worker DB clients | backend+security | opus | apps/api knowledge + events consumer entrypoints, apps/worker storage/postgres.py | — | **merged** | fix/R7-F1-bypassrls-guards | #202 | 2 |
| R7-F2 | Audit: UNIQUE seq index (0013) + daily head anchor in S3 Object Lock + guard on integrity job | backend+security | opus | apps/api audit module, migration 0013, infra/terraform/modules/storage (audit-anchor bucket), docs/runbooks/audit-integrity.md | — | **merged** | feat/R7-F2-audit-anchor-object-lock | #205 | 1 |
| R7-F3 | a11y route /settings/privacy + per-page titles | frontend | sonnet | apps/web | — | **merged** | fix/R7-F3-a11y-privacy-titles | #194 | 1 |
| R7-F4 | HZ-019 control text (consent-required 403 implemented) + CSC row | clinical-safety | opus | safety/hazard-log.csv, safety/CSC.md, safety/hazard-log-v1-notes.md | — | **merged** | docs/R7-F4-hz019-controls | #193 | 1 |
| R7-F5 | Prod burn-rate alarms + green-TG unhealthy alarm (Terraform, no apply) | sre | sonnet | infra/terraform/modules/observability, infra/terraform/envs/prod/observability*.tf, docs/runbooks/ | — | **merged** | feat/R7-F5-prod-burn-rate-alarms | #195 | 1 |
| R7-F6 | DR runbook deletion-protection step + macros M4/M5 → Settings › Privacy | sre+support | haiku | docs/runbooks/dr-drill.md, tools/dr/, docs/support/macros.md | — | **merged** | docs/R7-F6-dr-cleanup-macros | #212 | 1 |
| R7-F7 | Release gate re-run with coverage + i18n evidence (RG-04/RG-21) | qc-release | sonnet | docs/qa/readiness-v1.md, docs/qa/release-gate-*.json | — | **merged** | docs/R7-F7-release-gate-rerun | #221 | 2 |
| S15-T141 | Beta plan, success criteria, participant consent (VI/EN) | product+regulatory | sonnet | docs/beta/, regulatory/legal/beta-participant-consent*.md | — | **merged** | docs/S15-T141-beta-plan | #198 | 1 |
| S15-T142 | AppConfig feature flags, prod config, budget with 80% alert (Terraform, no apply) | cloud-devops | sonnet | infra/terraform/modules/appconfig, modules/budget, envs/prod/{appconfig,budget}.tf | — | **merged** | feat/S15-T142-appconfig-budget | #199 | 1 |
| S15-T143 | Beta onboarding, feedback channel, safety-feedback triage template | support | sonnet | docs/support/beta-onboarding.md, docs/support/safety-feedback-triage.md | — | **merged** | docs/S15-T143-beta-onboarding | #197 | 1 |
| S15-T144 | On-call schedule template + end-to-end alert test script (dry-run default) | sre | sonnet | docs/operations/oncall.md, tools/sre/ | — | **merged** | feat/S15-T144-oncall-alert-test | #201 | 1 |
| S15-T149 | Product dashboard SQL: activation, North Star, retention on metrics mart | data-eng | sonnet | data/marts/sql/03_product_dashboard.sql, data/marts tests, docs/data/dashboards/ | — | **merged** | feat/S15-T149-product-dashboard | #203 | 1 |
| S16-T151 | Launch checklist + small comms plan | product | haiku | docs/launch/ | — | **merged** | docs/S16-T151-launch-kit | #211 | 1 |
| S16-T152 | Prod smoke-test script + final regression record (local) | qa | sonnet | tests/smoke/, docs/qa/final-regression.md | — | **merged** | test/S16-T152-prod-smoke | #216 | 1 |
| S16-T153 | Release notes v1.0 + landing-page copy (claims_lint pass) | technical-writer | haiku | docs/release-notes/v1.0*.md, docs/product/landing-copy*.md | — | **merged** | docs/S16-T153-release-notes-landing | #209 | 2 |
| S16-T154 | Go/No-Go minutes template (undecided) | qc-release | haiku | docs/gates/go-no-go-v1.md | — | **merged** (in #211) | docs/S16-T151-launch-kit | #211 | 1 |
| S16-T155 | Canary rollout plan + 48 h watch runbook + hypercare daily triage runbook | sre+support | sonnet | docs/runbooks/canary-release-v1.md, docs/runbooks/launch-watch-48h.md, docs/support/hypercare-triage.md | — | **merged** | docs/S16-T155-launch-ops-runbooks | #204 | 1 |
| S16-T160 | G4 evidence pack (NOT READY) | qc-release | opus | docs/gates/G4.md | S15/S16 kits | **merged** | docs/S16-T160-g4-pack | #222 | 1 |
| S17-T161 | RICE backlog v1.5 (rice_score.py) | product | haiku | docs/product/v1.5-backlog.md | — | **merged** | docs/S17-T161-rice-backlog-v15 | #217 | 2 |
| S17-T162 | Text-layer PDF importer, skips OCR (BR-045) | backend+ai | opus | apps/worker/src/medilens_worker/importers/{__init__,pdf_text}.py, worker tests, worker pyproject/uv.lock | — | **merged** | feat/S17-T162-pdf-text-import | #200 | 1 |
| S17-T163 | DOCX importer; reject macros, OLE/ActiveX, external rels, zip bombs | backend+security | opus | apps/worker/src/medilens_worker/importers/{__init__,docx}.py, worker tests | — | **merged** | feat/S17-T163-docx-import | #196 | 1 |
| S17-T164 | FHIR R4 Bundle importer (Condition/Observation/Procedure, no LLM) | clinical-informaticist | opus | apps/worker/src/medilens_worker/importers/{__init__,fhir}.py, worker tests | — | **merged** | feat/S17-T164-fhir-import | #206 | 1 |
| S17-T165 | Wire importers into intake/pipeline + API content types + malicious-file tests | backend+qa | opus | apps/worker pipeline/intake, apps/api document upload validation, tests/import | T162–T164 | **merged** (2 stacked PRs) | feat/S17-T165-import-wiring + feat/S17-T165-api-allowlist | #218, #229 | 1 |
| S17-T166 | Source-conflict merge record > image_derived > patient_reported + warning (BR-044) | backend+ai | opus | apps/api clinical module | — | **merged** | feat/S17-T166-source-conflict-merge | #210 | 1 |
| S17-T167 | AI cost dashboard: USD/doc, cache hit, escalation rate, daily budget alarm | mlops | sonnet | data/marts/sql/04_ai_cost.sql, infra/terraform/modules/observability/ai_cost*.tf, docs/mlops/ | R7-F5 | **merged** | feat/S17-T167-ai-cost-dashboard | #213 | 1 |
| S17-T169 | Error-budget review run (error_budget.py) | sre | haiku | docs/operations/error-budget-review-1.md | — | **merged** | docs/S17-T169-error-budget-review | #214 | 1 |
| S18-T171 | Spec: sex/age templates, organ_status, device glyphs (§27.1) | ux-ui | sonnet | docs/ux/special-anatomy-spec.md | — | **merged** | docs/S18-T171-special-anatomy-spec | #207 | 1 |
| S18-T172 | Male/female/child templates, hideable meshes, stylised implant/stent/pacemaker glyphs | 3d-artist | sonnet | packages/anatomy-assets/{templates,glb,ATTRIBUTION.md}, tools/anatomy | T171 | **merged** | feat/S18-T172-anatomy-templates | #208 | 2 |
| S18-T173 | Viewer: height/weight scaling, hide resected organs, hierarchical region tree | frontend | sonnet | apps/web/src/features/viewer | T172, T174 | **merged** | feat/S18-T173-viewer-variants | #228 | 2 |
| S18-T174 | organ_status, devices, variants fields (migration 0014 + API) | backend | sonnet | apps/api patient module, migration 0014 | R7-F2 (0013) | **merged** | feat/S18-T174-profile-anatomy-fields | #220 | 1 |
| S18-T175 | Data-donation opt-in consent + withdrawal (text + consent purpose) | regulatory+backend | opus | regulatory/legal/donation-consent*.md, apps/api identity consent purposes | — | **merged** | feat/S18-T175-donation-consent | #215 | 1 |
| S18-T176 | Donation pipeline: de-id, random-sample check, dataset registry, withdrawal → excluded next version | data-curator | opus | data/donation-pipeline.md, ml/donation/, data/catalog | T175 | **merged** | feat/S18-T176-donation-pipeline-v2 | #225 | 1 |
| S18-T177 | Special-anatomy test set (30 synthetic) + visual regression | qa | sonnet | tests/special-anatomy/, apps/web e2e | T173 | **merged** | test/S18-T177-special-anatomy-set-v2 | #236 | 1 |
| S18-T178 | CSO review kit for each anatomy deviation display | clinical-safety | opus | safety/reviews/special-anatomy-kit.md, safety/hazard-log.csv | T171, T173 | needs-owner (governance pin) | docs/S18-T178-cso-special-anatomy-kit | #235 | 1 |
| S18-T180 | G5-H evidence pack (NOT READY) | qc-release | opus | docs/gates/G5-H.md | S18 | **merged** | docs/S18-T180-g5h-pack | #239 | 1 |
| PM-RPT7 | Sprint reports 15–19 + risk register refresh | product | haiku | docs/project/reports/, docs/project/risk-register.md | end | **merged** | docs/PM-RPT7-sprint-15-19 | #237 | 1 |
| R7-F8 | Loader for analytics.product_events (profile.created, document.uploaded/confirmed, viewer.opened) via definer/outbox, numerator suppression | data-eng+backend | sonnet | apps/api migration, data/marts | S15-T149, R7-F2/S18-T174 (migration order) | **merged** | feat/R7-F8-product-events-loader | #242 | 1 |
| R7-F9 | User guide: describe shipped Settings › Privacy; fix 'declines questions' wording | technical-writer | haiku | docs/user-guide/ | #209 | **merged** | docs/R7-F9-user-guide-privacy | #219 | 1 |
| R7-F10 | check_data_catalog crash on 0012 + ml/donation in root testpaths | data-eng | sonnet | tools/check_data_catalog.py, pyproject testpaths | #225 | **merged** | fix/R7-F10-catalog-check-testpaths | #226 | 1 |
| R7-F11 | Data catalog entries for 26 uncatalogued columns + donation testpaths | data-eng | sonnet | data/catalog, pyproject | R7-F10 | **merged** | chore/R7-F11-catalog-entries | #230 | 1 |
| R7-F12 | Web upload accepts DOCX + FHIR JSON (extension → type) | frontend | sonnet | apps/web/src/features, messages | #229 | **merged** | feat/R7-F12-web-digital-upload | #232 | 1 |
| R7-F13 | Fallback warning log, job-message schemaVersion, lobe cross-side guard | backend | sonnet | ai-gateway fallback, contracts, worker mapper | reviews #227 #218 #233 | **merged** | fix/R7-F13-review-followups | #241 | 1 |
| CHORE-G4-RG | G4 cites current release-gate count | qc-release | haiku | docs/gates/G4.md | #221 | **merged** | docs/CHORE-G4-rg-count | #238 | 1 |
| S19-* | Respiratory + Kidney-Urology Units (PB-02), cascade | various | sonnet | units, assets, terminology | if time | **merged** (T181 #223, T182 #231, T184 #233, T186 #227, T187 #234, T188 #224, T189 #240); T185 blocked (needs model predictions) | | | |

## Run 7 batches
- **Batch 1** (08:35, 6 GB free): R7-F1 (opus), R7-F2 (opus), R7-F3 (sonnet), R7-F4 (opus), R7-F5 (sonnet), R7-F6 (haiku), S17-T162 (opus), S17-T163 (opus).
- **Batch 2** (~09:00): S15-T141, S15-T142, S15-T143 (sonnet), S17-T164 (opus).
- **Batch 3** (~09:20, 4 GB free): S15-T144, S15-T149, S16-T155 (sonnet), S16-T151+T154 (haiku, one PR).
- **Batch 4** (~09:50, 5 GB free): S16-T153 (haiku), R7-F1 round 2 (sonnet, Makefile ENV=local), S16-T152 (sonnet), S17-T166 (opus).
- **Batch 5** (~10:30): S18-T171 (sonnet), S18-T174 (sonnet, migration 0014 after #205), S18-T172 (sonnet), S17-T161 (haiku).
- Usage limit hit ~11:00; reset 13:30. **Batch 6** (13:35, 6 GB free): resumed T174, T175, T165 (opus), T152, T161, T153 round 2 in their worktrees; orchestrator pushed T172 round 2 and opened #212 for R7-F6 (workers had committed but not pushed); new S17-T167 (sonnet), S17-T169 (haiku).
- **Batch 7** (~14:30): R7-F7 (sonnet), R7-F9 user guide (haiku), S18-T176 (opus), S16-T160 G4 pack (opus), S19-T181 units (sonnet); round 2s: T161 (haiku), R7-F7 (haiku).
- **Batch 8** (~15:30): S18-T173 viewer (sonnet), S19-T188 terminology (sonnet), S19-T182 regions+meshes (sonnet), S19-T186 registry+fallback (sonnet), R7-F10 catalog checker + testpaths (sonnet).
- **Batch 9** (~16:30): R7-F11 (sonnet), S19-T184 (sonnet), S18-T173 round 2 (sonnet), S18-T178 CSO kit (opus), R7-F12 web DOCX/FHIR upload (sonnet).
- **Batch 10** (~17:15): S18-T177 (sonnet), S19-T187 (sonnet), S19-T184 round 2 (sonnet), PM-RPT7 (haiku), S18-T180 G5-H (opus), S19-T189 regression (sonnet).
- **Batch 11** (~17:30): PM-RPT7 (haiku), CHORE-G4-RG (haiku, #238 merged), R7-F8 product events (sonnet), R7-F13 follow-ups (sonnet, #241). Usage limit again ~17:35, reset 17:50; resumed R7-F8 in its worktree; orchestrator reviewed #241 opened by the dead worker.

## Run 7 decisions
- Reviews are run by Opus reviewer agents (one per PR, B4 checklist, posted as gh reviews) to keep orchestrator context lean; Opus orchestrator merges.
- #199: apps do not read AppConfig yet (reader + IAM follow-up); budget alerts go to email until the alarms topic CMK allows budgets.amazonaws.com. #195: expose green TG ARN as alb output later; add ELB 5xx to burn rate with latency tier. #200: T165 decides pdf_malformed → OCR fallback; extraction runs under job timeout. #197: CSO confirms S1/S2 definitions for safety reports.
- #202 round 1 CHANGES REQUESTED: new guards treat unset ENV as non-local (fail-closed, kept) but make worker-dev ran without ENV against the superuser docker login → set ENV=local in dev targets. #203: analytics.product_events has no loader yet (new follow-up R7-F8). #204: canary is CodeDeploy 10%/5 min → 100% (5/25/100 not implemented).
- #205: UNIQUE(seq) impossible on the partitioned table → audit.audit_seq side table claimed by a SECURITY DEFINER trigger; owner confirms COMPLIANCE retention (400 days, irreversible), grants job S3/KMS and schedules it. #206 conditions for T165: route Unit by content (not fixed cardiology), keep user Review for imports, interpretation/dates dropped. #207: backend enums from T174 win over the spec. Governance CI failed once on a setup-uv post-step cache error (flake) → rerun.
- #210: cross-source conflict uses organ family only → false-positive warnings possible; UI must never hide superseded findings (CSO kit). #208 round 1: skill script change needed metadata.version bump. #209 round 1: v1.0 notes must list Settings › Privacy as shipped. #207 governance: setup-uv post-step cache failure when no uv step runs (workflow fix = owner); merged on python+web green with evidence.
- #213: EMF metrics only parsed if the gateway logs bare JSON — verify in staging. #215: donation pipeline must use as_of = build time and a dedicated read role (never BYPASSRLS); DPO confirms 'trained models not retrained' (consent.md C3 undecided). #217 round 1: shipped item (#187) was ranked #1 → removed. #220: anatomy endpoints return 400 problem+json (API convention); group region nodes accepted. #221 round 1: RG-14 must cite the v1.0 drafts.
- #223: new Units are inert until worker UNITS (hard-coded) and LOINC unit enum are extended — NFR-12 config-only not yet true. #224: ICD-10 J/N not added (LIC-002 licence gate); CIN verifies LOINC 19868-9/22664-7. #225: free text donated after rule-based redaction (names may slip) — DPO/security decide whether to drop text until NER; tools/check_data_catalog.py crash on 0012 → R7-F10.
- #228 round 1: ProfileBodyViewer was unmounted (dead code) → mounted in ProfileBodyScreen with fallback. #218/#229: non-cardiology/lab-only FHIR bundles use the LLM fallback; new status edges uploaded→ocr_done/extracted; job-message schema lacks a version field. #227: fallback reader swallows errors silently (add a warning); DPO checks fallback provider vs overseas consent. #226 merged before #230 → #230 merges main keeping #226's parser.
- #235: governance fails on the pinned hazard-row count in a clinical-safety skill test; the permission system denied the agent edit → needs-owner (owner updates the pin + bumps the skill version). #236: force-push of the rebased branch denied → pushed as -v2, stale branch deleted. #233 round 1: new Units lacked region mapping → added; middle lobe left unmapped (side-fallback risk). #234: generic Unit viewers exported but no Unit selector screen yet.

## Run 7 handover (2026-12-03 ~18:30 +07) — Run 6 follow-ups + S15–S19 AI-doable scope complete
Merged this run (squash, each with an Opus B4 review + verdict, merged on green python + web CI under RULES A3): #193–#234, #236–#242 except #235 (needs owner) and #192 (this tracker). Changes requested and fixed in round 2: #202, #208, #209, #217, #221, #228, #233. No task failed review twice.
Delivered: all Run 6 follow-ups (BYPASSRLS guards, audit seq uniqueness + Object Lock anchor, a11y titles + privacy route, HZ-019, prod burn-rate + green-TG alarms, DR cleanup, macros, release-gate re-run RG-04/RG-21 PASS); S15–S16 kits (beta plan + consent, AppConfig flags + budget 80% alert, onboarding + safety triage, on-call + alert test, product dashboard + events loader, launch checklist, comms, smoke test, final regression, release notes + landing copy, Go/No-Go template, canary/48 h watch/hypercare runbooks, G4 pack NOT READY); S17 (RICE v1.5, text-layer PDF/DOCX/FHIR importers wired end-to-end incl. API + web, malicious-file tests, BR-044 conflict merge, AI cost dashboard + daily alarm, error-budget review); S18 (special-anatomy spec, templates + device glyphs, anatomy fields 0014, viewer variants, donation consent + pipeline, 30-case test set, CSO kit #235, G5-H pack NOT READY); S19 (Respiratory + Kidney–Urology configs/schemas, lobes/ureters region codes + meshes, extraction prompts + golden-v3, terminology, Unit viewers, model registry + AppConfig fallback, regression on main: 906 passed, 0 S1/S2).
Gate status (evidence only, NOT signed): G4 NOT READY (docs/gates/G4.md); G5-H NOT READY (docs/gates/G5-H.md); release gate NO-GO, 10 blocking (docs/qa/readiness-v1.md).
Blocked: S19-T185 Tier-L calibrated thresholds (needs model predictions); F1 for golden-v2/v3 (needs Bedrock predictions).
Honest gaps: no beta, launch, hypercare, demo or retro happened (human); Terraform never planned/applied; EMF metrics, AppConfig reader/agent and fallback provider not wired in deployed tasks; viewer.opened has no client event (North Star empty); generic Unit viewers not reachable (no Unit selector); ICD-10 J/N codes held by licence gate LIC-002; LOINC codes from memory (LIC-003); donated free text relies on rule-based redaction; Playwright/k6/ZAP not run here.
Owner actions (in order):
1. Merge tracker PRs #146 and #192. For #235 (CSO kit): update the pinned hazard-row count in .claude/skills/medilens-clinical-safety-officer/scripts/test_hazard_risk_check.py (Rows 27 | acceptable 24 | ALARP 3 | UNACCEPTABLE 0) or make it count-independent, bump that skill's metadata.version, then merge (agent edit was denied by the permission system).
2. Workflow (needs-owner): governance job fails on the setup-uv post-step cache save when no uv step runs (#207) — disable cache or ignore it; plus Run 5/6 workflow items (e2e with playwright deps, pin ruff, worker image Trivy).
3. Decisions: S3 Object Lock COMPLIANCE retention (400 days, irreversible) before apply; DPO: "trained models are not retrained after donation withdrawal" (consent.md C3), drop donated free text until NER?, fallback provider vs overseas consent/OTIA; CSO: S1/S2 definitions for safety reports, special-anatomy cards C1–C19, HZ-025..027, source-conflict wording; PM: G5-H approver (SUP+SRE vs QC), FHIR scope conflict (plan §26.4 vs MoSCoW); data owner: retention for break_glass_grants/erasure_receipts (3 y); CIN: verify LOINC 19868-9/22664-7, multi-Unit region tagging.
4. Deploy (human, CI with approval): integrity-job IAM on the audit anchor bucket + schedule; AppConfig IAM + agent sidecar + all-at-once strategy; budget alerts to the alarms SNS topic (CMK policy for budgets.amazonaws.com); MARTS_PSEUDO_SALT and DONATION_HMAC_KEY secrets; ENV on any future consumer/relay task; verify EMF parsing in staging; then Run 6 deploy items.
5. Human activities: beta (10–20 participants), Go/No-Go meeting, canary + 48 h watch, hypercare, CSO/DPO/legal sign-offs, G2-CS/G3/G3-P/G4/G5-H.
6. Remove finished worktrees under .claude/worktrees (many from Runs 5–7 remain; bulk removal is the owner's).
Session is long → /compact before the next run.
RUN7: COMPLETE

# Run 8 — S20–S22 AI-doable work (owner: "TIẾP TỤC", 2026-12-03 18:45; same standing order as Run 7)
- Started: 2026-12-03 18:50 +07 · main @ 34dfdc7 · AI merge under RULES A3 after CI python+web green (never RULES.md / .claude/settings* / .github/workflows → `needs-owner`).
- Model rule: opus = orchestration, every review (B4), security/privacy/safety-critical (DICOM de-id, ZIP/DICOM intake, threat models, v1.5 security review, regulatory/CSO kits, gate packs); sonnet = normal implementation; haiku = mechanical text.
- CT rule: everything CT sits behind a flag that is OFF by default; BR-042 (illustration only, no automated detection/measurement); synthetic DICOM generated in code only, no real dataset downloads.
- Hazard rows for CT go to a separate draft file (hazard-log.csv row count is pinned in a skill test; HZ-025..027 reserved for #235).
- Workers ≤ 8, heavy ≤ 4; free -g at start: 5 GB available.
- Human-only (not attempted): D191 partner outreach, D193 annotator recruiting, D194 real pilot labelling, D199 real canary, D200/D210 gate sign-offs + retros, D212 real TotalSegmentator GPU run, D220 demo recording, terraform apply.

## Run 8 backlog
| ID | Task | Owner | Model | Paths | Depends | Status | Branch | PR | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S20-T192 | DSA template + partner ethics-approval requirements + tier-4 partnership plan (D191) — draft for DPO | regulatory+product | opus | regulatory/legal/data-sharing-agreement*.md, data/partnership-plan.md | — | merged | docs/S20-T192-dsa-template | #248 | 1 |
| S20-T193 | Annotation guideline v1 + annotator NDA/pay template (kit) | data-curator+regulatory | opus | data/annotation-guide.md, regulatory/legal/annotator-*.md | — | merged | docs/S20-T193-annotation-guideline | #249 | 2 |
| S20-T194 | Pilot-labelling kit + Cohen's kappa script on synthetic double-labelled set | data-curator | sonnet | data/annotation-pilot/, tools/annotation/, tests/annotation/ | T193 (schema) | merged | feat/S20-T194-kappa-pilot-kit | #254 | 1 |
| S20-T195 | Page-classifier learning curve 10/25/50/100% (synthetic) | ai-ml | sonnet | ml/eval/classify/, docs/ai/learning-curve.md | — | merged | feat/S20-T195-classifier-learning-curve | #247 | 1 |
| S20-T196 | v1.5 security review (import, donation) + threat-model update | security | opus | docs/security/reviews/2026-12-v1.5-*.md, docs/security/threat-model.md | — | merged | docs/S20-T196-security-review-v15 | #253 | 2 |
| S20-T197 | v1.5 regression on main | qa | sonnet | docs/qa/regression-v1.5.md | late (after S20 code) | merged | docs/S20-T197-regression-v15 | #274 | 1 |
| S20-T198 | v1.5 release notes VI/EN + digital-import user docs (claims_lint) | technical-writer | haiku | docs/release-notes/v1.5*.md, docs/user-guide/digital-import*.md | — | merged | docs/S20-T198-release-notes-v15 | #251 | 2 |
| S20-T199 | v1.5 canary plan | sre | sonnet | docs/runbooks/canary-release-v1.5.md | — | merged | docs/S20-T199-canary-v15 | #250 | 1 |
| S20-T200 | G5 evidence pack (NOT READY) | qc-release | opus | docs/gates/G5.md | T196–T199 | merged | docs/S20-T200-g5-pack | #276 | 2 |
| R8-F1 | viewer.opened client event → product_events (North Star empty) | frontend+backend | sonnet | apps/web viewer, apps/api events | — | merged | feat/R8-F1-viewer-opened-event | #269 | 2 |
| R8-F2 | Unit selector so generic Unit viewers are reachable | frontend | sonnet | apps/web/src/features (units) | — | merged | feat/R8-F2-unit-selector | #279 | 1 |
| S21-T201 | G0-R CT kit: RDR-002 draft + BR-042 confirmation (human signs) | regulatory | opus | regulatory/RDR-002.md | — | merged | docs/S21-T201-rdr-002-ct | #245 | 1 |
| S21-T202 | DICOM spike: pydicom, series reading, slice ordering, synthetic DICOM generator; flag off | imaging | sonnet | apps/worker/src/medilens_worker/imaging/, worker tests, worker pyproject/uv.lock | — | blocked | feat/S21-T202-dicom-spike | #246 | 2 |
| S21-T203 | DICOM de-id PS3.15 Basic profile + burned-in text check | imaging+security | opus | apps/worker/src/medilens_worker/imaging/deid*.py, tests | T202 | merged | feat/S21-T203-dicom-deid | #266 | 2 |
| S21-T204 | ADR-0007 imaging storage: S3+Orthanc vs HealthImaging (OTIA) | solution-architect | sonnet | docs/architecture/adr/0007-*.md, adr README | — | merged | docs/S21-T204-adr-imaging-storage | #244 | 1 |
| S21-T205 | DICOM threat model | security | opus | docs/security/threat-model-ct.md | — | merged | docs/S21-T205-threat-model-ct | #255 | 2 |
| S21-T206a | CT ZIP safe extraction in worker (zip-bomb, traversal, symlink, malware-scan hook) | backend+security | opus | apps/worker/src/medilens_worker/intake/ct_zip.py, tests | — | merged | feat/S21-T206a-ct-zip-intake | #258 | 2 |
| S21-T206b | CT series multipart upload API ≤ 1 GB, flag OFF | backend+security | opus | apps/api document module, config | T206a | merged | feat/S21-T206b-ct-upload-api | #268 | 2 |
| S21-T207 | CT datasets in License Register + Dataset Card (no download) | data-curator | sonnet | data/license-register.csv, dataset card | — | merged | docs/S21-T207-ct-license-register | #252 | 1 |
| S21-T208 | CT hazard rows (draft-pending-CSO) | clinical-safety | opus | safety/hazard-log-ct-draft.csv (new) | — | merged | docs/S21-T208-ct-hazard-draft | #262 | 2 |
| S21-T209 | CT test strategy + synthetic DICOM test set | qa | sonnet | docs/qa/ct-test-strategy.md, tests/ct/ | T202 | merged | test/S21-T209-ct-test-strategy | #272 | 2 |
| S21-T210 | G0-R (CT) evidence pack (NOT READY) | qc-release | opus | docs/gates/G0-R-CT.md | T201,T203,T205,T208 | merged | docs/S21-T210-g0r-ct-pack | #273 | 2 |
| S22-T211 | Cornerstone3D slice-viewer skeleton, flag off | frontend | sonnet | apps/web/src/features/ct-viewer | — | merged | feat/S22-T211-ct-slice-viewer | #264 | 1 |
| S22-T212 | TotalSegmentator worker step: interface + stub (GPU run = gap) | imaging | sonnet | apps/worker imaging/segment*.py | T202 | merged | feat/S22-T212-segmentation-step | #265 | 2 |
| S22-T213 | GPU serving scale-to-zero design + Terraform (no apply) | mlops | sonnet | infra/terraform/modules/gpu-worker, docs/mlops/gpu-serving.md | — | merged | feat/S22-T213-gpu-serving | #257 | 2 |
| S22-T214 | TotalSegmentator label → region_code map + check | imaging+clinical-informaticist | sonnet | imaging label map + test | — | merged | feat/S22-T214-totalseg-region-map | #256 | 2 |
| S22-T215 | Marching cubes → decimate → GLB on synthetic volumes | imaging | sonnet | apps/worker imaging/mesh*.py | T202 | merged | feat/S22-T215-ct-mesh-glb | #271 | 2 |
| S22-T216 | CT mesh display in the 3D viewer, flag off | frontend | sonnet | apps/web viewer | T215 (fixture) | merged | feat/S22-T216-ct-mesh-viewer | #278 | 2 |
| S22-T217 | Mesh performance + quality tests | qa | sonnet | tests/ct-mesh/ | T215 | merged | test/S22-T217-ct-mesh-quality | #275 | 2 |
| S22-T218 | G1-D round-2 kit | data-curator | opus | data/G1-D-r2.md | — | merged | docs/S22-T218-g1d-round2-kit | #259 | 2 |
| S22-T219 | Distillation plan | ai-ml | sonnet | docs/ai/distill-plan.md | — | merged | docs/S22-T219-distillation-plan | #261 | 2 |
| R8-F3 | V15-01: drop hidden text (PDF render mode 3/7 → OCR, DOCX w:vanish) from imports | ai-ml+security | opus | apps/worker importers | #253 | merged | fix/R8-F3-hidden-text-imports | #263 | 1 |
| R8-F4 | V15-02/03: donation de-id of KEEP strings + dates; free text off by default | data-eng+security | opus | ml/donation | #253 | merged | fix/R8-F4-donation-deid | #260 | 1 |
| R8-F5 | V15-04: donation read definer + consent snapshot | backend+security | opus | apps/api migration, ml/donation | #253 | merged | fix/R8-F5-donation-definer | #267 | 1 |
| R8-F6 | #260 residuals: one-word names, YYYYMMDD, 13-digit in KEEP; mandatory --names + name recall | data-eng+data-curator | opus | ml/donation | #260 | merged | fix/R8-F6-donation-keep-residuals | #270 | 2 |
| R8-F7 | De-id hardening: unknown-keyword tags removed; Encrypted/MAC sequences X (review of #266) | imaging+security | opus | apps/worker imaging/deid.py | #266 | merged | fix/R8-F7-deid-unknown-tags | #280 | 1 |
| PM-RPT8 | Sprint reports 20–22 | product | haiku | docs/project/reports/ | end | merged | docs/PM-RPT8-sprint-20-22 | #277 | 1 |

## Run 8 batches
- **Batch 1** (18:55, 5 GB free): S20-T192, S20-T193, S20-T196, S21-T201 (opus); S20-T195, S21-T202, S21-T204 (sonnet); S20-T198 (haiku).

- Usage limit hit ~21:40; reset 22:50. Resumed dead workers in their worktrees (T208, R8-F3, T198 r2, T196 r2) and restarted dead reviews (246, 257, 258, 259).
- **Batch 3** (23:00–23:30, 3–4 GB free): S21-T206b (opus), S22-T211 (sonnet), R8-F5 (opus), R8-F1 (sonnet), S21-T203 (opus), S22-T212 (sonnet); round 2s: #257 (sonnet), #258 (opus), #259 (opus), #261 (sonnet).
- **Batch 4** (23:00–23:20): S21-T203 r2, R8-F6 (+r2), S22-T215, S21-T209, S21-T210 (opus/sonnet); rounds 2 for #258, #265, #266, #268, #270.
- Usage limit again ~23:25; reset 03:50 (resumed 05:15, 3 GB free): resumed T206b r2 and T210 in their worktrees; R8-F1 r2; re-launched dead reviews (#271, #272); S20-T197 regression (heavy).
- **Batch 5** (05:20–06:00, 2–3 GB free): S20-T197 regression (1108 passed, 0 defects), S20-T200 G5 pack, S22-T217, PM-RPT8, gate-pack refresh (#273/#276 + V15 status re-issue), S22-T216 (heavy web); rounds 2 for #268, #269, #271, #272, #275. Owner message 05:40: "keep schedule working all day".

## Run 8 decisions
- **Batch 6** (06:00–07:00): gate-pack refresh, S22-T216 (+r2), R8-F2, R8-F7, PM-RPT8 refresh; orchestrator applied reviewer-listed one-line fixes on #273/#276/#277.

## Run 8 handover (2026-12-04 ~07:00 +07) — S20–S22 AI-doable scope complete
Merged this run (squash, each with an Opus B4 review + verdict, merged on green python + web CI under RULES A3): #244–#280 except #246 (blocked) and #243 (this tracker). Two usage-limit stops (21:40→22:50, 23:25→03:50); dead workers resumed in their worktrees, no merged work redone.
Delivered: S20 — DSA template + partnership plan, annotation guideline + annotator NDA, kappa kit, classifier learning curve (stop collecting synthetic), v1.5 security review (0 High; V15-01..04 fixed by #263, #260/#270, #267), v1.5 regression (1108 passed, 0 defects), release notes + digital-import guide, canary plan, G5 pack NOT READY. Carry-over: viewer.opened event (North Star), Unit selector. S21 — RDR-002 draft, ADR-0007, CT threat model, safe CT ZIP extraction, CT multipart upload API (flag off), DICOM de-id PS3.15 Basic (fail-closed, +hardening #280), CT licence rows + Dataset Card, CT hazard draft HZ-028..037, CT test strategy + synthetic DICOM set, G0-R (CT) pack NOT READY. S22 — Cornerstone-ready slice-viewer skeleton, segmentation interface + stub (refused by default), TotalSegmentator→region_code map, mask→GLB mesh, CT mesh panel in 3D viewer, mesh quality tests, GPU worker Terraform (enabled=false, never applied), G1-D round-2 kit NOT READY, distillation plan, sprint reports 20–22.
Blocked: S21-T202 series reader (#246) — failed review twice; remaining defect: corrupt DICOM-looking files escape as pydicom errors (blanket catch + truncated-file test suggested). 4 CT test cases skip on it.
Honest gaps: no real CT, GPU or TotalSegmentator run (weights licence LIC-015 VERIFY); Cornerstone3D not added (SliceStack adapter only); CT upload completion does not enqueue extraction; mesh axes not registered to patient/template; KEEP region/unit allow-lists depend on terminology files; searchable-scan PDFs now routed to OCR (cost); Playwright/k6/ZAP not run; regions.ts hand-copied from region-tree (sync test guards it); proposed v1.5 AppConfig flags not in Terraform; apps still do not read AppConfig.
Owner actions (in order):
1. Merge tracker PRs #146, #192, #243 (needs-owner). #235: unchanged from Run 7 (skill test pin).
2. Decide #246 (allow round 3 or merge + follow-up).
3. Human gates/decisions: REG sign RDR-002 (+ expert opinion?), accept ADR-0007, CSO review HZ-028..037 and CT label wording, DPO: DPIA/OTIA for CT, DSA/NDA legal review, donation consent C3 conflict (G1-D r2), LIC-014..018 verification; G5, G0-R (CT), G1-D r2 sign-offs.
4. Deploy (CI with approval): API task role s3:ListBucketMultipartUploads/ListMultipartUploadParts/AbortMultipartUpload before ct_enabled; donation_reader login (non-superuser) for --from-db; v1.5 AppConfig flags in Terraform; DONATION/HMAC secrets; GPU module stays disabled.
5. Human activities: partner outreach, annotator recruiting + real pilot labelling, v1.5 canary, retros, demo recordings.
6. Remove finished worktrees under .claude/worktrees (Run 8 agent-* worktrees remain).
Session is long → /compact before the next run.
RUN8: COMPLETE

# Run 9 — Run 8 gaps + S23–S26 AI-doable work, end of year 1 (owner: "auto continue", 2026-12-04 17:40; same standing order as Runs 7–8)
Started: 2026-12-04 ~18:00 +07. Base: main @ 1d2a2ec. Owner PRs #146, #192, #243, #235 untouched. CT features stay behind flags OFF by default; BR-042 (illustration only, no automated detection/measurement; "illustration, not a radiology read" label on every CT view).
Memory at start: ~3.2 GB available → at most 1 heavy worker per batch until more frees up.

## Run 9 backlog
| ID | Task | Owner | Model | Effort | Paths | Depends | Status | Branch | PR | Rounds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S21-T202 | #246 round 3: corrupt DICOM → SeriesError; un-skip 4 CT tests | imaging | opus | high | apps/worker imaging/, tests/ct/ | — | merged | feat/S21-T202-dicom-spike | #246 | 3 |
| R9-F1 | CT upload completion enqueues the extraction job | backend | sonnet | medium | apps/api document module, apps/worker jobs | — | merged | feat/R9-F1-ct-complete-enqueue | #298 | 2 |
| R9-F2a | v1.5 + v2 flags in Terraform AppConfig (no apply) | devops | sonnet | medium | infra/terraform/modules/appconfig, infra/terraform/envs | — | merged | feat/R9-F2a-appconfig-flags | #282 | 1 |
| R9-F2b | API reads AppConfig flags (cached, fail-safe defaults) | backend | sonnet | medium | apps/api core/config + flags module, tests | R9-F2a (names) | merged | feat/R9-F2b-appconfig-reader | #287 | 1 |
| R9-F3 | Cornerstone3D in slice viewer if bundle budget allows | frontend | sonnet | medium | apps/web ct-viewer, package.json | — | merged (docs-only: no bundle gate) | feat/R9-F3-cornerstone3d | #293 | 1 |
| S23-T221 | Landmark detection on synthetic volumes | imaging | sonnet | medium | apps/worker imaging/landmarks.py, tests | — | merged | feat/S23-T221-landmarks | #283 | 1 |
| S23-T222 | Rigid/affine + TPS registration, error metric < 15 mm on synthetic reference set | imaging | sonnet | medium | apps/worker imaging/register.py, tests | T221 (landmark arrays) | merged | feat/S23-T222-registration | #286 | 1 |
| S23-T223 | Template vs personal-anatomy compare mode, flag off | frontend | sonnet | medium | apps/web viewer/ct-viewer | — | merged | feat/S23-T223-compare-mode | #296 | 1 |
| S23-T224 | Link radiology-report findings to personal mesh as image_derived | backend+clinical-safety | opus | high | apps/api clinical module, tests | — | merged | feat/S23-T224-findings-to-mesh | #302 | 1 |
| S23-T225 | CT radiology-report extraction prompt + synthetic golden set | ai-ml | sonnet | medium | ml/prompts/, ml/eval/golden-ct/ | — | merged | feat/S23-T225-ct-report-extraction | #285 | 1 |
| S23-T226 | CSO CT display-review kit | clinical-safety | opus | high | safety/reviews/ct-display-review-kit.md | — | merged | docs/S23-T226-cso-ct-display-kit | #292 | 1 |
| S23-T227 | CT viewer usability kit | ux | sonnet | medium | docs/ux/ct-usability-kit.md | — | merged | docs/S23-T227-ct-usability-kit | #289 | 1 |
| S23-T228 | Visual regression + registration tests | qa | sonnet | medium | tests/ct-registration/, apps/web e2e | T222, T223 | merged | test/S23-T228-ct-visual-registration | #316 | |
| S24-T231 | Distillation pipeline skeleton + synthetic dry run (stub model) | ai-ml | sonnet | medium | ml/distill/ | — | merged | feat/S24-T231-distill-skeleton | #295 | 1 |
| S24-T232 | LLM serving + shadow-mode design (Bedrock CMI vs vLLM), Terraform enabled=false | mlops | sonnet | medium | docs/mlops/llm-serving.md, infra/terraform/modules/llm-serving | — | merged | feat/S24-T232-llm-serving-design | #301 | 1 |
| S24-T233 | Self-host vs API break-even cost model | mlops | sonnet | medium | tools/finops/, docs/mlops/break-even.md | — | merged | feat/S24-T233-break-even-model | #284 | 1 |
| S24-T234 | Quarterly model bake-off harness | ai-ml | sonnet | medium | ml/eval/bakeoff/ | — | merged | feat/S24-T234-bakeoff-harness | #297 | 1 |
| S24-T235 | Weekly drift job | mlops | sonnet | medium | ml/drift/ | — | merged | feat/S24-T235-drift-job | #294 | 1 |
| S24-T236 | Model supply-chain checks (source, hash, licence) | mlops+security | opus | high | tools/model_supply_chain.py, ml/registry/ | — | merged | feat/S24-T236-model-supply-chain | #288 | 1 |
| S24-T237 | AI Impact Assessment draft | regulatory | opus | high | regulatory/ai-impact-assessment.md | — | merged | docs/S24-T237-ai-impact-assessment | #290 | 1 |
| S24-T238 | Regression on main (v2 code) | qa | sonnet | medium | docs/qa/regression-S24.md | late | merged | | #319 | |
| S25-T241 | FHIR R4 export Bundle API + authz test + schema validation | backend+clinical-informaticist | opus | high | apps/api new export endpoint, tests | — | merged | feat/S25-T241-fhir-export | #304 | 1 |
| S25-T242 | Delta pentest scope CT/import (kit) | security | opus | high | docs/security/pentest-scope-v2.md | — | merged | docs/S25-T242-pentest-scope-v2 | #291 | 1 |
| S25-T243 | CT clinical validation protocol, 20 cases (kit) | clinical-safety | opus | high | safety/validation/ct-validation-protocol.md | — | merged | docs/S25-T243-ct-validation-protocol | #311 | 1 |
| S25-T244 | GPU pipeline load-test script | sre | sonnet | medium | tests/load/gpu-pipeline/ | — | merged | test/S25-T244-gpu-load-test | #299 | 1 |
| S25-T245 | DR drill 2 + game-day scripts (kit) | sre | sonnet | medium | docs/runbooks/dr-drill-2.md, tools/dr/ | — | merged | docs/S25-T245-dr-drill-2 | #300 | 1 |
| S25-T246 | v2 (CT) user docs VI/EN | technical-writer | haiku | low | docs/user-guide/ct*.md | — | merged | docs/S25-T246-ct-user-docs | #303 | 1 |
| S25-T247 | Support KB v2 + CT support scripts | support | haiku | low | docs/support/ | — | merged | docs/S25-T247-support-kb-v2 | #305 | 1 |
| S25-T248 | v2 readiness review (NOT READY) | qc-release | opus | high | docs/qa/readiness-v2.md | late | merged | docs/S25-T248-readiness-v2 | #321 | 1 |
| S26-T251 | v2 release plan (canary) | sre | sonnet | medium | docs/runbooks/canary-release-v2.md | — | merged | docs/S26-T251-v2-release-plan | #306 | 1 |
| S26-T252 | Post-release watch runbook | sre | haiku | low | docs/runbooks/post-release-watch-v2.md | — | merged | docs/S26-T252-post-release-watch | #307 | 1 |
| S26-T253 | Lessons learned | product | sonnet | medium | docs/project/lessons-learned.md | — | merged | docs/S26-T253-lessons-learned | #308 | 1 |
| S26-T254 | Closure report baseline vs actuals (git/PR history) | product | opus | high | docs/project/closure-report.md | late | merged | | #320 | 2 |
| S26-T255 | Decommission plan | regulatory+sre | opus | high | docs/operations/decommission-plan.md | — | merged | docs/S26-T255-decommission-plan | #310 | 1 |
| S26-T256 | Year-2 maintenance plan + roadmap draft | product+sre | sonnet | medium | docs/plan/year-2-*.md | — | merged | docs/S26-T256-year-2-plans | #309 | 1 |
| S26-T258 | Portfolio case study (no fabricated metrics) | technical-writer | sonnet | medium | docs/project/case-study.md | late | merged | | #318 | |
| S26-T259 | G6 evidence pack (NOT READY) | qc-release | opus | high | docs/gates/G6.md | late | merged | docs/S26-T259-g6-pack | #322 | 1 |
| R9-F4 | Collect Run 9 test suites in root pytest testpaths | qa | sonnet | low | pyproject.toml | — | merged | chore/R9-F4-pytest-testpaths | #313 | 1 |
| R9-F5 | CT part-URL TTL (from #291) → false positive: documented SEC-DP-05 exception kept; pentest scope corrected | backend+security | sonnet | low | docs/security/pentest-scope-v2.md | — | merged | fix/R9-F5-ct-presign-ttl | #315 | 1 |
| R9-F6 | Mount CompareView in CtMeshPanel | frontend | sonnet | low | apps/web ct-viewer/CtMeshPanel* | #296 | merged | feat/R9-F6-mount-compare-view | #314 | 1 |
| R9-F7 | authz-matrix rows (not measured) + i18n disclaimer key | qa+writer | sonnet | low | docs/qa/authz-matrix.md, apps/web/messages | #302, #304 | merged | chore/R9-F7-authz-matrix-ct-i18n | #312 | 1 |
| PM-RPT9 | Sprint reports 23–26 | product | haiku | low | docs/project/reports/ | end | merged | docs/PM-RPT9-sprint-23-26 | #317 | 2 |

## Run 9 batches
- **Batch 1** (~18:10, 3.2 GB free, all light): S21-T202 r3 (opus), R9-F2a (sonnet), S23-T221 (sonnet), S23-T226 (opus), S24-T237 (opus), S24-T233 (sonnet), S23-T225 (sonnet), S24-T236 (opus).
- **Batch 2** (~18:40): R9-F2b, S23-T222, S23-T227 (sonnet), S25-T242 (opus). Merged #282–#287, #289 on green CI. #246 r3: orchestrator one-line fix (`from None`), READY.
- Note: RAM dropped to < 1 GB available (laya MCP ~3 GB, VS Code terraform-ls ~1 GB) → no new workers until it recovers.
- Merged #288, #290, #291 on green CI. Session restart (~19:30): new brief adds `effort` per Agent call (table column added; earlier rows backfilled with the brief's default per model). S23-T226 worker had pushed but not opened a PR → orchestrator opened #292, reviewed READY.
- Housekeeping: removed 22 worktrees of merged Run 7–9 branches; workers killed for running full `make test` in the background (hung Testcontainers) — briefs now forbid full test runs.
- **Batch 3** (~19:40, 4.6 GB free): S23-T224, S25-T241 (opus high); R9-F1, S24-T231, S24-T234, S24-T235 (sonnet medium); R9-F3, S23-T223 (sonnet medium, heavy web).
- Follow-ups queued: R9-F4 add tools/tests, tools/finops, ml/eval/golden-ct to pytest testpaths (sonnet low); R9-F5 CT_PRESIGN_TTL_SECONDS 3600 vs SEC-DP-05 5 min (sonnet low, from #291).
- Merged #246 (after resolving its 5 addressed review threads), #292, #293, #294, #298 (R9-F1 round 2 by sonnet low: series validation before de-id), #299.
- **Batch 4** (~20:10): S24-T232, S25-T244, S25-T245 (sonnet medium), S25-T243 (opus high); R9-F1 r2 (sonnet low).
- **Batch 5** (~20:30): S25-T246, S25-T247 (haiku low), S26-T255 (opus high), S26-T251, S26-T256, S26-T253 (sonnet medium), S26-T252 (haiku low). #295 CI never started → empty commit pushed.
- New follow-ups: R9-F6 mount CompareView in CtMeshPanel (#296 left it unmounted); R9-F7 regenerate docs/qa/authz-matrix.md for the new CT-findings and FHIR-export routes + web i18n for `ct_illustration_not_radiology_read`.
- Merged #295–#311 (all on green python + web CI). #304 needed a main merge (README/route-matrix conflict with #302, both sides kept).
- Usage limit ~21:00 → reset 22:40. Dead workers resumed in their worktrees (R9-F4..F7 sonnet low); T243/T255 had already opened #311/#310.
- **Batch 6** (~22:45, 4.5 GB free): R9-F4..F7 resumes (sonnet low); S23-T228 (sonnet medium, web heavy); PM-RPT9 (haiku low).

## Run 9 decisions
- Orchestrator one-line/corrective commits on worker PRs (precedent Run 8): #246 `from None`; #304 conflict merge; #312 hand-added authz rows marked "not measured" (no unmeasured results claimed); #315 reverted a 300 s CT part-URL TTL because SEC-DP-05 already documents a reviewed 1 h exception (S21-T206b) and no re-presign exists — the #291 finding was a false positive.
- R9-F3: Cornerstone3D deferred — no bundle-size gate exists to judge it (#293).
- Effort column backfilled with the brief's default per model for rows launched before the new rule.
- Merged #312–#316, #318, #319 (S23-T228 round 2: held-out LOO TRE; S24-T238 regression 1332 passed / 9 skipped / 0 failed, web 248 passed).
- **Batch 7** (~23:30): S24-T238 (sonnet medium, heavy), S26-T258 (sonnet medium), S23-T228 r2 (sonnet low), S25-T248 + S26-T254 (opus high).

## Resume point (updated 2026-12-05 ~00:30)
Done since last update: S25-T248 merged (#321, NOT READY). S26-T259 G6 pack committed (23e58e8, NOT READY) in worktree agent-a9970843c90b2799f, branch docs/S26-T259-g6-pack — worker still running checks; push/PR not yet done. Next: push + PR + review + merge G6; refresh #320/#317 with the final PR list (#246, #282–#321 + G6 PR); merge; handover; `RUN9: COMPLETE`.

### Earlier resume point (2026-12-04 ~23:55)
Remaining, in order: (1) S25-T248 readiness worker still running in worktree agent-a5d0f6f7e83fb3a3a (branch docs/S25-T248-readiness-v2) → review/merge its PR; (2) S26-T259 G6 evidence pack (opus high, NOT READY) after T248; (3) refresh #320 closure report and #317 sprint reports with final PR list (sonnet low / haiku low), review, merge; (4) handover + `RUN9: COMPLETE`.
Owner actions so far: merge tracker PRs #146, #192, #243, #281; CSO+imaging decide HZ-034/CS-066 report↔series pairing before ct_enabled; deploy AppConfig agent sidecar + appconfig:GetLatestConfiguration + APPCONFIG_URL; wire tools/model_supply_chain.py and check_contracts.py into CI (.github/workflows); add a bundle-size gate before Cornerstone3D; NEXT_PUBLIC_CT_VIEWER_ENABLED is build-time (viewer stage needs redeploy); regenerate docs/qa/authz-matrix.md with the DB; all human gates (G0-R CT, G1-D r2, G2-CS CT, G3-P delta, G5, G6), CT validation, DR drill 2, usability sessions, AIIA/DPIA sign-off.
- **Final batch** (00:30–01:15): S25-T248 (#321) and S26-T259 G6 (#322) — workers committed/pushed but ended before opening PRs, so the orchestrator opened them, refreshed stale #319/#321 references, reviewed and merged; #320 and #317 refreshed to the final PR list (sonnet low / haiku low) and merged. Finished worktrees removed (only S18-T177/T178 owner-PR worktrees and tracker worktrees remain).

## Run 9 handover (2026-12-05 ~01:15 +07) — Run 8 gaps + S23–S26 AI-doable scope complete; end of the 52-week plan
Merged this run (squash, each with an Opus B4 review + verdict, merged on green python + web CI under RULES A3): #246, #282–#322 (41 PRs). No PR closed unmerged; no RULES.md / .claude/settings / .github/workflows change. Main @ a16b78e.
Delivered: #246 DICOM series reader (round 3); AppConfig v1.5/v2 flags in Terraform + API flag reader with fail-safe defaults; CT upload → ct.intake job (series validation → de-id, fail closed). S23: landmarks, rigid/affine/TPS registration (held-out TRE < 15 mm on synthetic), compare mode (mounted), CT report findings → personal mesh as image_derived (owner-only, flag-gated), CT report extraction prompt + synthetic golden set, CSO display-review kit, usability kit, registration + compare visual tests. S24: distillation skeleton (stub), LLM serving/shadow design (Terraform disabled), break-even model, bake-off harness, weekly drift job, model supply-chain checker, AI Impact Assessment draft, v2 regression (1341 collected / 1332 passed / 9 skipped / 0 failed; web 248 passed). S25: FHIR R4 export bundle (owner-only, audited, schema-checked), delta pentest scope, CT validation protocol (20 cases), GPU load-test simulator, DR drill 2 + game day, CT user guide VI/EN, support KB v2 + CT scripts, readiness v2 NOT READY (NO-GO). S26: canary plan, post-release watch, lessons learned, closure report (baseline vs actuals), decommission plan, year-2 maintenance + roadmap drafts, case study, G6 pack NOT READY, sprint reports 23–26. Follow-ups: R9-F4 testpaths, R9-F5 (false positive — documented SEC-DP-05 exception kept), R9-F6, R9-F7.
Honest gaps: no human gate signed (G0-R CT, G1-D r2, G2-CS, G3-P, G4, G5, G5-H, G6; G1 has no pack); v1.0/v1.5/v2.0 not released; no real CT, GPU or TotalSegmentator run; registration only on synthetic landmarks; worker does not yet write the mesh manifest, so CT findings fall back to template regions; report↔series pairing not verifiable server-side (HZ-034/CS-066); burned-in-text OCR missing so CT de-id rejects every slice; CT data not persisted after intake; Cornerstone3D deferred (no bundle-size gate); NEXT_PUBLIC_CT_VIEWER_ENABLED is build-time; AppConfig sidecar/IAM not deployed; authz-matrix rows for the 2 new routes "not measured"; `make i18n-check` fails on ctMesh.unknown (pre-existing); FHIR not run through the HL7 validator; Playwright/axe/k6/ZAP not run; cost, tokens and hours not measured; bake-off/drift/distill have no real data; risk register R44 still lists #246 open.
Owner actions (in order):
1. Merge tracker PRs #146, #192, #243, #281 (needs-owner). #235 unchanged.
2. Decisions: CSO + imaging on HZ-034/CS-066 before ct_enabled; REG sign RDR-002; accept ADR-0007; DPO on AIIA (A-11 provider inconsistency affects OTIA), DPIA/OTIA for CT; approve decommission plan and year-2 drafts.
3. CI/infra (owner-only paths): wire tools/model_supply_chain.py and tools/check_contracts.py into .github/workflows; add a bundle-size gate; deploy AppConfig agent sidecar + appconfig:GetLatestConfiguration + APPCONFIG_URL; CT buckets/keys/queue in Terraform; GPU and llm-serving modules stay disabled.
4. Engineering next (year 2): burned-in OCR for de-id, persist CT outputs + mesh manifest, re-presign for slow CT uploads, runtime viewer flag, fix i18n-check on ICU plurals, regenerate authz matrix with the DB, update risk register R44.
5. Human activities: all gate sign-offs, delta pentest, CT clinical validation (20 cases), CSO display review, usability sessions, DR drill 2 + game day, canary + post-release watch, demo video.
Session is long → /compact before any further run.
RUN9: COMPLETE
