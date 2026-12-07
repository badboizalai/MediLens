# Year-1 closure report: baseline vs actuals (S26-T254)

> Prepared by AI (owner skill: medilens-product-manager). Data cut: 2026-12-04, `origin/main` @ `ed49856` (last commit 2026-12-04 23:03 +07). Every number below names its source command or file. Where a number cannot be computed from the repo, the report says so and gives no estimate. This report records facts. It signs no gate and makes no GO decision (RULES A3).

## 1. Summary

- **Scope:** all 26 planned sprints (S01-S26) have merged PRs (247 sprint-tagged). In total, 314 PRs merged and 321 commits landed on `main`. These cover the AI-doable part of the plan: code, Terraform code, kits, drafts and evidence packs.
- **Human and real-system work: none happened.** No interviews, beta, UAT, external pentest, clinical validation, usability test, deployment, launch, hypercare or retro took place. No model was called on real predictions and no `terraform apply` was run.
- **Gates:** all 14 planned gates (G0-G6) are open. No human has signed any gate. G1 has no evidence pack. The G6 pack (#322, merged with this closure set) has verdict NOT READY.
- **Releases:** v1.0, v1.5 and v2.0 were **not released**. The release gate script returns NO-GO.
- **Schedule:** the plan is 52 weeks (2026-10-19 → 2027-11-01). The actual work ran in 9 compressed AI-driven runs on 6 calendar days between 2026-10-22 and 2026-12-04. No commits landed from 2026-10-24 to 2026-12-02.
- **Cost:** actual cloud spend is **unknown** (nothing was ever deployed to real AWS). Token cost and effort hours were **not measured**.

## 2. Sources and commands

| Ref | Source | Command or file |
| --- | --- | --- |
| S-GIT | Commits on main | `git rev-list --count origin/main`; `git log origin/main --format='%ad\|%h\|%s' --date=iso-strict` |
| S-PR | Merged PRs | `gh pr list --state merged --limit 500 --json number,title,mergedAt,headRefName` |
| S-PRALL | All PR states | `gh pr list --state all --limit 600 --json number,state,title` |
| S-PLAN | Plan baseline | [project-plan.en.md](../plan/project-plan.en.md) §1, §5, §12; `MediLens_Sprint_Plan_52w.xlsx` sheets Settings, Roadmap, Sprints, Gates, Daily Plan (`uv run --with openpyxl python`) |
| S-TRK | Autopilot tracker, Runs 1-9 | `git show origin/chore/autopilot-state-run9:docs/operations/autopilot-state.md` (PR #281, open) |
| S-GATE | Gate packs | [docs/gates/](../gates/README.md) `*.md` decision and readiness lines |
| S-REG | Regression reports | [regression-S11.md](../qa/regression-S11.md), [regression-S19.md](../qa/regression-S19.md), [regression-v1.5.md](../qa/regression-v1.5.md), [regression-v2.md](../qa/regression-v2.md) (#319, merged) |
| S-LL | Lessons learned | [lessons-learned.md](lessons-learned.md) (#308). It was written at 299 commits and 292 merged PRs, so the counts in this report are later and supersede it |
| S-RPT | Sprint reports | [reports/](reports/): sprint-01 and sprint-06..22 on `main`; 23-26 in PR #317 (merged with this closure set); no reports exist for sprints 02-05 |

To classify PRs, this report takes the last `[...]` tag in each merged PR title and uses its prefix (S1..S26, R7-R9, BUG, CHORE, PM, other). The PR type is the Conventional Commit word at the start of the title.

## 3. Actuals at a glance

| Metric | Value | Source |
| --- | --- | --- |
| Commits on main | 321 (314 squash-merged PRs, plus 7 bootstrap commits on 2026-10-22/23 that have no PR) | S-GIT |
| First / last commit | 2026-10-22 22:57 +07 (`90dbb29`) / 2026-12-04 23:03 +07 (`ed49856`) | S-GIT |
| Commits per month | 2026-10: 150; 2026-11: 0; 2026-12: 171 | S-GIT |
| Commits per day | 10-22: 2; 10-23: 101; 10-24: 47; 12-02: 42; 12-03: 78; 12-04: 51 | S-GIT |
| PRs total / merged / open / closed unmerged | 322 / 314 / 8 / 0 | S-PRALL |
| Merged PRs per day (+07) | 10-23: 96; 10-24: 47; 12-02: 42; 12-03: 78; 12-04: 51 | S-PR (`mergedAt` shifted to +07) |
| Merged PRs by type | feat 141, docs 114, fix 39, test 14, chore 3, ci 3 | S-PR |
| Merged PRs by prefix | S01-S26: 247 (incl. 16 `Sn-Fnn` follow-ups); R7: 13, R8: 7, R9: 8; BUG: 17; PM: 5; CHORE: 2; other tags (AUTH, AUTHZ, CLAIMS, CONSENT x3, COV, DSR, INFRA, rules): 10; untagged: 5 | S-PR |
| Distinct sprint task ids (`Sn-Tnn`) in merged titles | 204 | S-PR |
| Open PRs | #146, #192, #243, #281 (trackers, owner merge); #235 (CSO kit, needs owner); #317 (sprint reports 23-26, merged with this closure set); #320 (this report); #322 (G6 pack, merged with this closure set) | S-PRALL |
| Autopilot runs | 9 | S-TRK |

Per-day completion against the Daily Plan (D01-D260) **cannot be computed**. Task numbers in PR titles do not map 1:1 to plan days: for example, the case study is D259 in the plan but S26-T258 (#318) in the PR title. The per-sprint PR count is used instead.

## 4. Scope: baseline vs delivered

Status key:
- **Delivered**: every item in the sprint goal has merged PR evidence and runs locally on synthetic data.
- **Partially**: code or kits are merged, but a goal item needs a human, a deployed environment or a real model, and that step did not happen.
- **Not done**: no merged evidence.

None of these labels means approved, deployed or released.

### 4.1 Per phase

| Phase | Plan sprints / dates | Exit gate | Merged PRs (S-prefix) | Status | Main gap |
| --- | --- | --- | --- | --- | --- |
| P0 Initiation & Discovery | S01-S02, 2026-10-19 → 11-13 | G0, G0-R | 27 | Partially | No interviews, no clinical advisor, no prototype test; G0/G0-R unsigned |
| P1 Foundation | S03-S05, 11-16 → 12-28 | G1, G1-D r1 | 27 | Partially | Terraform never applied, so there is no nonprod/staging and no pipeline run on staging; G1 has no pack |
| P2 Build MVP | S06-S11, 12-29 → 2027-03-30 | G2 | 69 | Partially | Features merged; extraction F1 and the other model metrics never measured (no LLM called); G2 unsigned |
| P3 Hardening | S12-S14, 2027-03-31 → 05-13 | G2-CS, G3, G3-P | 31 | Partially | DAST/k6 local only; no clinician validation, no usability study, no external pentest, no UAT |
| P4 Beta & Launch v1.0 | S15-S16, 05-14 → 06-10 | G4 | 10 | Partially (kits only) | No beta; **v1.0 not released** |
| P5 Hypercare & v1.5 | S17-S20, 06-11 → 08-05 | G5-H, G5 | 33 | Partially | No hypercare; **v1.5 not released**; no partner data or real labelling |
| P6 v2.0 CT | S21-S26, 08-06 → 11-01 | G0-R (CT), G1-D r2, G6 | 50 | Partially | No real CT, no GPU run, RDR-002 unsigned; **v2.0 not released**; G6 pack NOT READY |

Sources: S-PLAN (Roadmap sheet), S-PR, S-GATE, S-TRK. The phase counts sum to 247, all S-prefixed PRs, including the 16 `Sn-Fnn` follow-ups counted under their sprint.

### 4.2 Per sprint

| Sprint | Planned goal (Sprints sheet) | Merged PRs | Evidence (examples) | Status | Not done / gap |
| --- | --- | --- | --- | --- | --- |
| S01 | Charter, intended use, user research | 5 | #5, #4, #3, #6, #9 | Partially | 5-8 interviews not run (kit only, #6) |
| S02 | MVP scope, BRD, prototype, golden v0, OCR choice → G0, G0-R | 22 | #8, #13, #23, #15, #24, #22 | Partially | 3-person prototype test not run; personas are proto-personas (#11) |
| S03 | Repo, CI, landing zone, Terraform VPC, auth | 10 | #30, #35, #31, #33, #32 | Partially | Demo "sign in on nonprod" impossible: no environment applied |
| S04 | Data model, level-A PHI boundary, secure upload, design system | 7 | #39, #42, #57, #38 | Partially | Real quarantine bucket never created (code and tests only) |
| S05 | Minimal end-to-end AI pipeline on staging; AI Gateway v0 → G1, G1-D | 10 | #43, #46, #51, #54, #52 | Partially | No staging; no LLM call; G1 pack missing |
| S06 | Secure upload, state machine, OCR, realtime status | 24 | #58, #73, #99, #102, #139 | Delivered | OCR CER measured on synthetic data only (#139) |
| S07 | LLM extraction, Review screen, cascade v1 | 12 | #75, #122, #94, #110 | Partially | Extraction and cascade never run against a real model |
| S08 | 2D whole-body viewer + Dental Unit | 11 | #93, #105, #95, #118 | Delivered | D79 tooth/palette CSO decision pending (#127 kit) |
| S09 | 3D viewer + Cardiology Unit | 4 | #104, #109, #114 | Delivered | GLBs are stylised placeholders (Run 5 handover) |
| S10 | Oncology Unit + guarded RAG | 7 | #129, #120, #101, #119 | Partially | 20 KnowledgeArticles are drafts pending CSO (#111); no live LLM answers |
| S11 | Timeline, sharing, admin, data rights → G2 | 11 | #117, #124, #116, #137, #144 | Partially | G2 NOT READY, unsigned |
| S12 | Level-B security, performance, a11y | 11 | #147, #149, #170, #174, #181 | Partially | NFR-03 peak failed on one local process; NFR-04 not measured; staging DAST not run |
| S13 | Clinical safety, regulatory, summative usability → G2-CS | 9 | #152, #156, #177, #180 | Partially | Kits only: no clinician validation, no usability sessions, CSC unsigned |
| S14 | Independent pentest, UAT, prod ready → G3, G3-P | 11 | #163, #167, #172, #186, #190 | Partially | Pentest not run, RoE unsigned, UAT not run, prod not deployed |
| S15 | Closed beta, 10-20 users | 5 | #198, #197, #199, #203 | Partially (kit only) | No participant recruited, no beta run |
| S16 | Release v1.0 → G4 | 5 | #211, #216, #209, #222 | Partially (kit only) | **v1.0 not released**; no Go/No-Go meeting |
| S17 | Hypercare + digital record import | 9 | #200, #196, #206, #218, #229 | Partially | Import code merged; hypercare did not happen (no launch) |
| S18 | Anatomy templates + opt-in donation → G5-H | 8 | #208, #220, #228, #215, #225 | Partially | CSO kit #235 open; G5-H NOT READY |
| S19 | Respiratory + Kidney-Urology Units + full cascade | 7 | #223, #231, #234, #227, #240 | Partially | S19-T185 Tier-L thresholds blocked (needs predictions, Run 7) |
| S20 | Data partnership, annotation, v1.5 → G5 | 9 | #248, #249, #254, #253, #276 | Partially | No partner, no real labelling or kappa; **v1.5 not released** |
| S21 | Regulatory re-assessment for CT + safe DICOM intake | 11 | #245, #246, #258, #266, #273 | Partially | RDR-002 unsigned draft; G0-R (CT) NOT READY |
| S22 | Slice viewer, segmentation, mesh from CT | 9 | #264, #265, #271, #278, #259 | Partially | Segmentation is a stub; no real TotalSegmentator or GPU run |
| S23 | Template registration + CT report linking | 8 | #286, #296, #302, #285, #316 | Partially | Synthetic landmarks only; no real CT |
| S24 | Distillation + model cost optimisation | 8 | #295, #284, #301, #294, #319 | Partially | No small model run in shadow mode; v2 regression merged (#319) |
| S25 | FHIR export, v2 hardening, CT clinical validation | 8 | #304, #291, #311, #300, #321 | Partially | CT validation is a protocol kit; readiness v2 (#321) is NOT READY / NO-GO |
| S26 | Release v2.0 + year-1 closure → G6 | 6 | #306, #307, #308, #309, #310, #318 | Partially | **v2.0 not released**; G6 pack (#322) NOT READY; this report is S26-T254 |

Run 9 closing items: the v2 regression (#319, 1341 collected, 1332 passed, 9 skipped, 0 failed) and readiness review v2 (#321, NOT READY / NO-GO) are merged. Sprint reports 23-26 (#317) and the G6 pack (#322) merge with this closure set.

Work outside the sprint plan (67 PRs): 17 BUG PRs (#60-#188), 28 Run 7-9 follow-ups (R7/R8/R9), 5 PM report PRs, 2 CHORE, 10 other tagged and 5 untagged PRs (S-PR). Follow-up and BUG volume per run is in the S-TRK handovers.

### 4.3 Plan goals (§1) vs evidence

| Goal | Success measure (plan) | Actual | Source |
| --- | --- | --- | --- |
| G1 upload → lesion on body | ≥ 85 % of test documents extracted and mapped correctly | Not measurable: no model predictions exist; region accuracy 1.000 comes from rule-based mapping on synthetic data only | S-TRK Run 5 handover; S-REG v2 "Not run" |
| G2 explanations with sources | 100 % of AI answers carry citations + disclaimer | Not measured on live answers (no LLM called); guardrail and red-team tests exist (#101, #119) | [G2.md](../gates/G2.md) |
| G3 progression over time | Timeline shows ≥ 2 points | Feature merged (#117); not used by real users | S-PR |
| G4 enterprise-grade | CI/CD, coverage ≥ 70 %, 99.5 % SLO, audit log | Coverage met (API 95 %, web 76.08 %, [coverage-v1.md](../qa/coverage-v1.md)); audit log merged (#158, #205); SLO not measurable (nothing deployed); CD workflow exists but never deployed | S-REG, S-TRK |
| G5 learning / document set | Full §12 document set | Most documents exist as drafts; every human-approved document is still unsigned | S-GATE, S-LL §8 |

## 5. Gates: planned vs status

All 14 planned gates (Gates sheet) are **open**. No human has signed any of them. The AI prepares evidence only (RULES A3).

| Gate | Planned date | Approver (plan) | Pack | Status at data cut |
| --- | --- | --- | --- | --- |
| G0 Discovery | 2026-11-13 (overdue vs plan) | PM + QC | [G0.md](../gates/G0.md) | NOT YET READY, unsigned |
| G0-R Regulatory | 2026-11-13 (overdue vs plan) | REG | [G0-R.md](../gates/G0-R.md) | NOT YET READY, RDR-001 unverified |
| G1 Architecture ready | 2026-12-28 | SA + QC | none | No pack written; criterion "one document end-to-end on staging" not met (no staging) |
| G1-D Data licence r1 | 2026-12-28 | DC + REG | [G1-D.md](../gates/G1-D.md) | Evidence complete for synthetic sets; NOT SIGNED |
| G2 Feature complete | 2027-03-30 | QC | [G2.md](../gates/G2.md) | NOT READY |
| G2-CS Clinical safety | 2027-04-28 | CSO | [G2-CS.md](../gates/G2-CS.md) | NOT READY |
| G3 Release gate | 2027-05-13 | QC | [G3.md](../gates/G3.md) | NOT READY; release gate NO-GO, 12 of 21 checks FAIL, 10 blocking ([readiness-v1.md](../qa/readiness-v1.md)) |
| G3-P External pentest | 2027-05-13 | SEC | [G3-P.md](../gates/G3-P.md) | NOT READY; pentest not run |
| G4 Launch review | 2027-06-10 | PM + QC | [G4.md](../gates/G4.md) | NOT READY; no beta, no launch |
| G5-H Hypercare exit | 2027-07-08 | SUP + SRE | [G5-H.md](../gates/G5-H.md) | NOT READY; no hypercare |
| G5 Release v1.5 | 2027-08-05 | QC | [G5.md](../gates/G5.md) | NOT READY |
| G0-R (CT) | 2027-08-19 | REG + CSO | [G0-R-CT.md](../gates/G0-R-CT.md) | NOT READY; RDR-002 unsigned |
| G1-D r2 | 2027-09-06 | DC + REG | kit [data/G1-D-r2.md](../../data/G1-D-r2.md) (#259) | NOT READY |
| G6 Release v2.0 | 2027-11-01 | QC + steering | [G6.md](../gates/G6.md) (#322, merged with this closure set) | NOT READY; v2.0 not released |

Most of these gates fall due after the data cut, so their dates are not yet missed. Only G0 and G0-R are past their planned date (2026-11-13). Their evidence was all merged by 2026-10-23, but every gate is waiting on human sign-off.

## 6. Schedule: plan calendar vs actual

| Item | Plan | Actual | Source |
| --- | --- | --- | --- |
| Start | S01 on 2026-10-19 | First commit 2026-10-22 22:57 +07 | S-PLAN Settings; S-GIT |
| End | 2027-11-01 (260 working days, 26 two-week sprints) | Last commit at data cut 2026-12-04 22:50 +07 | S-PLAN; S-GIT |
| Working days with commits | 260 planned | 6 calendar days | S-GIT |
| Gap | none planned | No commits from 2026-10-24 to 2026-12-02 | S-GIT |
| Plan sprint on the data cut | S04 (2026-12-01 → 12-14) | PRs exist for S01-S26 | S-PLAN Sprints; S-PR |

The work ran in compressed runs. In each run, an Opus orchestrator dispatched parallel Sonnet workers (later also Haiku). Run times come from the tracker (S-TRK), in +07:

| Run | Window (+07) | Scope |
| --- | --- | --- |
| 1 | 2026-10-23 00:30 → ~02:30 | S01-S02 |
| 2 | 2026-10-23 06:33 → 11:35 | S03-S06 |
| 3 | 2026-10-23 12:01 → 16:40 | Bug closure + S06/S07 |
| 4 | 2026-10-23 18:27, 5 h window | Run 3 decisions + backlog (no merges) |
| 5 | 2026-10-23 23:49 → 10-24 ~19:00 | S06-S11 |
| — | 2026-10-24 → 2026-12-02 | No activity (gap) |
| 6 | 2026-12-02 21:47 → 12-03 ~00:00 | S12-S14 |
| 7 | 2026-12-03 08:20 → ~18:30 | Run 6 follow-ups + S15-S19 |
| 8 | 2026-12-03 18:50 → 12-04 ~07:00 | S20-S22 |
| 9 | 2026-12-04 ~18:00 → open at data cut | Run 8 gaps + S23-S26 |

Engineering and document output therefore ran far ahead of the plan calendar. Human activities did not start: the plan has interviews in S01 and gates G0/G0-R in S02, and none of these happened.

The workbook's planned-vs-actual hours cannot be compared. The plan has 1,040 hours (Settings sheet), but every "Giờ TT" (actual hours) cell and every Status cell in the Daily Plan is still empty or "Chưa làm" (not started). Nobody updated the workbook.

## 7. Quality evidence

| Run | Python tests | Web tests | Defects | Source |
| --- | --- | --- | --- | --- |
| S11 (D107) | API 221 passed; worker 240 passed, 8 skipped | not in table | see report | [regression-S11.md](../qa/regression-S11.md) |
| S19 (T189) | 906 passed, 9 skipped | web vitest 136, design-system 16 | 0 S1/S2 | [regression-S19.md](../qa/regression-S19.md) |
| v1.5 (S20-T197) | 1108 passed, 9 skipped, 0 failed (1117 collected) | web vitest 232, design-system 16 | S1-S4: 0 | [regression-v1.5.md](../qa/regression-v1.5.md) |
| v2 (S24-T238, #319) | 1332 passed, 9 skipped, 0 failed (1341 collected) | web vitest 248 | S1-S4: 0 | [regression-v2.md](../qa/regression-v2.md) |

Other quality evidence:
- All 9 skips need OpenCV, which is not installed on the host (S-REG v2).
- Import-linter: 12 contracts kept, 0 broken (S-REG v2).
- Coverage: API 95 % and web 76.08 % against a 70 % target ([coverage-v1.md](../qa/coverage-v1.md)).
- 39 of 314 merged PRs are `fix` (S-PR). Neither the PR titles nor the tracker separate review follow-ups from defects, so no defect rate is claimed.

Never run on any build (S-REG v2 "Not run", S-TRK Runs 6-8):
- Playwright e2e and axe in CI against staging.
- k6 against staging.
- OWASP ZAP against staging.
- Extraction quality (field F1, region accuracy) on model predictions.
- Real CT or GPU paths.
- Every human sign-off.

## 8. Cost

| Line | Plan baseline | Actual | Source |
| --- | --- | --- | --- |
| Effort | 1,040 h (workbook); 1,000-1,200 h (plan §12) | **Not measured.** The workbook has no actual hours, and git timestamps do not measure effort | S-PLAN |
| Cloud (AWS) | $0-50/month enterprise-learning cloud; small prod 100-250 USD/month (plan §12.2, §19.5) | **Unknown.** Terraform was validated but never planned or applied, and no real AWS account was used, so there is no bill to read | S-TRK Runs 2, 6-8 |
| Early hosting, domain | $10-25 and $1-5/month | Unknown; no evidence of purchase in the repo | none |
| LLM API | $5-30/month cap; ≤ 0.10 USD/document | No LLM was called by the product (G2.md), so product LLM spend is presumed 0 but not verified against a bill | [G2.md](../gates/G2.md) |
| AI-agent tokens (Claude Code runs) | not in the plan | **Not measured.** No token or cost export was taken for the 9 runs | none |
| Tools | $0 (free plans) | Not computable from the repo | none |

## 9. Open risks and owner actions carried into year 2

Open risks (S-TRK Run 8 and 9 handovers, [year-2-roadmap.md](../plan/year-2-roadmap.md) §1 and §6, [risk-register.md](risk-register.md)):
1. **No human evidence at all.** There is no user research, clinical validation or usability study, so the product's value and safety have not been tested with people.
2. **Never deployed.** Terraform, AppConfig, EMF metrics and the fallback provider have not been verified in any environment, and the SLOs are unmeasured.
3. **AI quality unknown.** There are no model predictions, so F1, ECE and Tier-L thresholds are open, and the ICD-10 J/N and LOINC codes are licence-gated (LIC-002, LIC-003).
4. **CT path is synthetic only.** No real CT or GPU has been used, the TotalSegmentator weights licence (LIC-015) is still VERIFY, and the CT hazard rows HZ-028..037 are drafts awaiting the CSO.
5. **Regulatory position unsigned.** RDR-001 and RDR-002 are drafts, and the DPIA/OTIA is not updated for CT.
6. **Process.** Tracker PRs need an owner merge, workflow and settings edits are denied to agents, and usage-limit stops interrupted workers (S-LL §2).

Owner actions, in order (consolidated from the S-TRK Run 5-9 handovers):
1. Merge or close the open PRs: #146, #192, #243 and #281 (trackers), and #235 (fix the skill test pin first, as the Run 7 handover describes). #317, #320 and #322 merge with this set.
2. Recruit a clinical advisor and a REG/legal reviewer. Then run the human items in [G0.md](../gates/G0.md) and [G0-R.md](../gates/G0-R.md) first: interviews, prototype test and RDR-001 verification.
3. Provide AWS credentials, remote state and environment reviewers. Then run `terraform plan`/`apply` for staging and the deploy items in the Run 5-8 handovers.
4. Grant Bedrock access and run golden-v2/v3 predictions. This yields F1, ECE and the Tier-L thresholds for G2.
5. Sign or reject each gate pack in order. Schedule the external pentest, UAT, beta, Go/No-Go and canary.
6. Decide whether CT (v2) stays in year 2. The CT path needs a signed RDR-002, a real-data licence (G1-D r2) and the CSO review.

Year-2 documents: [year-2-roadmap.md](../plan/year-2-roadmap.md), [year-2-maintenance.md](../plan/year-2-maintenance.md), [decommission-plan.md](../operations/decommission-plan.md), [lessons-learned.md](lessons-learned.md), [case-study.md](case-study.md).

## 10. Not computable

The repo cannot answer these, and this report does not estimate them:
- effort hours
- AWS spend
- token spend
- CI pass rate (no Actions history was pulled)
- review rounds for every PR (the tracker records only some)
- per-day completion against the Daily Plan
- real-world product metrics (activation, North Star, retention; there are no users)
