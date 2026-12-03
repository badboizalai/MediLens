# Launch comms plan (v1.0)

> Owner skill: medilens-product-manager. Wording reviewed by medilens-regulatory-privacy-officer (claims) and medilens-technical-writer (VI/EN). Task S16-T151. Version 0.1 DRAFT, 2026-12-03.
>
> **Nothing here is approved or scheduled.** The launch date is `<T0 — set at Go/No-Go>`. Dates are relative to T0 until the Go decision is recorded in [go-no-go-v1.md](../gates/go-no-go-v1.md).

## 1. Rules for every message

- MediLens **helps people view and understand what is written in their own records**. It is not a medical service: it does not assess health, recommend treatment or medicines, or forecast outcomes (BR-042).
- Do not promise accuracy numbers. Do not claim medical-device status or any certification. Use the phrasing in [claims-review.md](../../regulatory/claims-review.md).
- Every health-related message points to a doctor and to 115 for emergencies (see [macros.md](../support/macros.md), M1 and M2).
- No personal data, record photos or record text in any message, email or status update.

## 2. Audiences

| Audience | Size | What they need to know | Consent or basis |
| --- | --- | --- | --- |
| Beta users (already onboarded) | `<count — from beta roster>` | What changed in v1.0, what to re-check, how to report a wrong finding | Beta participant consent, [VI](../../regulatory/legal/beta-participant-consent.vi.md) / [EN](../../regulatory/legal/beta-participant-consent.en.md) |
| Invited users (waitlist with invitation) | `<count>` | What MediLens does and does not do, how to start, where to get help | Invitation and sign-up consent texts, [consent.md](../../regulatory/legal/consent.md) |
| Clinicians and hospital contacts (if any partnership exists) | `<count>` | What the product shows and what it does not do; how to flag an issue | Only with a signed data-sharing agreement (pending) |
| Internal team and on-call | all | Launch timeline, roles, incident path | Internal |

Public (non-invited) announcements are out of scope for v1.0 until G3 is met.

## 3. Channels

| Channel | Used for | Owner | Approver |
| --- | --- | --- | --- |
| In-app notice (once, on next login) | Release notes link, safety reminder | medilens-frontend-engineer | medilens-regulatory-privacy-officer |
| Email to invited users (via `<email provider>`) | Invitation, T0 notice, incident notice | medilens-support-success | medilens-regulatory-privacy-officer |
| Support inbox and macros | Questions and reports | medilens-support-success | medilens-clinical-safety-officer (medical macros) |
| Status page (`<STATUS_PAGE_URL>`, placeholder) | Planned maintenance and incidents | medilens-sre-operations | medilens-product-manager |
| Release notes page (docs/release-notes/v1.0.md, pending) | What changed | medilens-technical-writer | medilens-qc-release-gatekeeper |

Social media and press: not used for v1.0.

## 4. Timing

| When | Action | Owner |
| --- | --- | --- |
| T-7 | Go/No-Go invitation sent to approvers; beta users told the date of the change in writing (draft in section 5.1) | medilens-product-manager |
| T-7 | Support macros and status page text approved | medilens-support-success |
| T-2 | Final message review; confirm on-call rota; confirm status page is live | medilens-product-manager, medilens-sre-operations |
| T0 | Go decision applied; release; in-app notice on next login; invitation emails sent in waves | medilens-sre-operations, medilens-product-manager |
| T+2 | First check-in: support volume, safety reports, incidents; post a short internal summary | medilens-support-success, medilens-qc-release-gatekeeper |

If the decision is NO-GO, nothing is sent to users. A short "delayed, no action needed" note is sent only to people who were already told the date (section 5.1, variant).

## 5. Message skeletons

Skeletons only. The owner and approver fill the placeholders and approve the final text.

### 5.1 Beta users, T-7 (date notice)

VI: Chào bạn, MediLens sẽ có bản cập nhật `<version>` vào `<date>`. Bản này giúp bạn xem và hiểu nội dung đã được ghi trong hồ sơ của chính bạn. MediLens không phải dịch vụ y tế và không nhận định tình trạng sức khỏe, không tư vấn điều trị hay thuốc. Hãy trao đổi với bác sĩ về mọi điều bạn băn khoăn.

EN: Hello, MediLens will release update `<version>` on `<date>`. It helps you view and understand what is written in your own records. MediLens is not a medical service: it does not assess health or recommend treatment or medicines. Please talk to your doctor about anything you are unsure of.

### 5.2 Invited users, T0 (invitation and what it is)

VI: MediLens giúp bạn xem và hiểu những nội dung trong hồ sơ y tế của chính bạn, sau khi bạn đồng ý. Ứng dụng không phải dịch vụ y tế, không nhận định tình trạng sức khỏe và không tư vấn điều trị. Hãy trao đổi với bác sĩ. Nếu bạn có triệu chứng khẩn cấp, hãy gọi 115 ngay.

EN: MediLens helps you view and understand what is written in your own medical records, once you agree to the terms. It is not a medical service: it does not assess your health and does not advise on treatment. Talk to your doctor. If you have emergency symptoms, call 115 now.

### 5.3 Release notice, in-app (T0)

VI: Phiên bản `<version>` đã có. Xem những thay đổi tại `<release notes link>`.

EN: Version `<version>` is out. See what changed at `<release notes link>`.

### 5.4 Incident notice, status page (template)

Title: `<Short description, no personal data>`
Status: `Investigating | Identified | Monitoring | Resolved`
Impact: `<what users see, e.g. uploads are slow>`. Health records are `<not affected | under review>`.
Last update: `<time, timezone>`. Next update by: `<time>`.

VI: Chúng tôi đang kiểm tra `<mô tả ngắn>`. `<Ảnh hưởng>`. Dữ liệu hồ sơ `<không bị ảnh hưởng | đang được kiểm tra>`. Cập nhật tiếp theo lúc `<giờ>`.

EN: We are looking into `<short description>`. `<Impact>`. Your records are `<not affected | under review>`. Next update at `<time>`.

Do not write cause, data counts or user identifiers in a public notice. A personal-data breach follows the 72-hour notice route in [IR plan](../security/IR-plan.md), owned by the DPO.

### 5.5 Wrong finding reported (reply, from macro M3)

Use [macros.md](../support/macros.md) M3 as is. The case is routed to the clinical content reviewer.

## 6. Approvals

| Item | Approver (role) | Status |
| --- | --- | --- |
| Any message that mentions health, records or the product's purpose | medilens-regulatory-privacy-officer (claims review, BR-042) | PENDING |
| Medical macros and safety wording | medilens-clinical-safety-officer (human) | PENDING |
| Consent and data wording | medilens-regulatory-privacy-officer, DPO (human) | PENDING |
| Go/No-Go announcement | Decision owner (see [go-no-go-v1.md](../gates/go-no-go-v1.md)) | PENDING |

No approval is recorded here. Approvers record their decision in the approval PR or the Go/No-Go minutes.

## 7. Incident comms roles

| Role | Task |
| --- | --- |
| Incident commander (medilens-sre-operations) | Decides status page updates and their timing |
| Support lead (medilens-support-success) | Sends user-facing replies from approved macros only |
| DPO (medilens-regulatory-privacy-officer) | Decides whether a personal-data breach notice is needed |
| CSO (medilens-clinical-safety-officer) | Reviews any incident that could affect a finding shown to a user |
