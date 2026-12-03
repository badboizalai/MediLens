# Model Card: claude-haiku-5-5 (Tier S)

| Field | Value |
| --- | --- |
| Registry id | `claude-haiku-5-5` (`ml/registry/models.toml`) |
| Provider / access | Anthropic API; Bedrock is the AppConfig fallback provider. The gateway uses the stub until real adapters land. |
| Role | Tier S of the cascade: first-pass extraction and patient Q&A. Escalates to Tier M when confidence < 0.7 (BR-012). |
| Owner | medilens-mlops-engineer |
| Status | active |

## Intended use
Structured extraction from redacted record text and short plain-language explanations. It illustrates and explains; it never diagnoses, doses or gives prognosis (BR-042). Guardrails run on every Q&A answer.

## Not for
Clinical decisions, un-redacted PHI input, dosing or prognosis.

## Evaluation
No model prediction exists in the repo yet; see `docs/ai/eval-report-v1.md` (all model-dependent metrics are n/m). Only synthetic data has been used. Re-fill this section after the first measured golden-set run.

## Cost (assumption, verify against the provider price list)
USD 0.001 per 1K input tokens, 0.005 per 1K output tokens (`apps/ai-gateway/config/gateway.toml`).

## Risks and limits
Confidence is self-reported and not yet calibrated (ECE n/m). Vietnamese medical text accuracy is unmeasured. Fairness: see `docs/ai/fairness-report.md`.

## Change log
2026-12: card created with the registry (S19-T186).
