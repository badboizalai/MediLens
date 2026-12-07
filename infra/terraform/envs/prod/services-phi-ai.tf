# S12-T112: PHI Service and AI Gateway as separate, internal-only ECS services (SEC-AR-01, SEC-AR-04).
# Only the ai-gateway task role may call Bedrock; api/worker/phi task roles carry an explicit Deny.
locals {
  internal_svcs = {
    phi-service = 8001
    ai-gateway  = 8002
  }
  # Callers allowed to reach the internal services.
  callers         = { api = module.network.app_security_group_id, worker = module.network.worker_security_group_id }
  bedrock_actions = ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"]
}

variable "bedrock_model_arns" {
  type        = list(string)
  description = "Allowlisted Bedrock model ARNs the ai-gateway may invoke (SEC-AR-04)."
}
variable "phi_service_image" {
  type        = string
  description = "Full ECR image URI for the phi-service."
}
variable "ai_gateway_image" {
  type        = string
  description = "Full ECR image URI for the ai-gateway."
}

# Internal base URLs (no service discovery in this stack yet): supply the internal DNS name or NLB/Cloud Map
# address owners create for each service, e.g. http://phi-service.internal:8001.
variable "phi_service_url" {
  type        = string
  description = "Base URL the api uses to reach the phi-service (internal only)."
}
variable "ai_gateway_url" {
  type        = string
  description = "Base URL the worker uses to reach the ai-gateway (internal only)."
}
# Secrets Manager ARNs only; values are created out-of-band and never pass through Terraform.
variable "phi_service_secret_arn" {
  type        = string
  description = "Secret holding the shared service-token secret (PHI_SERVICE_SECRET) for api and phi-service."
}
variable "phi_kek_secret_arn" {
  type        = string
  description = "Secret holding PHI_KEK_B64 (base64 32-byte profile-key KEK) for phi-service."
}
variable "ai_gateway_secret_arn" {
  type        = string
  description = "Secret holding AI_GATEWAY_SERVICE_SECRET for worker and ai-gateway."
}

resource "aws_ecr_repository" "internal" {
  for_each             = local.internal_svcs
  name                 = "${local.name}/${each.key}"
  image_tag_mutability = "IMMUTABLE"
  image_scanning_configuration { scan_on_push = true }
  encryption_configuration {
    encryption_type = "KMS"
    kms_key         = aws_kms_key.data.arn
  }
  tags = local.tags
}

resource "aws_security_group" "internal" {
  for_each    = local.internal_svcs
  name_prefix = "${local.name}-${each.key}-"
  description = "${each.key}: internal only, reachable from api/worker"
  vpc_id      = module.network.vpc_id
  tags        = merge(local.tags, { Name = "${local.name}-${each.key}" })
  lifecycle { create_before_destroy = true }
}

locals {
  # svc/caller pairs, e.g. "phi-service|api"
  svc_callers = { for p in setproduct(keys(local.internal_svcs), keys(local.callers)) : "${p[0]}|${p[1]}" => { svc = p[0], caller = p[1] } }
}

# Only api/worker may reach the services, on their port only.
resource "aws_vpc_security_group_ingress_rule" "internal_from_caller" {
  description                  = "internal from caller"
  for_each                     = local.svc_callers
  security_group_id            = aws_security_group.internal[each.value.svc].id
  ip_protocol                  = "tcp"
  from_port                    = local.internal_svcs[each.value.svc]
  to_port                      = local.internal_svcs[each.value.svc]
  referenced_security_group_id = local.callers[each.value.caller]
}

resource "aws_vpc_security_group_egress_rule" "caller_to_internal" {
  description                  = "caller to internal"
  for_each                     = local.svc_callers
  security_group_id            = local.callers[each.value.caller]
  ip_protocol                  = "tcp"
  from_port                    = local.internal_svcs[each.value.svc]
  to_port                      = local.internal_svcs[each.value.svc]
  referenced_security_group_id = aws_security_group.internal[each.value.svc].id
}

# Internal services reach AWS APIs (Bedrock, KMS, ECR, logs) via VPC endpoints only.
resource "aws_vpc_security_group_egress_rule" "internal_https" {
  description       = "internal https"
  for_each          = aws_security_group.internal
  security_group_id = each.value.id
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
  cidr_ipv4         = "10.30.0.0/16"
}

resource "aws_vpc_security_group_ingress_rule" "vpce_from_internal" {
  description                  = "vpce from internal"
  for_each                     = aws_security_group.internal
  security_group_id            = module.network.vpce_security_group_id
  ip_protocol                  = "tcp"
  from_port                    = 443
  to_port                      = 443
  referenced_security_group_id = each.value.id
}

