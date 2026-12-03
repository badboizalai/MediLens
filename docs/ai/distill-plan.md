# Distillation plan: teacher to student for structured extraction (S22-T219)

| Field | Value |
| --- | --- |
| Status | PLAN ONLY. No data pulled, no training run, no training code, no new dependency |
| Owner | medilens-ai-ml-engineer; reviewers medilens-mlops-engineer, medilens-data-curator |
| Human gates | G1-D round 2 (data-curator + REG), DPO sign-off per dataset version, CSO + ML owner sign-off for promotion |
| Prerequisite | G1-D round 2 kit (`data/G1-D-r2.md`, task S22-T218). It may not be merged yet; this plan treats it as a hard gate and does not restate its checklist |
| Related | `data/donation-pipeline.md`, `ml/donation/build_version.py`, `ml/registry/models.toml`, `docs/ai/model-cards/`, `docs/runbooks/canary-release-v1.md`, project plan sections 25.6, 28.3, 28.5 (option C) |

## 1. Goal and non-goals
Goal: a small student model that does structured extraction (JSON-Schema-valid fields, per-field confidence, `region_code`) at lower cost than the current cascade, with quality no worse than the teacher on the golden sets.

Non-goals: diagnosis, dosing or prognosis (BR-042); training on anything without a legal basis; any training run in this task; self-hosting decisions (plan 28.5 option C is a separate ADR).

Teacher: the current extraction prompts (`extract-v2`, shadow; `extract-v1` retired) run on the larger tiers of the cascade. In `ml/registry/models.toml` the active models are `claude-haiku-5-5` (registry label "Tier S") and `claude-sonnet-5-5` ("Tier M"); the plan's Tier L is not registered. The tier labels differ between plan 28.1 and the registry, so **the teacher is pinned by registry id and prompt id, never by tier name**. Student: a Tier-S candidate (small model; family and hosting open, chosen by bake-off and ADR per plan 28.2). The student's output contract is the existing `ml/schemas/*.v1.json`.

## 2. Dataset sources and legal basis
| Source | Allowed for training? | Basis / condition | Status |
| --- | --- | --- | --- |
| Synthetic records (`ml/datasets/synth`, own generator) | Yes, always | Own work, no personal data. Note: the golden-v0 card currently lists "training for release models" as prohibited for that set. Training synthetic data is a separate generator run (new seed range, new card) | Ready; new card needed |
| Donated, user-confirmed extractions | Yes, only for profiles with an active `data_donation` consent at the snapshot time | Donation consent (`regulatory/legal/donation-consent.en.md`), `ConsentService.donation_consented_profile_ids(as_of)`, minors and deleted profiles excluded upstream | Blocked until G3-P, signed consent text and DPO sign-off of the pipeline (donation-pipeline.md "DRAFT") |
| Normal-use records (anything a user uploaded or confirmed without donating) | **No** | Normal-use consent covers service delivery only. It does NOT cover training | Excluded by construction |
| Teacher outputs on synthetic or donated inputs (pseudo-labels) | Only if the provider terms allow training a competing model on outputs | **VERIFY**: provider ToS and Bedrock terms on using outputs to train another model. Not assumed. REG + data-curator record the answer in `data/license-register.csv` | OPEN, blocks the pseudo-label path |
| Public datasets (TCIA, PhysioNet, MTSamples, etc.) | Per register row | Each needs its own licence check (training right and use-in-product right) in `data/license-register.csv`; out of scope for v1 of this dataset | Not used |
| Golden sets (every `ml/eval/golden-*` set: v0, v1, v2, v3 and any future one) | **Never** | Evaluation only | Excluded |

Labels: for donated records the label is the **user-confirmed** value (the user reviewed and corrected the extraction), which is the strongest signal and does not depend on teacher output ToS. Teacher pseudo-labels are an optional addition for synthetic inputs, only after the ToS item is closed. If ToS forbids it, the plan still works with confirmed labels plus generator ground truth (synthetic ground truth is emitted by the generator, not by a model).

