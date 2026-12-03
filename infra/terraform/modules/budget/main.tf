resource "aws_budgets_budget" "monthly" {
  name         = "${var.name}-monthly"
  budget_type  = "COST"
  limit_amount = tostring(var.monthly_limit_usd)
  limit_unit   = "USD"
  time_unit    = "MONTHLY"
  tags         = var.tags

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 80
    threshold_type             = "PERCENTAGE"
    notification_type          = "ACTUAL"
    subscriber_email_addresses = var.alert_emails
    subscriber_sns_topic_arns  = var.alert_sns_topic_arn == null ? [] : [var.alert_sns_topic_arn]
  }

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 100
    threshold_type             = "PERCENTAGE"
    notification_type          = "FORECASTED"
    subscriber_email_addresses = var.alert_emails
    subscriber_sns_topic_arns  = var.alert_sns_topic_arn == null ? [] : [var.alert_sns_topic_arn]
  }

  lifecycle {
    precondition {
      condition     = length(var.alert_emails) > 0 || var.alert_sns_topic_arn != null
      error_message = "Set alert_emails or alert_sns_topic_arn; a budget without subscribers alerts nobody."
    }
  }
}
