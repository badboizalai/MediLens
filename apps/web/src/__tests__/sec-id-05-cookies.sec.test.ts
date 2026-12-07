import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
import { describe, expect, it } from 'vitest';
import { buildAuthConfig } from '@/lib/auth/config';

// R17-05 SEC-ID-05: drive the real Auth.js handler with the real config and read the Set-Cookie
// flags it emits (HttpOnly, Secure, SameSite) for both the CSRF and the session cookie.
const SECRET = 'test-only-secret-not-a-real-one-0123456789';
const env = { AUTH_OIDC_ISSUER: 'https://idp.test', AUTH_OIDC_CLIENT_ID: 'c' };
// @auth/core is next-auth's own engine (not a direct dep); next-auth/index needs next/server, which
// plain Node ESM cannot resolve under vitest. Same Auth() handler, same config.
const req = createRequire(createRequire(import.meta.url).resolve('next-auth'));
const core = (n: string) => import(pathToFileURL(req.resolve(n)).href);
const { Auth } = await core('@auth/core');
const { encode } = await core('@auth/core/jwt');
const cfg = { ...buildAuthConfig(env as unknown as NodeJS.ProcessEnv), secret: SECRET, basePath: '/api/auth' };

async function setCookies(url: string, cookie = ''): Promise<string[]> {
  const res = await Auth(new Request(url, { headers: cookie ? { cookie } : {} }), cfg);
  return res.headers.getSetCookie();
}

describe('SEC-ID-05 real Auth.js Set-Cookie flags', () => {
  it.each([
    ['https://app.test', '__Host-authjs.csrf-token'],
    ['http://localhost:3000', 'authjs.csrf-token'],
  ])('CSRF cookie on %s is HttpOnly + SameSite', async (origin, name) => {
    const c = (await setCookies(`${origin}/api/auth/csrf`)).find((x) => x.startsWith(`${name}=`))!;
    expect(c).toBeDefined();
    expect(c).toMatch(/;\s*HttpOnly/i);
    expect(c).toMatch(/;\s*SameSite=(Lax|Strict)/i);
    expect(c).toMatch(/;\s*Path=\//i);
    if (origin.startsWith('https')) expect(c).toMatch(/;\s*Secure/i);
  });

  it('session cookie over https: __Secure- prefix, HttpOnly, Secure, SameSite, expiry <= 30 min', async () => {
    const jwt = await encode({
      token: { sub: 'u1', name: 'Synthetic' },
      secret: SECRET,
      salt: '__Secure-authjs.session-token',
      maxAge: 1800,
    });
    const cookies = await setCookies(
      'https://app.test/api/auth/session',
      `__Secure-authjs.session-token=${jwt}`,
    );
    const c = cookies.find((x) => x.startsWith('__Secure-authjs.session-token='))!;
    expect(c).toBeDefined();
    expect(c).toMatch(/;\s*HttpOnly/i);
    expect(c).toMatch(/;\s*Secure/i);
    expect(c).toMatch(/;\s*SameSite=(Lax|Strict)/i);
    const exp = /Expires=([^;]+)/i.exec(c)![1];
    expect(new Date(exp).getTime() - Date.now()).toBeLessThanOrEqual(30 * 60 * 1000 + 5000);
  });
});
