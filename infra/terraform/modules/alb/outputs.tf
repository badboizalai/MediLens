output "target_group_arn" { value = aws_lb_target_group.this.arn }
output "dns_name" { value = aws_lb.this.dns_name }
output "arn" { value = aws_lb.this.arn }
output "target_group_name" { value = aws_lb_target_group.this.name }
output "green_target_group_name" { value = one(aws_lb_target_group.green[*].name) }
output "https_listener_arn" { value = one(concat(aws_lb_listener.https[*].arn, aws_lb_listener.https_blue_green[*].arn)) }
output "test_listener_arn" { value = one(aws_lb_listener.test[*].arn) }
