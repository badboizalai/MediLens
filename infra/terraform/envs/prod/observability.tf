variable "alert_email" {
  type        = string
  default     = null
  description = "On-call email subscribed to the alarm SNS topic (optional)."
}

# Module output exposes only the green TG name; look up its ARN (deferred until the TG exists).
data "aws_lb_target_group" "green" {
  name       = module.alb.green_target_group_name
  depends_on = [module.alb]
}

module "observability" {
  source = "../../modules/observability"

  name                      = local.name
  cluster_name              = aws_ecs_cluster.this.name
  api_service_name          = module.api.service_name
  worker_service_name       = module.worker.service_name
  alb_arn                   = module.alb.arn
  target_group_arn          = module.alb.target_group_arn
  green_target_group_arn    = data.aws_lb_target_group.green.arn
  enable_burn_rate_alarms   = true
  enable_ai_cost_monitoring = true
  jobs_queue_arn            = module.jobs_queue.queue_arn
  jobs_dlq_arn              = module.jobs_queue.dlq_arn
  api_events_queue_arn      = module.api_events_queue.queue_arn
  api_events_dlq_arn        = module.api_events_queue.dlq_arn
  rds_identifier            = local.name          # rds-postgres module sets identifier = name
  rds_phi_identifier        = "${local.name}-phi" # must match module.rds_phi name
  alert_email               = var.alert_email
  tags                      = local.tags
}
