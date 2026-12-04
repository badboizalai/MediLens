# Self-hosted LLM serving and shadow mode (S24-T232)

Owner: medilens-mlops-engineer. Reviewers: solution-architect, cloud-devops, security. Design only. The module `infra/terraform/modules/llm-serving/` is `enabled = false`, wired into no environment, never planned or applied. Every price, quota and regional availability below is **VERIFY**; none is a quote.

Related: `docs/mlops/break-even.md` (cost model, placeholder inputs), `docs/mlops/gpu-serving.md` (scale-to-zero pattern we reuse), `docs/ai/distill-plan.md` (the student model that would be served), `docs/mlops/model-supply-chain.md` (weights hash and licence gate), `docs/mlops/drift.md` (monitoring, if present), `apps/ai-gateway` (routing, allowlist), `ml/registry/models.toml` (status).

## Recommendation
**Stay on the API (Anthropic, Bedrock as AppConfig fallback) until break-even is reached with verified inputs.** Break-even today is computed from placeholders (`break-even.md`); at personal scale pay-per-token wins. Do not provision GPUs for self-hosting yet. What we build now is the cheap part: the gateway shadow path and the promotion procedure, so a candidate can be judged on real traffic shape the day a distilled student exists. Revisit when (a) measured docs/month approaches the verified break-even and (b) a student passes the offline gates in `distill-plan.md`.

## Options
| | A. Keep API | B. Bedrock Custom Model Import (CMI) | C. vLLM on ECS/EC2 GPU (g5/g6) |
| --- | --- | --- | --- |
| Availability in ap-southeast-1 | Provider/Bedrock model list: VERIFY | CMI region and supported architectures (open-weight families only): **VERIFY** for ap-southeast-1 | g5/g6 offerings and G/VT quota: VERIFY |
| Idle cost | 0 | Pay per active model copy time; scale-to-zero with cold start: VERIFY pricing model | 0 only if ASG min 0; cold start minutes (boot, AMI, weights load) |
| Ops burden | Lowest | Low: managed runtime, no GPU fleet | Highest: AMI, drivers, vLLM upgrades, capacity, patching |
| Control of weights / runtime | None | Weights imported into AWS-managed runtime | Full |
| Data boundary | Prompts leave to provider (redacted by gateway; Bedrock stays in-region, VERIFY) | In our account and region | In our VPC, no egress beyond AWS endpoints |
| Fit | Today | Candidate if the student is a supported architecture and ap-southeast-1 supports CMI | Candidate if CMI is unavailable/unsuitable or we need custom serving |
| Lock-in | Provider | AWS | Low (standard OpenAI-compatible server) |

## Decision criteria (all measured, none assumed)
1. Cost per document at verified inputs vs API (`tools/finops`, break-even above current volume).
2. Quality: student meets the offline gates (field F1, faithfulness, safety wording) on the golden sets; no regression on severity/laterality.
3. Latency p95 and cold-start tolerance: extraction is asynchronous, a "processing" state exists, but interactive Q&A is not tolerant of minutes.
4. Region/data residency: serving stays in ap-southeast-1 (see below).
5. Ops cost: who is on call for a GPU fleet. If the answer is nobody, choose A or B.
6. Supply chain: weights pinned by sha256 and licence approved in the register, otherwise the entry cannot leave `not-deployed`.

Default if the criteria are met: **B before C** (less ops), provided CMI is verified in-region; C only if B is unavailable or inadequate. Serving never changes the contract: the gateway keeps its API and the model is one more allowlisted id.

## Shadow-mode design
Goal: compare a candidate (self-hosted student, or a new API model) with the active model on real traffic shape, with zero user impact.

