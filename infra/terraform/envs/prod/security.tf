# Edge protection and detective controls (S12-T115, plan D115).
module "edge_security" {
  source = "../../modules/edge-security"

  name        = local.name
  alb_arn     = module.alb.arn
  kms_key_arn = aws_kms_key.data.arn
  rate_limit  = var.waf_rate_limit

  log_retention_days    = 365
  config_retention_days = 2557 # ~7 years
  tags                  = local.tags
}

variable "waf_rate_limit" {
  type        = number
  default     = 2000
  description = "Max requests per IP per 5 minutes before the WAF rate rule blocks."
}
