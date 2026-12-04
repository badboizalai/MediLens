# MediLens, year 1: portfolio case study

Status: draft for the owner. Written 2026-12-04 (S26-T258). Every number has a source in the line or table that holds it; numbers I could not source are left out. Screenshots and the demo video are **to be recorded by the owner**; none exist yet.

## 1. The problem

Patients get records they cannot read: lab sheets, discharge notes, imaging reports, often photographed or scanned. MediLens helps a person **understand** what is already written in their own record. It illustrates and explains. It never diagnoses, doses or gives prognosis (BR-042; [intended use](../../regulatory/intended-use.md), [forbidden claims](../../regulatory/forbidden-claims.md)). <!-- claims-ok -->

Users named in the intended-use statement: adults managing their own records, carers managing a dependant's record (child records are created by the guardian only, BR-001), and doctors who view a record the user shared (view only). The personas are still hypotheses: the patient interviews were not done ([lessons learned](lessons-learned.md) section 8).

## 2. What was built

- Upload a photo, scanned PDF or typed text, then OCR plus LLM extraction, then a **review screen** where the user confirms every item before it counts, then a 2D/3D body viewer coloured by `region_code`. `region_code` is the contract between data, API, GLB/SVG assets and the viewer ([CLAUDE.md](../../CLAUDE.md)).
- **Units**: config-driven organ/department modules. In the repo today: dental, cardiology, oncology (with metastasis lines), and respiratory and kidney/urology ([v1.5 release notes](../release-notes/v1.5.en.md), [unit doc](../units/respiratory-kidney-urology.md)).
- **Digital import** (v1.5): text-layer PDF, DOCX and FHIR R4 bundles are read directly, still followed by review ([guide](../user-guide/digital-import.en.md)).
- **Body templates and special anatomy** (v1.5): male/female/child templates; removed organs drawn as a dotted outline; device symbols.
- **CT illustration path** (v2, beta): slice viewer plus a 3D illustration built from a CT series. All CT paths are off by default behind feature flags, and no real CT was ever processed ([CT guide](../user-guide/ct-viewer.en.md), [G0-R CT](../gates/G0-R-CT.md)).
- Opt-in donation of de-identified copies for model evaluation ([v1.5 release notes](../release-notes/v1.5.en.md)).

Scale, from the repo on 2026-12-04: 314 commits on `origin/main` (`git log --oneline origin/main | wc -l`); 307 merged PRs (`gh pr list --state merged --limit 400`). The delivery window is 2026-10-22 to 2026-12-04, with no commits from 2026-10-24 to 2026-12-02 ([lessons learned](lessons-learned.md) section 1, which counted 299 commits earlier the same day).

Screenshots: *to be recorded by the owner* (upload, review screen, body viewer, Unit view). Demo video: *to be recorded by the owner*.

## 3. Architecture and key decisions

Modular monolith (FastAPI, PostgreSQL with row-level security) plus an AI worker; modules talk only through application services and domain events, enforced by import-linter (12 contracts, 0 broken in the v1.5 regression run, [regression-v1.5](../qa/regression-v1.5.md)). Diagrams: [context](../architecture/c4/context.md), [containers](../architecture/c4/containers.md), [API components](../architecture/c4/api-components.md), [SAD](../architecture/SAD.md).

| ADR | Decision | Status |
| --- | --- | --- |
| [0001](../architecture/adr/0001-monorepo-and-skill-pack.md) | Monorepo with in-repo Claude skills and router agent | Accepted |
| [0002](../architecture/adr/0002-modular-monolith.md) | Modular monolith with an AI worker | Proposed |
| [0003](../architecture/adr/0003-hybrid-ocr.md) | Hybrid OCR: local plus cloud/LLM vision | Proposed |
| [0004](../architecture/adr/0004-region-and-bedrock.md) | AWS region and Bedrock model availability | Proposed |
| [0005](../architecture/adr/0005-worker-api-handoff.md) | Worker to API hand-off of status and results | Accepted |
| [0006](../architecture/adr/0006-rls-system-access-definer-functions.md) | System access to RLS tables via SECURITY DEFINER functions | Accepted |
| [0007](../architecture/adr/0007-imaging-storage.md) | Imaging storage for CT: S3 plus Orthanc vs HealthImaging | Proposed |

Status is as listed in the [ADR index](../architecture/adr/README.md); several are still Proposed, waiting for a human to accept them.

A decision I would defend: the user reviews every extracted item before it is used, so a wrong OCR or LLM result is a correctable draft and not a fact. A bug I would not repeat: the API could connect to the database as a role that bypasses row-level security (BUG-17, Medium), found in review and fixed in #188 ([lessons learned](lessons-learned.md) section 3).

