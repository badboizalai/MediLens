import { readdirSync, readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { beforeAll, describe, expect, it } from 'vitest';

// R17-09. SEC-AP-05: the web BFF (Auth.js route handler + Next server actions) refuses cross-site
// state-changing requests. Runs the REAL Auth.js core with the app's own buildAuthConfig (the route
// handler is `handlers` from next-auth, a thin wrapper over @auth/core that vitest cannot load: its
// `next/server` import has no .js extension).
const ORIGIN = 'https://app.medilens.test';
const WEB = join(__dirname, '../..');
let run: (r: Request) => Promise<Response>;
const GET = (r: Request) => run(r);
const POST = (r: Request) => run(r);

beforeAll(async () => {
  process.env.AUTH_SECRET = 'test-secret-not-real-0123456789abcdef';
  process.env.AUTH_URL = ORIGIN;
  process.env.AUTH_OIDC_ISSUER = 'https://idp.test';
  process.env.AUTH_OIDC_CLIENT_ID = 'c';
  // @auth/core is a transitive dep of next-auth: resolve it from there.
  const core = createRequire(createRequire(import.meta.url).resolve('next-auth')).resolve('@auth/core');
  const { Auth } = await import(/* @vite-ignore */ pathToFileURL(core).href);
  const { buildAuthConfig } = await import('@/lib/auth/config');
  run = (r) => Auth(r, { ...buildAuthConfig(), basePath: '/api/auth', secret: process.env.AUTH_SECRET }); // next-auth sets this basePath
});

const form = (path: string, init: { origin?: string; cookie?: string; body?: string } = {}) =>
  new Request(`${ORIGIN}/api/auth/${path}`, {
    method: 'POST',
    headers: {
      'content-type': 'application/x-www-form-urlencoded',
      ...(init.origin ? { origin: init.origin } : {}),
      ...(init.cookie ? { cookie: init.cookie } : {}),
    },
    body: init.body ?? 'callbackUrl=/',
  });

describe('SEC-AP-05 Auth.js CSRF (double-submit token)', () => {
  it('serves a csrf token and sets an HttpOnly SameSite cookie', async () => {
    const res = await GET(new Request(`${ORIGIN}/api/auth/csrf`));
    const setCookie = res.headers.get('set-cookie') ?? '';
    expect(setCookie).toMatch(/csrf-token/);
    expect(setCookie).toMatch(/HttpOnly/i);
    expect(setCookie).toMatch(/SameSite=Lax/i);
    expect(setCookie).toMatch(/Secure/i); // AUTH_URL is https
  });

  it.each(['signin/oidc', 'signout'])('refuses a cross-origin POST to %s without a CSRF token', async (p) => {
    const res = await POST(form(p, { origin: 'https://evil.test' }));
    const loc = res.headers.get('location') ?? '';
    expect(loc).toMatch(/error=/);
    expect(loc).not.toContain('idp.test'); // never reaches the IdP redirect
  });

  it('refuses a POST whose body token does not match the cookie token', async () => {
    const res = await POST(
      form('signin/oidc', {
        origin: 'https://evil.test',
        cookie: '__Host-authjs.csrf-token=aaa%7Cbbb',
        body: 'csrfToken=forged&callbackUrl=/',
      }),
    );
    expect(res.headers.get('location') ?? '').not.toContain('idp.test');
  });
});

describe('SEC-AP-05 server actions', () => {
  it('does not widen the built-in Origin==Host check (no serverActions.allowedOrigins)', () => {
    expect(readFileSync(join(WEB, 'next.config.mjs'), 'utf8')).not.toMatch(/allowedOrigins/);
  });
  it('has no hand-written mutating route handlers besides Auth.js', () => {
    const routes = (readdirSync(join(WEB, 'src/app'), { recursive: true }) as string[])
      .filter((f) => /(^|[\\/])route\.tsx?$/.test(f))
      .map((f) => `src/app/${f.replace(/\\/g, '/')}`);
    expect(routes).toEqual(['src/app/api/auth/[...nextauth]/route.ts']);
  });
});
