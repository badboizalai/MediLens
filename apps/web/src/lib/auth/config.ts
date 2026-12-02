import type { NextAuthConfig } from 'next-auth';

/**
 * Generic OIDC provider built from env (Keycloak locally, Cognito in AWS).
 * Authorization-code flow with PKCE. Cognito's web client is public (no secret, #162): when
 * AUTH_OIDC_CLIENT_SECRET is unset, no secret is sent and the token endpoint auth method is `none`.
 */
export function buildAuthConfig(env: NodeJS.ProcessEnv = process.env): NextAuthConfig {
  const secret = env.AUTH_OIDC_CLIENT_SECRET;
  return {
    providers: [
      {
        id: 'oidc',
        name: 'MediLens',
        type: 'oidc',
        issuer: env.AUTH_OIDC_ISSUER,
        clientId: env.AUTH_OIDC_CLIENT_ID,
        ...(secret ? { clientSecret: secret } : { client: { token_endpoint_auth_method: 'none' } }),
        checks: ['pkce', 'state'],
        authorization: { params: { scope: 'openid profile email', response_type: 'code' } },
      },
    ],
    session: { strategy: 'jwt', maxAge: 60 * 30 },
    pages: { signIn: '/sign-in' },
    trustHost: true,
  };
}
