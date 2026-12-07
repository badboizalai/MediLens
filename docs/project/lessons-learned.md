# Year 1 lessons learned (S26-T253)

Scope: 2026-10-22 to 2026-12-04, the AI-doable part of the 52-week plan. Facts carry a source. **Opinion** lines are judgement and are marked as such. Numbers that could not be computed are said so.

Sources: `git log origin/main` (299 commits), `gh pr list --state merged` (292 merged PRs, numbered up to #305 in total), the autopilot tracker (`docs/operations/autopilot-state.md` on branch `chore/autopilot-state-run9`, Runs 1-9, cited as "Run N"), and `docs/project/reports/` (sprint-01 and sprint-06..22 only; no sprint-02..05 or 23+ report exists).

## 1. Baseline facts

| Fact | Value | Source |
| --- | --- | --- |
| Commits on main | 299; per day: 10-22: 2, 10-23: 101, 10-24: 47, 12-02: 42, 12-03: 78, 12-04: 29 | `git log` |
| Calendar gap | no commit between 2026-10-24 and 2026-12-02 | `git log`, Run 5 / Run 6 headers |
| Merged PRs by type | feat 135, docs 101, fix 39, test 13, ci 3, chore 1 | `gh pr list` titles |
| Merged PRs by scope (top) | api 38, worker 35, web 24, ml 19, infra 18, data 17, security 15, qa 12 | `gh pr list` titles |
| Open PRs now | 13: #146, #192, #243, #281 (trackers), #235 (needs-owner), #295-#297, #301-#305 | `gh pr list --state open` |
| Closed without merge | 0 in the closed-PR listing | `gh pr list --state closed` |
| Autopilot runs | 9 | tracker |

Not computable from the repo: effort in hours, token cost, review-round counts for every PR (only those the tracker names), CI pass rate (no CI run history was pulled).

## 2. Delivery process (AI orchestrator + workers)

Went well
- 22 reviewed PRs (#2-#24) in about 1h20 of Run 1; 37 PRs merged in Run 8 (#244-#280 except #246 and #243).
- Every merge had a written review against the B4 checklist plus a verdict; Opus re-ran tests on clean worktrees (Run 3 handover, #59-#83).
- Reviews caught real defects before merge: gate dates (#5), UI copy failing claims lint (#14), regex exception (#19), full-frame scan crop (#74), bilateral node (#83), DEK race (#148), listener scope (#172), and round-1 changes on #202, #208, #209, #217, #221, #228 (unmounted component), #233. Run 7 states no task failed review twice.
- Dead workers were resumed in their existing worktrees; no merged work was redone (Run 8 handover).

Did not go well
- #246 (DICOM series reader) failed review twice and was blocked at the end of Run 8; round 3 plus a one-line orchestrator fix made it READY in Run 9. Opinion: the brief lacked a hostile-input test list up front.
- Usage-limit stops: Run 3 (~12:45, reset 16:30), Run 6 (~02:30, reset 23:10 next day), Run 7 (~11:00 and ~17:35), Run 8 (21:40 and 23:25, reset 03:50). Workers died mid-task; some had committed but not pushed (#212 opened by the orchestrator), or pushed without a PR (#292).
- Agent permission denials forced hand-offs: AI merge blocked after #2/#3 until the owner re-authorised (led to the RULES change in #7); force-push denied (#236 pushed as -v2); edits to root `.env.example`, workflow files and a skill test pin denied (#235 still open).
- Run 1 Batch 2 started BRD and wireframes without waiting for their dependency ("don't care about dates, fill tasks fast").

Change
- Briefs list hostile and edge tests up front for parser/security tasks (opinion, from #246, #74).
- A worker's last step is opening the PR; after each stop the orchestrator checks for pushed branches without a PR (from #212, #292).
- Tracker PRs (#146, #192, #243, #281) all wait for an owner merge; give them a standing merge path (opinion).

## 3. Quality

Went well
- v1.5 regression: 1108 passed, 0 defects (Run 8, S20).
- v1.5 security review: 0 High; V15-01..04 fixed by #263, #260/#270, #267 (Run 8).
- Run 3 check on main @ cdc1928: pytest pass, lint-imports 12 contracts / 0 broken, ruff clean, governance PASS.

Did not go well
- BUG-17 (Medium): API could connect as superuser/BYPASSRLS; found in the #183 review, fixed by #188 (app-layer ownership checks and a guard). Opinion: DB-role assumptions need a test from day one.
- Gaps repeat in every handover: NFR-03 peak failed on a single local process, NFR-04 end-to-end not measured, Playwright/k6/ZAP not run (Runs 6-8).
- AI quality metrics are synthetic-only; F1 for golden-v2/v3 and S19-T185 thresholds are blocked on real model predictions (Run 7).
- Shipped but unreachable: generic Unit viewers have no selector (#234); `viewer.opened` has no client event so the North Star is empty (Runs 7-8).
- CI flakes: governance failed on a setup-uv cache post-step (#207) and on a pinned hazard-row count (#235).
- 39 of 292 merged PRs are `fix` (13%); the tracker does not say how many were review follow-ups versus defects, so no regression rate is claimed.

Change
- Add reachability tests (page mounts the component), prompted by #228 and #234.
- Run k6, ZAP and Playwright against a real staging environment before claiming NFRs.

## 4. Safety and regulatory

Facts
- Gate evidence is prepared; none is signed. G2-CS, G3, G3-P NOT READY (Run 6); G4, G5-H NOT READY (Run 7); G5 and G0-R (CT) NOT READY (Run 8). Release gate NO-GO with 10 blocking items (`docs/qa/readiness-v1.md`, Run 7).
- Kits delivered: CSO review kits (#127, #235, #292), hazard rows draft-pending-CSO, CT hazards HZ-028..037, RDR-002 draft, pentest scope (#291).
- BR-042 guard: claims lint and a diagnosis regex, narrowed after false blocks (#101).

Did not go well
- Human gates are the critical path and all remain open: CSO review of the hazard log and 20 KnowledgeArticles, REG sign-off, DPO decisions (consent C3 conflict, fallback provider vs overseas consent), external pentest, clinical validation (n=100 per question).
- Licence items stay VERIFY: LIC-002 (ICD-10 J/N), LIC-003 (LOINC codes from memory), LIC-015 (TotalSegmentator weights).

Change
- Put human gate reviews on the calendar with named owners. Opinion: AI output outran human review capacity, so more AI output does not move the release date.

## 5. Data

- Synthetic data only; no real patient data in the repo (RULES A5; `data/raw`, `ml/datasets/real`, `imaging/dicom-real` gitignored).
- Consequence: no real model predictions exist, so evaluation is synthetic-only and thresholds are uncalibrated (Runs 6-7). The classifier learning curve recommended stopping synthetic collection (Run 8, S20).
- Donated free text relies on rule-based redaction and names may slip (#225); decision pending with the DPO.
- Real annotator labelling, partner data (DSA template and plan exist) and real CT were not started (Run 8 gaps).
- Change (opinion): the next data milestone needs a data partner and annotators, not more synthetic generation.

## 6. Infrastructure

- Terraform was never planned or applied; DR and rollback drills not run (Runs 6-8).
- Controls written but not wired in deployed tasks: EMF metrics parsing (#213), AppConfig reader (#199, apps still do not read AppConfig), proposed v1.5 flags not in Terraform (Run 8).
- Opinion: the 18 merged infra PRs are unverified until a staging apply; treat them as drafts for risk purposes.
- Change: owner provides AWS credentials, remote state and approvers first (Run 1 owner action 4, still open in Run 8).

## 7. Tooling and resources

- RAM limited parallelism: 10 GB free in Run 1 (6-7 workers), ~4 GB in Run 6 (max 4 workers), 3.2 GB in Run 9 (1 heavy worker), then under 1 GB (laya MCP ~3 GB, VS Code terraform-ls ~1 GB), pausing new workers.
- Workers running full `make test` in the background hung on Testcontainers and were killed; briefs now forbid full test runs (Run 9).
- GitHub Actions: runs stayed queued in Run 1 (only 2 runs ever), later queued slowly; some PRs had no `pull_request` run until an empty commit or reopen (Run 1, Run 6).
- `gh pr edit` failed on gh 2.46 (Projects classic GraphQL); `gh api` was used (Run 1).
- Worktree sprawl: 22 worktrees removed in Run 9; bulk removal was denied to the agent in earlier runs (owner action).
- Auto-close keyword risk: this task's brief bans issue-closing keywords in commits. The tracker records no PR closed by mistake, and #188 is MERGED, so no such incident is verified here.
- Change (opinion): cap worker count from free RAM at batch start; move CI hardening to the owner's first-day list.

## 8. People and human activities not done

Per the tracker handovers (Runs 1, 6, 7, 8), none of these happened:
- 5-8 patient/caregiver interviews, clinical advisor recruitment, 3-person prototype test.
- Sign-offs for G0, G0-R, G2-CS, G3, G3-P, G4, G5-H.
- Beta (10-20 participants), UAT (3-5 people), canary, hypercare, Go/No-Go meeting, demo recordings, retros.
- External pentest, clinical validation, summative usability test, partner outreach, annotator recruiting.

Consequence: personas remain proto-personas marked as hypotheses (S2-T09); no user evidence supports the roadmap. Opinion: year 2 planning should start with these human items before new AI work.

## 9. What we change (summary)

1. Name owners and dates for human gates.
2. Stand up a real staging environment (Terraform apply, k6, ZAP, Playwright).
3. Stronger briefs: hostile-input tests, open the PR as the last step, no full `make test` in workers.
4. Cap workers by free RAM; owner handles workflow-file and CI-queue issues.
5. Recruit real data partners and annotators; stop synthetic expansion.
