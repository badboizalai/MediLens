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
    # v1.5 (proposed names, canary-release-v1.5.md): all off until the flag owner flips them.
    digital_import_enabled    = { enabled = false, owner = "backend-engineer" }
    data_donation_enabled     = { enabled = false, owner = "regulatory-privacy-officer" }
    anatomy_templates_enabled = { enabled = false, owner = "3d-medical-artist" }
    units_v15_enabled         = { enabled = false, owner = "frontend-engineer" }
    model_cascade_enabled     = { enabled = false, owner = "mlops-engineer" }
    # v2 CT: ct_enabled mirrors API ct_enabled / WORKER_CT_ENABLED; ct_viewer_enabled is read by the web at runtime via GET /v1/flags (no build-time env).
    ct_enabled        = { enabled = false, owner = "medical-imaging-engineer" }
    ct_viewer_enabled = { enabled = false, owner = "frontend-engineer" }
  }
}
