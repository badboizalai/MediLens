# Closed beta - success, exit and stop criteria

> Targets from project plan 10.2, NFR-11 and the release checklist. **No results yet**; record actuals only from real beta data. With n = 10-20, rates are indicative, not statistical proof.

## 1. Success criteria (numeric; measured at D14)
| # | Metric | Target | Data source |
| --- | --- | --- | --- |
| M1 | Activation: invited users who upload and confirm >= 1 document within 7 days | >= 40% | Product analytics events `document.uploaded`, `document.confirmed` (pseudonymised; needs analytics consent) |
| M2 | Task success: participants finishing T1-T3 unaided | >= 80% | Moderated observation sheet (UX) |
| M3 | Time-to-first-insight: upload to first viewer visit | median <= 5 min | Analytics timestamps |
| M4 | Review completion: extracted documents confirmed | >= 70% | API document status counts |
| M5 | SUS | >= 70 | SUS questionnaire (10 items) |
| M6 | CSAT | >= 4.0 / 5 | End-of-beta survey |
| M7 | Comprehension: 3 questions answered correctly after viewing | >= 80% | Survey on synthetic sample |
| M8 | Confirmed S1 safety reports | 0 | Safety-report queue triaged by CSO |
| M9 | Confirmed wrong-region / misleading display (S2) | <= 1, each fixed or mitigated before launch | Same queue; hazard log |
| M10 | Crash-free sessions | >= 99% | Frontend error/RUM telemetry |
| M11 | Availability / 5xx rate | >= 99.5% / <= 0.5% | CloudWatch SLO dashboards |
| M12 | Field correction rate (AI quality signal) | tracked; investigate if > 30% | Review audit events |
| M13 | North Star: confirmed records viewed per week | +10% week over week | Analytics `viewer.opened` on confirmed docs |
| M14 | Retention D7 (indicative) | >= 25% | Analytics |

## 2. Exit criteria (beta passes, proceed to S16 / G4 prep)
M1, M2, M5, M8 (= 0) and M10 met; M9 within limit; no open S1/S2 defects; all withdrawals/deletions completed and verified; beta report and updated hazard log filed. Missed non-safety targets go to the backlog with an owner; PM decides extend vs proceed.

## 3. Stop / pause criteria (act immediately, PM + CSO)
- **Any S1 safety issue** (wrong or misleading information that could harm, or any output resembling diagnosis, dosing or prognosis): **pause the beta**, switch the feature flag off, inform participants as needed; resume only after CSO sign-off. <!-- claims-ok -->
- Suspected data exposure or SEV1 security incident: pause, start the incident process (72 h breach rules via DPO).
- Processing without valid consent: pause and fix.
- Crash-free < 95% or availability < 99% on 2 consecutive days: pause and review.
- A participant reports distress: Support contacts them and routes to CSO.
