# Scale-to-zero GPU worker: ECS on GPU EC2 Spot, driven by SQS backlog.
# Design and alternatives: docs/mlops/gpu-serving.md. Not wired into any env.
data "aws_region" "current" {}

locals {
  on          = var.enabled ? 1 : 0
  bucket_arn  = "arn:aws:s3:::${var.deid_bucket_name}"
  deid_input  = "${local.bucket_arn}/${var.deid_prefix}/input/*"
  deid_output = "${local.bucket_arn}/${var.deid_prefix}/output/*"
}

data "aws_ssm_parameter" "ami" {
  count = local.on
  name  = var.ecs_gpu_ami_ssm_parameter
}

resource "aws_cloudwatch_log_group" "this" {
  count             = local.on
  name              = "/medilens/${var.name}"
  retention_in_days = var.log_retention_days
  kms_key_id        = var.log_kms_key_arn
  tags              = var.tags
}

resource "aws_ecs_cluster" "this" {
  count = local.on
  name  = var.name
  tags  = var.tags
}

# ---------- network: no ingress, HTTPS egress only ----------
resource "aws_security_group" "this" {
  count       = local.on
  name        = var.name
  description = "GPU worker: egress 443 only"
  vpc_id      = var.vpc_id
  tags        = var.tags

  egress {
    description = "HTTPS to AWS APIs (SQS, S3, ECR, logs, KMS)"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

# ---------- IAM ----------
data "aws_iam_policy_document" "ec2_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ec2.amazonaws.com"]
    }
  }
}

data "aws_iam_policy_document" "tasks_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ecs-tasks.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "instance" {
  count              = local.on
  name               = "${var.name}-instance"
  assume_role_policy = data.aws_iam_policy_document.ec2_assume.json
  tags               = var.tags
}

resource "aws_iam_role_policy_attachment" "instance" {
  count      = local.on
  role       = aws_iam_role.instance[0].name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonEC2ContainerServiceforEC2Role"
}

resource "aws_iam_instance_profile" "this" {
  count = local.on
  name  = var.name
  role  = aws_iam_role.instance[0].name
}

resource "aws_iam_role" "execution" {
  count              = local.on
  name               = "${var.name}-exec"
  assume_role_policy = data.aws_iam_policy_document.tasks_assume.json
  tags               = var.tags
}

