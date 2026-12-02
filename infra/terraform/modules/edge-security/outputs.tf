output "web_acl_arn" { value = aws_wafv2_web_acl.this.arn }
output "waf_log_group_name" { value = aws_cloudwatch_log_group.waf.name }
output "guardduty_detector_id" { value = aws_guardduty_detector.this.id }
output "config_bucket_name" { value = aws_s3_bucket.config.id }
