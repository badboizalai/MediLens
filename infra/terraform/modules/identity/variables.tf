variable "name" { type = string }
variable "callback_urls" {
  type        = list(string)
  description = "OIDC redirect URIs (Auth.js: <web-origin>/api/auth/callback/oidc)."
}
variable "logout_urls" { type = list(string) }
variable "mfa_configuration" {
  type        = string
  default     = "ON"
  description = "ON satisfies SEC-ID-03 for every role; OPTIONAL cannot enforce per-role and needs app-side enforcement."
  validation {
    condition     = contains(["ON", "OPTIONAL"], var.mfa_configuration)
    error_message = "mfa_configuration must be ON or OPTIONAL."
  }
}
variable "deletion_protection" {
  type    = bool
  default = true
}
variable "tags" {
  type    = map(string)
  default = {}
}
variable "ses_source_arn" {
  type        = string
  default     = ""
  description = "Verified SES identity ARN used to email takeover-risk alerts (SEC-ID-08). Empty (default) skips the risk configuration, so envs without an SES identity still apply."
}
variable "risk_email_from" {
  type        = string
  default     = null
  description = "From address for risk alerts; must belong to the verified SES identity. Null uses the SES default."
}
