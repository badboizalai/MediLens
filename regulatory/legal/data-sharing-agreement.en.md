# Data Sharing Agreement (DSA) template - hospital/clinic partner to MediLens - EN

> **DRAFT — not legal advice; DPO/legal must review.** Drafted by an AI agent (task S20-T192); not approved, not signed. Do not send to a partner or use with real data until a human DPO and legal counsel have reviewed and adapted it. Version `dsa-template-v0.1-draft`. Vietnamese: [data-sharing-agreement.vi.md](data-sharing-agreement.vi.md). Related: [OTIA](../privacy/OTIA.md), [DPIA v1](../privacy/DPIA-v1.md), [data inventory](../privacy/data-inventory.md), [partnership plan](../../data/partnership-plan.md), gate [G1-D](../../docs/gates/G1-D.md). Legal basis to verify: Law 91/2025/QH15 on Personal Data Protection (PDPL) and Decree 356/2025. If the two language versions differ, `<governing language - legal to decide>` prevails.

Placeholders are written `<like this>`. Every placeholder must be filled or the clause removed by legal before signature.

## 1. Parties and contacts
- **Data Provider ("Partner"):** `<partner legal name>`, `<address>`, business/licence no. `<...>`, represented by `<title>`. Data protection contact: `<role, email>`.
- **Data Recipient ("MediLens"):** `<MediLens legal entity>`, `<address>`, represented by `<title>`. DPO: `<role, email>`.
- Each party names a single operational contact and a security/breach contact in Annex C.

## 2. Definitions
- **Personal data, sensitive personal data, health data:** as defined in the PDPL and Decree 356/2025.
- **Direct identifiers:** names, national ID/citizen ID, health-insurance number, facility patient/record number, phone, email, full address, signatures, face photographs, and any other item listed in Annex B.
- **De-identified data:** data from which all direct identifiers have been removed and indirect identifiers generalised under the standard in Annex B, verified by the sample check in clause 5.
- **Derived outputs:** labels, statistics, evaluation results and model weights produced by MediLens from the de-identified data.

## 3. Purpose limitation
3.1 MediLens may use the data **only** for: `<purpose, e.g. evaluating and improving document reading, field extraction and body-region mapping models of the MediLens app>` ("Permitted Purpose").
3.2 Prohibited uses: re-identification (clause 8); sale, licensing or disclosure of the data to third parties; advertising or profiling; any decision about an individual; use to give medical advice to any person; any purpose not listed in 3.1.
3.3 A new purpose needs a written amendment, a new or updated ethics approval (clause 4) and, where required, updated DPIA/OTIA.

