# Support model, SLAs and knowledge base (S14-T137)

Owner: medilens-support-success. Status: DRAFT for CSO, DPO and QC review. Macros: [macros.md](macros.md).
All contacts, names and hours are placeholders. Never put real contacts, PHI or record content in this file or in tickets.
Basis: BR-042 (illustration and explanation only; no diagnosis, dosing or prognosis), plan D137 (clinical-safety feedback is routed to the CSO), [forbidden claims](../../regulatory/forbidden-claims.md), [user guide](../user-guide/user-guide.en.md). <!-- claims-ok -->

## 1. Tiers

| Tier | Who (placeholder roles) | Handles | Does not handle |
| --- | --- | --- | --- |
| L1 | Support agent on rotation (`<support-lead>` owns the queue) | How-to questions, capture and upload tips, sharing questions, known issues, macros, KB links, first triage and tagging | Medical content, data-rights decisions, security analysis, code changes |
| L2 | Engineer on rotation (`<eng-rotation>`: backend, frontend or AI) | Reproduce, check logs by trace id, workaround, hot-fix proposal | Clinical meaning, legal decisions |
| L3 | Owner skill for the area (backend, frontend, AI/ML, imaging, security, CSO) | Code, model, asset or infra fix through the normal PR flow | Direct user contact |

Specialists who are not tiers but receive routed tickets: CSO (`<cso-name>`), DPO (`<dpo-name>`), security engineer (`<security-name>`), QA (`<qa-name>`).

## 2. Channels

| Channel | Use | Notes |
| --- | --- | --- |
| In-app help form | Default for all users | Pre-fills app version, locale and trace id. Never attaches record images or extracted data automatically; the user chooses what to add. |
| Email | Backup for users who cannot log in | `<SUPPORT_EMAIL>` (placeholder). Auto-reply asks users not to send record photos or medical documents by email. |
| Status page | Incidents and planned maintenance | `<STATUS_PAGE_URL>` (placeholder). |
| Phone | None in v1 | Emergencies are sent to 115 in every channel. |

Support hours: placeholder `<weekday hours, ICT>`. Outside hours the auto-reply gives the 115 line, the self-help link and the expected first-response time.

## 3. Priority and SLAs

Business hours. Priority follows [ticket taxonomy](../../.claude/skills/medilens-support-success/references/ticket-taxonomy.md).

| Priority | Typical cases | First response | Update cadence | Target resolution |
| --- | --- | --- | --- | --- |
| S1 | Service unusable; any `safety` class A item; any `security` data exposure | 1 h (alert-driven, also out of hours for S1 security) | every 2 h | workaround same day |
| S2 | Major feature broken, no workaround (upload, review or viewer broken for many users) | 4 h | daily | 2 working days |
| S3 | Feature impaired, workaround exists; wrong extraction on one record | 1 working day | on change | next release |
| S4 | Question, cosmetic issue, idea | 2 working days | none | backlog |

Rules:
- A `safety` or `privacy` flag raises the ticket to at least S2 until its routing is acknowledged by the owner role.
- Data-rights requests (delete, export) follow the DPO timeline, not the S-table. The 72-hour acknowledgement in the macros is a placeholder until the DPO confirms it against the current legal text.
- If a user writes about self-harm or a medical emergency, send the 115 macro first and then route the ticket to the CSO the same business day.

## 4. Routing rules

| Report type | Route to | Deadline | Support action |
| --- | --- | --- | --- |
| Clinical-safety report (unsafe wording, misleading explanation, possible harm) | CSO | Same business day | Send macro M3 (wrong finding) or M1 (advice request). Do not judge medical content yourself. |
| Wrong finding (extraction or region is wrong) | QA (reproduce) and CSO (clinical impact) | QA same business day; CSO same business day | Ask the user to correct the field in Review (macro M3). Do not ask for the record photo by email. |
| Privacy or data-subject request (access, export, deletion, consent withdrawal, worry about data) | DPO | DPO acknowledges within the placeholder 72 h | Send macro M4 (delete) or M5 (export). Support does not delete or export data by hand. |
| Security concern or suspected leak | Security engineer, plus the IR plan ([IR-plan.md](../security/IR-plan.md), from S13-T128; if not yet merged, read from `origin/docs/S13-T128-ir-plan`) | Immediately (S1) | Send macro M8. Do not reply with technical details. Do not ask for passwords or tokens. Open the incident record. |
| Medical-advice request ("what does this mean for my health", "what dose", "should I stop") | None; answered by macro | Same day | Send macro M1. Log tag `safety`. Do not give an interpretation. |
| Emergency symptoms in the message | None; answered by macro | Immediately | Send macro M2 (emergency) first. Log tag `safety`, and copy the CSO. |
| Upload, capture or sharing problem | L1, then L2 if it reproduces | per S-table | Send macro M6 (upload) or M7 (share link). |
| Bug in viewer or 3D rendering | L2, then L3 frontend | per S-table | Ask for browser and app version only. |