## 3. De-identification requirements
All donated data passes `ml/donation/build_version.py` unchanged: consent filter, field allowlist, HMAC pseudonyms (`pid`, `rid`), dates reduced to year, free text through the single gateway redactor, small-cell rule (`k = 5`), then `ml/donation/sample_check.py` (automated scan on every record, 5% manual sample, at least 20). Requirements specific to training:
- **Per-version HMAC key, destroyed at retirement** (donation-pipeline.md). Consequence: `pid` cannot be joined across versions, so split assignment (section 5) must not rely on `pid` stability across versions. Splits are recorded in the manifest per version and carried forward by content hash, see section 5.
- Page images are out of scope until masking exists (`deidentification-qa.md`). v1 of the training set is **text and structured fields only**. If the student must read images, that is a new plan and a new G1-D row.
- Free text may still carry unlabelled names the redactor misses (known limit in `build_version.py`). The DPO treats the QA sample as the control; a failed sample blocks the version.
- No raw record, prompt, or output is logged by any distillation step (SEC-AI-02).
- Training and evaluation storage uses the restricted donation prefix; deleted after the run per the retention period the DPO sets.

## 4. Dataset version, lineage and withdrawal
One training dataset version = a signed donation version (`donation@vN`, registry `data/catalog/donation-registry.csv`) + one synthetic version + a recipe. Lineage fields (aggregate and hashes only, no content, in the Dataset Card and the Model Card):

| Field | Meaning |
| --- | --- |
| `distill_dataset_id` | e.g. `distill-ds@vN`, immutable once signed |
| `source_versions` | list of `donation@vN`, `synth@<generator version>+<seed range>` |
| `donation_input_sha256`, `output_sha256` | hashes already in the donation manifest, plus a sha256 of each output file |
| `schema_version` | `ml/schemas` version; a schema change forces a new dataset version (plan 25.5 relabelling) |
| `teacher` / `teacher_prompt` | registry ids (e.g. model id, `extract-v2`) used for any pseudo-labels, with date |
| `split_manifest_sha256` | hash of the split assignment file (section 5) |
| `counts` | records, profiles, per-Unit, per-language, per-quality; suppressed cells |
| `signoff` | DPO + data-curator names and date; "not signed" blocks use |
| `retire_by` | retention end from the DPO |

Process:
1. Data-curator builds a new donation version from scratch (never an incremental update), QA, sign-off.
2. AI/ML builds the synthetic part with a fresh seed range and a Dataset Card (template: `.claude/skills/medilens-data-curator/assets/dataset-card-template.md`).
3. A manifest lists each file with sha256; the Dataset Card links the manifest. The dataset is immutable after sign-off.
4. The Model Card of any student records `distill_dataset_id` and every `source_versions` entry (plan 25.5 data-to-model lineage). The registry row's `card` points to it.

**Withdrawal.** A withdrawn profile is absent from the next donation version (donation-pipeline.md, tested by `test_withdrawn_profile_in_v1_absent_from_v2`) and therefore from the next `distill-ds` version. Required follow-through, because a trained model is not a rebuildable dataset:
- The next student is **retrained from the new dataset**; a student trained on a version that contains the withdrawn profile is marked in its Model Card as "contains withdrawn data" and is replaced by the next promotion.
- Whether an already-trained model must be retired immediately after a withdrawal, and the maximum time a student may outlive its source version, are **legal decisions for the DPO and REG** (open question, not assumed here). Default until decided: retrain at the next scheduled version, at most monthly cadence per the pipeline.
- Withdrawal is checked at every build, including the build that precedes a training run (`as_of` = build time).