resource "aws_iam_role_policy_attachment" "execution" {
  count      = local.on
  role       = aws_iam_role.execution[0].name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

resource "aws_iam_role" "task" {
  count              = local.on
  name               = "${var.name}-task"
  assume_role_policy = data.aws_iam_policy_document.tasks_assume.json
  tags               = var.tags
}

data "aws_iam_policy_document" "task" {
  statement {
    sid       = "ConsumeJobs"
    actions   = ["sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:ChangeMessageVisibility", "sqs:GetQueueAttributes"]
    resources = [var.queue_arn]
  }
  statement {
    sid       = "ReadDeidInput"
    actions   = ["s3:GetObject"]
    resources = [local.deid_input]
  }
  statement {
    sid       = "WriteDeidOutput"
    actions   = ["s3:PutObject"]
    resources = [local.deid_output]
  }
  statement {
    sid       = "ListDeidPrefix"
    actions   = ["s3:ListBucket"]
    resources = [local.bucket_arn]
    condition {
      test     = "StringLike"
      variable = "s3:prefix"
      values   = ["${var.deid_prefix}/*"]
    }
  }
  statement {
    sid       = "UseKeys"
    actions   = ["kms:Decrypt", "kms:GenerateDataKey"]
    resources = [var.queue_kms_key_arn, var.deid_kms_key_arn]
  }
  statement {
    sid       = "CostMetric"
    actions   = ["cloudwatch:PutMetricData"]
    resources = ["*"] # PutMetricData does not support resource-level ARNs; namespace-conditioned
    condition {
      test     = "StringEquals"
      variable = "cloudwatch:namespace"
      values   = ["MediLens/GpuWorker"]
    }
  }
}

resource "aws_iam_role_policy" "task" {
  count  = local.on
  name   = "deid-prefix-only"
  role   = aws_iam_role.task[0].id
  policy = data.aws_iam_policy_document.task.json
}

# ---------- GPU capacity: Spot ASG, min 0 ----------
resource "aws_launch_template" "this" {
  count                  = local.on
  name_prefix            = "${var.name}-"
  image_id               = data.aws_ssm_parameter.ami[0].value
  instance_type          = var.instance_types[0]
  vpc_security_group_ids = [aws_security_group.this[0].id]
  user_data              = base64encode("#!/bin/bash\necho ECS_CLUSTER=${var.name} >> /etc/ecs/ecs.config\necho ECS_ENABLE_SPOT_INSTANCE_DRAINING=true >> /etc/ecs/ecs.config\n")
  tags                   = var.tags

  iam_instance_profile { arn = aws_iam_instance_profile.this[0].arn }

  metadata_options {
    http_endpoint = "enabled"
    http_tokens   = "required"
  }

  block_device_mappings {
    device_name = "/dev/xvda"
    ebs {
      volume_size = 100
      encrypted   = true
    }
  }

  tag_specifications {
    resource_type = "instance"
    tags          = var.tags
  }
}

resource "aws_autoscaling_group" "this" {
  count                 = local.on
  name                  = var.name
  min_size              = 0
  max_size              = var.max_instances
  vpc_zone_identifier   = var.private_subnet_ids
  protect_from_scale_in = true # required for ECS managed termination protection

  mixed_instances_policy {
    instances_distribution {
      on_demand_percentage_above_base_capacity = 0
      spot_allocation_strategy                 = "price-capacity-optimized"
    }
    launch_template {
      launch_template_specification {
        launch_template_id = aws_launch_template.this[0].id
        version            = aws_launch_template.this[0].latest_version
      }
      dynamic "override" {
        for_each = var.instance_types
        content { instance_type = override.value }
      }
    }
  }

  tag {
    key                 = "AmazonECSManaged"
    value               = "true"
    propagate_at_launch = true
  }
}

resource "aws_ecs_capacity_provider" "this" {
  count = local.on
  name  = var.name
  tags  = var.tags

  auto_scaling_group_provider {
    auto_scaling_group_arn         = aws_autoscaling_group.this[0].arn
    managed_termination_protection = "ENABLED"
    managed_scaling {
      status          = "ENABLED"
      target_capacity = 100
    }
  }
}

resource "aws_ecs_cluster_capacity_providers" "this" {
  count              = local.on
  cluster_name       = aws_ecs_cluster.this[0].name
  capacity_providers = [aws_ecs_capacity_provider.this[0].name]
}

# ---------- task + service ----------
resource "aws_ecs_task_definition" "this" {
  count                    = local.on
  family                   = var.name
  requires_compatibilities = ["EC2"]
  network_mode             = "awsvpc"
  execution_role_arn       = aws_iam_role.execution[0].arn
  task_role_arn            = aws_iam_role.task[0].arn
  tags                     = var.tags

  container_definitions = jsonencode([{
    name                 = "segmentation"
    image                = var.image
    essential            = true
    resourceRequirements = [{ type = "GPU", value = "1" }]
    environment = [
      { name = "QUEUE_ARN", value = var.queue_arn },
      { name = "DEID_PREFIX", value = "s3://${var.deid_bucket_name}/${var.deid_prefix}" },
    ]
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        awslogs-group         = aws_cloudwatch_log_group.this[0].name
        awslogs-region        = data.aws_region.current.name
        awslogs-stream-prefix = "seg"
      }
    }
  }])
}

