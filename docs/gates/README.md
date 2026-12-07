# Gates

Phase gates are go/no-go checkpoints. Each gate has a **criterion**, an **owner** who assembles evidence, and a **human approver** who decides. Source of truth: `docs/plan/MediLens_Sprint_Plan_52w.xlsx` (sheet Gates) and the orchestrator handoff protocol (section 5).

## Rule: AI prepares, humans sign
An evidence pack is a **draft for human sign-off**. AI agents never sign a gate, never tick a signature cell and never write a date into it. A gate is passed only when every required human has signed in the pack's sign-off table via a merged PR.

## Process
1. Owner skill builds the pack in `docs/gates/<GATE>.md`: criterion -> evidence link(s) -> status -> gap -> owner.
2. Status vocabulary: `met` (evidence exists and is merged/approved), `partially met` (evidence exists but draft, unmerged or incomplete), `not met` (no evidence). Evidence in an open PR is never better than `partially met`.
3. Reviewers (named in the pack) check evidence against the criterion. Unmerged evidence PRs must be reviewed and merged first.
4. Approvers decide GO / NO-GO / GO with conditions in the sign-off table. Conditions become tracked tasks with an owner and date.
5. The pack is re-issued (new version row) whenever evidence changes. Closed gates are not edited; re-runs get a new pack (e.g. `G0-R-CT`).

## Index
| Gate | Pack | Approver (plan) | Readiness at pack v0.1 |
| --- | --- | --- | --- |
| G0 Discovery Go/No-Go | [G0.md](G0.md) | PM + QC | Not yet ready |
| G0-R Regulatory | [G0-R.md](G0-R.md) | REG | Not yet ready (human REG verification pending) |
| G0-R (CT) Regulatory re-run | [G0-R-CT.md](G0-R-CT.md) | REG + CSO | Not ready (RDR-002 unsigned, CT hazards pending CSO, DPIA/OTIA not updated for CT) |
| G2 Feature complete | [G2.md](G2.md) | PM + QC (G2-CS: CSO) | Not ready (2 open S2, model metrics n/m, human sign-offs pending) |
| G2-CS Clinical safety | [G2-CS.md](G2-CS.md) | CSO | Not ready (human validation, usability, CSO reviews pending) |
| G3 Production readiness | [G3.md](G3.md) | PM + QC | Not ready (release gate NO-GO, nothing deployed, human sign-offs pending) |
| G3-P Pentest | [G3-P.md](G3-P.md) | Security lead | Not ready (RoE unsigned, external pentest not run) |
| G4 Launch review | [G4.md](G4.md) | PM + QC | Not ready (no beta run, no Go/No-Go, no launch, no retro) |
| G5-H Hypercare exit | [G5-H.md](G5-H.md) | SUP + SRE | Not ready (no launch, no hypercare, no S1/S2 or SLO data) |
| G5 Release v1.5 | [G5.md](G5.md) | PM + QC | Not ready (release gate NO-GO, v1.5 flags not in Terraform, v1.0 not launched) |
| G6 Release v2.0 + year-1 closure | [G6.md](G6.md) | QC + steering | Not ready (no CT clinical validation, no delta pentest, registration and cost not measured on real CT, all upstream gates open) |

Note: the orchestrator handoff table lists steering as G0-R approver, the plan sheet lists REG. Both packs record REG as approver per the plan sheet; PM to confirm whether steering also countersigns.