## 4. Legal basis and ethics-committee approval
4.1 The Partner warrants that it has a lawful basis under the PDPL and Decree 356/2025 to disclose the data for the Permitted Purpose (for example, explicit consent from data subjects, or another basis the Partner's counsel confirms in writing), and records it in Annex A.
4.2 **No data is transferred until the Partner has given MediLens its ethics-committee (IRB) approval or written waiver reference**, completing the checklist in clause 15. MediLens records the reference in Annex A and in the Dataset Card.
4.3 Conditions set by the ethics committee are binding on both parties and are copied into Annex A. If the approval expires, is suspended or is withdrawn, transfers stop and clause 9.2 applies to the data already received.

## 5. Data description and de-identification before transfer
5.1 Data scope, volume, period, format and fields: Annex A. Only the minimum fields needed for the Permitted Purpose are included.
5.2 **De-identification happens at the Partner, before transfer. No direct identifier leaves the Partner's systems.** The Partner applies the standard in Annex B (removal or masking of direct identifiers in structured fields, free text and page images; date coarsening; generalising rare values; replacing record numbers with random codes).
5.3 The Partner keeps any key linking codes to patients inside its own systems and never gives it to MediLens.
5.4 Verification: before each batch is accepted, MediLens checks a sample of `<n % or n records>` for leftover identifiers. If any direct identifier is found, the whole batch is rejected, quarantined, deleted under clause 9.2 and the Partner is notified within `<n>` business days; the Partner re-processes it.
5.5 Data received in breach of 5.2 is treated as a personal data incident (clause 10).

## 6. Transfer, overseas processing and data residency
6.1 Transfer method: `<encrypted SFTP / pre-signed upload to an encrypted bucket / other>`, encrypted in transit (TLS 1.2+) and at rest; no email or removable media.
6.2 Location of processing: `<cloud provider, region - planned: AWS ap-southeast-1 (Singapore)>`. This is processing outside Vietnam; MediLens maintains an overseas-transfer impact assessment ([OTIA](../privacy/OTIA.md)) covering this data and files it with the competent authority within 60 days of starting the transfer, as the PDPL and Decree 356/2025 require. The Partner does its own OTIA if the law places that duty on it.
6.3 Data residency: `<any data that must stay in Vietnam, e.g. none / specific categories>`. MediLens will not move the data to another country or sub-processor without prior written consent of the Partner and updated OTIA.
6.4 Sub-processors (cloud, annotation tools): listed in Annex C; MediLens remains responsible for them. AI model providers used by MediLens may not train their own models on the data.

## 7. Security controls
MediLens applies at least: encryption at rest (KMS-managed keys) and in transit; role-based access limited to named staff in Annex C under confidentiality agreements; MFA; access logging kept `<n>` months; separate storage from production user data; no copies on personal devices; annotators see de-identified data only, under NDA; regular access review every `<n>` months. Details: `<MediLens security evidence pack - link>`. The Partner secures data until the moment of transfer.

## 8. No re-identification
MediLens will not attempt to re-identify any individual, link the data with other data to do so, or contact any data subject. If MediLens finds it can identify a person, it stops processing that record, notifies the Partner within `<n>` business days and deletes or returns the record as the Partner instructs.

## 9. Retention, return and deletion
9.1 MediLens keeps the data only for `<retention period>` or until the Permitted Purpose ends, whichever is earlier.
9.2 At the end of the term, on termination, or at the Partner's written request, MediLens returns or deletes (as the Partner chooses) all data and copies, including backups within `<n>` days of their normal rotation, and gives a **certificate of deletion** signed by its DPO within `<n>` days.
9.3 Derived outputs that contain no data from the Partner at record level (for example aggregate metrics, model weights) may be kept, unless Annex A says otherwise. `<legal to confirm treatment of model weights>`.

## 10. Breach notification
10.1 Each party notifies the other of any actual or suspected personal-data incident affecting the data **without undue delay and in any case within `<24>` hours** of becoming aware, so that the controller can meet the **72-hour** notice to the competent authority (`<authority name - DPO to confirm>`) under Law 91/2025/QH15 and Decree 356/2025.
10.2 The notice includes: what happened, data and records affected, time found, measures taken, contact person. Parties cooperate on investigation, mitigation and any notice to data subjects.
10.3 `<Which party files the authority notice - legal to decide based on controller/processor roles>`.

## 11. Audit rights
11.1 The Partner (or an independent auditor bound by confidentiality) may audit MediLens' compliance with this agreement once per `<12 months>` on `<30>` days' notice, and at any time after a breach.
11.2 MediLens provides on request: access logs for the data, the current access list, Dataset Cards, sample-check results and deletion certificates.
11.3 MediLens reports in writing every `<6 months>` on use of the data and any incidents.

## 12. Publications and attribution
12.1 Publications or public statements using the data or results show only aggregate, de-identified results; no individual-level data, images or quotes.
12.2 MediLens sends drafts to the Partner `<30>` days before submission; the Partner may require removal of anything that could identify a person or the Partner's confidential information, but may not block publication of results otherwise.
12.3 Attribution: `<agreed acknowledgement text>`. No party uses the other's name or logo in marketing without written consent.

## 13. Term and termination
13.1 Term: from signature until `<date>` unless ended earlier.
13.2 Either party may terminate on `<60>` days' written notice. Either party may terminate immediately for a material breach (including breach of clauses 5.2, 8 or 10) not cured within `<10>` days, or if the ethics approval or legal basis ends.
13.3 On termination clause 9.2 applies. Clauses 7, 8, 9, 10, 11 and 12 survive until deletion is certified, and confidentiality survives for `<n>` years.

## 14. Intellectual property, liability, law
14.1 The Partner keeps all rights in the source data. Ownership of derived outputs: `<legal to decide>`.
14.2 Liability and indemnity: `<legal to draft>`.
14.3 Governing law: law of Vietnam. Disputes: `<negotiation, then court/arbitration - legal to decide>`.

## 15. Ethics requirement checklist (before any transfer)
The Partner provides, and MediLens' DPO and Data Curator check, all items. Transfer is blocked until every item is ticked.
- [ ] Name of the ethics committee and the institution it belongs to.
- [ ] Approval or waiver reference number and date; copy of the decision attached to Annex A.
- [ ] Approved scope matches clause 3.1 and Annex A (purpose, data fields, period, volume).
- [ ] Validity period stated; expiry date recorded; renewal owner named.
- [ ] Consent position stated: consent obtained, or waiver of consent granted and its grounds.
- [ ] Committee conditions (if any) copied into Annex A.
- [ ] Overseas processing (clause 6) disclosed to and accepted by the committee.
- [ ] Partner's legal basis under PDPL/Decree 356/2025 recorded (clause 4.1).
- [ ] De-identification standard (Annex B) agreed and a test batch passed the sample check (clause 5.4).
- [ ] MediLens DPIA and OTIA updated to cover this data; DSA signed by both parties.

## Annexes (to be completed per partner)
- **Annex A** - Data description (scope, fields, volume, period, format), legal basis, ethics reference and conditions, derived-output terms.
- **Annex B** - De-identification standard: identifier list, masking method for text and images, date and rare-value rules, sample-check size and pass criterion.
- **Annex C** - Contacts, named access list, sub-processors and their locations.

## Signatures
| Party | Name | Title | Date | Signature |
| --- | --- | --- | --- | --- |
| Partner | `<...>` | `<...>` | `<...>` | |
| MediLens | `<...>` | `<...>` | `<...>` | |