1. The AI Gateway already redacts before any provider call. For a sampled fraction (`shadow_sample_rate`, AppConfig, default 0) of requests it sends the **same already de-identified prompt** to the candidate asynchronously (fire and forget, own timeout, own queue/limit). The active model's response is the only one returned.
2. Candidate responses are **never** shown to users, never cached into the user-facing cache, never written to the user's record. Failures and timeouts of the candidate are swallowed and counted; they cannot add latency or errors to the request.
3. Stored for comparison: `(request_hash, active_model, candidate_model, both structured outputs, tokens, latency, cost)` in the de-identified ML store, with the same retention as other eval artefacts. No raw text beyond what redaction already allowed; consent and DPIA scope must cover this use (regulatory-privacy-officer to confirm before enabling).
4. Comparison is offline. If the bake-off harness for LLM extraction exists (none under `ml/eval` yet; only `ocr_bakeoff` for OCR), reuse it; otherwise a generic script scores per-field agreement with the active model, schema validity, escalation rate, and a clinician-reviewed sample for disagreements. Agreement with the active model is not accuracy: accuracy comes only from golden-set labels.
5. Cost guardrail: shadow traffic is capped by `shadow_sample_rate` and a monthly shadow budget; the gateway disables shadow when the budget alarm fires.

## Promotion: shadow, canary, active
Status lives in `ml/registry/models.toml` (`shadow | canary | active | retired`), and the gateway allowlist must match (existing registry test). Promotion needs a Model Card update in the same PR (existing rule).

| Step | Entry condition | Traffic | Exit / rollback |
| --- | --- | --- | --- |
| shadow | Supply-chain check green (sha256, licence approved), golden-set gates passed offline | Sampled mirror, no user impact | Disagreement and cost report reviewed; owner + CSO sign-off for medical wording changes |
| canary | Shadow report acceptable for the agreed window | Small share of real responses (e.g. 5%), only for low-risk tiers; low-confidence fields still go to user review (BR-012) | Any gate breach (schema errors, escalation rate, safety flag) reverts via the kill switch |
| active | Canary clean for the agreed window, drift monitors in place | Default route | Previous model stays `active`-capable for one release as instant rollback, then `retired` |

Thresholds and windows are set when real numbers exist; they are intentionally not invented here.

## Kill switch
AppConfig flags read by the gateway with fail-safe defaults (existing pattern, `ai_fallback_provider`): `llm_candidate_enabled` (default false), `shadow_sample_rate` (default 0), `canary_share` (default 0). A missing, malformed or unreachable value means **off**. Turning the flag off must take effect without a deploy and the next request uses the active API model only.

## Data residency and OTIA note
Serving, weights and shadow logs stay in ap-southeast-1; no cross-border transfer is introduced by self-hosting (it removes the provider hop). If the API provider route is used for shadowing a hosted candidate outside the region, that is an overseas transfer and falls under the transfer impact assessment (Law 91/2025/QH15, Decree 356/2025); regulatory-privacy-officer decides before enabling. OTIA coverage of the shadow store: **VERIFY** with the DPO.

## Cost guardrails
- Module: `max_instances` default 1, ASG `min_size = 0`, service `desired_count = 0`, nothing exists unless `enabled = true`.
- AWS Budgets alarm on the tagged serving cost (tags on every resource) and the existing token FinOps dashboard; self-host unit cost tracked next to API unit cost.
- Shadow sample rate and monthly shadow budget as above.
- On-Demand in the module by default (endpoint should not vanish mid-request); Spot is an option for shadow-only use. Prices: VERIFY.

## Open items before any enablement
- VERIFY CMI region support and supported model architectures; VERIFY g5/g6 availability, quota and price in ap-southeast-1.
- Request-driven scale-from-zero is not in the module: a gateway-side wake-up and a "warming" response path are needed. Until then a GPU stays up while enabled.
- Internal load balancer/service discovery for the endpoint; model-allowlist entry and registry row for the candidate (`hosting = "self-hosted"`, pinned revision and sha256).
- Privacy sign-off for shadow data use; security review of the module (SG, IAM, weights bucket).
- Terraform has been `fmt`/`validate`d only (no providers' API calls, no plan).
