# Tier-4 data partnership plan (S20-T192, D191)

> **DRAFT.** Owner: Data Curator with the Regulatory & Privacy officer (DPO); reviewer: Product Manager. Not approved; no partner contacted; no agreement signed. **All outreach, negotiation and signing is human work**; AI agents only prepare documents. No real data enters MediLens until every condition below is met.

Tier 4 = partner hospitals/clinics, the last step of the sourcing ladder (synthetic → licensed public → opt-in donations → partners; see `.claude/skills/medilens-data-curator/references/data-sourcing-playbook.md`). Use it only when tiers 1-3 cannot meet a measured need (for example field-extraction F1 per Unit or Vietnamese OCR CER on real-world layouts).

## 1. Candidate partner types (no names)
| Type | Why useful | Main concern |
| --- | --- | --- |
| Public provincial/central hospital with a research office and ethics committee | Volume, varied document layouts, own ethics committee | Slow approvals; strict data-residency expectations |
| Private hospital group | Faster decisions, consistent digital formats | Commercial terms, IP of derived outputs |
| Specialist clinics matching active Units (dental, cardiology, oncology) | Targeted coverage per Unit | Small volume; may lack an ethics committee (needs an external one) |
| University teaching hospital / medical school | Ethics committee, annotators (medical students), publication interest | Publication timelines (DSA clause 12) |

## 2. Conditions before any transfer
1. A written data need: component, fields, volume, strata, why tiers 1-3 are not enough.
2. Signed [DSA](../regulatory/legal/data-sharing-agreement.en.md) ([VI](../regulatory/legal/data-sharing-agreement.vi.md)) reviewed by DPO and legal.
3. Partner ethics-committee approval or waiver reference, with the DSA clause 15 checklist complete.
4. De-identification at the partner (no direct identifiers leave the partner) and a test batch passing the MediLens sample check.
5. DPIA and OTIA updated to cover the partner data; OTIA filed within 60 days of starting transfer (Law 91/2025/QH15, Decree 356/2025).
6. License Register row for the source (`data/license-register.csv`) with a positive decision for this use.
7. Security maturity C in place (separate PHI-vault account, PrivateLink, Macie, SIEM; see `docs/plan/project-plan.en.md`).

## 3. Sequence
| Step | Work | Who |
| --- | --- | --- |
| 1 | Confirm need and shortlist partner types | Data Curator, PM (AI may draft) |
| 2 | First contact, NDA, scoping meeting | **Human** (PM / founders) |
| 3 | Adapt DSA template; agree Annexes A-C | **Human** DPO and legal (AI may draft changes) |
| 4 | Partner obtains ethics approval/waiver | **Human** (partner) |
| 5 | Update DPIA/OTIA; register source | DPO, Data Curator |
| 6 | Pilot batch (small), sample check, Dataset Card | Data Curator |
| 7 | Gate G1-D round 2 sign-off for the dataset | **Human** Regulatory & Data Curator |
| 8 | Full transfer; periodic report and audit; deletion certificate at end | Data Curator, DPO |

## 4. Gates that apply
- **G1-D (data licence), round 2:** every partner dataset needs a register entry, Dataset Card, checksum, de-identification sample check, kappa >= 0.8 for human labels, leakage check against the golden set, and both signatures ([G1-D](../docs/gates/G1-D.md)).
- **G3-P and the "no real data before G3-P" rule** (data-curator non-negotiable): no partner data before the pentest gate passes.
- **G0-R re-run** if the use of partner data changes the intended use or adds features (for example CT); partner data must not move MediLens into diagnosis, dosing or prognosis (BR-042). <!-- claims-ok -->

## 5. Out of scope
Recruiting patients directly, live system integrations with hospital systems, payments to partners per record. Each would need its own decision.
