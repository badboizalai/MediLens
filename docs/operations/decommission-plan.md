# Decommission plan (S26-T255)

> **Status: DRAFT. Human approval required. Nothing in this plan has been executed.**
> Owner: Regulatory & Privacy officer (DPO), with SRE/operations and the data engineer. AI agents prepare documents only; they never decide, sign, send notices, schedule key deletion or delete data.
> Educational guidance for a learning project, not legal advice. Have a qualified lawyer review it before it is used with real users or real data. Items marked `VERIFY` are not confirmed against an official text or the deployed configuration.

This plan covers two scopes: **A. the whole service** (end of life of MediLens) and **B. a single feature** (for example CT: flag off and purge). Both scopes use the same steps; scope B only touches the stores tagged *CT*.

## 1. Triggers and decision authority

| Trigger | Example | Who proposes | Who decides (human) |
| --- | --- | --- | --- |
| Product decision | Learning project ends; a Unit or CT is dropped | Product Manager | Owner |
| Regulatory | G0-R re-run (`docs/gates/G0-R-CT.md`) finds a feature crosses the medical-device line; consent basis lost | Regulatory & Privacy officer | Owner, on the DPO's written advice |
| Safety | Unresolvable unacceptable residual risk in `safety/hazard-log.csv` or `safety/hazard-log-ct-draft.csv` | Clinical Safety Officer | Owner, on the CSO's written advice |
| Security | Breach or provider issue that cannot be fixed (`docs/security/IR-plan.md`) | Security engineer | Owner |
| Cost or provider exit | Budget cannot be met; a processor ends the service | SRE / MLOps | Owner |

Decision record: the Owner writes the decision (scope, reason, dates) in the product decision log and links this plan. Without that record, nothing below starts.

## 2. Scopes

| Step | A. Whole service | B. Single feature (CT example) |
| --- | --- | --- |
| Stop new use | `beta_invite_only` on and sign-ups closed; banner in app | `ct_enabled` = false in `infra/terraform/envs/prod/appconfig.tf` via PR (`docs/operations/feature-flags.md`); the API refuses CT uploads (`require_ct_enabled` in `apps/api/src/medilens/modules/document/api/router.py`) |
| User notice | All users (section 3) | Users with at least one CT study only |
| Export window | Full account export | CT studies and derived meshes only |
| Data disposition | Every store in section 4 | Rows tagged *CT* in section 4 |
| Processors | All (section 5) | GPU/segmentation and any CT-specific processor |
| Notifications | Regulator, partners, licensors (section 6) | Update DPIA/OTIA scope; RDR-002 and G0-R-CT note |
| Infrastructure closure | Section 7 in full | Remove CT modules/queues/buckets only |
| Safety file | CRMP post-market activity ends; final hazard-log entry | Close CT hazards as "feature withdrawn"; keep the file |

## 3. User notice and export window

Timeline (from the decision date D; final numbers are set by the Owner with the DPO):

| Day | Action | Owner |
| --- | --- | --- |
| D | Decision recorded; this plan approved | Owner, DPO |
| D+1 | Banner, email, status page (`docs/support/plan.md` channels); support macros updated (`docs/support/macros.md`) | Support, Technical writer |
| D+1 to D+60 | Export window open (minimum 30 days; `VERIFY` whether Decree 356/2025 sets a deadline for portability requests) | Backend, Support |
| D+30 | Reminder notice | Support |
| D+60 | Uploads and processing stopped; read and export only | SRE |
| D+67 | Last reminder; export still open | Support |
| D+74 | Export closed; disposition (section 4) starts | SRE, Data engineer |
| D+74 + backup/key windows | Final confirmation to users that deletion is complete | DPO |

Export available:
- `GET /v1/me/export` (JSON: account, profiles, consents, document metadata, confirmed fields, clinical facts, shares) in `apps/api/src/medilens/modules/identity/api/router.py`; originals via 15-minute presigned URLs (`docs/data/dsr-store-inventory.md`).
- FHIR export (`/export/fhir`): **planned**, not merged in `apps/api`. If it lands before D, add it to the notice.
- CT (scope B): de-identified series and GLB meshes. Export path is **planned** (ADR `docs/architecture/adr/0007-imaging-storage.md`, `VERIFY` when CT ships).