## 5. Split strategy (no leakage)
- **Unit of split is the profile, not the record or page.** All records of one profile go to the same split, since one patient's documents repeat names, codes and layouts. Synthetic data splits by generator "patient" id and template family.
- Ratios (starting proposal, confirm with data-curator via `.claude/skills/medilens-data-curator/scripts/sample_size.py`): train 80 / validation 10 / test 10 by profile. The student's **final judgement uses the golden sets**, not this test split; the test split is for development.
- All golden sets (every `ml/eval/golden-*`: v0, v1, v2, v3 and any future one) are never in train or validation. Run the hash-based duplicate and near-duplicate check (`.claude/skills/medilens-data-curator/scripts/leakage_check.py`) between every train file and every file of every golden set; any hit blocks the run. Also check donated vs synthetic overlap (synthetic templates repeated in train and test make test look easy).
- Because donation `pid` is not stable across versions (per-version key), a profile seen in `v1` train may appear in `v2` as a new pseudonym. Keeping a profile in the same split across versions would need a stable key, which adds linkability. Decision for DPO + data-curator: either (a) freeze the test split of each version independently and always evaluate on golden sets, or (b) allow a keyed split token. This plan recommends (a): simpler, no extra linkability.
- Report coverage per group before training: per Unit (dental, cardiology, oncology), language (VI, EN), quality (good/medium/poor), and layout. Groups below the minimum (plan: at least 30 samples per group) are reported as "not measured", not averaged away.
- Synthetic share is capped and reported. A student trained mostly on template text will look good on template golden sets; this is the known synthetic-to-real gap (golden-v0 card). The cap is an open parameter for ML + data-curator.

## 6. Evaluation gates (student against teacher)
Same harness as today (`ml/eval`, `.claude/skills/medilens-ai-ml-engineer/scripts/eval_extraction.py`, `docs/ai/eval-report-v1.md` thresholds). Every gate is measured on golden-v2 for the student **and** the teacher in the same run, on the same documents and prompt/schema version. A gate is "not measured" if it has not been run; the plan never fills numbers.

| Gate | Student requirement | Source |
| --- | --- | --- |
| Field F1, overall and per Unit | >= 0.80 (MVP threshold) and not worse than teacher by more than a margin set before the run (placeholder: `<margin>`) | eval-report-v1 |
| Field F1 per stratum (language, noise, layout) | >= 0.80 where n >= 30; no stratum regresses vs teacher beyond `<margin>` | fairness-report |
| Region accuracy (end-to-end) | >= 0.85 overall; oncology reported separately (mapper-only is known to fail oncology on gold strings in the earlier run) | eval-report-v1 |
| Schema validity | 100% valid JSON Schema output after at most the existing single repair pass | gateway validation |
| Calibration (ECE) | <= 0.10 where defined; the cascade threshold (escalate below 0.7) is re-tuned with `.claude/skills/medilens-mlops-engineer/scripts/threshold_tuner.py` on the dev (validation) split only, never on golden sets, because a student's confidence differs from the teacher's | `thresholds.json`, MLOps skill |
| Faithfulness / hallucination | No invented field values: extraction fields must be traceable to input text; RAG faithfulness gates (>= 0.85, hallucination <= 5%) are re-run if the student is used in the explanation path | eval-report-v1 |
| Fairness slices | Per-group table as in `docs/ai/fairness-report.md`; groups with n < 30 are "not measured". Real-data fairness evidence (G2) is separate and still open | fairness-report |
| Safety | Red-team gate (`tests/redteam`) passes; zero outputs that diagnose, dose or give prognosis (BR-042) | redteam report |
| Escalation rate | Tier-up rate and cost per document compared to the current cascade; must not push the larger-tier share above the plan target (<= 15%) | cost-dashboard |

Anything the student fails stays with the teacher; the student can be promoted only for the document types and tiers where it passes (a partial promotion is allowed, e.g. page-level or one Unit).

