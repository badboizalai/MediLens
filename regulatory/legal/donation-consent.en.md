# Data donation consent (optional) - EN

> **DRAFT pending DPO/legal review.** Drafted by an AI agent; not legal advice; not approved. Do not show to users or use with real data until a human DPO/legal reviewer signs it off. Version `donation-consent-v0.1-draft`. Vietnamese: [donation-consent.vi.md](donation-consent.vi.md). Related: [consent.md](consent.md) (C3), [privacy-notice.md](privacy-notice.md), [OTIA](../privacy/OTIA.md), [DPIA v1](../privacy/DPIA-v1.md). Legal basis to verify: Law 91/2025/QH15 on Personal Data Protection and Decree 356/2025 (separate, explicit consent for sensitive health data).

## 1. What we ask
You can choose to donate **de-identified copies** of the records you have reviewed and confirmed in MediLens. This is a separate choice. It is **off unless you turn it on**, and it is never bundled with the Terms, the privacy notice or any other consent.

**Saying no is free.** If you do not donate, or stop donating later, you can use every MediLens feature exactly as before.

## 2. Purpose (and only this purpose)
- To evaluate and improve MediLens models (reading documents, extracting fields, linking findings to body regions).
- Donated data is **never used to make decisions about you**, and it is not linked back to your account in the dataset.
- Donated data is **never sold** and is not used for advertising.
- MediLens helps you understand your records; it does not diagnose. Donated data does not change that. <!-- claims-ok -->

## 3. What data
- Included: records you have **confirmed** on the review screen (extracted fields such as findings, codes, body regions, dates) and, where needed for document-reading models, the page images after masking.
- Not included: account details (email, login), payment details, records you have not confirmed, records you have deleted.
- Profiles of children (minors) are **not** included, even if the guardian has opted in.

## 4. How it is de-identified (summary)
Before any record enters a dataset:
- direct identifiers are removed or masked: names, ID/insurance numbers, phone, email, address, facility patient numbers, signatures and photos of faces;
- dates are coarsened (for example to the year or to intervals) and rare values that could single someone out are generalised or dropped;
- the copy gets a random dataset id that is not your account id;
- a person checks a sample for leftover identifiers before the dataset version is released.

De-identification lowers the risk of re-identification; it cannot make it zero. Details: `<de-identification standard and QA procedure - to be linked by data curator>`.

## 5. Who can access it
- Only a small, named MediLens team (data curation and ML) under confidentiality agreements, with access logged.
- Annotators may see de-identified copies under NDA.
- No other company receives the dataset. AI model providers we use for the service may not train their own models on your data.

## 6. Retention
- De-identified copies are kept while the dataset version that contains them is in use, for at most `<retention period - DPO to decide>`.
- Each dataset version is documented in a Dataset Card (source, consent date, de-identification checks).

## 7. Where the data is processed (overseas)
Datasets are stored and processed on cloud infrastructure outside Vietnam, currently planned in `<region/country - to be confirmed, planned: Singapore>`. See the overseas transfer impact assessment: [OTIA](../privacy/OTIA.md).

## 8. Withdrawal
- **How:** Settings > Privacy > turn off "Donate de-identified copies to improve models", or `POST /v1/me/consents/data_donation/withdraw`. We record the time you withdrew.
- **Effect, plainly:**
  - your data is **excluded from the next dataset version** and every later one;
  - dataset versions already created before you withdrew are not edited, and **models already trained on them are not retrained**, because the copies cannot be linked back to you;
  - your records in your own account are not deleted by withdrawal. To delete your account and data use Settings > Delete account (`DELETE /v1/me`).
- You can turn donation on again at any time; only data from dataset versions after that point is used.

## 9. Consent text shown in the app
"I agree to donate de-identified copies of records I have confirmed to evaluate and improve MediLens models. Saying no does not affect the service."

## 10. Contact
- Data Protection Officer: `<name, email>`
- Controller: `<legal entity, address>`

---
Sign-off (human only): DPO `________` date `____` · Legal `________` date `____`
