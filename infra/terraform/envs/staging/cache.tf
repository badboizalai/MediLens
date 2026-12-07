# R17-19: Redis for shared rate limits (RATE_LIMIT_BACKEND) and OIDC revocation (SEC-ID-07) once >1 API task.
# COSTS MONEY once applied (owner decision to apply). Smallest node size; only the app SG may connect.
variable "redis_auth_token_secret_arn" {
  type        = string
  description = "Secret holding the Redis AUTH token (ElastiCache needs the value at create time, so it also lands in encrypted state)."
}
variable "redis_url_secret_arn" {
  type        = string
  description = "Secret holding REDIS_URL (rediss://:<token>@<primary endpoint>:6379/0), created out-of-band after the first apply."
}

data "aws_secretsmanager_secret_version" "redis_auth" {
  secret_id = var.redis_auth_token_secret_arn
}

resource "aws_security_group" "cache" {
  name_prefix = "${local.name}-cache-"
  description = "Redis: 6379 from the API only"
  vpc_id      = module.network.vpc_id
  tags        = merge(local.tags, { Name = "${local.name}-cache" })
  lifecycle { create_before_destroy = true }
}

resource "aws_vpc_security_group_ingress_rule" "cache_from_app" {
  description                  = "redis from app"
  security_group_id            = aws_security_group.cache.id
  ip_protocol                  = "tcp"
  from_port                    = 6379
  to_port                      = 6379
  referenced_security_group_id = module.network.app_security_group_id
}

resource "aws_vpc_security_group_egress_rule" "app_to_cache" {
  description                  = "app to redis"
  security_group_id            = module.network.app_security_group_id
  ip_protocol                  = "tcp"
  from_port                    = 6379
  to_port                      = 6379
  referenced_security_group_id = aws_security_group.cache.id
}

resource "aws_elasticache_subnet_group" "cache" {
  name       = "${local.name}-cache"
  subnet_ids = module.network.worker_subnet_ids
  tags       = local.tags
}

resource "aws_elasticache_replication_group" "cache" {
  replication_group_id       = "${local.name}-cache"
  description                = "${local.name} rate limits and OIDC revocation"
  engine                     = "redis"
  node_type                  = "cache.t4g.micro"
  num_cache_clusters         = 1
  automatic_failover_enabled = false
  multi_az_enabled           = false
  subnet_group_name          = aws_elasticache_subnet_group.cache.name
  security_group_ids         = [aws_security_group.cache.id]
  at_rest_encryption_enabled = true
  kms_key_id                 = aws_kms_key.data.arn
  transit_encryption_enabled = true
  auth_token                 = data.aws_secretsmanager_secret_version.redis_auth.secret_string
  tags                       = local.tags
}