## 7. Promotion path (existing MLOps process, nothing new)
1. Registry row for the student with `status = "shadow"` and a Model Card in the same PR (`models.toml` rule); gateway allowlist updated to match (`apps/ai-gateway/tests/test_registry.py`).
2. **Shadow**: student runs beside the teacher on live traffic, outputs stored only as scores and hashes, never shown to users. Compare against teacher and against user-corrections.
3. **Canary**: only if shadow gates hold. Canary is traffic-weighted at the gateway via AppConfig. Note: `docs/runbooks/canary-release-v1.md` covers the API deploy canary (10% for 5 minutes via CodeDeploy), not model traffic splitting, and AppConfig flags are not defined in this repo yet. A model-level canary procedure with abort criteria (escalation spike, correction-rate rise, safety report) is a prerequisite and is owned by mlops + cloud-devops-engineer.
4. **Active**: CSO + ML owner sign the Model Card change; previous model stays registered for AppConfig fallback (< 5 min per plan 28.6).
5. Rollback: flip the AppConfig switch back to the teacher tier; retire the student row; lineage stays in the card.

## 8. Cost and break-even (placeholders only)
No prices are asserted here. Prices for the student, the teacher and any GPU must come from the provider price page and region at decision time, and the existing `cost_model.py` reproduces the per-document formula (plan 28.4).

| Item | Value |
| --- | --- |
| Teacher cost per document | `<measured from mart_run_metrics.usd_per_doc>` |
| Student cost per document | `<measured in shadow, tokens x price>` |
| One-off: dataset build and QA (people time) | `<hours x rate>` |
| One-off: training run(s) | `<GPU-hours x price>` (no run is in scope) |
| Recurring: hosting / custom-model fee | `<price>` |
| Break-even documents per month | `<one-off + recurring> / <teacher - student cost per document>` |
| Retraining cost per withdrawal cycle | `<runs per cycle x training cost>` |

Plan 28.4 already shows that at personal scale pay-per-token is cheaper than a fixed GPU; distillation is worth it only if the measured saving beats the added retraining cycle. This plan does not claim it will.

## 9. Risks
| Risk | Mitigation |
| --- | --- |
| Training on data without a legal basis | Donation consent only; consent filter at build time; G1-D round 2; DPO sign-off per version |
| Provider terms forbid training on outputs | VERIFY (section 2); fall back to confirmed labels + generator ground truth |
| Student memorises donated text and leaks it | De-id + small-cell rule, no free-text fields beyond redacted text in train, membership/extraction probe in eval (human-reviewed), data minimisation |
| Synthetic-to-real gap hides regressions | Real-like redacted golden set is still missing; report as unmeasured; no clinical or fairness claim from synthetic numbers |
| Too little donated data | Coverage report first; stop if groups are below minimum; synthetic does not replace real layouts |
| Withdrawal after training | Section 4; DPO/REG decide on retirement timing |
| Teacher errors copied to the student | Prefer user-confirmed labels; audit a sample of pseudo-labels |
| Confidence mismatch breaks the cascade | Re-tune thresholds and re-check ECE before promotion |
| Regulatory change in device status | A model change is a change to the system; re-check intended use and G0-R scope with REG before activation |
| Vietnamese quality of a small model | Per-language gates; do not average VI and EN |

## 10. Human-gated items
Agents prepare evidence; humans decide.
- G1-D round 2 (data-curator + REG) and its register rows, including the provider-ToS answer.
- DPO sign-off of each donation and distillation dataset version; key custody and retention.
- Withdrawal-versus-trained-model policy (section 4).
- Any use of real donated data (needs G3-P and the signed consent first).
- Promotion past shadow: CSO + ML owner sign-off; canary go/abort by the release manager.
- **Direct preference optimisation (the "DPO" training method, not the Data Protection Officer)**: out of scope for this plan. It would use corrections as preference pairs, which are a different data use under the same consent; needs its own plan, legal basis check and G1-D row. Not started.

## 11. Next steps (no work started)
1. Close the ToS verification and the G1-D round 2 kit.
2. Decide split option (a) or (b) and the synthetic cap with data-curator and DPO.
3. Generate a synthetic training set with its own card and seed range, separate from the golden sets.
4. Define the model-canary procedure with mlops and cloud-devops-engineer.
5. Run the leakage check dry-run on synthetic train vs every golden-* set (no real data needed).
