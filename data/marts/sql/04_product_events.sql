-- Reload of analytics.product_events from the consent-aware definers metrics.product_events(salt)
-- (migration 0015) and metrics.viewer_opens(salt) (migration 0016, viewer.opened with
-- doc_confirmed). Full replace, one transaction => idempotent. The salt comes from the session
-- setting medilens.pseudo_salt (run.py).
DELETE FROM analytics.product_events;
INSERT INTO analytics.product_events (pseudo_id, event, occurred_at)
SELECT pseudo_id, event, occurred_at
FROM metrics.product_events(current_setting('medilens.pseudo_salt'));
INSERT INTO analytics.product_events (pseudo_id, event, occurred_at, doc_confirmed)
SELECT pseudo_id, 'viewer.opened', occurred_at, doc_confirmed
FROM metrics.viewer_opens(current_setting('medilens.pseudo_salt'));
