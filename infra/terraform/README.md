# Terraform
`modules/` reusable modules (network, ecs-service, rds, s3, kms…), `envs/{dev,staging,prod}` compositions with remote state. Standards: `.claude/skills/medilens-cloud-devops-engineer/references/terraform-standards.md`. `terraform apply` is never run by the agent.

Staging `services-phi-ai.tf`: phi-service and ai-gateway run as internal-only ECS services with their own roles (SEC-AR-01); only the ai-gateway task role may call Bedrock, all other task roles carry an explicit Deny of `bedrock:InvokeModel*` (SEC-AR-04). Set `bedrock_model_arns` to the allowlist.

Module `edge-security` adds WAF, Security Hub, GuardDuty and Config for staging (S12-T115).

Offline check (no backend, no AWS credentials): `make tf-check` runs `terraform fmt -check`, then `init -backend=false` + `validate` in every module, env and `org`. Never run plan/apply from an agent.