## 4. Safety and privacy by design

- **Synthetic data only.** No real patient data in the repo, tests, fixtures or prompts; real-data folders are gitignored and denied to the agents (RULES A5, [CLAUDE.md](../../CLAUDE.md)). The cost: no real model predictions exist, so AI quality metrics are synthetic-only and thresholds are uncalibrated ([lessons learned](lessons-learned.md) section 5).
- **De-identification** for donated free text is rule-based; names may slip, and the decision is pending with the data protection officer (#225, same source).
- **Authorization on every endpoint, with a test** ([authz matrix](../qa/authz-matrix.md)).
- **Claims lint** blocks diagnosis, dosing and prognosis wording in user-facing text; it was narrowed after false blocks (#101, [lessons learned](lessons-learned.md) section 4). <!-- claims-ok -->
- **Hazard log and clinical risk plan**: [hazard-log.csv](../../safety/hazard-log.csv), [CRMP](../../safety/CRMP.md). CT hazards HZ-028 to HZ-037 are drafts pending the clinical safety officer ([G0-R CT](../gates/G0-R-CT.md)).
- **Security review of v1.5**: 0 High findings; four Medium findings fixed ([G5](../gates/G5.md)).

## 5. AI-assisted delivery model

An Opus orchestrator splits the plan into briefs; parallel Sonnet workers each take one task on its own branch and worktree; the orchestrator reviews every PR against a written checklist and posts a verdict ([RULES](../../RULES.md), [autopilot](../operations/autopilot.md)). Authors never merge their own work. Under rule A3 (owner-authorised 2026-10-23) the orchestrator may merge a worker's PR only if its verdict is READY TO MERGE, threads are resolved, checks are green, and the PR touches no rules, settings or workflows and implies no human gate. Two failed review rounds escalate a task to blocked.

What the lessons-learned doc records ([source](lessons-learned.md)):
- Reviews caught real defects before merge, for example UI copy failing claims lint (#14), a DEK race (#148) and an unmounted component (#228).
- #246 (DICOM series reader) failed review twice, then passed on round 3 after a one-line orchestrator fix. My reading: the brief lacked a hostile-input test list.
- Usage-limit stops killed workers mid-task and some branches were pushed without a PR; the process now makes opening the PR the last step.
- Opinion in that doc: AI output outran human review capacity, so more AI output does not move the release date.

## 6. Honest status

Built and merged is not the same as released. Nothing here has reached a real user.

| Area | State | Source |
| --- | --- | --- |
| Human gates (G0-R, G2-CS, G3, G3-P, G4, G5-H, G5, G0-R CT) | Evidence prepared; the packs say NOT READY; AI signed nothing | [gates](../gates/README.md) |
| Release go/no-go | Template only, no decision recorded | [go-no-go-v1](../gates/go-no-go-v1.md) |
| Beta and UAT | Not run | [lessons learned](lessons-learned.md) section 8 |
| External pentest | Scope written, not performed | [G3-P](../gates/G3-P.md) |
| Clinical validation | Protocol drafted, not run with clinicians | [G2-CS](../gates/G2-CS.md), [validation protocol](../../safety/validation-protocol.md) |
| Real CT and GPU segmentation | Not done; CT regulatory decision (RDR-002) is an unsigned draft | [G0-R CT](../gates/G0-R-CT.md) |
| Infrastructure | Terraform never planned or applied; DR and rollback drills not run | [lessons learned](lessons-learned.md) section 6 |
| Load, browser and DAST checks | Not run against a real environment | [final regression](../qa/final-regression.md), [regression-v1.5](../qa/regression-v1.5.md) |
| Tests that did run (v1.5, dev host) | 1108 Python tests passed, 9 skipped, 0 failed; 232 web tests passed | [regression-v1.5](../qa/regression-v1.5.md) |

## 7. What I would do next

From [lessons learned](lessons-learned.md) section 9 and the gate gaps:
1. Put the human gate reviews on a calendar with named owners (clinical safety, regulatory, data protection). They are the critical path.
2. Stand up a real staging environment, then run load, DAST and browser tests before claiming any NFR.
3. Interview patients and carers; recruit a clinical advisor; run a small beta and UAT.
4. Find a data partner and annotators, and stop generating more synthetic data.
5. Decide CT regulatory status (RDR-002) before any real CT or GPU work.

## Evidence index

[Charter](charter.md) · [risk register](risk-register.md) · [sprint reports](reports/sprint-22.md) · [readiness v1](../qa/readiness-v1.md) · [project context](../agents/project-context.md)
