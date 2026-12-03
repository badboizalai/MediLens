variable "monthly_budget_usd" {
  type        = number
  default     = 100
  description = "Monthly AWS cost budget (USD). Default: plan s12.2 ceiling (cloud <=50 + LLM <=30 + hosting/email headroom)."
}

# Emails only: the alarms topic's CMK/policy do not allow budgets.amazonaws.com (follow-up to wire the topic).
module "budget" {
  source = "../../modules/budget"

  name              = local.name
  tags              = local.tags
  monthly_limit_usd = var.monthly_budget_usd
  alert_emails      = var.alert_email == null ? [] : [var.alert_email]
}
