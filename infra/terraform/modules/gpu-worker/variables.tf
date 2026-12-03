variable "enabled" {
  description = "Master switch. false creates nothing (no GPU cost). Not wired into any env yet."
  type        = bool
  default     = false
}
variable "name" { type = string }
variable "vpc_id" { type = string }
variable "private_subnet_ids" {
  description = "Private subnets only; the worker has no public IP."
  type        = list(string)
}
variable "image" {
  description = "TotalSegmentator worker image (digest-pinned, from the private ECR)."
  type        = string
}
variable "ecs_gpu_ami_ssm_parameter" {
  description = "SSM parameter of the ECS-optimised GPU AMI (resolved per region, VERIFY for ap-southeast-1)."
  type        = string
  default     = "/aws/service/ecs/optimized-ami/amazon-linux-2023/gpu/recommended/image_id"
}
variable "instance_types" {
  description = "GPU instance types for Spot diversification, e.g. g5.xlarge. VERIFY availability in the target region."
  type        = list(string)
  default     = ["g5.xlarge", "g4dn.xlarge"]
}
variable "max_instances" {
  type    = number
  default = 2
}
variable "queue_arn" {
  description = "Segmentation job queue ARN (SQS module output)."
  type        = string
}
variable "queue_name" {
  description = "Segmentation job queue name, used for the backlog alarms."
  type        = string
}
variable "queue_kms_key_arn" { type = string }
variable "deid_bucket_name" {
  description = "De-identified imaging bucket name. Never the PHI bucket."
  type        = string
}
variable "deid_prefix" {
  description = "Prefix the worker may read (input/) and write (output/) under."
  type        = string
  default     = "ct-deid"
}
variable "deid_kms_key_arn" { type = string }
variable "log_kms_key_arn" { type = string }
variable "log_retention_days" {
  type    = number
  default = 30
}
variable "scale_in_idle_periods" {
  description = "Consecutive empty 5-minute periods before scaling to zero."
  type        = number
  default     = 3
}
variable "tags" {
  type    = map(string)
  default = {}
}

variable "task_memory" {
  description = "Task-level memory (MiB); required for EC2 launch type. Keep below the instance RAM minus ECS agent overhead."
  type        = number
  default     = 14336
}

variable "root_volume_gb" {
  description = "Root EBS size (GiB); holds the model image and scratch."
  type        = number
  default     = 100
}
