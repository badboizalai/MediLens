# Model Card: claude-sonnet-5-5 (Tier M)

| Field | Value |
| --- | --- |
| Registry id | `claude-sonnet-5-5` (`ml/registry/models.toml`) |
| Provider / access | Anthropic API; Bedrock is the AppConfig fallback provider. The gateway uses the stub until real adapters land. |
| Role | Tier M of the cascade: the single escalation when Tier S confidence < 0.7 (BR-012); never beyond M. |
| Owner | medilens-mlops-engineer |
| Status | active |

## Intended use
Re-run of low-confidence extractions on redacted record text. It illustrates and explains; it never diagnoses, doses or gives prognosis (BR-042).

## Not for
Clinical decisions, un-redacted PHI input, dosing or prognosis.

## Evaluation
No model prediction exists in the repo yet; see `docs/ai/eval-report-v1.md` (all model-dependent metrics are n/m). Only synthetic data has been used. Re-fill this section after the first measured golden-set run, including the escalation rate and the share still flagged for review.

## Cost (assumption, verify against the provider price list)
USD 0.003 per 1K input tokens, 0.015 per 1K output tokens (`apps/ai-gateway/config/gateway.toml`).

## Risks and limits
Confidence is self-reported and not yet calibrated (ECE n/m). Escalated documents cost the sum of both tiers. Fairness: see `docs/ai/fairness-report.md`.

## Change log
2026-12: card created with the registry (S19-T186).