Every routed ticket keeps the taxonomy flags (`safety`, `privacy`, `security`) and a summary without personal data.

## 5. Metrics

| Metric | Definition | Target (v1) | Source |
| --- | --- | --- | --- |
| First response time (FRT) | created to first human reply, business hours | p90 within S-table SLA | ticket system |
| Resolution time | created to resolved, by priority | p90 within S-table SLA | ticket system |
| CSAT | 1–5 survey after resolution | at least 4.3 | ticket system |
| Safety-flag rate | `safety` tickets per 1,000 documents | tracked; every one reviewed by CSO | ticket system + product dashboard |
| Self-service rate | KB views that end without a ticket | rising | KB analytics |
| Ticket rate | tickets per 100 active users per week | falling after hypercare | ticket system |
| Activation | users who confirm at least one document within 7 days | from product dashboard | product dashboard |
| Retention | users active in week 4 | from product dashboard | product dashboard |

Metrics use aggregates only. Do not report a metric that identifies a user or a record.

## 6. Hypercare

- Runs for 4 weeks after each major release (see [hypercare playbook](../../.claude/skills/medilens-support-success/references/hypercare-playbook.md)).
- Daily: triage all new tickets by 10:00; review error and latency dashboards with SRE; CSO reviews all `safety` tickets; publish the daily report.
- Weekly: themes to product manager; KB updates; batch of fixes released.
- S1 and S2 fixes use the hot-fix branch.
- Exit (gate G5-H): no new S1/S2 for 14 consecutive days; SLOs met for 14 days; open S3 backlog not growing week over week; no open safety class A or B items; KB covers the top 10 questions. Recorded by Support and SRE, approved by QC.

## 7. Knowledge base outline

Format rules come from the [KB guide](../../.claude/skills/medilens-support-success/references/knowledge-base-guide.md): title is the user's question, answer in the first two sentences, screenshots with synthetic data only, alt text for every image, VI and EN versions.

| Section | Example article titles (user's words) | Owner / reviewer |
| --- | --- | --- |
| 1. Getting started | What is MediLens and what it does not do | Technical writer / CSO |
| 2. Capturing a record | Why was my photo rejected? | Technical writer |
| 3. Checking extracted items | How do I correct a field? | Technical writer / QC |
| 4. Body viewer | What do the colours mean? | UX writer / CSO |
| 5. Timeline | How do I compare two visits? | Technical writer |
| 6. Sharing with a doctor | Why does my share link say expired? | Technical writer |
| 7. Privacy and data rights | How do I export or delete my data? | Technical writer / DPO |
| 8. Security | How do I know my account is safe? | Technical writer / security engineer |
| 9. Medical limits and emergencies | Can MediLens tell me what my results mean? | CSO (required) |
| 10. Troubleshooting | Upload failed: what now? | Support |

Each article has an owner, a version, a review date and a count of related tickets. Medical articles (sections 4 and 9) need CSO sign-off before publication. Articles with no views for two quarters are retired.

## 8. Open items and risks

- Delete and export have no in-app button yet (user guide §10). Until they exist, all such requests go through the form and the DPO. Revisit when the feature ships.
- The IR plan (S13-T128) is not on `main` yet; routing links point to its branch until it merges.
- Legal deadlines (72 h) and the DPO contact are placeholders until the DPO confirms them.
- Hours, contacts and the status page URL are placeholders to be filled by the owner before launch. No real contact is committed.
- Risk: users treat the assistant or macros as medical advice. Mitigation: macros M1 and M2 on every medical or emergency request, CSO review of all `safety` tickets, and KB section 9.
