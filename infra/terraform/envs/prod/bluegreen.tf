# S14-T138: blue/green for the api via CodeDeploy (ECS native blue/green needs AWS provider >= 6.x; this
# repo pins ~> 5.80, so CodeDeploy is the smaller change). Rollback runbook: docs/runbooks/rollback.md.
resource "aws_vpc_security_group_ingress_rule" "alb_test_listener" {
  description       = "alb test listener"
  security_group_id = aws_security_group.alb.id
  ip_protocol       = "tcp"
  from_port         = 8443
  to_port           = 8443
  cidr_ipv4         = "10.30.0.0/16" # test listener reachable from inside the VPC only
}

data "aws_iam_policy_document" "codedeploy_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["codedeploy.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "codedeploy" {
  name               = "${local.name}-codedeploy"
  assume_role_policy = data.aws_iam_policy_document.codedeploy_assume.json
  tags               = local.tags
}

resource "aws_iam_role_policy_attachment" "codedeploy" {
  role       = aws_iam_role.codedeploy.name
  policy_arn = "arn:aws:iam::aws:policy/AWSCodeDeployRoleForECS"
}

resource "aws_codedeploy_app" "api" {
  name             = "${local.name}-api"
  compute_platform = "ECS"
  tags             = local.tags
}

resource "aws_codedeploy_deployment_group" "api" {
  app_name               = aws_codedeploy_app.api.name
  deployment_group_name  = "${local.name}-api"
  service_role_arn       = aws_iam_role.codedeploy.arn
  deployment_config_name = "CodeDeployDefault.ECSCanary10Percent5Minutes"
  tags                   = local.tags

  deployment_style {
    deployment_type   = "BLUE_GREEN"
    deployment_option = "WITH_TRAFFIC_CONTROL"
  }

  ecs_service {
    cluster_name = aws_ecs_cluster.this.name
    service_name = module.api.service_name
  }

  blue_green_deployment_config {
    deployment_ready_option {
      action_on_timeout = "CONTINUE_DEPLOYMENT"
    }
    terminate_blue_instances_on_deployment_success {
      action                           = "TERMINATE"
      termination_wait_time_in_minutes = 10 # blue kept 10 min: rollback inside this window is a traffic flip only
    }
  }

  load_balancer_info {
    target_group_pair_info {
      prod_traffic_route { listener_arns = [module.alb.https_listener_arn] }
      test_traffic_route { listener_arns = [module.alb.test_listener_arn] }
      target_group { name = module.alb.target_group_name }
      target_group { name = module.alb.green_target_group_name }
    }
  }

  auto_rollback_configuration {
    enabled = true
    events  = ["DEPLOYMENT_FAILURE", "DEPLOYMENT_STOP_ON_ALARM"]
  }

  # Alarm names are "<name>-<key>" from modules/observability; depends_on orders creation after them.
  alarm_configuration {
    enabled = true
    alarms  = ["${local.name}-alb-5xx-rate", "${local.name}-alb-latency-p95"]
  }

  depends_on = [module.observability]
}

output "codedeploy_app_name" { value = aws_codedeploy_app.api.name }
output "codedeploy_deployment_group_name" { value = aws_codedeploy_deployment_group.api.deployment_group_name }
