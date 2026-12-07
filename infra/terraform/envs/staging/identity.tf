variable "web_callback_urls" {
  type        = list(string)
  description = "Web OIDC redirect URIs, e.g. https://<staging-host>/api/auth/callback/oidc."
}
variable "web_logout_urls" {
  type        = list(string)
  description = "Web post-logout URLs."
}

module "identity" {
  source         = "../../modules/identity"
  name           = local.name
  callback_urls  = var.web_callback_urls
  logout_urls    = var.web_logout_urls
  ses_source_arn = var.ses_source_arn
  tags           = local.tags
}

output "oidc_issuer_url" { value = module.identity.issuer_url }
output "oidc_client_id" { value = module.identity.client_id }
output "cognito_user_pool_id" { value = module.identity.user_pool_id }
