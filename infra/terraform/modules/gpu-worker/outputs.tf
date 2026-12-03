output "cluster_name" {
  description = "ECS cluster running the GPU worker (null when disabled)."
  value       = one(aws_ecs_cluster.this[*].name)
}

output "task_role_arn" {
  description = "Task role with access to the de-id prefix only (null when disabled)."
  value       = one(aws_iam_role.task[*].arn)
}

output "log_group_name" {
  value = one(aws_cloudwatch_log_group.this[*].name)
}
