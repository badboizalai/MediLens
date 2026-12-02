# Incident Response Plan (IRP)

Task S13-T128. Owner: security-engineer (+ sre-operations). Requirements: SEC-LG-04, SEC-LG-05 ([security-requirements.md](security-requirements.md)).
Status: DRAFT for DPO and legal review. Legal deadlines below are taken from the project skill references; the DPO must confirm them against the current text of Law 91/2025/QH15 and Decree 356/2025/ND-CP before this plan is approved.
All names, phone numbers and e-mails are placeholders. Never put real contacts or PHI in this file; the live contact list lives in the access-controlled on-call system.

## 1. Scope
Any event that confirms or plausibly involves loss, exposure, alteration or unavailability of C3/C4 data (PII/PHI), a leaked production credential, or active intrusion, in prod or staging. Operational outages without data exposure follow [incident-management.md](../../.claude/skills/medilens-sre-operations/references/incident-management.md). Threat context: [threat-model.md](threat-model.md) (e.g. U-07 public `phi` bucket), [abuse-cases.md](abuse-cases.md).

## 2. Roles
| Role | Holder (placeholder) | Responsibility |
| --- | --- | --- |
| Incident Commander (IC) | `<IC-name>` | Declares, owns decisions and timeline, assigns SEV |
| Security Lead | `<SEC-name>` | Triage, containment, forensics, evidence chain of custody |
| DPO | `<DPO-name>` | Decides notifiability, files authority notice, approves user notice |
| Comms Lead | `<COMMS-name>` | Status page, in-app banner, user and support messaging (VI/EN) |
| CSO (clinical safety) | `<CSO-name>` | Assesses clinical impact on affected users; reviews wording; no diagnosis (BR-042) |
| Scribe | `<SCRIBE-name>` | Timestamped log (UTC) |

Solo or small team: one person may hold several roles but each must be written down in the incident record.

## 3. Severity matrix
Security severity (SEC) maps to operational SEV from the sre skill.

| SEC | SEV | Examples | Response | Update cadence |
| --- | --- | --- | --- | --- |
| SEC-1 | SEV1 | Confirmed PHI exposure, active intrusion, leaked prod credentials | Immediate; notification clock runs from detection | every 30 min |
| SEC-2 | SEV1/2 | Suspected exposure, exploited vuln in prod, executed malicious upload | <= 1 h | every 60 min |
| SEC-3 | SEV3 | Vulnerability without evidence of exploitation | Per vulnerability SLA | daily |
| SEC-4 | SEV4 | Policy deviation | Next sprint | none |

Default to the higher severity when unsure; downgrade only with evidence.

## 4. Phases
Detail source: [incident-response-plan.md](../../.claude/skills/medilens-security-engineer/references/incident-response-plan.md).
1. **Detect**: sources are GuardDuty, AWS Config, Security Hub (`infra/terraform/modules/edge-security/main.tf`), WAF logs, CloudWatch alarms, user or researcher reports. Open the incident record with the UTC detection time. **That time starts the 72 h clock.**
2. **Triage**: what data class, which bucket/key/profile, how many subjects, still ongoing, any evidence of access by third parties. Assign SEC/SEV.
3. **Contain**: stop the exposure first (e.g. re-enable S3 Public Access Block, remove public policy/ACL), revoke or rotate keys and sessions, block in WAF/Cognito, disable the feature flag. Snapshot before destroying anything. Do not delete objects or logs.
4. **Eradicate**: fix the root cause through Terraform (`infra/terraform/modules/storage/main.tf` sets the public access block, SSE-KMS and versioning); remove malicious artefacts; add or tighten the preventive control (SCP, Config rule).
5. **Recover**: restore from clean state if needed, verify controls with read-only checks, heightened monitoring for 7 days. See [dr-plan.md](../../.claude/skills/medilens-sre-operations/references/dr-plan.md).
6. **Notify**: see section 6. DPO decides; IC records decisions and times.
7. **Post-mortem**: blameless report within 5 days (SEV1-2 meeting within 48 h per sre skill); action items with owner and date; update the threat model, requirements and runbooks.

## 5. Evidence preservation (SEC-LG-05)
- Collect before changing state where possible; otherwise record exactly what was changed and when.
- Sources: CloudTrail management and S3 data events, S3 server access logs, GuardDuty and Config findings/history, VPC Flow Logs, ALB/WAF logs, application audit log, bucket policy/ACL/PAB snapshots, object version listings, KMS key policy and usage.
- Copy to the write-once log-archive account/bucket; compute SHA-256 per file; record who collected, when, from where, and each handover in a chain-of-custody table (item, hash, collector, UTC time, location, handed to).
- Never copy PHI objects into the evidence store; keep object keys and metadata only.
- Retain evidence until the DPO and legal confirm release.

