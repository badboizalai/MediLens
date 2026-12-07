-- Product dashboard (S15-T149): activation, North Star, W1/W4 retention. Plain views, so the daily
-- mart refresh (run.py) always serves current numbers. Aggregates only, weekly grain (UTC, ISO week
-- start Monday). Every view drops a row whose cohort/week has fewer than 5 distinct profiles
-- (same k as metrics.* in ADR-0006); no view exposes pseudo_id.
-- Source contract: analytics.product_events, pseudonymised events of users with analytics consent
-- (docs/beta/success-criteria.md). Loaded by 04_product_events.sql
-- (metrics.product_events definer). activated/retained numerators < 5 are NULL, rates too.
CREATE TABLE IF NOT EXISTS analytics.product_events (
  pseudo_id text NOT NULL,          -- salted hash of profile id, never the raw id
  event text NOT NULL,              -- profile.created | document.uploaded | document.confirmed | viewer.opened
  occurred_at timestamptz NOT NULL,
  doc_confirmed boolean             -- viewer.opened only: the opened document was confirmed
);
CREATE INDEX IF NOT EXISTS product_events_pseudo_idx ON analytics.product_events (pseudo_id, occurred_at);

-- One row per signed-up profile: first signup, first upload and first confirm in the 7-day window.
CREATE OR REPLACE VIEW analytics.v_profile_activation_base AS
SELECT s.pseudo_id, s.signed_at,
       bool_or(e.event = 'document.uploaded') AS uploaded_7d,
       bool_or(e.event = 'document.confirmed') AS confirmed_7d
FROM (SELECT pseudo_id, min(occurred_at) AS signed_at
      FROM analytics.product_events WHERE event = 'profile.created' GROUP BY pseudo_id) s
LEFT JOIN analytics.product_events e
  ON e.pseudo_id = s.pseudo_id AND e.event IN ('document.uploaded', 'document.confirmed')
 AND e.occurred_at >= s.signed_at AND e.occurred_at < s.signed_at + interval '7 days'
GROUP BY s.pseudo_id, s.signed_at;

-- Activation: signed-up profiles that upload AND confirm >= 1 document within 7 days of signup.
-- A cohort is reported only once its 7-day window has closed.
CREATE OR REPLACE VIEW analytics.v_activation_weekly AS
SELECT date_trunc('week', signed_at)::date AS cohort_week,
       count(*)::int AS signed_up,
       CASE WHEN count(*) FILTER (WHERE uploaded_7d AND confirmed_7d) >= 5
            THEN count(*) FILTER (WHERE uploaded_7d AND confirmed_7d)::int END AS activated,
       CASE WHEN count(*) FILTER (WHERE uploaded_7d AND confirmed_7d) >= 5
            THEN (count(*) FILTER (WHERE uploaded_7d AND confirmed_7d))::float8 / count(*) END
         AS activation_rate  -- numerator < 5: NULL (small-cell suppression)
FROM analytics.v_profile_activation_base
WHERE date_trunc('week', signed_at) + interval '14 days' <= now()
GROUP BY 1 HAVING count(*) >= 5;

-- North Star: confirmed records viewed per week (viewer.opened on a confirmed document), with WoW.
CREATE OR REPLACE VIEW analytics.v_north_star_weekly AS
WITH w AS (
  SELECT date_trunc('week', occurred_at)::date AS week, count(*)::int AS confirmed_views,
         count(DISTINCT pseudo_id)::int AS viewing_profiles
  FROM analytics.product_events WHERE event = 'viewer.opened' AND doc_confirmed
  GROUP BY 1 HAVING count(DISTINCT pseudo_id) >= 5
)
SELECT week, confirmed_views, viewing_profiles,
       confirmed_views::float8 / nullif(lag(confirmed_views) OVER (ORDER BY week), 0) - 1
         AS wow_change
FROM w;

-- Retention: share of a signup-week cohort with any event (other than signup) in week N after it.
-- Only elapsed weeks are reported.
CREATE OR REPLACE VIEW analytics.v_retention_weekly AS
WITH c AS (
  SELECT pseudo_id, date_trunc('week', min(occurred_at))::date AS cohort_week
  FROM analytics.product_events WHERE event = 'profile.created' GROUP BY pseudo_id
), n(week_offset) AS (VALUES (1), (4))
SELECT cohort_week, week_offset, cohort_size,
       CASE WHEN r >= 5 THEN r END AS retained,
       CASE WHEN r >= 5 THEN r::float8 / cohort_size END AS retention_rate  -- numerator < 5: NULL
FROM (
  SELECT c.cohort_week, n.week_offset, count(*)::int AS cohort_size,
         count(*) FILTER (WHERE EXISTS (
           SELECT 1 FROM analytics.product_events e
           WHERE e.pseudo_id = c.pseudo_id AND e.event <> 'profile.created'
             AND e.occurred_at >= c.cohort_week + n.week_offset * 7
             AND e.occurred_at < c.cohort_week + (n.week_offset + 1) * 7))::int AS r
  FROM c CROSS JOIN n
  WHERE c.cohort_week + (n.week_offset + 1) * 7 <= now()
  GROUP BY 1, 2 HAVING count(*) >= 5) t;
