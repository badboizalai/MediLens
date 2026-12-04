# Self-hosted LLM serving (vLLM on ECS/GPU EC2). Design: docs/mlops/llm-serving.md.
# Skeleton only: enabled=false, never applied, wired into no env. Reuses the gpu-worker pattern.
# Request-driven scale-from-zero is intentionally NOT here: see the doc (open item).
data "aws_region" "current" {}

locals {
  on         = var.enabled ? 1 : 0
  bucket_arn = "arn:aws:s3:::${var.model_bucket_name}"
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

# ---------- network: ingress from the AI Gateway only, HTTPS egress only ----------
resource "aws_security_group" "this" {
  count       = local.on
  name        = var.name
  description = "LLM server: ingress 8000 from AI Gateway, egress 443"
  vpc_id      = var.vpc_id
  tags        = var.tags

  ingress {
    description     = "AI Gateway to vLLM"
    from_port       = 8000
    to_port         = 8000
    protocol        = "tcp"
    security_groups = [var.gateway_security_group_id]
  }
  egress {
    description = "HTTPS to AWS APIs (S3, ECR, logs, KMS)"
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
  tags  = var.tags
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

# Read-only access to the verified weights prefix. No PHI bucket, no queue.
data "aws_iam_policy_document" "task" {
  statement {
    sid       = "ReadWeights"
    actions   = ["s3:GetObject"]
    resources = ["${local.bucket_arn}/${var.model_prefix}/*"]
  }
  statement {
    sid       = "ListWeightsPrefix"
    actions   = ["s3:ListBucket"]
    resources = [local.bucket_arn]
    condition {
      test     = "StringLike"
      variable = "s3:prefix"
      values   = ["${var.model_prefix}/*"]
    }
  }
  statement {
    sid       = "DecryptWeights"
    actions   = ["kms:Decrypt"]
    resources = [var.model_kms_key_arn]
  }
}

resource "aws_iam_role_policy" "task" {
  count  = local.on
  name   = "weights-read-only"
  role   = aws_iam_role.task[0].id
  policy = data.aws_iam_policy_document.task.json
}

# ---------- GPU capacity: ASG, min 0 ----------
resource "aws_launch_template" "this" {
  count                  = local.on
  name_prefix            = "${var.name}-"
  image_id               = data.aws_ssm_parameter.ami[0].value
  instance_type          = var.instance_types[0]
  vpc_security_group_ids = [aws_security_group.this[0].id]
  user_data              = base64encode("#!/bin/bash\necho ECS_CLUSTER=${var.name} >> /etc/ecs/ecs.config\n")
  tags                   = var.tags

  iam_instance_profile { arn = aws_iam_instance_profile.this[0].arn }

  metadata_options {
    http_endpoint = "enabled"
    http_tokens   = "required"
  }

  block_device_mappings {
    device_name = "/dev/xvda"
    ebs {
      volume_size = var.root_volume_gb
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
    # On-Demand: a serving endpoint should not vanish mid-request; Spot is a doc option.
    instances_distribution {
      on_demand_percentage_above_base_capacity = 100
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
  dynamic "tag" {
    for_each = var.tags
    content {
      key                 = tag.key
      value               = tag.value
      propagate_at_launch = true
    }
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

# ---------- task + service (desired 0; a later request-driven policy scales it) ----------
resource "aws_ecs_task_definition" "this" {
  count                    = local.on
  family                   = var.name
  requires_compatibilities = ["EC2"]
  network_mode             = "awsvpc"
  execution_role_arn       = aws_iam_role.execution[0].arn
  task_role_arn            = aws_iam_role.task[0].arn
  memory                   = var.task_memory
  tags                     = var.tags

  container_definitions = jsonencode([{
    name                 = "vllm"
    image                = var.image
    essential            = true
    portMappings         = [{ containerPort = 8000, protocol = "tcp" }]
    resourceRequirements = [{ type = "GPU", value = "1" }]
    environment = [
      { name = "MODEL_S3_URI", value = var.model_s3_uri },
      { name = "HF_HUB_OFFLINE", value = "1" },
    ]
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        awslogs-group         = aws_cloudwatch_log_group.this[0].name
        awslogs-region        = data.aws_region.current.name
        awslogs-stream-prefix = "vllm"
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

  lifecycle { ignore_changes = [desired_count] }
  depends_on = [aws_ecs_cluster_capacity_providers.this]
}
