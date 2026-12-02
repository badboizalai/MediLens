# Risk Register

Version 0.3 | 2026-12-02 | Owner: PO/PM (`medilens-product-manager`) | Task PM-RPT (refresh after Run 6, S12-S13)

Score = Likelihood (1-5) x Impact (1-5). Score >= 15 is red; 10-14 is amber (amber is not labelled in the table, as in v0.2). IDs match the [charter](../charter.md) top-5 (R01, R02, R03, R04, R07) and R18. Sources: `docs/plan/project-plan.en.md` section 11 (R01-R16), the PM skill seed (R17-R25), and the Run 6 review notes in `docs/operations/autopilot-state.md` (R26-R35, added in v0.3). Review at every sprint planning (D1).

The Response column holds the mitigation; plan contingencies are in plan section 11. Only measured evidence changes a score's likelihood; status notes may cite merged PRs without a score change.

| ID | Area | Risk | Cause | L | I | Score | Owner role | Response | Trigger | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R01 | Safety | Users mistake illustrations for diagnosis and self-treat | Wording or UI implies a diagnosis or prognosis | 3 | 5 | 15 (red) | ux-ui / qc | Disclaimers on every screen, 'your record states...' wording, no prognosis, guardrails | Any user feedback implying self-treatment | Open (mitigating: guardrails #101, red-team gate #119, fixes #121; claims review #155 and copy fixes #160 merged; claims_lint not re-run; rules level only) |
| R02 | Security | Health-data leak (IDOR, misconfigured S3, leaked secrets) | Missing authz, weak config, secrets in repo | 3 | 5 | 15 (red) | security | Threat model, authz tests, RLS, encryption, secret scanning, synthetic data until audit | Any High finding open past SLA | Open (mitigating: ASVS L2 evidence #150, DEK #148, WAF/GuardDuty code #149; Terraform not applied; DAST S12-T117 not delivered) |
| R03 | Project | Solo overload, burnout, abandonment | One person carries all roles | 4 | 4 | 16 (red) | pm | 3-Unit MVP, timeboxes, 20% buffer, retros, permission to cut scope | Velocity drops 2 sprints in a row | Open (Run 6 ran 8 worker PRs per batch; human-only gates still pending, see R27) |
| R04 | AI | LLM hallucination | Model generates unsupported content | 4 | 4 | 16 (red) | ai-ml | Structured output + citations, human review, RAG on approved sources | Hallucination rate > 5% | Open (no real model run on golden-v2; see R26) |
| R05 | AI | Poor OCR on handwriting and bad phone photos | Low image quality, handwriting | 5 | 3 | 15 (red) | ai-ml | Image quality gate, capture tips, LLM vision / cloud OCR fallback | CER > 20% | Open |
| R06 | Data | No real data to train or evaluate | Real data barred before G3-P | 5 | 3 | 15 (red) | ai-ml / data-curator | Synthetic generator, public datasets, self-labelling | Golden set < 200 docs at G2 | Open (mitigating: 600-doc synthetic golden set #118; real-data limit unchanged) |
| R07 | Legal | Breach of Law 91/2025 / Decree 356/2025 (sensitive data, cross-border via APIs) | Missing consent, DPIA or transfer assessment | 3 | 5 | 15 (red) | security / regulatory-privacy-officer | Consent, DPIA, PII redaction, vendor choice, OTIA within 60 days | New provider or data purpose | Open (DPIA v1 #159 and OTIA draft #154 merged; consent enforcement missing, see R29; filing human) |
| R08 | Content | Wrong or outdated explanations | Stale or unreviewed articles | 3 | 4 | 12 | qc / ba | Authoritative sources, review dates, re-review cron | Article past review date | Open (20 KnowledgeArticles still need CSO approval, D99) |
| R09 | Licensing | 3D/SVG assets or datasets violate licences | Asset used without recorded licence | 3 | 3 | 9 | frontend / ai-ml | ATTRIBUTION.md, open licences only | New asset without licence | Open |
| R10 | Frontend | Laggy 3D viewer on weak or mobile devices | Heavy meshes | 4 | 3 | 12 | frontend | Compression, LOD, size budget, 2D fallback | FPS < 30 on test device | Open (mitigating: size budget and 2D fallback #114; FPS not measured, GLBs are placeholders #104; WCAG and perf work S12-T118 not delivered) |
| R11 | Mapping | Wrong region or side (left/right) | Ambiguous text, laterality errors | 3 | 4 | 12 | ai-ml / frontend | Laterality rules, mapping tests, show source text on click | Region accuracy < 0.85 | Open (mitigating: mapper #83, #98, synonyms #136; mapper-only accuracy 0.910, oncology 0.769, #134) |
| R12 | Cost | LLM/cloud spend exceeds budget | Uncapped usage | 3 | 3 | 9 | cloud-devops | Caching, small models, budget alerts, daily upload caps | 80% budget alert | Open (mitigating: per-user token quota and cache #108, upload quota #131; cost not measured, no AWS apply) |
| R13 | Vendor | LLM provider changes pricing or retires a model | Provider dependency | 3 | 3 | 9 | ai-ml | Provider abstraction, nightly eval, pinned versions | Deprecation notice | Open |
| R14 | Operations | Data loss from failed migration or broken backup | Untested restore | 2 | 5 | 10 | sre | Expand/contract migrations, backup + verify, DR drills, PITR | Backup verify fails | Open (mitigating: DR runbook and local restore rehearsal #166; no AWS restore drill run; drill instance needs deletion protection disabled before cleanup) |
| R15 | Engineering | Architecture too complex for one person | Early microservices or K8s | 3 | 3 | 9 | architect | Modular monolith, K8s post-MVP only | Infra work > 25% of sprint | Open (Run 6 added separate PHI and AI ECS services #147; watch infra share) |
| R16 | Ethics / UX | Cancer and metastasis visuals cause fear | Alarming colours or copy | 3 | 4 | 12 | ux-ui | Reassuring copy, summary-only mode, no prognosis figures, support links | Negative usability feedback | Open (mitigating: oncology summary mode #129; summative usability kit #156 ready, sessions not run, see R27) |
| R17 | Regulatory | Feature drifts into medical-device scope (detection, risk score, CT measurement) | Backlog creep | 3 | 5 | 15 (red) | regulatory-privacy-officer | Intended use, RDR, G0-R re-run, claims lint, BR-042 | Backlog item touching diagnosis or detection | Open |
| R18 | Clinical safety | No real clinician available to sign G2-CS | No advisor recruited or confirmed in repo records | 4 | 4 | 16 (red) | clinical-safety-officer | Name the clinician and CSO before D122; fallback mentor network; Clinical Safety Case draft (S13-T127, not delivered) | Advisor not confirmed by S04 (trigger passed; raised 12 to 16 in v0.3) | Open |
| R19 | Data licence | Dataset used outside its licence (NC/DUA/SA) | Download before licence decision | 3 | 4 | 12 | data-curator | License Register before download, G1-D, license_register_check.py | Any dataset without decision | Open (mitigating: ICD-10 stays licence-gated #91, #115; LIC-002 undecided) |
| R20 | Data quality | Annotation agreement too low (kappa < 0.8) | Weak guidelines | 3 | 3 | 9 | data-curator | Calibration, guideline iterations, adjudication | Pilot kappa < 0.7 | Open (D122 clinician kappa not run; protocol kit #152) |
| R21 | Cost | Escalation to Tier L > 15% inflates token cost | Thresholds too strict | 3 | 3 | 9 | mlops-engineer | Threshold tuning, prompt/schema fixes, caching, batch | Escalation > 15% for a week | Open (mitigating: cascade metering and one escalation #94; escalation rate not measured) |
| R22 | Imaging | CT pipeline (GPU, registration error) slips v2.0 | Registration accuracy, GPU cost | 4 | 3 | 12 | medical-imaging-engineer | Template fallback, scale-to-zero GPU, cut to slice viewer + report linking | Registration error >= 15 mm at S23 | Open |
| R23 | Privacy | Overseas processing without OTIA or consent | New vendor or region | 2 | 5 | 10 | regulatory-privacy-officer | OTIA within 60 days, consent screens, vendor DPA | New provider or region | Open (OTIA dossier draft #154 merged; filing decision human; consent gap tracked in R29) |
| R24 | Support | Safety signals from users missed after launch | No triage path | 2 | 5 | 10 | support-success | Safety flag in taxonomy, CSO triage <= 1 working day, hypercare | Safety ticket older than SLA | Open (support model and SLAs #165 merged; DSR macros route to DPO until DSR-UI ships) |
| R25 | Localization | VI/EN meaning differs for medical strings | Literal translation | 3 | 3 | 9 | technical-writer | Glossary, CSO review, i18n_check in CI | i18n errors or CSO findings | Open (CSO confirmation of severity label pending, #160) |
| R26 | AI | AI quality metrics are synthetic-only and no model predictions exist | Golden sets are synthetic; no provider run on golden-v2; no real-data validation | 4 | 4 | 16 (red) | ai-ml / mlops-engineer | Label every metric as synthetic with n; run golden-v2 predictions when provider access exists; per-stratum check #164 is synthetic | Any metric quoted without "synthetic, n=" label, or any gate that cites F1/ECE/fairness | Open |
| R27 | Clinical safety / UX | Clinical validation (kappa with clinicians) and summative usability not run | Human-only sessions; AI prepared kits only (#152, #156) | 4 | 4 | 16 (red) | clinical-safety-officer / ux-ui | Human-run D122 (n=100 per question per CSO checklist) and D123; AI records no results | G2-CS or G3 requested without these results | Open |
| R28 | Infra | Terraform written but not applied; review assumptions unverified | Code-only merges (#147, #149, #151, #162); assumptions on ports 8001/8002, DB user, ECR egress, ALB WAF path | 3 | 4 | 12 | cloud-devops-engineer | Close review follow-ups before first apply; human-run plan review with CI approval | First apply attempted | Open |
| R29 | Privacy | Processing without enforced purpose consent (AI and overseas) | CONSENT-ENF in progress, no PR; DPIA v1 names the gap | 3 | 5 | 15 (red) | regulatory-privacy-officer / backend | Merge CONSENT-ENF; block AI calls without consent; DPO sign-off on DPIA v1 | Any user data sent to AI gateway before enforcement | Open |
| R30 | Privacy | DSR erasure leaves PHI recoverable (profile key not shredded) | DSR-SHRED todo; the erase flow does not call phi-service key deletion (#148 follow-up) | 3 | 5 | 15 (red) | backend / security | DSR-SHRED before any deletion claim is shown; keep the SQL key store outside data backups | Any deletion wording in user copy before DSR-SHRED | Open |
| R31 | Security | MFA policy decision pending: ON for all users is stricter than SEC-ID-03 | Decision not recorded (#162) | 3 | 3 | 9 | security / PO | Owner decides ON vs OPTIONAL and records it in the decision log before Cognito apply | Cognito apply planned | Open |
| R32 | Security | Cognito token and client config weaknesses (public client sends clientSecret; API lacks iss/client_id checks) | AUTH-CFG todo | 3 | 5 | 15 (red) | security / frontend | AUTH-CFG with authz tests before first staging login | First staging login or any PHI on staging | Open |
| R33 | Security | Container and dependency CVE drift | Trivy OS CVEs failed every PR until BUG-16 (#153); pnpm audit non-blocking; base image not pinned by digest in every path | 3 | 3 | 9 | security / cloud-devops-engineer | Pin base digests; scheduled rebuild and Trivy; make pnpm audit blocking for HIGH after triage | Trivy HIGH on main or failing PR | Open |
| R34 | Delivery | Gate evidence cites work that is not merged | Tracker mixes launched and merged work (batch notes list launched tasks); a reader can mistake one for the other | 2 | 3 | 6 | product-manager | Gate packs cite merged PR numbers verified with `gh pr view`; status only from the backlog table | A gate or report cites a PR not merged | Open |
| R35 | AI fairness | Bias check covers synthetic strata only; handwritten and photo strata missing; 5 pp threshold not confirmed | Strata plan incomplete (#164) | 3 | 3 | 9 | ai-ml / data-curator | CSO confirms threshold; data-curator adds strata from licensed or synthetic data | Any fairness claim in copy or gate evidence | Open |

## Red risks (score >= 15)

- R03 (16): Solo overload, burnout, abandonment
- R04 (16): LLM hallucination
- R18 (16): No real clinician available to sign G2-CS
- R26 (16): AI quality metrics are synthetic-only and no model predictions exist
- R27 (16): Clinical validation and summative usability not run
- R01 (15): Users mistake illustrations for diagnosis and self-treat
- R02 (15): Health-data leak (IDOR, misconfigured S3, leaked secrets)
- R05 (15): Poor OCR on handwriting and bad phone photos
- R06 (15): No real data to train or evaluate
- R07 (15): Breach of Law 91/2025 / Decree 356/2025 (sensitive data, cross-border via APIs)
- R17 (15): Feature drifts into medical-device scope (detection, risk score, CT measurement)
- R29 (15): Processing without enforced purpose consent (AI and overseas)
- R30 (15): DSR erasure leaves PHI recoverable
- R32 (15): Cognito token and client config weaknesses

## Change log

| Date | Change |
| --- | --- |
| 2026-10-23 | Initial register, 25 risks, all Open. |
| 2026-10-24 | Status notes only, no score changed (no measured evidence): R01, R06, R10, R11, R12, R16, R19, R21 cite merged PRs #101, #119, #121, #118, #114, #104, #83, #98, #136, #134, #108, #131, #129, #91, #115, #94 (task PM-RPT). |
| 2026-12-02 | v0.3 (PM-RPT, Run 6). Added R26-R35 from the S12-S13 reviews. R18 raised 12 to 16: the S04 trigger has passed with no confirmed clinician in repo records. Status notes added for R01, R02, R07, R10, R14, R15, R16, R23, R24, R25, R03 from merged PRs #147-#166 and open #167. Only R18 changed its score, by trigger, not by measurement. No AI-run result is recorded as a measurement. |