### Notice template (VI)

> **MediLens sẽ ngừng [dịch vụ / tính năng {tên tính năng}] vào ngày {ngày D+74}.**
> Từ ngày {D+60}, bạn không thể tải hồ sơ mới lên. Đến hết ngày {D+74}, bạn vẫn có thể xem và tải về dữ liệu của mình tại Cài đặt > Quyền riêng tư > Tải dữ liệu.
> Sau ngày {D+74}, chúng tôi xóa dữ liệu của bạn khỏi hệ thống. Bản sao lưu tự hết hạn trong tối đa {N} ngày và được làm cho không thể đọc được bằng cách xóa khóa mã hóa. Chúng tôi cũng yêu cầu các nhà cung cấp dịch vụ xử lý dữ liệu xóa dữ liệu liên quan.
> MediLens chỉ minh họa và giải thích hồ sơ; hãy giữ bản gốc hồ sơ và hỏi bác sĩ của bạn về sức khỏe.
> Câu hỏi: {kênh hỗ trợ}. Nếu cần cấp cứu, gọi 115.

### Notice template (EN)

> **MediLens will close [the service / the {feature} feature] on {D+74}.**
> From {D+60} you cannot upload new records. Until the end of {D+74} you can still view and download your data in Settings > Privacy > Download my data.
> After {D+74} we delete your data. Backups expire automatically within at most {N} days and are made unreadable by deleting their encryption keys. We also ask our processors to delete related data.
> MediLens only illustrates and explains records; keep your original records and ask your doctor about your health.
> Questions: {support channel}. In an emergency, call 115.

## 4. Data disposition per store

Rule: run the existing per-user erasure (`DELETE /v1/me`, `verify_erased`, `apps/api/src/medilens/modules/identity/application/dsr_service.py`) for every remaining account first, so each user gets a receipt; then remove the stores. Crypto-shred before deleting rows (same order as the DSR flow).

