# Go/No-Go minutes v1.0 — TEMPLATE

> Owner skill: medilens-qc-release-gatekeeper (minutes), with medilens-product-manager (meeting). Task S16-T151. Template version 0.1, prepared 2026-12-03.
>
> **This is a template. It records no decision and no signature.** AI agents never fill the decision, a gate status or a signature (RULES A3, [gates README](README.md)). The owner fills it in at the meeting.

## Decision

**Decision: PENDING — to be decided by the owner at the meeting.**

| Field | Value |
| --- | --- |
| Decision owner | `<role, named by the product owner at the meeting>` |
| Meeting date and time | `<to be filled at the meeting>` |
| Outcome | `<GO | NO-GO | GO with conditions>` (to be filled at the meeting) |
| Target release | `1.0.0` (candidate) |

## Attendees (roles)

| Role | Attends | Vote or sign-off |
| --- | --- | --- |
| Decision owner (product) | Required | Decides |
| QC and release gatekeeper | Required | Presents release gate |
| Clinical Safety Officer (human) | Required | G2-CS sign-off |
| Regulatory and privacy officer / DPO (human) | Required | G0-R, G1-D, consent, claims |
| Security lead (human) | Required | G3-P, security sign-off |
| Solution architect | Optional | Architecture questions |
| Cloud and DevOps engineer | Required | Infra, secrets, rollback |
| SRE and operations | Required | Alarms, on-call, DR drill |
| Support and success lead | Optional | Support readiness |
| Technical writer | Optional | Release notes |
| Product manager (scribe) | Required | Minutes |

## Inputs

| Input | Link | Status |
| --- | --- | --- |
| Launch checklist | [checklist.md](../launch/checklist.md) | Unchecked |
| Release gate result | [readiness-v1.md](../qa/readiness-v1.md) | Recorded as NO-GO on 2026-12-03 (re-run needed at the meeting) |
| Comms plan | [comms-plan.md](../launch/comms-plan.md) | Draft |
| Gate packs | [G0-R](G0-R.md), [G1-D](G1-D.md), [G2](G2.md), [G2-CS](G2-CS.md), [G3](G3.md), [G3-P](G3-P.md), G4 (pending) | See table below |
| Rollback plan | [rollback.md](../runbooks/rollback.md) | Runbook only |
| Release notes v1.0 | docs/release-notes/v1.0.md (pending) | Not written |

## Per-gate criteria

Criteria are taken from each gate pack. Evidence and status are filled by the gate owner before the meeting. Status vocabulary: `met`, `partially met`, `human-only`, `not met` (see [gates README](README.md)). Evidence in an open PR is never better than `partially met`.

| # | Gate | Criterion | Evidence (link) | Status | Notes |
| --- | --- | --- | --- | --- | --- |
| 1 | G0-R Regulatory | Regulatory Decision Record current for this scope | [G0-R.md](G0-R.md), [RDR-001](../../regulatory/RDR-001.md) | | |
| 2 | G1-D Data licence | Licence gate PASS for every dataset and model in the release | [G1-D.md](G1-D.md) | | |
| 3 | G2 Feature complete | Feature criteria met, open S2 defects resolved | [G2.md](G2.md) | | |
| 4 | G2-CS Clinical safety | No unacceptable residual risk; Clinical Safety Case signed by the CSO | [G2-CS.md](G2-CS.md) | | |
| 5 | G3 Production readiness | Release gate GO; infra, secrets and rollback evidence | [G3.md](G3.md), [readiness-v1.md](../qa/readiness-v1.md) | | |
| 6 | G3-P Pentest | Independent pentest done; no open High or Critical | [G3-P.md](G3-P.md) | | |
| 7 | G4 | Criteria defined in the G4 pack | docs/gates/G4.md (pending) | | |
| 8 | Release gate RG-01..RG-21 | Script returns GO with no unwaived blocking failure | [readiness-v1.md](../qa/readiness-v1.md) | | |
| 9 | Ops readiness | Alarms, on-call, DR drill on staging, rollback drill | [checklist.md](../launch/checklist.md) sections 4 and 5 | | |
| 10 | Legal and claims | Terms, privacy notice, consent texts signed; claims review done | [checklist.md](../launch/checklist.md) section 7 | | |

## Conditions

Conditions are recorded only if the decision is GO with conditions. Each condition gets an owner role, a due date and a task id.

| # | Condition | Owner role | Due | Task id |
| --- | --- | --- | --- |
| C1 | `<to be filled at the meeting>` | | | |
| C2 | `<to be filled at the meeting>` | | | |

## Risks accepted

| Risk | Register ref | Accepted by (role) | Expiry | Notes |
| --- | --- | --- | --- | --- |
| `<to be filled at the meeting>` | | | | |

`release_gate.py` only waives a check through a risk acceptance listed here (`risk_acceptances`). Nothing is waived by this template.

## Sign-off

Sign-off is by the named human, in writing, in this file via a merged PR. No line below is signed.

| Role | Name | Decision | Signature | Date |
| --- | --- | --- | --- | --- |
| Decision owner (product) | | | | |
| QC and release gatekeeper | | | | |
| Clinical Safety Officer | | | | |
| Regulatory and privacy officer / DPO | | | | |
| Security lead | | | | |
| Cloud and DevOps engineer | | | | |
| SRE and operations | | | | |

## Minutes log

| Time | Item | Note |
| --- | --- | --- |
| | Opening, scope of the meeting | |
| | Gate-by-gate review | |
| | Conditions and risk acceptances | |
| | Decision recorded | PENDING |
| | Close | |
