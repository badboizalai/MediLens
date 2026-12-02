import { describe, expect, it } from 'vitest';
import { buildAuthConfig } from './config';

describe('buildAuthConfig', () => {
  it('builds an OIDC provider with PKCE from env', () => {
    const cfg = buildAuthConfig({
      AUTH_OIDC_ISSUER: 'https://idp.example/realms/x',
      AUTH_OIDC_CLIENT_ID: 'cid',
      AUTH_OIDC_CLIENT_SECRET: 'secret',
    } as unknown as NodeJS.ProcessEnv);
    const p = cfg.providers[0] as unknown as Record<string, unknown>;
    expect(p.type).toBe('oidc');
    expect(p.issuer).toBe('https://idp.example/realms/x');
    expect(p.clientId).toBe('cid');
    expect(p.clientSecret).toBe('secret');
    expect(p.checks).toEqual(['pkce', 'state']);
    expect(p.client).toBeUndefined();
  });

  it('public client (Cognito): no secret, token auth none, PKCE code flow', () => {
    const cfg = buildAuthConfig({
      AUTH_OIDC_ISSUER: 'https://cognito-idp.ap-southeast-1.amazonaws.com/pool',
      AUTH_OIDC_CLIENT_ID: 'cid',
    } as unknown as NodeJS.ProcessEnv);
    const p = cfg.providers[0] as unknown as Record<string, unknown>;
    expect('clientSecret' in p).toBe(false);
    expect(p.client).toEqual({ token_endpoint_auth_method: 'none' });
    expect(p.checks).toEqual(['pkce', 'state']);
    expect(p.authorization).toEqual({
      params: { scope: 'openid profile email', response_type: 'code' },
    });
  });

  it('uses a JWT session (cookie) and custom sign-in page', () => {
    const cfg = buildAuthConfig({} as NodeJS.ProcessEnv);
    expect(cfg.session?.strategy).toBe('jwt');
    expect(cfg.pages?.signIn).toBe('/sign-in');
  });
});