| Store | Tag | Disposition | Waiting period / expiry | Evidence |
| --- | --- | --- | --- | --- |
| RDS PostgreSQL (`identity`, `clinical`, `worker` schemas) | A | Per-user erasure, then final snapshot (encrypted, for audit only) and instance deletion with `deletion_protection` turned off by PR (`infra/terraform/modules/rds-postgres/main.tf`, `skip_final_snapshot = false`) | Automated backups: prod `backup_retention_days = 35` (`infra/terraform/envs/prod/services.tf`); final snapshot deleted after the audit decision (`VERIFY` retention) | Erasure receipts; `verify_erased` output; snapshot ids and deletion dates |
| phi-service subjects + per-profile DEKs (`apps/phi-service`) | A | Crypto-shred each profile key (`DELETE /v1/profiles/{id}/key`) before rows are removed | Immediate for the DEK; ciphertext in backups is unreadable afterwards | `summary.phi_keys_shredded` per receipt |
| `audit.audit_events`, `audit.erasure_receipts` | A | Keep (pseudonymised ids only) for legal/accountability retention, then delete | 3 years per `regulatory/legal/privacy-notice.md` §6 (`VERIFY` against Decree 356/2025) | Export of receipts to the compliance archive |
| S3 `quarantine`, `phi`, `assets` buckets (`infra/terraform/modules/storage/main.tf`) | A | Delete objects (current + noncurrent versions), then schedule deletion of the per-bucket CMK | Noncurrent versions expire after 90 days if not deleted explicitly; CMK `deletion_window_in_days = 30` | Object counts before/after; `ScheduleKeyDeletion` record |
| S3 `audit` bucket (Object Lock COMPLIANCE) | A | Cannot be deleted before retention ends; leave to expire, then delete bucket and key | `audit_anchor_retention_days` default 400 (`infra/terraform/modules/storage/README.md`) | Retention end date noted in the sign-off |
| S3 access-log bucket (SSE-S3) | A | Lifecycle expiry, then delete bucket | `log_retention_days` in the storage module | Bucket deletion record |
| S3 `quarantine-ct` and `imaging` (de-identified DICOM) + Orthanc index DB (`docs/security/threat-model-ct.md`, ADR-0007) | A, CT | Delete series, Orthanc studies and index DB; then schedule deletion of the CT key | `VERIFY`: CT buckets/keys are not yet in Terraform; apply the same 30-day KMS window | Study counts before/after; Orthanc empty; key deletion record |
| CT derived meshes/GLB and segmentation outputs | A, CT | Delete with the series (same prefixes/keys) | Same as above | Listing shows zero objects |
| RDS backups and snapshots | A | Not rewritten; expire by retention; crypto-shredded content stays unreadable | Up to 35 days (prod) after the last erasure | Last backup expiry date |
| CloudWatch logs (ECS, GPU worker, edge, VPC flow logs) | A | Let expire, then delete log groups with the stack | `log_retention_days = 365` / `flow_log_retention_days = 365` in `infra/terraform/envs/prod/` | Log-group list empty |
| Analytics marts (`data/marts`, `data/dbt`, `docs/data/metrics-mart.md`) | A | Drop gold/silver/bronze tables and outputs (pseudonymised, still personal data) | Same day as RDS | Table list empty |
| Donation datasets (`data/donation-pipeline.md`, `data/catalog/donation-registry.csv`) | A | Delete every version's output files and its version key; mark registry `signoff` as `retired <date>` | At the decision; earlier versions cannot be traced back to users, so key deletion is the control | Registry rows retired |
| ML artefacts: prompts, eval outputs, model registry (`ml/registry/models.toml`, `docs/ai/model-cards/`) | A | Mark entries `retired`; delete any stored provider outputs. Synthetic golden sets in the repo hold no personal data and may stay | At the decision | Registry diff |
| AppConfig, SQS queues and DLQs (`infra/terraform/modules/appconfig`, `infra/terraform/modules/sqs`) | A | Drain DLQs (`docs/runbooks/dlq-not-empty.md`) then destroy | Queue retention (`VERIFY` value) | Queue list empty |
| Repo synthetic data and fixtures | A | Keep (no personal data) | n/a | n/a |

KMS crypto-shredding: AWS keeps a scheduled key for a 7 to 30 day waiting period (module sets 30). During that window the deletion can be cancelled, and data is still recoverable. **Do not report "deleted" to users until the waiting period has ended.** Only a human with a role in `kms_admin_role_arns` can schedule or cancel; through PR/CI, never from a workstation.

## 5. Third-party processors

| Processor | Data | Request | Confirmation needed |
| --- | --- | --- | --- |
| AWS (infrastructure, ap-southeast-1) | All stores above | Account closure after section 7; follow AWS data-deletion terms (`VERIFY`) | Account closed; final bill |
| LLM provider(s) (Anthropic API; Bedrock fallback per `ml/registry/models.toml`, `regulatory/privacy/OTIA.md`) | Redacted text, prompts/responses (masked logs 30 days per privacy notice) | Written deletion request; confirm no training use and retention expiry | Written confirmation or the provider's documented retention (`VERIFY`: DPA not yet signed) |
| OCR provider(s) (`docs/architecture/adr/0003-hybrid-ocr.md`) | Page images, OCR text | Same as above | Same as above |
| Email and sign-in providers (`regulatory/legal/privacy-notice.md` §4) | Email address, identity | Delete user pool / contact lists | Written confirmation |
| Annotators and data partners (`regulatory/legal/annotator-nda.en.md`, `regulatory/legal/data-sharing-agreement.en.md`) | Any data they hold | Return or destroy per agreement | Signed destruction certificate |

## 6. Regulator, partner and licensor notifications

