locals {
  tags = {
    project       = "medilens"
    env           = "prod"
    owner         = "platform"
    "cost-center" = "medilens-prod"
    managed_by    = "terraform"
  }
  name = "medilens-prod"
}

data "aws_caller_identity" "current" {}

resource "aws_kms_key" "data" {
  description             = "${local.name} data (RDS, SQS, logs)"
  enable_key_rotation     = true
  deletion_window_in_days = 30
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "AccountAdmin"
        Effect    = "Allow"
        Principal = { AWS = "arn:aws:iam::${data.aws_caller_identity.current.account_id}:root" }
        Action    = "kms:*"
        Resource  = "*"
      },
      {
        Sid       = "CloudWatchLogs"
        Effect    = "Allow"
        Principal = { Service = "logs.ap-southeast-1.amazonaws.com" }
        Action    = ["kms:Encrypt*", "kms:Decrypt*", "kms:ReEncrypt*", "kms:GenerateDataKey*", "kms:Describe*"]
        Resource  = "*"
      }
    ]
  })
  tags = local.tags
}

resource "aws_ecr_repository" "svc" {
  for_each             = toset(["api", "worker"])
  name                 = "${local.name}/${each.key}"
  image_tag_mutability = "IMMUTABLE"
  image_scanning_configuration { scan_on_push = true }
  encryption_configuration {
    encryption_type = "KMS"
    kms_key         = aws_kms_key.data.arn
  }
  tags = local.tags
}

resource "aws_ecs_cluster" "this" {
  name = local.name
  setting {
    name  = "containerInsights"
    value = "enabled"
  }
  tags = local.tags
}

# ---------- Security groups (rules the network module leaves to the env) ----------
resource "aws_security_group" "alb" {
  name_prefix = "${local.name}-alb-"
  description = "Public ALB: 443/80 in, app out"
  vpc_id      = module.network.vpc_id
  tags        = merge(local.tags, { Name = "${local.name}-alb" })
  lifecycle { create_before_destroy = true }
}

resource "aws_security_group" "db" {
  name_prefix = "${local.name}-db-"
  description = "App RDS (no PHI store): 5432 from app and worker only"
  vpc_id      = module.network.vpc_id
  tags        = merge(local.tags, { Name = "${local.name}-db" })
  lifecycle { create_before_destroy = true }
}

resource "aws_vpc_security_group_ingress_rule" "alb_https" {
  description       = "alb https"
  security_group_id = aws_security_group.alb.id
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
  cidr_ipv4         = "0.0.0.0/0"
}

resource "aws_vpc_security_group_ingress_rule" "alb_http" {
  #checkov:skip=CKV_AWS_260:Accepted: port 80 on the public ALB only serves a 301 redirect to 443.
  description       = "alb http"
  security_group_id = aws_security_group.alb.id
  ip_protocol       = "tcp"
  from_port         = 80
  to_port           = 80
  cidr_ipv4         = "0.0.0.0/0" # redirect-only listener
}

resource "aws_vpc_security_group_egress_rule" "alb_to_app" {
  description                  = "alb to app"
  security_group_id            = aws_security_group.alb.id
  ip_protocol                  = "tcp"
  from_port                    = 8000
  to_port                      = 8000
  referenced_security_group_id = module.network.app_security_group_id
}

resource "aws_vpc_security_group_ingress_rule" "app_from_alb" {
  description                  = "app from alb"
  security_group_id            = module.network.app_security_group_id
  ip_protocol                  = "tcp"
  from_port                    = 8000
  to_port                      = 8000
  referenced_security_group_id = aws_security_group.alb.id
}

resource "aws_vpc_security_group_ingress_rule" "db_from_client" {
  description                  = "db from client"
  for_each                     = { app = module.network.app_security_group_id, worker = module.network.worker_security_group_id }
  security_group_id            = aws_security_group.db.id
  ip_protocol                  = "tcp"
  from_port                    = 5432
  to_port                      = 5432
  referenced_security_group_id = each.value
}

resource "aws_vpc_security_group_egress_rule" "client_to_db" {
  description                  = "client to db"
  for_each                     = { app = module.network.app_security_group_id, worker = module.network.worker_security_group_id }
  security_group_id            = each.value
  ip_protocol                  = "tcp"
  from_port                    = 5432
  to_port                      = 5432
  referenced_security_group_id = aws_security_group.db.id
}

resource "aws_vpc_security_group_egress_rule" "client_https" {
  description       = "client https"
  for_each          = { app = module.network.app_security_group_id }
  security_group_id = each.value
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
  cidr_ipv4         = "10.30.0.0/16" # VPC endpoints only (no internet from tasks)
}

# ---------- Data plane ----------
module "rds" {
  source = "../../modules/rds-postgres"

  name               = local.name
  subnet_ids         = module.network.worker_subnet_ids
  security_group_ids = [aws_security_group.db.id]
  kms_key_arn        = aws_kms_key.data.arn
  multi_az           = var.rds_multi_az
  instance_class     = var.rds_instance_class

  backup_retention_days = 35
  deletion_protection   = true
  tags                  = local.tags
}

