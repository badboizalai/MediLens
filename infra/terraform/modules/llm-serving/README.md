# llm-serving (S24-T232)

Skeleton for self-hosted LLM serving (vLLM on ECS with GPU EC2). **`enabled = false` by default: creates nothing.** Never applied, wired into no environment. Design, options, shadow mode and cost guardrails: `docs/mlops/llm-serving.md`.

- Reuses the `gpu-worker` structure and tagging (`tags` on every resource).
- Ingress only from the AI Gateway security group on 8000; egress 443; task role reads one weights prefix, nothing else. No secrets in variables.
- `model_s3_uri` must point to weights already verified by `tools/model_supply_chain.py`.
- Not included on purpose: request-driven scale-from-zero (needs a gateway-side wake-up; see the doc), internal load balancer, AppConfig flags.
- Instance types, quotas, prices: VERIFY for ap-southeast-1 before any apply.

Check: `terraform fmt -check && terraform init -backend=false && terraform validate`.
