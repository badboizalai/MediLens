# Business-rule traceability (BR-xxx to tests)

Source of rules: `docs/brd/business-rules.md` (BR-052..055 are drafts in `docs/units/respiratory-kidney-urology.md`, not counted). Snapshot 2026-12-06 (R13-03).

Rebuild the candidate list (code mentions are a start, not proof; read the test to judge):

```bash
for b in $(grep -oE '^\| BR-0[0-9]{2}' docs/brd/business-rules.md | grep -oE 'BR-[0-9]+'); do
  echo "$b: $(grep -rlE "$b\b" apps/*/tests apps/web/src tests packages ml tools --include='*test*.py' --include='*.test.ts*' --include='*.spec.ts' | tr '\n' ' ')"; done
```

Status: tested = a test fails if the rule breaks; partial = some aspect tested (named in the Gap column); untested = no test found; not-testable = lives in infra/config, not app code.
Totals (38 BRs, recounted from the rows, R13-03b): tested 14, partial 19, untested 2 (BR-001, BR-014), not testable in code 3. BR-010 becomes tested when #393 merges.

| BR | Rule | Tests | Status / gap |
|---|---|---|---|
| BR-001 | Age >= 18 to register; guardian-created minor profiles | none | untested: not implemented in code (no birth year, no `minor` flag); defect candidate R13-03b |
| BR-002 | Terms + health consent before first upload; re-consent on new version | `apps/api/tests/dsr/test_consents.py` | tested |
| BR-003 | MFA mandatory for Clinician/Admin | none | not testable in code: Cognito pool setting (`infra/`) |
| BR-004 | Lock 15 min after 5 failed logins | none | not testable in code: Cognito |
| BR-005 | 30 min idle expiry; refresh rotation <= 7 d | none | not testable in code: Cognito token settings |
| BR-006 | RBAC + ownership, break-glass for Admin | `apps/api/tests/authz/test_route_matrix.py`, `identity/test_auth.py` | tested |
| BR-010 | JPG/PNG/HEIC/PDF, <= 20 MB, <= 30 pages | `apps/worker/tests/intake/test_br_010_size_limit.py`, `apps/web/src/features/documents/validation.test.ts`, `apps/worker/tests/intake/test_br_010_page_cap.py` (PR #393) | partial until #393 merges (worker allowed 50 pages, defect R13-D31); then tested |
| BR-011 | Reject blurry / short side < 1000 px | `apps/worker/tests/ocr/test_gate_and_service.py`, `test_preprocess_cv.py` | partial: confirm the 1000 px bound |
| BR-012 | Confidence < 0.7 must be confirmed | `apps/api/tests/extraction/test_br_012_threshold.py`, `tests/e2e/upload-review-confirm.spec.ts` | tested |
| BR-013 | Draft until confirmed; only confirmed on viewer/timeline | `apps/api/tests/extraction/test_review.py`, `apps/api/tests/clinical/test_projection.py` | partial: viewer/timeline filter on the web side |
| BR-014 | Edits versioned (who, old/new) | none | untested: not implemented (`set_user_value` overwrites in place; audit holds ids only, no old/new); defect candidate R13-03b |
| BR-015 | Unmappable finding -> `unmapped`, never guessed | `apps/api/tests/clinical/test_reported.py`, `OncologyView.test.tsx` | partial: extraction-side fallback |
| BR-016 | Duplicate file / visit -> warning, no new record | `apps/api/tests/shared/test_extraction_ingest.py` | partial: same-visit rule, 409 path |
| BR-017 | ICD-10 -> Unit mapping, multi-Unit | `apps/worker/tests/normalise/test_normalise.py` | partial: Oncology-primary ordering |
| BR-020 | One severity palette with symbol/text | `packages/design-system/src/components/components.test.tsx` | partial: label pairing per colour |
| BR-021 | Metastasis only when the record states it | `apps/api/tests/clinical/test_projection.py` | partial: extraction side |
| BR-022 | RAG only from approved articles; else "no information" | `apps/api/tests/knowledge/test_search.py` (retrieval only) | partial: no answer-generation code with the fallback sentence or citations exists yet; defect candidate R13-03b |
| BR-023 | No doses, no medication change, no survival; emergency -> 115 | `apps/ai-gateway/tests/test_guardrails.py`, `tests/content/test_br_042_wording.py` | tested |
| BR-024 | Article needs sources, reviewer, review date, 12-month re-review | `tests/content/test_knowledge_articles.py` | tested |
| BR-025 | Compare same region+condition, convert units | `apps/web/src/features/viewer/CompareView.test.tsx` | partial: unit conversion / refusal |
| BR-030 | Share scope; expiry default 7 d, max 90; revoke | `apps/api/tests/sharing/test_sharing_api.py`, `test_br_030_expiry.py` | partial: expiry maths and cap tested with an injected clock; code caps at 7 d (BRD says 90) and `expires_in_hours` has no 7-day default; spec/code mismatch to decide (R13-03b) |
| BR-031 | Share links need sign-in, no anonymous | `apps/api/tests/authz/test_route_matrix.py`, `apps/api/tests/sharing/test_sharing_api.py::test_unauthenticated_is_401` | tested |
| BR-032 | Export; soft delete now, hard delete after 30 d | `apps/api/tests/dsr/test_dsr.py`, `clinical/test_fhir_export.py` | partial: erase is an immediate hard delete (`dsr_service.erase`); no soft-delete state or 30-day purge exists; defect candidate R13-03b |
| BR-033 | Encrypted originals; watermarked previews | `apps/web/src/features/sharing/SharingScreens.test.tsx` | partial: KMS part is infra |
| BR-034 | No training without separate opt-in | `apps/api/tests/dsr/test_consents.py`, `ml/donation/tests/test_donation.py` | partial: dataset-build exclusion |
| BR-035 | Every read/write audited, append-only | `apps/api/tests/dsr/test_dsr.py`, `sharing/test_sharing_api.py` | partial: read-path coverage, 3-year retention |
| BR-040 | patient_reported: no ICD, no colour, "you described" | `apps/api/tests/clinical/test_reported.py`, `OncologyView.test.tsx` | tested |
| BR-041 | Emergency signs -> 115 first | `apps/api/tests/clinical/test_reported.py`, `apps/ai-gateway/tests/test_guardrails.py` | tested |
| BR-042 | CT = illustration only, no detection/measurement (also: no diagnosis wording, R13-03) | `tests/content/test_br_042_wording.py`, `apps/api/tests/clinical/test_ct_link.py`, `ml/eval/golden-ct/test_golden_ct.py`, `tests/ct-mesh/test_mesh_quality.py` | tested |
| BR-043 | DICOM de-identified before processing | `apps/worker/tests/imaging/test_deid.py`, `test_burned_in.py` | tested |
| BR-044 | record > image_derived > patient_reported | `apps/api/tests/clinical/test_source_merge.py` | tested |
| BR-045 | Text-layer / FHIR imported without OCR/LLM | `apps/worker/tests/test_digital_import.py`, `test_importers_fhir.py` | tested |
| BR-046 | Oncology opens in summary mode | `OncologyView.test.tsx` | partial: default mode asserted, not "no metastasis layer" |
| BR-047 | No survival/prognosis statements | `apps/ai-gateway/tests/test_guardrails.py`, `tests/content/test_br_042_wording.py` | tested |
| BR-048 | TNM verbatim + plain-language note | `OncologyView.test.tsx`, `tests/content/test_knowledge_articles.py` | partial: verbatim rendering |
| BR-049 | Metastasis markers neutral, no flashing/animation | `OncologyView.test.tsx` (labelled neutral marker, "spread" style) | partial: no-animation not asserted; web deps not installed here so a new test could not be run (R13-03b) |
| BR-050 | Calm oncology wording, care-team prompts, support links | `OncologyView.test.tsx`, `tests/content/test_knowledge_articles.py` | partial: support-link presence |
| BR-051 | Oncology article needs CSO review date | `tests/content/test_knowledge_articles.py` | tested |

Clinical wording decisions (forbidden-word list in `tests/content/test_br_042_wording.py`) need CSO sign-off before widening.
