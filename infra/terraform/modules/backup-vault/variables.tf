variable "name" {
  type        = string
  description = "Backup vault name."
}

variable "kms_key_arn" {
  type        = string
  description = "Customer-managed KMS key in this (vault) account; its key policy must let the source accounts' backup service use it for copies."
}

variable "source_account_ids" {
  type        = list(string)
  description = "12-digit AWS account ids allowed to copy recovery points INTO this vault. Owner decision; no default."

  validation {
    condition     = length(var.source_account_ids) > 0 && alltrue([for id in var.source_account_ids : can(regex("^[0-9]{12}$", id))])
    error_message = "source_account_ids must be non-empty and every entry a 12-digit account id."
  }
}

variable "break_glass_role_arn" {
  type        = string
  default     = null
  description = "Only principal (besides the vault account root user) exempt from the delete/lifecycle/policy-change deny. Null = root user only. Later policy changes must run as the vault-account root user or this role (e.g. pass the CI deploy role here), because everyone else is denied."

  validation {
    condition     = var.break_glass_role_arn == null || can(regex("^arn:aws:iam::[0-9]{12}:role/.+$", var.break_glass_role_arn))
    error_message = "break_glass_role_arn must be an IAM role ARN or null."
  }
}

variable "tags" {
  type = map(string)
}
