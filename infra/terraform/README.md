# Terraform
`modules/` reusable modules (network, ecs-service, rds, s3, kms…), `envs/{dev,staging,prod}` compositions with remote state. Standards: `.claude/skills/medilens-cloud-devops-engineer/references/terraform-standards.md`. `terraform apply` is never run by the agent.

Module `edge-security` adds WAF, Security Hub, GuardDuty and Config for staging (S12-T115).