## 6. Notification timeline
Clock T0 = time of detection (not time of confirmation). Confirm exact wording and thresholds with the DPO and counsel.

| Deadline | Audience | Obligation / basis | Owner | Output |
| --- | --- | --- | --- | --- |
| T+0 to T+1 h | Internal | Declare incident, page IC, Security Lead, DPO | IC | Incident record opened |
| T+4 h (target) | Internal leadership | Initial scope and containment status | IC | Update |
| T+24 h (target) | DPO decision | Notifiable or not, with reasons recorded | DPO | Decision record |
| **<= T+72 h** | Data protection authority (A05, Ministry of Public Security) | Breach notice within 72 h of detection, Form 08 (Decree 356/2025). If late, record the reason for delay | DPO | Filed Form 08 + proof of submission |
| Without undue delay once confirmed (DPO to confirm the exact legal period) | Affected data subjects | Plain-language notice: what data, what we did, what they can do | Comms + CSO + DPO | VI/EN user notice |
| As contract requires | Hospital partners, processors (AWS, LLM/OCR vendors) | Per data-sharing agreements | DPO | Partner notice |
| Within 5 days | Internal | Post-mortem report | IC | Report |

Every notice, and the decision not to notify, is recorded with author, approver and UTC time.

### Template: authority notice (EN, fill Form 08 fields)
Subject: Personal data breach notification, `<organisation>`, `<incident-id>`
Detected: `<UTC time>`. Nature: `<description>`. Data categories: `<categories>`; approx. subjects: `<N>`. Likely consequences: `<text>`. Measures taken and planned: `<text>`. DPO contact: `<placeholder>`. Reason for delay, if any: `<text>`.

### Template: authority notice (VI)
Tiêu đề: Thông báo vi phạm dữ liệu cá nhân, `<tổ chức>`, `<mã sự cố>`. Thời điểm phát hiện: `<UTC>`. Tính chất: `<mô tả>`. Loại dữ liệu: `<loại>`; số chủ thể ước tính: `<N>`. Hậu quả có thể xảy ra: `<nội dung>`. Biện pháp đã và sẽ thực hiện: `<nội dung>`. Đầu mối DPO: `<placeholder>`. Lý do chậm (nếu có): `<nội dung>`.

### Template: user notice
VI: "Ngày `<date>`, chúng tôi phát hiện `<mô tả ngắn>`. Dữ liệu có thể bị ảnh hưởng: `<loại dữ liệu>`. Chúng tôi đã `<hành động>`. Bạn nên `<khuyến nghị>`. Liên hệ: `<kênh>`."
EN: "On `<date>` we found `<short description>`. Data that may be affected: `<data types>`. We have `<actions taken>`. We recommend you `<advice>`. Contact: `<channel>`."
Rules: no diagnosis, no clinical advice, no internal details; CSO reviews any statement about health impact.

## 7. Contact tree (placeholders)

| Order | Contact | Channel | Escalate if no answer in |
| --- | --- | --- | --- |
| 1 | On-call engineer `<ONCALL>` | `<pager>` | 10 min |
| 2 | Security Lead `<SEC>` | `<phone>` | 10 min |
| 3 | IC `<IC>` | `<phone>` | 15 min |
| 4 | DPO `<DPO>` | `<phone/e-mail>` | 30 min |
| 5 | CSO `<CSO>` | `<phone/e-mail>` | 60 min |
| 6 | Legal counsel `<LEGAL>` | `<e-mail>` | n/a |
| 7 | AWS Support / TAM `<AWS>` | `<console case>` | n/a |
| 8 | Hospital partner contacts `<PARTNER>` | `<per DSA>` | n/a |

## 8. References
- SRE incident management: [incident-management.md](../../.claude/skills/medilens-sre-operations/references/incident-management.md); alarms: [alerting-rules.md](../../.claude/skills/medilens-sre-operations/references/alerting-rules.md)
- Privacy duties: [vn-data-protection-compliance.md](../../.claude/skills/medilens-security-engineer/references/vn-data-protection-compliance.md)
- Evidence: [evidence-pack.md](evidence-pack.md)
- Infra controls: `infra/terraform/modules/storage/main.tf`, `infra/terraform/modules/edge-security/main.tf`
- Runbooks: `docs/runbooks/` is currently empty. Open item: create runbooks (public bucket containment, evidence collection) and link them here.
- Tabletop: [tabletop-public-phi-bucket.md](tabletop-public-phi-bucket.md). Cadence: every 6 months (SEC-LG-04); other scenarios: IDOR reported by user, leaked CI token, prompt injection extracting data.
