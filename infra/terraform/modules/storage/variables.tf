variable "name" {
  description = "Name prefix, e.g. medilens-dev."
  type        = string
}

variable "tags" {
  description = "Tags applied to all resources."
  type        = map(string)
  default     = {}
}

variable "kms_admin_role_arns" {
  description = "Roles that may administer (not use) the CMKs. Required: keys have no account-root statement."
  type        = list(string)
  validation {
    condition     = length(var.kms_admin_role_arns) > 0
    error_message = "At least one KMS admin role is required."
  }
}

variable "quarantine_role_arns" {
  description = "Roles that may write/read the quarantine bucket and use its key (e.g. presign/upload role, scan worker)."
  type        = list(string)
  default     = []
}

variable "phi_role_arns" {
  description = "Roles that may use the PHI store key: the phi-service task role ONLY (SEC-AR-01, ADR-0016)."
  type        = list(string)
  default     = []
}

variable "phi_docs_role_arns" {
  description = "Roles that may use the key of the phi documents bucket (api and worker task roles). Not the PHI store key."
  type        = list(string)
  default     = []
}

variable "assets_role_arns" {
  description = "Roles that may use the assets key."
  type        = list(string)
  default     = []
}

variable "quarantine_expiration_days" {
  description = "Quarantine objects (and noncurrent versions) expire after N days."
  type        = number
  default     = 7
}

variable "log_retention_days" {
  description = "Access-log retention in days."
  type        = number
  default     = 365
}

variable "enable_malware_protection" {
  description = "GuardDuty Malware Protection for S3 on quarantine. VERIFY aws_guardduty_malware_protection_plan exists in the pinned provider (added in 5.7x) and the service in ap-southeast-1."
  type        = bool
  default     = true
}

variable "scan_result_queue_arn" {
  description = "PLACEHOLDER: SQS queue ARN receiving scan results. The queue policy must allow events.amazonaws.com SendMessage from the rule ARN (output scan_result_rule_arn)."
  type        = string
}

variable "audit_role_arns" {
  description = "Roles that may use the audit anchor key (the audit integrity job's task role)."
  type        = list(string)
  default     = []
}

variable "audit_anchor_retention_days" {
  description = "COMPLIANCE-mode Object Lock retention for daily audit anchors. Cannot be shortened for written objects. Must cover the 3-year audit retention rule (SEC-LG-01)."
  type        = number
  default     = 1096 # 3 years + 1 day leap-year headroom
  validation {
    condition     = var.audit_anchor_retention_days >= 1095
    error_message = "audit_anchor_retention_days must be >= 1095 (3 years, SEC-LG-01)."
  }
}
