# Product dashboard (S15-T149)

Owner: data-engineer (metric meaning: product-manager). SQL: `data/marts/sql/03_product_dashboard.sql`, run by the daily mart job (`python -m marts.run`, see `../metrics-mart.md`). Plain views, so each refresh serves current numbers. Weekly grain, UTC, weeks start Monday. Aggregates only: no view exposes `pseudo_id`, and any row with fewer than 5 distinct profiles in its cohort/week is omitted (same k as ADR-0006).

## Source
`analytics.product_events(pseudo_id, event, occurred_at, doc_confirmed)`: pseudonymised events of users with analytics consent. Events: `profile.created`, `document.uploaded`, `document.confirmed`, `viewer.opened` (`doc_confirmed` = opened document is confirmed). The table is created by the SQL file; **loaded by `04_product_events.sql`** from the consent-aware definer `metrics.product_events(salt)` (migration 0015, `analytics_job` has EXECUTE only): `profile.created`, `document.uploaded`, `document.confirmed` for profiles whose owner has an active `product_analytics` consent; `pseudo_id` = sha256(salt || profile id), salt from `MARTS_PSEUDO_SALT`. `document.confirmed` uses the document's `updated_at` (proxy, no status history). `viewer.opened` comes from `identity.viewer_opens` (migration 0017): one row per profile per UTC day, written when the anatomy read that feeds the viewer is served, read through `metrics.viewer_opens(salt)` with the same consent rule; `doc_confirmed` = the profile had a confirmed document at open time (confirmed on or before the open, `updated_at` proxy). `activated` and `retained` numerators below 5 are NULL (with their rates).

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