module "jobs_queue" {
  source = "../../modules/sqs"

  name        = "${local.name}-jobs"
  kms_key_arn = aws_kms_key.data.arn
  tags        = local.tags
}

# ADR-0005: worker -> API status/result events (ids only, no PHI in messages).
module "api_events_queue" {
  source = "../../modules/sqs"

  name        = "${local.name}-api-events"
  kms_key_arn = aws_kms_key.data.arn
  tags        = local.tags
}

module "alb" {
  source = "../../modules/alb"

  name               = local.name
  vpc_id             = module.network.vpc_id
  subnet_ids         = module.network.public_subnet_ids
  security_group_ids = [aws_security_group.alb.id]
  certificate_arn    = var.certificate_arn
  blue_green         = true
  # WAF is associated ONLY by module.edge_security (single path, #149); do not pass waf_web_acl_arn here.
  tags = local.tags
}

# ---------- Services ----------
locals {
  dsr_phi_prefixes = ["raw", "pre", "ocr", "extractions", "retake", "ct"] # keep in sync with dsr.py _PER_DOC_PREFIXES
}

data "aws_iam_policy_document" "api_task" {
  # SEC-ID-07: sign out all devices; exactly this action on this pool.
  statement {
    actions   = ["cognito-idp:AdminUserGlobalSignOut"]
    resources = [module.identity.user_pool_arn]
  }
  statement {
    actions   = ["sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:ChangeMessageVisibility", "sqs:GetQueueAttributes"]
    resources = [module.api_events_queue.queue_arn]
  }
  statement {
    actions   = ["s3:PutObject", "s3:GetObject", "s3:DeleteObject", "s3:DeleteObjectVersion", "s3:AbortMultipartUpload"]
    resources = ["${local.quarantine_arn}/quarantine/*"]
  }
  # DSR erase (R14-03): the buckets are versioned, so erase lists and deletes every version and
  # delete marker per user-data prefix, and aborts open multipart uploads. No KMS change needed.
  statement {
    actions   = ["s3:DeleteObject", "s3:DeleteObjectVersion", "s3:AbortMultipartUpload"]
    resources = [for p in local.dsr_phi_prefixes : "${local.phi_arn}/${p}/*"]
  }
  statement {
    actions   = ["s3:ListBucket", "s3:ListBucketVersions"]
    resources = [local.quarantine_arn]
    condition {
      test     = "StringLike"
      variable = "s3:prefix"
      values   = ["quarantine/*"]
    }
  }
  statement {
    actions   = ["s3:ListBucket", "s3:ListBucketVersions"]
    resources = [local.phi_arn]
    condition {
      test     = "StringLike"
      variable = "s3:prefix"
      values   = [for p in local.dsr_phi_prefixes : "${p}/*"]
    }
  }
  # shortcut: ListBucketMultipartUploads has no s3:prefix condition key, so bucket-wide; narrow if S3 adds one.
  statement {
    actions   = ["s3:ListBucketMultipartUploads"]
    resources = [local.quarantine_arn, local.phi_arn]
  }
  statement {
    actions   = ["s3:GetObject"]
    resources = ["${local.phi_arn}/extractions/*"]
  }
  statement {
    actions   = ["kms:GenerateDataKey", "kms:Decrypt"]
    resources = [module.storage.kms_key_arns["quarantine"], module.storage.kms_key_arns["phi_docs"]]
  }
  statement {
    actions   = ["sqs:SendMessage", "sqs:GetQueueAttributes"]
    resources = [module.jobs_queue.queue_arn]
  }
  statement {
    actions   = ["rds-db:connect"]
    resources = ["arn:aws:rds-db:ap-southeast-1:${data.aws_caller_identity.current.account_id}:dbuser:${module.rds.resource_id}/medilens_app"]
  }
  statement {
    actions   = ["kms:GenerateDataKey", "kms:Decrypt"]
    resources = [aws_kms_key.data.arn]
  }
}

data "aws_iam_policy_document" "worker_task" {
  statement {
    actions   = ["sqs:SendMessage"]
    resources = [module.api_events_queue.queue_arn]
  }
  statement {
    actions   = ["s3:GetObject", "s3:GetObjectTagging"]
    resources = ["${local.quarantine_arn}/quarantine/*"]
  }
  statement {
    actions   = ["s3:PutObject", "s3:GetObject"]
    resources = [for p in ["raw", "pre", "ocr"] : "${local.phi_arn}/${p}/*"]
  }
  statement {
    actions   = ["s3:ListBucket"]
    resources = [local.phi_arn]
    condition {
      test     = "StringLike"
      variable = "s3:prefix"
      values   = [for p in ["raw", "pre", "ocr"] : "${p}/*"]
    }
  }
  statement {
    actions   = ["s3:PutObject"]
    resources = ["${local.phi_arn}/extractions/*"]
  }
  statement {
    actions   = ["kms:GenerateDataKey", "kms:Decrypt"]
    resources = [module.storage.kms_key_arns["quarantine"], module.storage.kms_key_arns["phi_docs"]]
  }
  statement {
    actions   = ["sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:ChangeMessageVisibility", "sqs:GetQueueAttributes"]
    resources = [module.jobs_queue.queue_arn]
  }
  statement {
    actions   = ["rds-db:connect"]
    resources = ["arn:aws:rds-db:ap-southeast-1:${data.aws_caller_identity.current.account_id}:dbuser:${module.rds.resource_id}/medilens_worker"]
  }
  statement {
    actions   = ["kms:GenerateDataKey", "kms:Decrypt"]
    resources = [aws_kms_key.data.arn]
  }
}

