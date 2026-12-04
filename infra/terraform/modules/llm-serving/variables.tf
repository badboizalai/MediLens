variable "enabled" {
  description = "Master switch. false creates nothing (no GPU cost). Not wired into any env."
  type        = bool
  default     = false
}
variable "name" { type = string }
variable "vpc_id" { type = string }
variable "private_subnet_ids" {
  description = "Private subnets only; the server has no public IP."
  type        = list(string)
}
variable "image" {
  description = "vLLM serving image, digest-pinned, from the private ECR."
  type        = string
}
variable "model_s3_uri" {
  description = "S3 URI of the weights verified by tools/model_supply_chain.py (sha256 + licence). Never a public hub URL."
  type        = string
}
variable "model_bucket_name" {
  description = "Bucket holding the weights (read-only for the task)."
  type        = string
}
variable "model_prefix" {
  description = "Prefix the task may read."
  type        = string
  default     = "llm-weights"
}
variable "model_kms_key_arn" { type = string }
variable "log_kms_key_arn" { type = string }
variable "log_retention_days" {
  type    = number
  default = 30
}
variable "ecs_gpu_ami_ssm_parameter" {
  description = "SSM parameter of the ECS-optimised GPU AMI. VERIFY for ap-southeast-1."
  type        = string
  default     = "/aws/service/ecs/optimized-ami/amazon-linux-2023/gpu/recommended/image_id"
}
variable "instance_types" {
  description = "GPU instance types, e.g. g5.xlarge, g6.xlarge. VERIFY availability, quota and price in the target region."
  type        = list(string)
  default     = ["g5.xlarge", "g6.xlarge"]
}
variable "max_instances" {
  description = "Hard cap on GPU instances (cost guardrail)."
  type        = number
  default     = 1
}
variable "gateway_security_group_id" {
  description = "Only the AI Gateway may reach the server (port 8000)."
  type        = string
}
variable "task_memory" {
  description = "Task memory (MiB); keep below instance RAM minus ECS agent overhead."
  type        = number
  default     = 14336
}
variable "root_volume_gb" {
  type    = number
  default = 100
}
variable "tags" {
  type    = map(string)
  default = {}
}
