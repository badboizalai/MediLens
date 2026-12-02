variable "name" { type = string }
variable "alb_arn" {
  type        = string
  description = "ARN of the regional ALB the web ACL protects."
}
variable "kms_key_arn" {
  type        = string
  description = "CMK for the WAF log group; its policy must allow the CloudWatch Logs service."
}
variable "rate_limit" {
  type        = number
  default     = 2000
  description = "Max requests per source IP in a 5-minute window before the rate rule blocks."
}
variable "log_retention_days" {
  type    = number
  default = 90
}
variable "config_retention_days" {
  type        = number
  default     = 365
  description = "Days before AWS Config snapshots in the delivery bucket expire."
}
variable "tags" {
  type    = map(string)
  default = {}
}