# SEC-AR-01 / ADR-0016: the PHI store has its own RDS and SG; only phi-service reaches it.
resource "aws_security_group" "phi_db" {
  name_prefix = "${local.name}-phi-db-"
  description = "PHI RDS: 5432 from phi-service only"
  vpc_id      = module.network.vpc_id
  tags        = merge(local.tags, { Name = "${local.name}-phi-db" })
  lifecycle { create_before_destroy = true }
}

resource "aws_vpc_security_group_ingress_rule" "db_from_phi" {
  description                  = "db from phi"
  security_group_id            = aws_security_group.phi_db.id
  ip_protocol                  = "tcp"
  from_port                    = 5432
  to_port                      = 5432
  referenced_security_group_id = aws_security_group.internal["phi-service"].id
}

resource "aws_vpc_security_group_egress_rule" "phi_to_db" {
  description                  = "phi to db"
  security_group_id            = aws_security_group.internal["phi-service"].id
  ip_protocol                  = "tcp"
  from_port                    = 5432
  to_port                      = 5432
  referenced_security_group_id = aws_security_group.phi_db.id
}

# phi-service: its own DB user and the PHI CMK only; no Bedrock.
data "aws_iam_policy_document" "phi_task" {
  statement {
    actions   = ["rds-db:connect"]
    resources = ["arn:aws:rds-db:ap-southeast-1:${data.aws_caller_identity.current.account_id}:dbuser:${module.rds_phi.resource_id}/medilens_phi"]
  }
  statement {
    actions   = ["kms:GenerateDataKey", "kms:Decrypt"]
    resources = [module.storage.kms_key_arns["phi"]]
  }
}

# ai-gateway: the only role allowed to invoke Bedrock, on allowlisted models.
data "aws_iam_policy_document" "ai_task" {
  statement {
    actions   = local.bedrock_actions
    resources = var.bedrock_model_arns
  }
}

# PHI RDS: encrypted with the PHI CMK, reachable only through aws_security_group.phi_db.
module "rds_phi" {
  source = "../../modules/rds-postgres"

  name               = "${local.name}-phi"
  subnet_ids         = module.network.worker_subnet_ids
  security_group_ids = [aws_security_group.phi_db.id]
  kms_key_arn        = module.storage.kms_key_arns["phi"]
  multi_az           = var.rds_multi_az
  instance_class     = var.rds_instance_class

  backup_retention_days = 35
  deletion_protection   = true
  tags                  = local.tags
}

module "phi_service" {
  source = "../../modules/ecs-service"

  name               = "${local.name}-phi-service"
  cluster_arn        = aws_ecs_cluster.this.arn
  image              = var.phi_service_image
  container_port     = local.internal_svcs["phi-service"]
  subnet_ids         = module.network.worker_subnet_ids
  security_group_ids = [aws_security_group.internal["phi-service"].id]
  task_policy_json   = data.aws_iam_policy_document.phi_task.json
  log_kms_key_arn    = aws_kms_key.data.arn
  log_retention_days = 365
  environment = {
    ENV     = "prod" # phi-service refuses to start without PHI_KEK_B64 unless ENV=local
    DB_HOST = split(":", module.rds_phi.endpoint)[0]
  }
  secrets = { PHI_SERVICE_SECRET = var.phi_service_secret_arn, PHI_KEK_B64 = var.phi_kek_secret_arn }
  tags    = local.tags
}

module "ai_gateway" {
  source = "../../modules/ecs-service"

  name               = "${local.name}-ai-gateway"
  cluster_arn        = aws_ecs_cluster.this.arn
  image              = var.ai_gateway_image
  container_port     = local.internal_svcs["ai-gateway"]
  subnet_ids         = module.network.worker_subnet_ids
  security_group_ids = [aws_security_group.internal["ai-gateway"].id]
  task_policy_json   = data.aws_iam_policy_document.ai_task.json
  log_kms_key_arn    = aws_kms_key.data.arn
  log_retention_days = 30 # SEC-AI-08: gateway logs hold redacted prompt/response, <= 30 d
  environment        = { ENV = "prod" }
  secrets            = { AI_GATEWAY_SERVICE_SECRET = var.ai_gateway_secret_arn }
  tags               = local.tags
}

# SEC-AR-04: explicit Deny wins over any Allow, so no role except ai-gateway can call Bedrock.
data "aws_iam_policy_document" "deny_bedrock" {
  statement {
    effect    = "Deny"
    actions   = ["bedrock:InvokeModel*"]
    resources = ["*"]
  }
}

resource "aws_iam_role_policy" "deny_bedrock" {
  for_each = { api = module.api.task_role_name, worker = module.worker.task_role_name, phi = module.phi_service.task_role_name }
  name     = "deny-bedrock-invoke"
  role     = each.value
  policy   = data.aws_iam_policy_document.deny_bedrock.json
}
