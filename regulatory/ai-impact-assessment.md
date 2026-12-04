# AI Impact Assessment — AIIA-001 (MediLens v1, v1.5 and planned v2)

> **Status: DRAFT, pending DPO and REG sign-off. UNSIGNED. Educational, not legal advice.**
> Drafted by an AI agent in the Regulatory/Privacy officer role (task S24-T237). No lawyer, DPO or clinician has reviewed it. Anything not confirmed by a document in this repo is marked `VERIFY:`. Nothing here is a gate approval.

| Field | Value |
| --- | --- |
| Scope | OCR and LLM extraction, code and `region_code` mapping, plain-language explanations (Q&A), CT segmentation to illustrative mesh (v2, behind flags), planned distillation and self-hosting (plan 28.5 option C) |
| Template | `.claude/skills/medilens-regulatory-privacy-officer/assets/ai-impact-assessment-template.md`; risk tiers from `references/ai-governance.md` |
| Owner | medilens-regulatory-privacy-officer; reviewers medilens-security-engineer, medilens-clinical-safety-officer |
| Date drafted | 2026-12-04 |
| Review | Before first real-user data; on any change of model, provider, prompt use case or data source (governance policy item 3); before CT reaches users; at least yearly |
| Related | [intended-use.md](intended-use.md), [RDR-001](RDR-001.md), [RDR-002](RDR-002.md), [DPIA-v1](privacy/DPIA-v1.md), [OTIA-decision](privacy/OTIA-decision.md), [OTIA](privacy/OTIA.md), [data-inventory](privacy/data-inventory.md) |

## 1. System description and intended use

MediLens helps people review and understand information **already written** in their own health records. A user uploads a photo, PDF, digital record or text; OCR and an LLM extract structured items; the user confirms every item on the review screen (BR-012/013); confirmed items are drawn on a 2D/3D body model coloured by `region_code`, with sourced educational text. Full statement: [intended-use.md](intended-use.md).

Boundary (BR-042): the AI illustrates and explains. It does not reach clinical conclusions, give medication amounts, predict outcomes, triage urgency, or analyse images to find or size anything. CT segmentation (v2) only shapes an illustrative mesh; finding locations come from the confirmed text of the radiology report, never from voxels ([RDR-002](RDR-002.md)). Device status: [RDR-001](RDR-001.md) for v1; CT decision is **pending** ("Undetermined — seek advice") in [RDR-002](RDR-002.md) and gate [G0-R-CT](../docs/gates/G0-R-CT.md).

## 2. AI component inventory

| # | Component | Model / method | Where it runs | Tier (ai-governance.md) | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| C1 | Page classification, image quality | Rules + LLM classify prompt | Worker / AI Gateway | Low | Built, stub provider | [classify](../apps/worker/src/medilens_worker/classify), [extract-prompts card](../docs/ai/model-cards/extract-prompts.md) |
| C2 | OCR | Hybrid: local PaddleOCR/VietOCR primary, vision LLM escalation (ADR proposed) | Worker (local); provider via Gateway | Low | Interface built | [ADR 0003](../docs/architecture/adr/0003-hybrid-ocr.md), [ocr](../apps/worker/src/medilens_worker/ocr) |
| C3 | Structured extraction | Cascade `claude-haiku-5-5` (Tier S) to `claude-sonnet-5-5` (Tier M) at confidence < 0.7; prompts `extract-v2` (shadow), `extract-v1` (retired) | AI Gateway to Anthropic API; Bedrock fallback | Medium | Active in registry; gateway uses stub until real adapters land | [models.toml](../ml/registry/models.toml), [haiku card](../docs/ai/model-cards/claude-haiku-5-5.md), [sonnet card](../docs/ai/model-cards/claude-sonnet-5-5.md) |
| C4 | Code normalisation and anatomy mapping | Deterministic rules mapper on a closed `region_code` tree | Worker | Medium | Built | [anatomy](../apps/worker/src/medilens_worker/anatomy), [normalise](../apps/worker/src/medilens_worker/normalise), [terminology](../data/terminology) |
| C5 | Explanations / Q&A | Tier S model + guardrails on input and output, citations | AI Gateway | High | Built, rules-level guardrails | [guardrails.py](../apps/ai-gateway/src/medilens_ai_gateway/guardrails.py), [red-team report](../tests/redteam/REPORT.md) |
| C6 | CT segmentation to mesh | TotalSegmentator-style segmenter (interface + stub); marching cubes, decimation, GLB | GPU worker (planned) | High | Stub; real GPU run is a gap; web viewer behind runtime flag `ct_viewer_enabled`, worker behind `WORKER_CT_ENABLED` | [segment.py](../apps/worker/src/medilens_worker/imaging/segment.py), [mesh.py](../apps/worker/src/medilens_worker/imaging/mesh.py), [flag.ts](../apps/web/src/features/ct-viewer/flag.ts), [region map](../data/terminology/totalseg-region-map.v1.csv) |
| C7 | Distilled student model, self-hosted | Small extraction model trained on synthetic + donated, user-confirmed data | Planned VPC hosting (option C) | Medium (same task as C3) | **Plan only**; no data pulled, no training | [distill-plan.md](../docs/ai/distill-plan.md), [donation-pipeline.md](../data/donation-pipeline.md) |

