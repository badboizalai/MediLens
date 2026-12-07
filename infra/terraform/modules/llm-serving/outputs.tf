output "endpoint_security_group_id" {
  description = "SG of the server; null when disabled."
  value       = try(aws_security_group.this[0].id, null)
}
output "cluster_name" {
  value = try(aws_ecs_cluster.this[0].name, null)
}
output "service_name" {
  value = try(aws_ecs_service.this[0].name, null)
}