| Recipient | When | Content | Status |
| --- | --- | --- | --- |
| Personal data protection authority | If DPIA/OTIA dossiers were filed (`regulatory/privacy/DPIA-v1.md`, `regulatory/privacy/OTIA.md`) | Update or close the filed dossiers; whether a formal notice is required is `VERIFY` (Law 91/2025/QH15, Decree 356/2025) | Not sent |
| Medical-device authority | Only if an RDR ever classified a feature as a device (currently not: `regulatory/RDR-001.md`, `regulatory/RDR-002.md`) | n/a unless that changes | n/a |
| Data partners (`data/partnership-plan.md`) | Before D+60 | Termination per agreement; data return/destruction | No partner signed |
| Licensors (`data/license-register.csv`) | At closure | Stop use; remove attributions from public pages only after the assets are gone; delete downloaded datasets per DUA terms (e.g. TCIA, TotalSegmentator rows) | Not sent |
| Clinical advisor / CSO (`safety/CRMP.md`) | At closure | Final post-market summary; hazard log closed | Not done |

## 7. Certificates, DNS and accounts closure

Order matters: keep the export site reachable until D+74, and keep audit access until the audit retention ends.

1. Remove ECS services, ALB, CloudFront/WAF via Terraform PRs (`infra/terraform/envs/prod/`); CI applies, never by hand (`infra/terraform/README.md`).
2. ACM certificate (`certificate_arn`, `infra/terraform/envs/prod/variables.tf`): delete after the ALB/CloudFront that uses it.
3. DNS: replace records with a static "service closed" page for at least 90 days (`VERIFY` domain registrar), then let the domain lapse or keep it parked to prevent takeover by someone else.
4. Cognito / IdP (`infra/terraform/modules/identity`): delete user pool after the last erasure.
5. Secrets Manager, IAM roles, GitHub OIDC trust, CI secrets: revoke and delete.
6. Budgets and alarms (`infra/terraform/modules/budget`, `infra/terraform/modules/observability`): delete last.
7. AWS member accounts (`infra/terraform/org/`): close after the S3 `audit` Object Lock retention ends.
8. Third-party accounts (LLM, OCR, email, status page, support inbox): close after processor confirmations (section 5).

## 8. Records kept after closure (compliance archive)

Decision record, this plan with sign-offs, user notices sent (copies, dates), erasure receipt list (no PII), processor confirmations, KMS deletion records, regulator correspondence, final hazard log and post-market summary, licence-register final state. Retention period: `VERIFY` with a lawyer.

## 9. Evidence checklist

- [ ] Owner decision recorded with scope and dates
- [ ] Notices sent VI/EN on all channels (copies archived)
- [ ] Export window opened and closed on the planned dates
- [ ] Uploads disabled (flag or service stop) and verified
- [ ] Per-user erasure run for every account; `verify_erased` passed; receipts archived
- [ ] phi-service DEKs shredded (`phi_keys_shredded` totals)
- [ ] S3 objects and versions deleted (incl. CT buckets and Orthanc in scope B)
- [ ] KMS key deletions scheduled; waiting period ended without cancellation
- [ ] RDS automated backups expired; final snapshot handled per audit decision
- [ ] Analytics marts and donation versions removed; donation registry retired
- [ ] Model registry entries retired
- [ ] Processor deletion confirmations received (section 5)
- [ ] Regulator / partner / licensor notifications sent or documented as not required
- [ ] Certificates, DNS, IdP, secrets, accounts closed in order (section 7)
- [ ] Final user confirmation sent
- [ ] Compliance archive complete (section 8)

## 10. Sign-off

| Role | Name | Decision | Date | Signature |
| --- | --- | --- | --- | --- |
| Owner |  |  |  |  |
| Regulatory & Privacy officer (DPO) |  |  |  |  |
| SRE / operations |  |  |  |  |
| Data engineer |  |  |  |  |
| Security engineer |  |  |  |  |
| Clinical Safety Officer |  |  |  |  |
| Product Manager |  |  |  |  |
