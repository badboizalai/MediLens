# Product dashboard (S15-T149)

Owner: data-engineer (metric meaning: product-manager). SQL: `data/marts/sql/03_product_dashboard.sql`, run by the daily mart job (`python -m marts.run`, see `../metrics-mart.md`). Plain views, so each refresh serves current numbers. Weekly grain, UTC, weeks start Monday. Aggregates only: no view exposes `pseudo_id`, and any row with fewer than 5 distinct profiles in its cohort/week is omitted (same k as ADR-0006).

## Source
`analytics.product_events(pseudo_id, event, occurred_at, doc_confirmed)`: pseudonymised events of users with analytics consent. Events: `profile.created`, `document.uploaded`, `document.confirmed`, `viewer.opened` (`doc_confirmed` = opened document is confirmed). The table is created by the SQL file; **loading it is the analytics pipeline's job (open follow-up)**: the OLTP-only mart has no event store and `analytics_job` cannot read OLTP, so nothing populates it yet.

## Metrics
| View | Definition |
|---|---|
| `v_activation_weekly` | Per signup-week cohort: profiles that upload AND confirm >= 1 document within 7 days of signup / signed up. Shown once the cohort week plus 14 days has passed. Matches beta M1. |
| `v_north_star_weekly` | Confirmed records viewed per week (`viewer.opened` with `doc_confirmed`), distinct viewing profiles, `wow_change` (beta target +10%/week, M13). |
| `v_retention_weekly` | Per signup-week cohort, week offset 1 and 4: share with any non-signup event in the 7 days starting cohort_week + 7*N. Only elapsed weeks. (A weekly measure, not the beta's indicative D7, M14.) |

`v_profile_activation_base` is an internal helper (one row per pseudonymised profile): do not expose it to dashboard users.

## Notes
- Event names match `docs/beta/success-criteria.md` (`document.uploaded`, `document.confirmed`, `viewer.opened`); `profile.created` is new and must be added to the event contract.
- `activated` / `retained` counts below 5 can appear when the cohort itself has >= 5 profiles (k applies to the cohort only).
