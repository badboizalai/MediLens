data "aws_caller_identity" "current" {}

locals {
  # Root user is always exempt (it cannot be locked out anyway); optional break-glass role on top.
  exempt_arns = compact([
    "arn:aws:iam::${data.aws_caller_identity.current.account_id}:root",
    var.break_glass_role_arn,
  ])
}

resource "aws_backup_vault" "this" {
  name        = var.name
  kms_key_arn = var.kms_key_arn
  tags        = var.tags
}

# shortcut: no aws_backup_vault_lock_configuration (irreversible after cooling-off); owner decision, see README.
resource "aws_backup_vault_policy" "this" {
  backup_vault_name = aws_backup_vault.this.name
  policy = templatefile("${path.module}/policy.json.tftpl", {
    source_principals = jsonencode([for id in var.source_account_ids : "arn:aws:iam::${id}:root"])
    exempt_arns       = jsonencode(local.exempt_arns)
    vault_arn         = jsonencode(aws_backup_vault.this.arn)
  })
}