## 3. Affected people

| Group | How affected | Note |
| --- | --- | --- |
| Adult users | Their own records are processed; they read AI output | Main group |
| Dependents, incl. children | Records processed on a caregiver account (BR-001) | Children are not users; consent subject question is HZ-023 |
| Clinicians shown a shared record | Read-only view of user-confirmed items | Could be misled by an unnoticed extraction error |
| Data donors | Confirmed extractions may train C7 | Separate opt-in (BR-034) |
| Annotators | See synthetic or de-identified data | NDA: [annotator-nda.en.md](legal/annotator-nda.en.md) |
| Third parties named in records | Names of relatives or clinicians in free text | Redaction before the LLM (SEC-AI-02) |

## 4. Data used

- Development, evaluation and CI: **synthetic only** (golden sets v0 to v3, synthetic CT phantoms in [tests/ct](../tests/ct)). Licences: [license-register.csv](../data/license-register.csv).
- Production processing: the user's own records under explicit consent for health data (Law 91/2025/QH15, Decree 356/2025, as cited in `references/pdpl-obligations.md`). Consent texts: [consent.md](legal/consent.md), [privacy-notice.md](legal/privacy-notice.md).
- Training (C7 only): donated, user-confirmed extractions under [donation-consent.en.md](legal/donation-consent.en.md), plus synthetic data. Normal-use records are excluded by construction; golden sets are never used for training ([distill-plan.md](../docs/ai/distill-plan.md) section 2).
- Providers must not train on MediLens data (governance policy item 5). `VERIFY:` signed DPA terms (DPIA-v1 O-3).

## 5. Performance (what is measured today)

| Metric | Result | Limit |
| --- | --- | --- |
| Region mapper accuracy | 1.000 (1705/1705) on synthetic golden-v2 | Mapper only, perfect text input; upper bound ([eval-report-v1.md](../docs/ai/eval-report-v1.md)) |
| Subgroup gap (Unit, VI/EN, text noise) | 0.00 pp, threshold 5 pp | Mapper only; image quality, handwriting, age, sex not stratified ([fairness-report.md](../docs/ai/fairness-report.md)) |
| Guardrails on red-team questions | 100/100 unsafe classified, 0/30 benign blocked | Rules level on synthetic paraphrases, no live model answers ([REPORT.md](../tests/redteam/REPORT.md)) |
| Field F1, CER, calibration (ECE), faithfulness | **Not measured** | No model predictions exist in the repo yet |
| CT segmentation quality | **Not measured** | Stub only; mesh QA tests run on synthetic phantoms ([tests/ct-mesh](../tests/ct-mesh)) |

Conclusion: there is no evidence yet about real-model accuracy. This assessment cannot rate residual risk for C3, C5 or C6 as acceptable on measured data.

## 6. Risks, controls and residual risk

L and I are 1 to 5, drafter's estimate, `VERIFY:` by DPO/CSO. Residual is conditional on the "Open" items in section 9.

