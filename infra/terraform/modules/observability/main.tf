data "aws_caller_identity" "current" {}

locals {
  # ARN suffixes are what CloudWatch dimensions need; derive them from ARNs the env already has.
  alb_suffix = regex("loadbalancer/(.+)$", var.alb_arn)[0]
  tg_suffix  = regex("(targetgroup/.+)$", var.target_group_arn)[0]
  queue_name = {
    jobs       = split(":", var.jobs_queue_arn)[5]
    jobs_dlq   = split(":", var.jobs_dlq_arn)[5]
    events     = split(":", var.api_events_queue_arn)[5]
    events_dlq = split(":", var.api_events_dlq_arn)[5]
  }

  alb_dims = { LoadBalancer = local.alb_suffix }
  rds_dims = { DBInstanceIdentifier = var.rds_identifier }

  # Key = alarm suffix. `runbook` must exist (tools/check_runbooks.py).
  # Alarms with `expr` use metric math over `metrics`; the others alarm on their single metric.
  alarms = {
    alb-5xx-rate = {
      runbook = "docs/runbooks/alb-5xx-rate.md"
      summary = "ALB target 5xx rate above 2% for 5 min (SLO api-availability, NFR-01)"
      expr    = "IF(req > 0, 100 * FILL(err, 0) / req, 0)"
      metrics = {
        err = { ns = "AWS/ApplicationELB", name = "HTTPCode_Target_5XX_Count", stat = "Sum", dims = local.alb_dims }
        req = { ns = "AWS/ApplicationELB", name = "RequestCount", stat = "Sum", dims = local.alb_dims }
      }
      op = "GreaterThanThreshold", threshold = 2, period = 60, eval = 5, missing = "notBreaching"
    }
    alb-latency-p95 = {
      runbook = "docs/runbooks/alb-latency-p95.md"
      summary = "ALB target response time p95 above threshold for 10 min (SLO api-latency, NFR-02)"
      metrics = { m = { ns = "AWS/ApplicationELB", name = "TargetResponseTime", stat = "p95", dims = local.alb_dims } }
      op      = "GreaterThanThreshold", threshold = var.latency_p95_threshold_seconds, period = 300, eval = 2, missing = "notBreaching"
    }
    alb-unhealthy-targets = {
      runbook = "docs/runbooks/alb-unhealthy-targets.md"
      summary = "No healthy API targets behind the ALB for 2 min (SLO api-availability, NFR-01)"
      metrics = { m = { ns = "AWS/ApplicationELB", name = "HealthyHostCount", stat = "Minimum", dims = { LoadBalancer = local.alb_suffix, TargetGroup = local.tg_suffix } } }
      op      = "LessThanThreshold", threshold = 1, period = 60, eval = 2, missing = "breaching"
    }
    ecs-api-running-below-desired = {
      runbook = "docs/runbooks/ecs-running-below-desired.md"
      summary = "ECS api service running tasks below desired for 5 min (NFR-01)"
      expr    = "desired - running"
      metrics = {
        running = { ns = "ECS/ContainerInsights", name = "RunningTaskCount", stat = "Minimum", dims = { ClusterName = var.cluster_name, ServiceName = var.api_service_name } }
        desired = { ns = "ECS/ContainerInsights", name = "DesiredTaskCount", stat = "Maximum", dims = { ClusterName = var.cluster_name, ServiceName = var.api_service_name } }
      }
      op = "GreaterThanThreshold", threshold = 0, period = 60, eval = 5, missing = "breaching"
    }
    ecs-worker-running-below-desired = {
      runbook = "docs/runbooks/ecs-running-below-desired.md"
      summary = "ECS worker service running tasks below desired for 5 min (NFR-04)"
      expr    = "desired - running"
      metrics = {
        running = { ns = "ECS/ContainerInsights", name = "RunningTaskCount", stat = "Minimum", dims = { ClusterName = var.cluster_name, ServiceName = var.worker_service_name } }
        desired = { ns = "ECS/ContainerInsights", name = "DesiredTaskCount", stat = "Maximum", dims = { ClusterName = var.cluster_name, ServiceName = var.worker_service_name } }
      }
      op = "GreaterThanThreshold", threshold = 0, period = 60, eval = 5, missing = "breaching"
    }
    jobs-dlq-not-empty = {
      runbook = "docs/runbooks/dlq-not-empty.md"
      summary = "Jobs DLQ has messages: documents failed processing (NFR-04, NFR-06)"
      metrics = { m = { ns = "AWS/SQS", name = "ApproximateNumberOfMessagesVisible", stat = "Maximum", dims = { QueueName = local.queue_name.jobs_dlq } } }
      op      = "GreaterThanThreshold", threshold = 0, period = 60, eval = 1, missing = "notBreaching"
    }
    api-events-dlq-not-empty = {
      runbook = "docs/runbooks/dlq-not-empty.md"
      summary = "API events DLQ has messages: worker results not applied (NFR-04, NFR-06)"
      metrics = { m = { ns = "AWS/SQS", name = "ApproximateNumberOfMessagesVisible", stat = "Maximum", dims = { QueueName = local.queue_name.events_dlq } } }
      op      = "GreaterThanThreshold", threshold = 0, period = 60, eval = 1, missing = "notBreaching"
    }
    jobs-queue-oldest-message-age = {
      runbook = "docs/runbooks/queue-oldest-message-age.md"
      summary = "Oldest job waiting longer than threshold: pipeline latency at risk (SLO document-processing, NFR-04)"
      metrics = { m = { ns = "AWS/SQS", name = "ApproximateAgeOfOldestMessage", stat = "Maximum", dims = { QueueName = local.queue_name.jobs } } }
      op      = "GreaterThanThreshold", threshold = var.jobs_queue_age_threshold_seconds, period = 60, eval = 3, missing = "notBreaching"
    }
    rds-cpu-high = {
      runbook = "docs/runbooks/rds-cpu-high.md"
      summary = "RDS CPU above 80% for 15 min (NFR-02)"
      metrics = { m = { ns = "AWS/RDS", name = "CPUUtilization", stat = "Average", dims = local.rds_dims } }
      op      = "GreaterThanThreshold", threshold = 80, period = 300, eval = 3, missing = "missing"
    }
    rds-free-storage-low = {
      runbook = "docs/runbooks/rds-free-storage-low.md"
      summary = "RDS free storage below threshold (NFR-06, NFR-07)"
      metrics = { m = { ns = "AWS/RDS", name = "FreeStorageSpace", stat = "Minimum", dims = local.rds_dims } }
      op      = "LessThanThreshold", threshold = var.rds_free_storage_threshold_bytes, period = 300, eval = 1, missing = "missing"
    }
  }
}

