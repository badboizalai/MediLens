# AI cost dashboard + daily budget alarm (S17-T167) on the ai-gateway EMF namespace
# (apps/ai-gateway gateway.emit_metrics). Default off like the burn-rate alarms.
locals {
  ai_runbook          = "docs/runbooks/ai-cost-daily-budget.md"
  ai_failover_runbook = "docs/runbooks/ai-provider-fallback.md"
}

resource "aws_cloudwatch_metric_alarm" "ai_daily_budget" {
  count = var.enable_ai_cost_monitoring ? 1 : 0

  alarm_name          = "${var.name}-ai-daily-budget"
  alarm_description   = "AI spend over the last 24h above ${var.ai_daily_budget_usd} USD. Runbook: ${local.ai_runbook}"
  namespace           = "MediLens/AiGateway"
  metric_name         = "AiCostUsd"
  dimensions          = { Service = "ai-gateway" }
  statistic           = "Sum"
  period              = 86400
  evaluation_periods  = 1
  threshold           = var.ai_daily_budget_usd
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.alarms.arn]
  ok_actions          = [aws_sns_topic.alarms.arn]
  tags                = var.tags
}

# Cost guardrail early warning: slo-catalog says "alert at 80%" of the daily budget.
resource "aws_cloudwatch_metric_alarm" "ai_budget_warning" {
  count = var.enable_ai_cost_monitoring ? 1 : 0

  alarm_name          = "${var.name}-ai-budget-warning"
  alarm_description   = "AI spend over the last 24h above 80% of the ${var.ai_daily_budget_usd} USD daily budget (SLO AI cost guardrail). Runbook: ${local.ai_runbook}"
  namespace           = "MediLens/AiGateway"
  metric_name         = "AiCostUsd"
  dimensions          = { Service = "ai-gateway" }
  statistic           = "Sum"
  period              = 86400
  evaluation_periods  = 1
  threshold           = var.ai_daily_budget_usd * 0.8
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.alarms.arn]
  ok_actions          = [aws_sns_topic.alarms.arn]
  tags                = var.tags
}

# AI gateway availability: AiProviderFailure is 1 per failed provider attempt (error, timeout,
# circuit open) and 0 per success, so its Average is the failure ratio.
resource "aws_cloudwatch_metric_alarm" "ai_gateway_availability" {
  count = var.enable_ai_cost_monitoring ? 1 : 0

  alarm_name          = "${var.name}-ai-gateway-availability"
  alarm_description   = "AI gateway provider failure ratio above ${var.ai_gateway_failure_ratio_threshold * 100}% for 15 min (SLO AI Gateway availability). Runbook: ${local.ai_failover_runbook}"
  namespace           = "MediLens/AiGateway"
  metric_name         = "AiProviderFailure"
  dimensions          = { Service = "ai-gateway" }
  statistic           = "Average"
  period              = 300
  evaluation_periods  = 3
  datapoints_to_alarm = 3
  threshold           = var.ai_gateway_failure_ratio_threshold
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.alarms.arn]
  ok_actions          = [aws_sns_topic.alarms.arn]
  tags                = var.tags
}

resource "aws_cloudwatch_dashboard" "ai_cost" {
  count = var.enable_ai_cost_monitoring ? 1 : 0

  dashboard_name = "${var.name}-ai-cost"
  dashboard_body = jsonencode({
    widgets = [
      {
        type = "metric", x = 0, y = 0, width = 8, height = 6
        properties = {
          title       = "AI cost USD per day (budget ${var.ai_daily_budget_usd})", region = "ap-southeast-1", view = "timeSeries", period = 86400
          metrics     = [["MediLens/AiGateway", "AiCostUsd", "Service", "ai-gateway", { stat = "Sum" }]]
          annotations = { horizontal = [{ label = "daily budget", value = var.ai_daily_budget_usd }] }
        }
      },
      {
        type = "metric", x = 8, y = 0, width = 8, height = 6
        properties = {
          title   = "Cache hit rate", region = "ap-southeast-1", view = "timeSeries", period = 3600
          metrics = [["MediLens/AiGateway", "AiCacheHit", "Service", "ai-gateway", { stat = "Average" }]]
        }
      },
      {
        type = "metric", x = 16, y = 0, width = 8, height = 6
        properties = {
          title   = "Tier S to M escalation rate", region = "ap-southeast-1", view = "timeSeries", period = 3600
          metrics = [["MediLens/AiGateway", "AiEscalated", "Service", "ai-gateway", { stat = "Average" }]]
        }
      },
    ]
  })
}