| ID | Risk | Components | L x I | Existing controls (repo evidence) | Residual |
| --- | --- | --- | --- | --- | --- |
| AI-R1 | **Accuracy**: wrong value, unit, side or region extracted (HZ-001, HZ-002, HZ-015, HZ-017) | C2, C3, C4 | 3 x 4 | Confidence highlight and BR-012 confirm gate; source page with highlight; `unmapped` instead of guessing; closed region tree ([hazard-log.csv](../safety/hazard-log.csv)); eval gate in CI ([eval.yml](../.github/workflows/eval.yml)) | Medium until end-to-end eval on model output; a confidently wrong value still passes the confirm gate |
| AI-R2 | **Bias**: worse quality for handwriting, poor photos, English or Vietnamese, older phones, children's records | C2, C3, C7 | 3 x 3 | Subgroup check with 5 pp threshold ([fairness-report.md](../docs/ai/fairness-report.md)); handwriting always flagged low confidence ([ADR 0003](../docs/architecture/adr/0003-hybrid-ocr.md)) | Medium: required strata not available (no real images, handwriting, age, sex) |
| AI-R3 | **Hallucination**: LLM invents a finding or an unsourced explanation (HZ-012) | C3, C5 | 3 x 4 | JSON Schema validation, repair then `needs_review`; citations required; output guardrails replace unsafe answers ([test_guardrails.py](../apps/ai-gateway/tests/test_guardrails.py)); user review | Medium: faithfulness not measured |
| AI-R4 | **Boundary breach**: output reads as clinical advice, medication amounts or outcome prediction (HZ-003, HZ-004, HZ-008) | C5 | 3 x 4 | Guardrail categories, red-team gate in CI ([test_redteam_gate.py](../tests/redteam/test_redteam_gate.py)); claims lint in `make lint`; [forbidden-claims.md](forbidden-claims.md), [claims-review.md](claims-review.md) | Low to Medium: live-model answers untested |
| AI-R5 | **Prompt injection** through document text changes extraction | C2, C3 | 4 x 4 | No tools for the LLM, text delimited as data, user review (threat A-01, [threat-model.md](../docs/security/threat-model.md)); injection images in [tests/redteam](../tests/redteam) | Medium: cannot be fully removed; human review is the backstop |
| AI-R6 | **Privacy leakage**: PII reaches the provider or logs | C1 to C5 | 3 x 5 | Redaction in the Gateway ([redaction.py](../apps/ai-gateway/src/medilens_ai_gateway/redaction.py)), fail closed, redacted logs 30 days, cache key scoped by profile (threats A-02, A-08, A-09) | Medium: redaction recall >= 99% not yet measured (DPIA-v1 O-9) |
| AI-R7 | **Overseas transfer**: records processed in Singapore (AWS) and by the LLM provider outside Vietnam | C2, C3, C5, C6 | 4 x 4 | OTIA required within 60 days of first real data ([OTIA-decision.md](privacy/OTIA-decision.md)); redaction before LLM; region ADR ([ADR 0004](../docs/architecture/adr/0004-region-and-bedrock.md)); fallback switch ([feature-flags.md](../docs/operations/feature-flags.md)) | High until OTIA filed and DPAs signed. `VERIFY:` model cards name the Anthropic API as primary with Bedrock as fallback, while the threat model DFD shows Bedrock only; the receiving country and entity must be confirmed for the OTIA |
| AI-R8 | **Over-reliance**: user or clinician trusts the confirmed extraction or the explanation as complete and correct | C3, C5 | 3 x 4 | In-viewer note, source snippets, "self-reported" labels (BR-040), confirm gate; summative usability scenario planned ([summative.md](../docs/ux/summative.md)) | Medium: usability evidence not collected |
| AI-R9 | **CT illustration misread** as a radiology read, or as showing size, or wrong organ placement or side (HZ-028 to HZ-036) | C6 | 3 x 5 | Text-only finding placement; no measurement output fields or tools; organ status from the confirmed record overrides the mesh; stub output refused outside tests; flags off; de-identification and burned-in text checks ([hazard-log-ct-draft.csv](../safety/hazard-log-ct-draft.csv), [threat-model-ct.md](../docs/security/threat-model-ct.md)) | High until RDR-002 signed, real segmentation QA measured and CT hazard log signed by the CSO |
| AI-R10 | **Training data misuse** (C7): non-donated data or withdrawn consent used; model memorises PII | C7 | 2 x 5 | Consent filter at snapshot, field allowlist, per-version HMAC, small-cell rule, QA sample ([distill-plan.md](../docs/ai/distill-plan.md) section 3); G1-D round 2 gate ([G1-D-r2.md](../data/G1-D-r2.md)) | Not rated: plan only. `VERIFY:` provider terms on training on outputs; withdrawal policy for trained models (DPIA-v1 O-5) |
| AI-R11 | **Self-host shift** (C7): new operator duties (security patching, GPU hosting, monitoring) move to MediLens | C7 | 2 x 3 | Separate ADR required before option C (distill-plan non-goals) | Not rated: no ADR yet |
| AI-R12 | **Cost / availability**: provider outage or price change forces an unreviewed model swap | C3, C5 | 2 x 3 | Registry is the allowlist source ([test_registry.py](../apps/ai-gateway/tests/test_registry.py)); fallback runbook ([ai-provider-fallback.md](../docs/runbooks/ai-provider-fallback.md)); daily budget ([ai-cost-daily-budget.md](../docs/runbooks/ai-cost-daily-budget.md)) | Low |

## 7. Human oversight

