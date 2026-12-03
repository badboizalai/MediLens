-- Reload of analytics.product_events from the consent-aware definer metrics.product_events(salt)
-- (migration 0015). Full replace, one transaction => idempotent. The salt comes from the session
-- setting medilens.pseudo_salt (run.py). viewer.opened is NOT loaded: no OLTP source yet (needs a
-- client event + API endpoint), so the North Star view stays empty rather than invent data.
DELETE FROM analytics.product_events WHERE event <> 'viewer.opened';
INSERT INTO analytics.product_events (pseudo_id, event, occurred_at)
SELECT pseudo_id, event, occurred_at
FROM metrics.product_events(current_setting('medilens.pseudo_salt'));