module "api" {
  source = "../../modules/ecs-service"

  name               = "${local.name}-api"
  cluster_arn        = aws_ecs_cluster.this.arn
  image              = var.api_image
  container_port     = 8000
  subnet_ids         = module.network.app_subnet_ids
  security_group_ids = [module.network.app_security_group_id]
  target_group_arn   = module.alb.target_group_arn

  deployment_controller = "CODE_DEPLOY" # blue/green, see bluegreen.tf
  task_policy_json      = data.aws_iam_policy_document.api_task.json
  log_kms_key_arn       = aws_kms_key.data.arn
  desired_count         = 3
  min_capacity          = 3
  max_capacity          = 12
  log_retention_days    = 365
  environment = {
    ENV                  = "prod" # read by api settings; non-local enables the fail-fast checks
    DB_HOST              = split(":", module.rds.endpoint)[0]
    WORKER_QUEUE_URL     = module.jobs_queue.queue_url
    API_EVENTS_QUEUE_URL = module.api_events_queue.queue_url
    MEDILENS_S3_BUCKET   = module.storage.bucket_names["quarantine"]
    # Result bucket for extractions/* (ADR-0005).
    EXTRACTION_RESULTS_BUCKET  = module.storage.bucket_names["phi"]
    MEDILENS_OIDC_ISSUER       = module.identity.issuer_url
    MEDILENS_OIDC_USER_POOL_ID = module.identity.user_pool_id
    MEDILENS_OIDC_CLIENT_IDS   = jsonencode([module.identity.client_id])
    MEDILENS_OIDC_JWKS_URL     = "${module.identity.issuer_url}/.well-known/jwks.json"
    PHI_SERVICE_URL            = var.phi_service_url
    # R17-19: shared state; per-process memory would miss a revoke or a rate hit on another task.
    MEDILENS_OIDC_REVOCATION_BACKEND = "redis"
    RATE_LIMIT_BACKEND               = "redis"
  }
  # The code has no RDS IAM-auth token flow (core/db.py reads DATABASE_URL), so the login URL comes from Secrets Manager.
  secrets = {
    PHI_SERVICE_SECRET = var.phi_service_secret_arn
    DATABASE_URL       = var.api_database_url_secret_arn
    REDIS_URL          = var.redis_url_secret_arn
  }
  tags = local.tags
}

module "worker" {
  source = "../../modules/ecs-service"

  name               = "${local.name}-worker"
  cluster_arn        = aws_ecs_cluster.this.arn
  image              = var.worker_image
  subnet_ids         = module.network.worker_subnet_ids
  security_group_ids = [module.network.worker_security_group_id]
  task_policy_json   = data.aws_iam_policy_document.worker_task.json
  log_retention_days = 365
  log_kms_key_arn    = aws_kms_key.data.arn
  environment = {
    ENV                  = "prod"
    DB_HOST              = split(":", module.rds.endpoint)[0]
    WORKER_QUEUE_URL     = module.jobs_queue.queue_url
    API_EVENTS_QUEUE_URL = module.api_events_queue.queue_url
    WORKER_RAW_BUCKET    = module.storage.bucket_names["quarantine"]
    WORKER_PAGES_BUCKET  = module.storage.bucket_names["phi"]
    # F1: never promote an upload without a clean GuardDuty verdict.
    WORKER_REQUIRE_MALWARE_SCAN = "true"
    EXTRACTION_RESULTS_BUCKET   = module.storage.bucket_names["phi"]
    DOCS_KMS_KEY_ID             = module.storage.kms_key_arns["phi_docs"]
    AI_GATEWAY_URL              = var.ai_gateway_url
    WORKER_TENANT_ID            = "medilens-prod"
  }
  # The worker reads WORKER_DATABASE_URL (apps/worker storage), not DB_HOST.
  secrets = {
    AI_GATEWAY_SERVICE_SECRET = var.ai_gateway_secret_arn
    WORKER_DATABASE_URL       = var.worker_database_url_secret_arn
  }
  tags = local.tags
}

variable "audit_integrity_database_url_secret_arn" {
  type        = string
  description = "Secret holding DATABASE_URL (SQLAlchemy URL, read-only app_ro login) for the audit-integrity job."
}
variable "api_database_url_secret_arn" {
  type        = string
  description = "Secret holding DATABASE_URL (SQLAlchemy URL, medilens_app login) for the api."
}
variable "worker_database_url_secret_arn" {
  type        = string
  description = "Secret holding WORKER_DATABASE_URL (medilens_worker login) for the worker."
}