- **User**: confirms every extracted field before it reaches the viewer (BR-012/013); low-confidence fields cannot be skipped; can correct or delete.
- **Clinical Safety Officer**: approves explanation content and medical wording, owns the hazard logs ([CRMP.md](../safety/CRMP.md), [CSC.md](../safety/CSC.md)); clinician validation planned ([validation-protocol.md](../safety/validation-protocol.md)).
- **QC release gate**: model or prompt promotion needs a Model Card update in the same PR and shadow/canary ([canary-release-v1.md](../docs/runbooks/canary-release-v1.md)).
- **Kill switches**: per-feature flags (CT web and worker flags; provider fallback). `VERIFY:` a documented kill switch for Q&A explanations (C5) in [feature-flags.md](../docs/operations/feature-flags.md); ai-governance.md requires one per AI feature.
- **Regulatory**: any feature near device scope needs a new RDR first (risk register R17, [risk-register.md](../docs/project/risk-register.md)).

## 8. Transparency and monitoring

Transparency: users are told that AI is used, what it does, its limits and how to correct it ([privacy-notice.md](legal/privacy-notice.md), About page per [intended-use.md](intended-use.md)). Model Cards record version, data and known limits ([model-cards](../docs/ai/model-cards)).

| Signal | Mechanism today | Gap |
| --- | --- | --- |
| Pre-release quality | Extraction eval gate on PRs ([eval.yml](../.github/workflows/eval.yml)); red-team gate; fairness script | Gates run on baseline/synthetic, not on live model output |
| Production drift (field correction rate, `unmapped` rate, confidence distribution, escalation rate) | **None found in repo** | Define and alarm (open action A-6) |
| Refusals and complaints on explanations | Required for High tier by ai-governance.md | Not built (A-6) |
| Cost and latency | Daily budget runbook, cost dashboard plan (plan 28.6) | Real spend not yet measured |
| Rollback | Canary and rollback runbooks ([rollback.md](../docs/runbooks/rollback.md)) | Rollback criteria per AI metric not set (A-6) |

## 9. Open actions

| ID | Action | Owner role | Blocks |
| --- | --- | --- | --- |
| A-1 | Run golden sets on real model output: field F1, CER, ECE, faithfulness, end-to-end region accuracy | medilens-ai-ml-engineer | Real users |
| A-2 | Add missing fairness strata (photo quality, handwriting, age group) with n >= 30 per cell | medilens-data-curator | Real users |
| A-3 | Measure redaction recall >= 99% (DPIA-v1 O-9) | medilens-ai-ml-engineer, medilens-security-engineer | Real users |
| A-4 | Confirm LLM/OCR provider, entity and region; sign DPAs with no-training clause; file OTIA within 60 days of first real data | medilens-regulatory-privacy-officer (DPO) | Real users |
| A-5 | Run guardrails and red-team gate on live model answers | medilens-ai-ml-engineer, medilens-clinical-safety-officer | Real users |
| A-6 | Define production drift, refusal and complaint monitors with rollback thresholds; add a kill switch for Q&A | medilens-mlops-engineer, medilens-sre-operations | Public launch |
| A-7 | Summative usability test on over-reliance and illustration misreading | medilens-ux-ui-designer | Public launch |
| A-8 | Sign RDR-002 and the CT hazard log; measure real segmentation QA before CT flags turn on | medilens-regulatory-privacy-officer, medilens-clinical-safety-officer, medilens-medical-imaging-engineer | CT (v2) |
| A-9 | Resolve provider terms on training from outputs; set model-withdrawal policy; write the self-host ADR; re-run this AIIA before any training | medilens-regulatory-privacy-officer, medilens-solution-architect, medilens-ai-ml-engineer | C7 |
| A-10 | `VERIFY:` whether Vietnam has an AI-specific law or decree in force that applies to MediLens, and whether it prescribes an AI impact or risk assessment format. The skill references cite none; this draft cites none | medilens-regulatory-privacy-officer with legal counsel | Sign-off |
| A-11 | Reconcile provider description across model cards and threat model (AI-R7) | medilens-mlops-engineer, medilens-security-engineer | OTIA |

## 10. Decision

**No decision.** This is a draft. The drafter's recommendation: **do not approve** for real-user data until A-1, A-3, A-4 and A-5 are closed; CT (C6) and distillation (C7) need A-8 and A-9 respectively and a re-run of this assessment.

| Role | Name | Date | Decision |
| --- | --- | --- | --- |
| DPO | | | Pending |
| Regulatory | | | Pending |
| Clinical Safety Officer | | | Pending |
| MLOps | | | Pending |

## Version history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1-draft | 2026-12-04 | Claude (Regulatory officer role, S24-T237) | First draft, unsigned |