resource "aws_ecs_service" "this" {
  count           = local.on
  name            = var.name
  cluster         = aws_ecs_cluster.this[0].id
  task_definition = aws_ecs_task_definition.this[0].arn
  desired_count   = 0
  tags            = var.tags

  capacity_provider_strategy {
    capacity_provider = aws_ecs_capacity_provider.this[0].name
    weight            = 1
  }

  network_configuration {
    subnets          = var.private_subnet_ids
    security_groups  = [aws_security_group.this[0].id]
    assign_public_ip = false
  }

  lifecycle { ignore_changes = [desired_count] } # owned by Application Auto Scaling
  depends_on = [aws_ecs_cluster_capacity_providers.this]
}

# ---------- queue-driven scaling: 0 <-> max ----------
resource "aws_appautoscaling_target" "this" {
  count              = local.on
  service_namespace  = "ecs"
  resource_id        = "service/${aws_ecs_cluster.this[0].name}/${aws_ecs_service.this[0].name}"
  scalable_dimension = "ecs:service:DesiredCount"
  min_capacity       = 0
  max_capacity       = var.max_instances
}

resource "aws_appautoscaling_policy" "out" {
  count              = local.on
  name               = "${var.name}-out"
  policy_type        = "StepScaling"
  service_namespace  = aws_appautoscaling_target.this[0].service_namespace
  resource_id        = aws_appautoscaling_target.this[0].resource_id
  scalable_dimension = aws_appautoscaling_target.this[0].scalable_dimension

  step_scaling_policy_configuration {
    adjustment_type         = "ExactCapacity"
    cooldown                = 60
    metric_aggregation_type = "Maximum"
    step_adjustment {
      metric_interval_lower_bound = 0
      scaling_adjustment          = var.max_instances
    }
  }
}

resource "aws_appautoscaling_policy" "in" {
  count              = local.on
  name               = "${var.name}-in"
  policy_type        = "StepScaling"
  service_namespace  = aws_appautoscaling_target.this[0].service_namespace
  resource_id        = aws_appautoscaling_target.this[0].resource_id
  scalable_dimension = aws_appautoscaling_target.this[0].scalable_dimension

  step_scaling_policy_configuration {
    adjustment_type         = "ExactCapacity"
    cooldown                = 300
    metric_aggregation_type = "Maximum"
    step_adjustment {
      metric_interval_upper_bound = 0
      scaling_adjustment          = 0
    }
  }
}

# Backlog = visible + in-flight, so a running job never triggers scale-in.
locals {
  backlog_metrics = {
    visible  = "ApproximateNumberOfMessagesVisible"
    inflight = "ApproximateNumberOfMessagesNotVisible"
  }
}

resource "aws_cloudwatch_metric_alarm" "backlog" {
  count               = local.on
  alarm_name          = "${var.name}-backlog"
  comparison_operator = "GreaterThanThreshold"
  threshold           = 0
  evaluation_periods  = 1
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_appautoscaling_policy.out[0].arn]
  tags                = var.tags

  metric_query {
    id          = "backlog"
    expression  = "visible + inflight"
    label       = "Backlog"
    return_data = true
  }
  dynamic "metric_query" {
    for_each = local.backlog_metrics
    content {
      id = metric_query.key
      metric {
        namespace   = "AWS/SQS"
        metric_name = metric_query.value
        period      = 60
        stat        = "Maximum"
        dimensions  = { QueueName = var.queue_name }
      }
    }
  }
}

resource "aws_cloudwatch_metric_alarm" "idle" {
  count               = local.on
  alarm_name          = "${var.name}-idle"
  comparison_operator = "LessThanOrEqualToThreshold"
  threshold           = 0
  evaluation_periods  = var.scale_in_idle_periods
  treat_missing_data  = "breaching"
  alarm_actions       = [aws_appautoscaling_policy.in[0].arn]
  tags                = var.tags

  metric_query {
    id          = "backlog"
    expression  = "visible + inflight"
    label       = "Backlog"
    return_data = true
  }
  dynamic "metric_query" {
    for_each = local.backlog_metrics
    content {
      id = metric_query.key
      metric {
        namespace   = "AWS/SQS"
        metric_name = metric_query.value
        period      = 300
        stat        = "Maximum"
        dimensions  = { QueueName = var.queue_name }
      }
    }
  }
}