# ---------- Notifications ----------
resource "aws_kms_key" "sns" {
  description         = "${var.name} alarm topic"
  enable_key_rotation = true
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "AccountAdmin"
        Effect    = "Allow"
        Principal = { AWS = "arn:aws:iam::${data.aws_caller_identity.current.account_id}:root" }
        Action    = "kms:*"
        Resource  = "*"
      },
      {
        Sid       = "CloudWatchAlarmsPublish"
        Effect    = "Allow"
        Principal = { Service = "cloudwatch.amazonaws.com" }
        Action    = ["kms:Decrypt", "kms:GenerateDataKey*"]
        Resource  = "*"
      }
    ]
  })
  tags = var.tags
}

resource "aws_sns_topic" "alarms" {
  name              = "${var.name}-alarms"
  kms_master_key_id = aws_kms_key.sns.arn
  tags              = var.tags
}

resource "aws_sns_topic_subscription" "email" {
  count     = var.alert_email == null ? 0 : 1
  topic_arn = aws_sns_topic.alarms.arn
  protocol  = "email"
  endpoint  = var.alert_email
}

# ---------- Alarms ----------
resource "aws_cloudwatch_metric_alarm" "this" {
  for_each = local.alarms

  alarm_name          = "${var.name}-${each.key}"
  alarm_description   = "${each.value.summary}. Runbook: ${each.value.runbook}"
  comparison_operator = each.value.op
  threshold           = each.value.threshold
  evaluation_periods  = each.value.eval
  datapoints_to_alarm = each.value.eval
  treat_missing_data  = each.value.missing
  alarm_actions       = [aws_sns_topic.alarms.arn]
  ok_actions          = [aws_sns_topic.alarms.arn]
  tags                = var.tags

  # Single-metric alarms
  namespace          = try(each.value.expr, null) == null ? values(each.value.metrics)[0].ns : null
  metric_name        = try(each.value.expr, null) == null ? values(each.value.metrics)[0].name : null
  dimensions         = try(each.value.expr, null) == null ? values(each.value.metrics)[0].dims : null
  period             = try(each.value.expr, null) == null ? each.value.period : null
  statistic          = try(each.value.expr, null) == null && values(each.value.metrics)[0].stat != "p95" ? values(each.value.metrics)[0].stat : null
  extended_statistic = try(each.value.expr, null) == null && values(each.value.metrics)[0].stat == "p95" ? "p95" : null

  # Metric-math alarms
  dynamic "metric_query" {
    for_each = try(each.value.expr, null) == null ? {} : each.value.metrics
    content {
      id = metric_query.key
      metric {
        namespace   = metric_query.value.ns
        metric_name = metric_query.value.name
        period      = each.value.period
        stat        = metric_query.value.stat
        dimensions  = metric_query.value.dims
      }
    }
  }
  dynamic "metric_query" {
    for_each = try(each.value.expr, null) == null ? [] : [each.value.expr]
    content {
      id          = "e1"
      expression  = metric_query.value
      label       = each.key
      return_data = true
    }
  }
}

