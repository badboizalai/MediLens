output "application_id" { value = aws_appconfig_application.this.id }
output "environment_id" { value = aws_appconfig_environment.this.environment_id }
output "profile_id" { value = aws_appconfig_configuration_profile.flags.configuration_profile_id }
output "deployment_strategy_id" { value = aws_appconfig_deployment_strategy.gradual.id }
output "latest_version" { value = aws_appconfig_hosted_configuration_version.flags.version_number }
