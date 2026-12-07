variable "name" { type = string }
variable "tags" { type = map(string) }
variable "cluster_name" { type = string }
variable "api_service_name" { type = string }
variable "worker_service_name" { type = string }
variable "alb_arn" { type = string }
variable "target_group_arn" { type = string }
variable "jobs_queue_arn" { type = string }
variable "jobs_dlq_arn" { type = string }
variable "api_events_queue_arn" { type = string }
variable "api_events_dlq_arn" { type = string }
variable "rds_identifier" { type = string }
variable "rds_phi_identifier" {
  type        = string
  default     = null
  description = "PHI RDS instance identifier (ADR-0016); null skips its alarms."
}
variable "alert_email" {
  type        = string
  default     = null
  description = "Optional on-call email subscribed to the alarm topic (confirm the subscription by hand)."
}
variable "latency_p95_threshold_seconds" {
  type    = number
  default = 0.6
}
variable "jobs_queue_age_threshold_seconds" {
  type        = number
  default     = 300
  description = "Oldest-message age that threatens the NFR-04 2-minute processing SLO."
}
variable "rds_free_storage_threshold_bytes" {
  type    = number
  default = 5368709120 # 5 GiB
}
variable "green_target_group_arn" {
  type        = string
  default     = null
  description = "ARN of the green target group (blue/green). Null skips the green unhealthy-targets alarm."
}
variable "enable_ai_cost_monitoring" {
  type        = bool
  default     = false
  description = "AI cost dashboard and daily-budget alarm on the ai-gateway EMF metrics (S17-T167); needs the gateway emitting."
}
variable "ai_daily_budget_usd" {
  type        = number
  default     = 1
  description = "Daily AI spend that triggers the alarm; cost plan caps LLM at 30 USD/month (~1 USD/day)."
}
variable "enable_burn_rate_alarms" {
  type        = bool
  default     = false
  description = "Multi-window SLO burn-rate alarms on the ALB; enable where real traffic makes the ratios meaningful (prod)."
}
variable "ai_gateway_failure_ratio_threshold" {
  type        = number
  default     = 0.05
  description = "Provider failure ratio (5 min x3) that alarms. ASSUMPTION (VERIFY): 5% not the 0.5% SLO budget, because low volume makes 0.5% flap; revisit with measured traffic."
}
