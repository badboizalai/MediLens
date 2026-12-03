# Flags default to the safe state; new features ship off. Changes roll out linearly via CI (docs/operations/feature-flags.md).
module "appconfig" {
  source = "../../modules/appconfig"

  name = local.name
  tags = local.tags
  flags = {
    beta_invite_only = { enabled = true, owner = "product-manager" }
    ai_fallback_provider = {
      enabled    = false
      owner      = "mlops-engineer"
      attributes = { provider = "none" }
    }
    viewer_3d_enabled = { enabled = true, owner = "frontend-engineer" }
  }
}
