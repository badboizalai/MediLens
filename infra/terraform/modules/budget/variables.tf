variable "name" { type = string }
variable "tags" { type = map(string) }
variable "monthly_limit_usd" {
  type        = number
  description = "Monthly cost budget in USD."
}
variable "alert_emails" {
  type        = list(string)
  default     = []
  description = "Notification emails (Budgets needs no subscription confirmation)."
}
variable "alert_sns_topic_arn" {
  type        = string
  default     = null
  description = "Optional SNS topic. Its policy (and CMK, if encrypted) must allow budgets.amazonaws.com to publish."
}
