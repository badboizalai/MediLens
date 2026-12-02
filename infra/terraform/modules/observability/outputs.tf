output "alarm_topic_arn" { value = aws_sns_topic.alarms.arn }
output "alarm_names" { value = [for a in aws_cloudwatch_metric_alarm.this : a.alarm_name] }
output "dashboard_name" { value = aws_cloudwatch_dashboard.ops.dashboard_name }
