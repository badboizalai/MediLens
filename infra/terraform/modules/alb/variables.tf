variable "name" { type = string }
variable "vpc_id" { type = string }
variable "subnet_ids" {
  type        = list(string)
  description = "Public subnets."
}
variable "security_group_ids" { type = list(string) }
variable "certificate_arn" {
  type        = string
  description = "ACM certificate ARN for the HTTPS listener."
}
variable "waf_web_acl_arn" {
  type        = string
  default     = null
  description = "WAFv2 web ACL ARN to associate; null skips association."
}
variable "target_port" {
  type    = number
  default = 8000
}
variable "health_check_path" {
  type    = string
  default = "/healthz"
}
variable "tags" {
  type    = map(string)
  default = {}
}
variable "blue_green" {
  type        = bool
  default     = false
  description = "Create the green target group and test listener for CodeDeploy blue/green."
}
variable "test_listener_port" {
  type    = number
  default = 8443
}
variable "deletion_protection" {
  type        = bool
  default     = true
  description = "ALB deletion protection; set false before destroying a non-prod stack."
}
