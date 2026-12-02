-- Full rebuild, one transaction. Reads only metrics.* (ADR-0006 definer functions, k-suppressed
-- aggregates); the job role has no OLTP table privileges.
DELETE FROM analytics.mart_run_metrics;
INSERT INTO analytics.mart_run_metrics
SELECT day, model, prompt_version, runs, docs, cost_usd, cost_usd / nullif(docs, 0),
       fields_total, fields_reviewed, fields_corrected,
       fields_corrected::float8 / nullif(fields_reviewed, 0),
       fields_reviewed::float8 / nullif(fields_total, 0)
FROM metrics.run_metrics();

DELETE FROM analytics.mart_doc_status;
INSERT INTO analytics.mart_doc_status
SELECT day, docs, needs_retake, rejected, failed, needs_retake::float8 / docs,
       rejected::float8 / docs, failed::float8 / docs, latency_p50_s, latency_p95_s
FROM metrics.doc_status();

INSERT INTO analytics.mart_refresh (id, refreshed_at) VALUES (1, now())
ON CONFLICT (id) DO UPDATE SET refreshed_at = excluded.refreshed_at;