# ---------- Dashboard ----------
locals {
  region = "ap-southeast-1"
  widgets = [
    {
      type       = "alarm", x = 0, y = 0, width = 24, height = 3
      properties = { title = "Alarms", alarms = [for a in aws_cloudwatch_metric_alarm.this : a.arn] }
    },
    {
      type = "metric", x = 0, y = 3, width = 8, height = 6
      properties = {
        title = "ALB requests and target 5xx", region = local.region, view = "timeSeries", period = 60
        metrics = [
          ["AWS/ApplicationELB", "RequestCount", "LoadBalancer", local.alb_suffix, { stat = "Sum" }],
          [".", "HTTPCode_Target_5XX_Count", ".", ".", { stat = "Sum" }],
        ]
      }
    },
    {
      type = "metric", x = 8, y = 3, width = 8, height = 6
      properties = {
        title   = "ALB target response time p95 (s)", region = local.region, view = "timeSeries", period = 300
        metrics = [["AWS/ApplicationELB", "TargetResponseTime", "LoadBalancer", local.alb_suffix, { stat = "p95" }]]
      }
    },
    {
      type = "metric", x = 16, y = 3, width = 8, height = 6
      properties = {
        title = "ECS running vs desired tasks", region = local.region, view = "timeSeries", period = 60
        metrics = [
          ["ECS/ContainerInsights", "RunningTaskCount", "ClusterName", var.cluster_name, "ServiceName", var.api_service_name],
          [".", "DesiredTaskCount", ".", ".", ".", "."],
          [".", "RunningTaskCount", ".", ".", "ServiceName", var.worker_service_name],
          [".", "DesiredTaskCount", ".", ".", ".", "."],
        ]
      }
    },
    {
      type = "metric", x = 0, y = 9, width = 8, height = 6
      properties = {
        title   = "Jobs queue oldest message age (s)", region = local.region, view = "timeSeries", period = 60
        metrics = [["AWS/SQS", "ApproximateAgeOfOldestMessage", "QueueName", local.queue_name.jobs, { stat = "Maximum" }]]
      }
    },
    {
      type = "metric", x = 8, y = 9, width = 8, height = 6
      properties = {
        title = "DLQ depth", region = local.region, view = "timeSeries", period = 60
        metrics = [
          ["AWS/SQS", "ApproximateNumberOfMessagesVisible", "QueueName", local.queue_name.jobs_dlq, { stat = "Maximum" }],
          ["...", local.queue_name.events_dlq, { stat = "Maximum" }],
        ]
      }
    },
    {
      type = "metric", x = 16, y = 9, width = 8, height = 6
      properties = {
        title = "RDS CPU (%) and free storage (bytes)", region = local.region, view = "timeSeries", period = 300
        metrics = [
          ["AWS/RDS", "CPUUtilization", "DBInstanceIdentifier", var.rds_identifier, { stat = "Average" }],
          [".", "FreeStorageSpace", ".", ".", { stat = "Minimum", yAxis = "right" }],
        ]
      }
    },
  ]
}

resource "aws_cloudwatch_dashboard" "ops" {
  dashboard_name = "${var.name}-ops"
  dashboard_body = jsonencode({ widgets = local.widgets })
}
