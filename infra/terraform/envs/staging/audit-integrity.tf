# SEC-AR-05: daily audit hash-chain verification + anchor (docs/runbooks/audit-integrity.md).
# One-off Fargate task of the api image, started by an EventBridge rule. It has its own task and
# execution roles (least privilege: no PHI key, no other buckets); it reuses the api security group.

data "aws_iam_policy_document" "audit_integrity_assume_task" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ecs-tasks.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "audit_integrity_task" {
  name               = "${local.name}-audit-integrity-task"
  assume_role_policy = data.aws_iam_policy_document.audit_integrity_assume_task.json
  tags               = local.tags
}

# Exactly what anchor_s3.py calls: ListObjectsV2, GetObject, conditional PutObject (+ the audit CMK).
data "aws_iam_policy_document" "audit_integrity_task" {
  statement {
    actions   = ["s3:ListBucket"]
    resources = [module.storage.bucket_arns["audit"]]
  }
  statement {
    actions   = ["s3:GetObject", "s3:PutObject"]
    resources = ["${module.storage.bucket_arns["audit"]}/audit-anchors/*"]
  }
  statement {
    actions   = ["kms:Decrypt", "kms:GenerateDataKey"]
    resources = [module.storage.kms_key_arns["audit"]]
  }
}

resource "aws_iam_role_policy" "audit_integrity_task" {
  name   = "audit-anchor"
  role   = aws_iam_role.audit_integrity_task.id
  policy = data.aws_iam_policy_document.audit_integrity_task.json
}

# Image pull + logs only. The DATABASE_URL secret grant goes here with the task's `secrets` (R17-23).
resource "aws_iam_role" "audit_integrity_execution" {
  name               = "${local.name}-audit-integrity-exec"
  assume_role_policy = data.aws_iam_policy_document.audit_integrity_assume_task.json
  tags               = local.tags
}

resource "aws_iam_role_policy_attachment" "audit_integrity_execution" {
  role       = aws_iam_role.audit_integrity_execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

# The task reuses the api execution role, so grant it the job's own secret, and only that.
data "aws_iam_policy_document" "audit_integrity_execution_secret" {
  statement {
    actions   = ["secretsmanager:GetSecretValue"]
    resources = [var.audit_integrity_database_url_secret_arn]
  }
}

resource "aws_iam_role_policy" "audit_integrity_execution_secret" {
  name   = "audit-integrity-secret"
  role   = module.api.execution_role_name
  policy = data.aws_iam_policy_document.audit_integrity_execution_secret.json
}

resource "aws_ecs_task_definition" "audit_integrity" {
  family                   = "${local.name}-audit-integrity"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = 512
  memory                   = 1024
  execution_role_arn       = aws_iam_role.audit_integrity_execution.arn
  task_role_arn            = aws_iam_role.audit_integrity_task.arn
  tags                     = local.tags

  container_definitions = jsonencode([{
    name                   = "audit-integrity"
    image                  = var.api_image
    essential              = true
    command                = ["python", "-m", "medilens.modules.audit.infra.integrity"]
    readonlyRootFilesystem = true
    environment = [
      { name = "ENV", value = "staging" },
      { name = "DB_HOST", value = split(":", module.rds.endpoint)[0] },
      { name = "MEDILENS_AUDIT_ANCHOR_BUCKET", value = module.storage.bucket_names["audit"] },
    ]
    # Read-only login (app_ro); the job needs no Redis.
    secrets = [{ name = "DATABASE_URL", valueFrom = var.audit_integrity_database_url_secret_arn }]
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        awslogs-group         = module.api.log_group_name
        awslogs-region        = "ap-southeast-1"
        awslogs-stream-prefix = "audit-integrity"
      }
    }
  }])
}

data "aws_iam_policy_document" "audit_integrity_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["events.amazonaws.com"]
    }
  }
}

