variable "name" { type = string }
variable "tags" { type = map(string) }
variable "flags" {
  type = map(object({
    enabled    = bool
    attributes = optional(map(string), {})
    owner      = string
  }))
  description = "Feature flags (key => default state, string attributes, owning role)."
}
variable "deployment_duration_minutes" {
  type        = number
  default     = 10
  description = "Linear rollout window for a flag change."
}
variable "final_bake_time_minutes" {
  type        = number
  default     = 10
  description = "Bake time after 100% before the deployment completes (rollback window)."
}
