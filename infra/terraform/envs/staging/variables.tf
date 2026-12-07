variable "api_image" {
  type        = string
  description = "Full ECR image URI (with tag or digest) for the api service."
}
variable "worker_image" {
  type        = string
  description = "Full ECR image URI (with tag or digest) for the worker service."
}
variable "certificate_arn" {
  type        = string
  description = "ACM certificate ARN for the ALB HTTPS listener."
}
variable "waf_web_acl_arn" {
  type        = string
  default     = null
  description = "WAFv2 web ACL ARN to associate with the ALB."
}
variable "rds_multi_az" {
  type    = bool
  default = false
}
variable "rds_phi_instance_class" {
  type        = string
  default     = "db.t4g.medium"
  description = "PHI RDS class. Smallest that supports Performance Insights (module keeps it on); prod uses db.r6g.large."
}
variable "kms_admin_role_arns" {
  type        = list(string)
  description = "Roles that administer (not use) the storage CMKs; the keys have no account-root statement."
}

variable "ses_source_arn" {
  type        = string
  default     = ""
  description = "Verified SES identity ARN for Cognito takeover-risk emails (SEC-ID-08). Empty skips the risk configuration."
}
