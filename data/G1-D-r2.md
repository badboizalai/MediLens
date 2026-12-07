# Gate G1-D round 2 - Right to train and right to ship the resulting model (kit + current status)

> Draft prepared by AI (owner skill: medilens-data-curator; reviewer: regulatory-privacy-officer). **Educational, not legal advice. AI does not sign gates.** Version 0.2, 2026-12-03. Task S22-T218.

**Criterion (plan s25.6, "before training/fine-tuning"):** every source is in the License Register and its licence allows this use (training, commercial if needed); no real data without consent; plus Dataset Card, checksum, kappa and leakage rows carried from [round 1](../docs/gates/G1-D.md).
**Scope of round 2:** the *rights* questions before any fine-tuning or distillation (plan s28 "Distillation": fine-tune a small model on user-confirmed outputs plus synthetic data, S24). Two questions per source: **may we train on it**, and **may the resulting model (weights, meshes, outputs) be used in the paid product**.
**Overall: NOT READY.** Only one source (synthetic) passes on the rights questions, and even that lacks the REG co-sign. Nothing here is verified by a human.

Status key: **PASS** = evidence in the repo supports it; **FAIL** = evidence says no (or a blocking precondition is unmet); **UNVERIFIED** = evidence missing, `unclear` or marked VERIFY. Only humans turn UNVERIFIED into PASS.

## 1. Sources and evidence
| Ref | Source | Evidence |
| --- | --- | --- |
| S1 | Own synthetic records (LIC-001) and synthetic DICOM (LIC-018) | [license-register.csv](license-register.csv) LIC-001, LIC-018 |
| S2 | Donated, de-identified user records | [donation-consent.en.md](../regulatory/legal/donation-consent.en.md) (`v0.1-draft`, unsigned), [consent.md](../regulatory/legal/consent.md) C3, [donation-pipeline.md](donation-pipeline.md), [ml/donation/](../ml/donation/), [catalog/donation-registry.csv](catalog/donation-registry.csv) (header only, no versions) |
| S3 | User-confirmed AI outputs used as distillation targets | Same consent as S2 (consent s3 includes "extracted fields" of confirmed records) plus the LLM provider's terms (S5) |
| S4 | Public CT / imaging sets | LIC-009/016 TCIA, LIC-012/014 TotalSegmentator data, LIC-015 TotalSegmentator weights, LIC-013/017 MSD; LIC-011 DENTEX; LIC-010 MTSamples |
| S5 | Provider LLM outputs (Bedrock-hosted models, [ADR-0004](../docs/architecture/adr/0004-region-and-bedrock.md)) | No provider-terms row in the License Register; no file in the repo records the provider's terms on training with outputs |

## 2. Checklist per source
Columns: **Train** = training allowed; **Ship** = product (commercial) use of the resulting model allowed; **Consent** = consent covers training; **Withdraw** = withdrawal handled; **SA** = share-alike propagation to weights/meshes resolved; **Attr** = attribution text known and recorded.

| Source | Train | Ship | Consent | Withdraw | SA | Attr | Row status | Note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S1 LIC-001 synthetic records | PASS (`training_allowed=yes`) | PASS (`product_use_allowed=yes`, `commercial_allowed=yes`) | n/a (no personal data) | n/a | PASS (`share_alike=no`) | n/a (own work) | **UNVERIFIED** | `reg_cosign` empty; round-1 gaps (Dataset Card fields, 5 % spot-check) still open |
| S1 LIC-018 synthetic DICOM | PASS (register says `yes`) | PASS (register says `yes`) | n/a | n/a | PASS (`no`) | n/a | **UNVERIFIED** | `reg_cosign` empty; intended use is "dev+test fixtures", not training; REG co-sign not claimed |
| S2 donated records | UNVERIFIED | UNVERIFIED | **FAIL** | UNVERIFIED | n/a | n/a | **FAIL** | Consent text is `v0.1-draft`, unsigned by DPO/legal; pipeline says real donations start only after G3-P, which is not signed ([G3-P.md](../docs/gates/G3-P.md)); registry has zero signed versions |
| S3 confirmed outputs for distillation | UNVERIFIED (provider terms) | UNVERIFIED (provider terms) | **FAIL** | UNVERIFIED | n/a | n/a | **FAIL** | Only donors (C3) may be used; C1 normal-use consent does **not** cover training. Inherits S2 FAIL and S5 VERIFY |
| S4 LIC-009/016 TCIA | UNVERIFIED | UNVERIFIED | n/a (public, de-identified - VERIFY per collection) | n/a | UNVERIFIED | UNVERIFIED | **UNVERIFIED** | Per-collection rows required before download; NC and Restricted collections excluded |
| S4 LIC-012/014 TotalSegmentator data | UNVERIFIED | UNVERIFIED | n/a | n/a | UNVERIFIED (`no` per plan; verify) | UNVERIFIED | **UNVERIFIED** | Source-image terms (IDC) may differ from the dataset licence |
| S4 LIC-015 TotalSegmentator weights | UNVERIFIED | UNVERIFIED | n/a | n/a | UNVERIFIED | UNVERIFIED | **UNVERIFIED** | Weight licence differs by task; some may need a commercial licence (register note) |
| S4 LIC-013/017 MSD | UNVERIFIED | UNVERIFIED | n/a | n/a | UNVERIFIED (`share_alike=yes`) | UNVERIFIED | **UNVERIFIED** | Open REG question: does CC BY-SA reach trained weights and derived meshes? |
| S4 LIC-011 DENTEX | UNVERIFIED | **FAIL** (`product_use_allowed=no`, NC) | n/a | n/a | UNVERIFIED (`yes`) | UNVERIFIED | **FAIL** (for product models) | Register: models trained on it must not ship in a commercial build |
| S4 LIC-010 MTSamples | UNVERIFIED | **FAIL** (`product_use_allowed=no`) | n/a | n/a | UNVERIFIED | n/a | **FAIL** (for product models) | Register: never in product, never in golden set |
| S5 provider LLM outputs | UNVERIFIED - VERIFY | UNVERIFIED - VERIFY | n/a (provider terms, not user consent) | n/a | n/a | UNVERIFIED | **UNVERIFIED** | VERIFY: the current terms of each model provider and of AWS Bedrock on using model outputs to train or distil another model (some providers restrict training models that compete with theirs). No register row exists |

