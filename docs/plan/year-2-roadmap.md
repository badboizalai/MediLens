# Year-2 roadmap (DRAFT for owner prioritisation) (S26-T256)

| Field | Value |
| --- | --- |
| Status | **DRAFT.** Themes, ordering and dependencies for the owner to cut and reorder. Not a commitment |
| Owner | medilens-product-manager |
| Basis | Honest gaps in the Run 7, 8 and 9 handovers (`docs/operations/autopilot-state.md`), `docs/project/risk-register.md`, gate packs in `docs/gates/`, `docs/ai/distill-plan.md`, `docs/mlops/` |
| Companion | [Year-2 maintenance plan](year-2-maintenance.md) |

## 0. Rules for reading this draft
- **No dates.** "Q1" means the first quarter after the owner starts year 2. Human gates and external parties set the real pace.
- **No metrics are promised.** Exit criteria name the evidence that must exist, using thresholds already in repo documents. Where a number is missing it is left out or marked VERIFY.
- Everything keeps BR-042: the product illustrates and explains; it never diagnoses, doses or gives prognosis. CT features stay behind flags that are OFF until the matching gate is signed.
- Existing fallback (risk R03): if the owner is overloaded, cut scope, not quality.

## 1. Starting position (honest gaps)
| Gap | Evidence |
| --- | --- |
| Closed in Run 10 (2026-12-05): burned-in OCR (#326); CT outputs persisted and manifest ingested (#328, #335); re-presign for slow CT uploads (#331); runtime CT viewer flag (#329, #333, #336); i18n-check ICU plurals (#324); authz matrix measured with DB, 34/34 (#339); terraform fmt and validate clean (#327); FHIR export 0 validator errors (#332); dependency audit (#330); Playwright chromium 35/35 and axe 24/24 (#334, #338); k6 local run (#340); ZAP baseline and fixes (#341, #342, #344) | `docs/qa`, `docs/project/risk-register.md` |
| No beta, launch, hypercare, demo or retro; G4, G5-H and the release gate are NOT READY | `docs/gates/G4.md`, `docs/gates/G5-H.md`, `docs/qa/readiness-v1.md` |
| Terraform never planned or applied; EMF metrics, AppConfig reader and fallback provider not verified in deployment | Run 7 and 8 handovers |
| No real CT, no GPU or TotalSegmentator run; weights licence LIC-015 is VERIFY | `docs/gates/G0-R-CT.md`, `docs/mlops/gpu-serving.md`, `data/license-register.csv` |
| Cornerstone3D is a slice-stack adapter plus a lazy-load change (#293); bundle-size script and report merged (#337), gate value is the owner's | `apps/web/src/features/ct-viewer`, `docs/qa` |
| Mesh axes not registered to patient or template; registration tested on synthetic landmarks only | S23-T221, S23-T222 (PRs #283, #286) |
| CT hazard rows are drafts awaiting CSO (HZ-028..037); RDR-002 unsigned | `safety/hazard-log-ct-draft.csv`, `regulatory/RDR-002.md` |
| No real partner data; DSA, annotation guide and pilot kit are drafts; G1-D round 2 NOT READY | `data/partnership-plan.md`, `data/G1-D-r2.md`, `docs/gates/G1-D.md` |
| No model F1 on golden-v2/v3; Tier-L thresholds uncalibrated (needs predictions) | Run 7 handover |
| ICD-10 J/N codes held by licence gate LIC-002; LOINC codes from memory (LIC-003) | Run 7 handover |
| Distillation is a plan only; break-even uses placeholder inputs | `docs/ai/distill-plan.md`, `docs/mlops/break-even.md` |
| Playwright firefox and webkit not run (host libs); k6 only on the local stack, not staging; NFR-04 end-to-end unmeasured | #334, #338, #340 |
| Burned-in text OCR unvalidated on real CT (real PaddleOCR path not run; single full-range window) | #326, R43, R50 |
| CT mesh manifest confirm decision open; findings keep the template fallback | #328, #335, R49 |

## 2. Themes
Ordered by dependency, not by value; the owner prioritises (section 5).

| # | Theme | Why | Main owner skill |
| --- | --- | --- | --- |
| T1 | Close the v1 human gates and go live safely | Everything else depends on a running, signed-off v1 | product-manager, qc-release, sre-operations |
| T2 | Operate and learn (maintenance plan, real metrics) | Replaces assumed numbers with measured ones | sre-operations, mlops |
| T3 | Real data and model quality | F1, thresholds and bake-off need real predictions; partner data needs legal work | data-curator, ai-ml, regulatory |
| T4 | CT: validate before extending | Real CT, clinical validation, G0-R (CT) | imaging, clinical-safety |
| T5 | CT viewer and registration on real data | Only after T4 gives real volumes and a bundle decision | frontend, imaging |
| T6 | Cost-driven model strategy (distillation, self-host) | Only if measured cost says so | mlops, ai-ml |
| T7 | Product growth from evidence | Backlog from support and feedback, interoperability | product-manager, ux |

## 3. Quarter by quarter
Each row lists dependencies and exit criteria. An exit criterion is evidence to produce, not a target to hit.

### Q1: Go live and start measuring (T1, T2)
| Item | Depends on | Exit criteria |
| --- | --- | --- |
| Merge pending owner PRs (trackers, CSO kit #235); fix workflow items | Owner | Governance and CI green on main |
| Terraform plan, then apply to a first environment | Owner decisions: Object Lock retention, secrets, IAM | Plan reviewed; apply done by CI with approval; smoke test passes |
| Verify EMF parsing, AppConfig reader, alarms and SNS routing in staging | Apply | Alarm test fired and received; dashboards show data |
| Run Playwright, k6 and ZAP in CI (workflow files are owner-only) | Owner enables | First reports stored; findings triaged |
| Beta with 10 to 20 participants (plan size), then Go/No-Go | Beta consent, support model, CSO and DPO sign-offs | G4 and G5-H packs move from NOT READY with signed approvals; release gate shows no blocking item |
| First DR drill and first monthly SLO report | Live environment | Records in `docs/operations/` with measured RPO/RTO |

### Q2: Quality on real predictions (T2, T3)
| Item | Depends on | Exit criteria |
| --- | --- | --- |
| Golden-v2/v3 F1 with real Bedrock predictions; calibrate Tier-L thresholds | Provider access, budget approved | Eval report in `docs/ai/`; thresholds committed with the report |
| First quarterly bake-off and drift baseline | Bake-off harness merged (S24-T234); a stable week of traffic | Bake-off report; drift baseline recorded |
| Resolve licence gates LIC-002 and LIC-003 | Licence owner, clinical informaticist | Codes verified or deliberately left out; register updated |
| Partner outreach, DSA legal review, annotator recruiting, real pilot labelling | DPO and REG review of drafts; ethics approval where required | Signed DSA or a recorded decision not to proceed; kappa reported on the real pilot set; G1-D round 2 evidence updated |
| Re-run break-even with measured tokens, prices and a GPU quote | Q1 metrics | `docs/mlops/break-even.md` updated; VERIFY flags cleared or kept with a reason |

### Q3: CT validation (T4)
| Item | Depends on | Exit criteria |
| --- | --- | --- |
| RDR-002 signed; DPIA and overseas-transfer assessment for CT | REG, DPO | Signed record, or a written decision to stay out of CT |
| CSO review of HZ-028..037 and CT display wording | CSO | Hazard rows accepted into the main log, or changes recorded |
| One real TotalSegmentator GPU run on legally usable CT (public dataset with a checked licence, or partner data) | G1-D round 2; LIC-014..018 and weights licence LIC-015 checked; GPU price and region availability confirmed | Run log with cost; label-to-`region_code` map checked on real output |
| CT clinical validation with clinicians (about 20 cases per the plan; protocol is task S25-T243, not merged) | CSO, clinician access | Validation report signed; G0-R (CT) and G5 packs move from NOT READY |
| Delta pentest of CT upload and import (`docs/security/pentest-scope-v2.md`) | CT deployed to staging | Report; High findings fixed |

### Q4: CT viewer and registration on real data; cost strategy (T5, T6, T7)
| Item | Depends on | Exit criteria |
| --- | --- | --- |
| Cornerstone3D bundle gate: measure the lazy chunk against a size budget; decide adopt, defer or keep the adapter | Owner sets the budget; frontend measurement | Decision recorded as ADR or decision-log entry; main bundle unchanged |
| Mesh registration to the template on real volumes; error measured against the 15 mm threshold in the plan | Q3 real CT output | Registration report with the real error distribution, not a single pass on synthetic data |
| Template vs personal anatomy compare mode on real meshes | Registration report; CSO review of the display | Usability session from `docs/ux/ct-usability-kit.md` done; owner decides the CT flag |
| Distillation: start only if the Q2 break-even favours it and G1-D round 2 is signed | Measured break-even; DPO sign-off on the dataset version | Go/no-go recorded; if go, follow `docs/ai/distill-plan.md`; if no, record why and stop |
| Backlog from support and feedback; FHIR export scope decision (plan 26.4 vs MoSCoW conflict) | Beta and live data | Next-year backlog ranked with RICE |
| Year-2 review of maintenance plan, risk register and SLO targets | Four quarters of records | Updated plan by PR |

## 4. Dependency view
```
T1 go-live --> T2 measure --> T3 real-prediction quality --> T6 cost strategy
   |                              |
   +--------> T4 CT validation --> T5 CT viewer on real data
T3 partner data / DSA can supply CT data for T4
```

## 5. Decisions the owner must take (they change the order)
1. Scope: which themes to run at all. Suggested cut order if capacity is short: T6, then T5, then T4 clinical validation, then the Q2 partner work. T1 and T2 are not optional.
2. Whether CT is pursued in year 2 or deferred; it needs a signed RDR-002 and CSO sign-off first.
3. Budget approval for provider calls, GPU time and annotator stipends (all VERIFY in the maintenance plan, section 4).
4. Owner for each human gate (the G5-H approver is an open PM decision).
5. Path for partner data: pursue, defer or drop.

## 6. Risks to the roadmap
- Solo-owner overload (R03): the largest risk; human gates, outreach and sign-offs cannot be done by AI agents.
- Gate sign-offs wait on external parties (CSO, DPO, REG, hospital partners); their timing is unknown.
- Real-data results may be worse than synthetic results; the plan must allow a decision to stop or narrow scope.
- Licence surprises (LIC-002, LIC-003, LIC-014..018) can remove a data source or code system.

## 7. After Run 11 (2026-12-06)
Added by R11-10 from the Run 11 handovers. Same rules as above: no dates, no promised metrics.
- Staging NFR-04 and k6 run (R53). #366 is a local run on a stub LLM, moto and WSL2, not a staging measurement.
- Owner merge of #352 (CI bundle budget gate, `make bundle-check`; R55).
- Cornerstone real DICOM loader: review the wasm and worker-src CSP (lesson of R54) and re-check the ADR-0008 CT group budget (1000 KB) before merge.
- Worker coverage gaps: `ocr/preprocess` 1%, `queue/sqs` 0%.
- Regenerate `packages/api-client` `schema.d.ts` after #364 (see `docs/qa/schemathesis-2026-12.md`, open items).
- Tidy: zod validators made redundant by the OpenAPI patterns (#364).
