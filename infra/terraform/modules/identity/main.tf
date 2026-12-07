data "aws_region" "current" {}

resource "aws_cognito_user_pool" "this" {
  name                = var.name
  deletion_protection = var.deletion_protection ? "ACTIVE" : "INACTIVE"
  mfa_configuration   = var.mfa_configuration
  user_pool_tier      = "PLUS" # required for advanced security ENFORCED

  username_attributes      = ["email"]
  auto_verified_attributes = ["email"]

  # SEC-ID-02: length >= 12, no forced rotation (no expiry/history configured;
  # temporary_password_validity_days only limits admin-issued temp passwords).
  password_policy {
    minimum_length                   = 12
    require_lowercase                = true
    require_uppercase                = true
    require_numbers                  = true
    require_symbols                  = true
    temporary_password_validity_days = 3
  }

  # TOTP only: no SMS (SIM-swap risk, and no phone number is collected).
  software_token_mfa_configuration {
    enabled = true
  }

  # SEC-ID-02 compromised-credential detection + SEC-ID-06 takeover protection (adaptive auth).
  user_pool_add_ons {
    advanced_security_mode = "ENFORCED"
  }

  account_recovery_setting {
    recovery_mechanism {
      name     = "verified_email"
      priority = 1
    }
  }

  tags = var.tags
}

resource "aws_cognito_user_pool_client" "web" {
  name         = "${var.name}-web"
  user_pool_id = aws_cognito_user_pool.this.id

  generate_secret                      = false # public client; PKCE protects the code flow
  allowed_oauth_flows_user_pool_client = true
  allowed_oauth_flows                  = ["code"]
  allowed_oauth_scopes                 = ["openid", "profile", "email"]
  supported_identity_providers         = ["COGNITO"]
  callback_urls                        = var.callback_urls
  logout_urls                          = var.logout_urls

  explicit_auth_flows           = ["ALLOW_REFRESH_TOKEN_AUTH"]
  prevent_user_existence_errors = "ENABLED"
  enable_token_revocation       = true

  access_token_validity  = 15
  id_token_validity      = 15
  refresh_token_validity = 12
  token_validity_units {
    access_token  = "minutes"
    id_token      = "minutes"
    refresh_token = "hours"
  }

  # SEC-ID-04: each refresh issues a new refresh token; the old one stays valid only for the grace
  # window (retries). Needs AWS provider >= 5.98.
  refresh_token_rotation {
    feature                    = "ENABLED"
    retry_grace_period_seconds = 30
  }
}

# SEC-ID-08: email the user on risky sign-ins and act on them. Needs a verified SES identity
# (var.ses_source_arn); empty skips this resource. Texts are neutral and carry no health data.
# Password/MFA-change emails are NOT a Cognito feature (owner action, see README).
resource "aws_cognito_risk_configuration" "this" {
  count        = var.ses_source_arn != "" ? 1 : 0
  user_pool_id = aws_cognito_user_pool.this.id

  account_takeover_risk_configuration {
    notify_configuration {
      from       = var.risk_email_from
      source_arn = var.ses_source_arn

      block_email {
        subject   = "Sign-in blocked / Đăng nhập bị chặn"
        text_body = "We blocked a suspicious sign-in to your account. If it was you, try again later or reset your password. / Chúng tôi đã chặn một lần đăng nhập đáng ngờ vào tài khoản của bạn. Nếu là bạn, hãy thử lại sau hoặc đặt lại mật khẩu."
        html_body = "<p>We blocked a suspicious sign-in to your account. If it was you, try again later or reset your password.</p><p>Chúng tôi đã chặn một lần đăng nhập đáng ngờ vào tài khoản của bạn. Nếu là bạn, hãy thử lại sau hoặc đặt lại mật khẩu.</p>"
      }
      mfa_email {
        subject   = "Verify your sign-in / Xác minh đăng nhập"
        text_body = "We noticed a sign-in from a new device or location and asked for extra verification. If this was not you, reset your password. / Chúng tôi phát hiện đăng nhập từ thiết bị hoặc vị trí mới và yêu cầu xác minh thêm. Nếu không phải bạn, hãy đặt lại mật khẩu."
        html_body = "<p>We noticed a sign-in from a new device or location and asked for extra verification. If this was not you, reset your password.</p><p>Chúng tôi phát hiện đăng nhập từ thiết bị hoặc vị trí mới và yêu cầu xác minh thêm. Nếu không phải bạn, hãy đặt lại mật khẩu.</p>"
      }
      no_action_email {
        subject   = "New sign-in to your account / Đăng nhập mới vào tài khoản"
        text_body = "A sign-in to your account was seen from a new device or location. If this was not you, reset your password. / Có một lần đăng nhập vào tài khoản của bạn từ thiết bị hoặc vị trí mới. Nếu không phải bạn, hãy đặt lại mật khẩu."
        html_body = "<p>A sign-in to your account was seen from a new device or location. If this was not you, reset your password.</p><p>Có một lần đăng nhập vào tài khoản của bạn từ thiết bị hoặc vị trí mới. Nếu không phải bạn, hãy đặt lại mật khẩu.</p>"
      }
    }

    actions {
      low_action {
        event_action = "NO_ACTION"
        notify       = true
      }
      medium_action {
        event_action = "MFA_REQUIRED"
        notify       = true
      }
      high_action {
        event_action = "BLOCK"
        notify       = true
      }
    }
  }

  compromised_credentials_risk_configuration {
    event_filter = ["SIGN_IN", "SIGN_UP", "PASSWORD_CHANGE"]
    actions {
      event_action = "BLOCK"
    }
  }
}