data "aws_iam_policy_document" "audit_integrity_start" {
  statement {
    actions   = ["ecs:RunTask"]
    resources = ["${aws_ecs_task_definition.audit_integrity.arn_without_revision}:*"]
    condition {
      test     = "ArnEquals"
      variable = "ecs:cluster"
      values   = [aws_ecs_cluster.this.arn]
    }
  }
  statement {
    actions   = ["iam:PassRole"]
    resources = [aws_iam_role.audit_integrity_task.arn, aws_iam_role.audit_integrity_execution.arn]
    condition {
      test     = "StringEquals"
      variable = "iam:PassedToService"
      values   = ["ecs-tasks.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "audit_integrity_events" {
  name               = "${local.name}-audit-integrity-events"
  assume_role_policy = data.aws_iam_policy_document.audit_integrity_assume.json
  tags               = local.tags
}

resource "aws_iam_role_policy" "audit_integrity_events" {
  name   = "start-audit-integrity"
  role   = aws_iam_role.audit_integrity_events.id
  policy = data.aws_iam_policy_document.audit_integrity_start.json
}

resource "aws_cloudwatch_event_rule" "audit_integrity" {
  name                = "${local.name}-audit-integrity-daily"
  description         = "Daily audit hash-chain verification (SEC-AR-05)"
  schedule_expression = "cron(15 18 * * ? *)" # 01:15 Asia/Ho_Chi_Minh, after the UTC day rolls over
  tags                = local.tags
}

resource "aws_cloudwatch_event_target" "audit_integrity" {
  rule     = aws_cloudwatch_event_rule.audit_integrity.name
  arn      = aws_ecs_cluster.this.arn
  role_arn = aws_iam_role.audit_integrity_events.arn

  ecs_target {
    task_definition_arn = aws_ecs_task_definition.audit_integrity.arn
    launch_type         = "FARGATE"
    task_count          = 1
    network_configuration {
      subnets          = module.network.app_subnet_ids
      security_groups  = [module.network.app_security_group_id]
      assign_public_ip = false
    }
  }
}

# Failure: the task stopped with a non-zero exit (chain BROKEN, exit 1) or never started.
resource "aws_cloudwatch_event_rule" "audit_integrity_failed" {
  name = "${local.name}-audit-integrity-failed"
  event_pattern = jsonencode({
    source        = ["aws.ecs"]
    "detail-type" = ["ECS Task State Change"]
    detail = {
      clusterArn = [aws_ecs_cluster.this.arn]
      group      = ["family:${aws_ecs_task_definition.audit_integrity.family}"]
      lastStatus = ["STOPPED"]
      "$or" = [
        { containers = { exitCode = [{ "anything-but" = 0 }] } },
        { stopCode = ["TaskFailedToStart"] },
      ]
    }
  })
  tags = local.tags
}

# EventBridge cannot publish to the KMS-encrypted alarm topic without a key change in the
# observability module, so count the rule's matches and alarm through the existing topic.
resource "aws_cloudwatch_metric_alarm" "audit_integrity_failed" {
  alarm_name          = "${local.name}-audit-integrity-failed"
  alarm_description   = "Audit chain BROKEN or the daily check failed: docs/runbooks/audit-integrity.md"
  namespace           = "AWS/Events"
  metric_name         = "TriggeredRules"
  dimensions          = { RuleName = aws_cloudwatch_event_rule.audit_integrity_failed.name }
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [module.observability.alarm_topic_arn]
  tags                = local.tags
}

# A rule with no target is not reliably reported in TriggeredRules; log the failure events too.
resource "aws_cloudwatch_log_group" "audit_integrity_failed" {
  name              = "/aws/events/${local.name}-audit-integrity-failed"
  retention_in_days = 30
  kms_key_id        = aws_kms_key.data.arn
  tags              = local.tags
}

data "aws_iam_policy_document" "audit_integrity_failed_logs" {
  statement {
    actions   = ["logs:CreateLogStream", "logs:PutLogEvents"]
    resources = ["${aws_cloudwatch_log_group.audit_integrity_failed.arn}:*"]
    principals {
      type        = "Service"
      identifiers = ["events.amazonaws.com", "delivery.logs.amazonaws.com"]
    }
  }
}

resource "aws_cloudwatch_log_resource_policy" "audit_integrity_failed" {
  policy_name     = "${local.name}-audit-integrity-failed"
  policy_document = data.aws_iam_policy_document.audit_integrity_failed_logs.json
}

resource "aws_cloudwatch_event_target" "audit_integrity_failed" {
  rule = aws_cloudwatch_event_rule.audit_integrity_failed.name
  arn  = aws_cloudwatch_log_group.audit_integrity_failed.arn

  depends_on = [aws_cloudwatch_log_resource_policy.audit_integrity_failed]
}
