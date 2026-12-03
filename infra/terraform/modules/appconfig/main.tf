resource "aws_appconfig_application" "this" {
  name        = var.name
  description = "MediLens feature flags"
  tags        = var.tags
}

resource "aws_appconfig_environment" "this" {
  name           = "prod"
  application_id = aws_appconfig_application.this.id
  tags           = var.tags
}

resource "aws_appconfig_configuration_profile" "flags" {
  application_id = aws_appconfig_application.this.id
  name           = "feature-flags"
  location_uri   = "hosted"
  type           = "AWS.AppConfig.FeatureFlags"
  tags           = var.tags
}

locals {
  flag_doc = {
    version = "1"
    flags = {
      for k, f in var.flags : k => merge(
        { name = k },
        length(f.attributes) == 0 ? {} : { attributes = { for a, _ in f.attributes : a => { constraints = { type = "string", required = true } } } }
      )
    }
    values = {
      for k, f in var.flags : k => merge({ enabled = f.enabled }, f.attributes)
    }
  }
}

resource "aws_appconfig_hosted_configuration_version" "flags" {
  application_id           = aws_appconfig_application.this.id
  configuration_profile_id = aws_appconfig_configuration_profile.flags.configuration_profile_id
  content_type             = "application/json"
  description              = "managed by terraform"
  content                  = jsonencode(local.flag_doc)
}

resource "aws_appconfig_deployment_strategy" "gradual" {
  name                           = "${var.name}-linear-${var.deployment_duration_minutes}m"
  deployment_duration_in_minutes = var.deployment_duration_minutes
  growth_factor                  = 20
  growth_type                    = "LINEAR"
  final_bake_time_in_minutes     = var.final_bake_time_minutes
  replicate_to                   = "NONE"
  tags                           = var.tags
}

# Deployed by CI only (aws appconfig start-deployment); terraform does not deploy to prod.
