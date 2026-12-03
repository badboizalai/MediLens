# Model Card: extraction prompts extract-v1 / extract-v2

| Field | Value |
| --- | --- |
| Registry ids | `extract-v1` (retired), `extract-v2` (shadow) in `ml/registry/models.toml` |
| Files | `ml/prompts/extract-v1/`, `ml/prompts/extract-v2/` (system, extract, classify, repair; v2 adds few-shot examples) |
| Used with | Tier S / Tier M models (see their cards) |
| Owner | medilens-ai-ml-engineer |

## Intended use
Turn redacted record text into JSON-Schema-valid fields with per-field confidence. Illustration only (BR-042).

## Evaluation
No LLM run has been recorded, so no F1 or ECE exists for either version (`docs/ai/eval-report-v1.md`, n/m). Golden sets are 100 % synthetic. v2 stays in shadow until a measured run beats v1 on golden-v2 and the CSO and ML owners sign the promotion.

## Risks and limits
Few-shot examples in v2 are synthetic and may not cover real layouts. The gateway cache key includes the prompt version, so a switch never serves stale answers.

## Change log
2026-12: card created with the registry (S19-T186).