Counts: PASS 0, UNVERIFIED 7 (S1 x2, S4 TCIA, TotalSegmentator data, weights, MSD, S5), FAIL 4 (S2, S3, DENTEX, MTSamples).

## 3. Findings the humans must resolve
1. **Normal-use consent does not cover training.** C1 (`health_data_processing`) and C2 (`ai_processing_overseas`) cover the service only ([consent.md](../regulatory/legal/consent.md)). Only C3 (`data_donation`) donors may enter a training set. The pipeline enforces this: `ConsentService.donation_consented_profile_ids(as_of)` feeds `ml/donation/build_version.py --consented`.
2. **Does C3 cover distillation?** Donation consent s2 says "evaluate and improve MediLens models". REG to decide whether that wording explicitly covers fine-tuning and distillation, and whether confirmed AI outputs (not only the user's own data) are in scope. [DPIA-v1](../regulatory/privacy/DPIA-v1.md) has no training or donation section; REG to decide whether a DPIA update is needed before the first training run.
3. **Withdrawal text is inconsistent.** Donation consent s8 says models already trained are **not retrained**; consent.md C3 says copies inside released datasets/models follow `<removal policy - DPO to decide>`. One answer, signed by the DPO. What the code does today: a withdrawn profile is absent from every later version (`test_withdrawn_profile_in_v1_absent_from_v2`); older versions are not edited and are retired at the retention date (still `<DPO to decide>`).
4. **Share-alike reach.** LIC-007/008 (BodyParts3D, Z-Anatomy) and LIC-013/017 (MSD) are CC BY-SA. REG to rule whether SA propagates to (a) trained weights, (b) meshes produced by a model trained on SA data, (c) GLBs shipped in the app. Until ruled, no SA source enters a product training set.
5. **Provider outputs.** The privacy notice and consent C2 say providers may not train on *our* data (DPA "not yet" signed). The reverse question (may *we* train on *their* outputs) is not recorded anywhere. Add one License Register row per provider/model with `training_allowed` and `product_use_allowed` after reading its terms.
6. **Non-commercial sources** (DENTEX, MTSamples) stay out of any model that ships. If used for internal learning, the resulting weights must be tagged in the Model Card as non-shippable.
7. **Lineage.** Every training run must list dataset versions and LIC ids in the Model Card (plan s25.5 "Data -> model lineage") so a later licence or consent finding can be traced to the affected models.

## 4. What remains before GO (exact list)
1. REG co-signs LIC-001 and LIC-018; round-1 gaps closed ([G1-D.md](../docs/gates/G1-D.md) s5).
2. DPO/legal sign donation consent (VI/EN) with an explicit training/distillation purpose and one withdrawal policy; G3-P signed; first donation version built, QA-checked and signed in `donation-registry.csv`.
3. Provider terms read and recorded as register rows (S5); distillation allowed only if both the provider row and C3 allow it.
4. REG ruling on share-alike for weights and meshes (finding 4).
5. Per-collection register rows and verified licences for any public CT set chosen for training; `license_register_check.py` passes with no `unclear` on the chosen rows.
6. For the actual training set: Dataset Card, checksum manifest and an immutable (frozen, never edited) dataset version; de-identification sample checked (`ml/donation/sample_check.py` exits 0 and a human reviews the seeded sample); enough coverage per group (`sample_size.py` per stratum, counts recorded in the Dataset Card); kappa >= 0.8 for any human labels; `leakage_check.py` against every `ml/eval/golden-*` set.
7. Human sign-off in section 6.

## 5. Re-run commands
```
python3 .claude/skills/medilens-data-curator/scripts/license_register_check.py data/license-register.csv
python3 .claude/skills/medilens-data-curator/scripts/leakage_check.py <training_dir> ml/eval/golden-v1 --text
python3 .claude/skills/medilens-data-curator/scripts/kappa.py ...   # human-labelled sets only
python3 .claude/skills/medilens-data-curator/scripts/sample_size.py --strata <groups>   # coverage per group
python3 ml/donation/sample_check.py --in <version.jsonl> --seed 42 --sample-out <sample.jsonl> --names <names.txt>   # de-identification QA
uv run pytest ml/donation
```
Not run for this kit: no training set exists yet, so the leakage, kappa, coverage and de-identification rows have nothing to check.

## 6. Sign-off (humans only)
| Role | Name | Decision (GO / NO-GO / GO with conditions) | Conditions | Signature | Date |
| --- | --- | --- | --- | --- | --- |
| REG (regulatory-privacy-officer, human) | | | | | |
| DPO (human) | | | | | |
| Data Curator (human) | | | | | |

## 7. Version history
| Version | Date | Author | Note |
| --- | --- | --- | --- |
| 0.1 | 2026-12-03 | AI (data-curator), S22-T218 | Round-2 kit for training and model-use rights; unsigned |
| 0.2 | 2026-12-03 | AI (data-curator), S22-T218 | LIC-014..018 now on `main` (#252); added coverage per group, immutable version and de-identification sample check (plan s25.6) |
