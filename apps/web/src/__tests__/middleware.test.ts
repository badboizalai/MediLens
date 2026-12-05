import { NextRequest } from 'next/server';
import { afterEach, describe, expect, it, vi } from 'vitest';

const dir = (csp: string, name: string) => csp.split('; ').find((d) => d.startsWith(name)) ?? '';
const nonceOf = (csp: string) => /'nonce-([^']+)'/.exec(dir(csp, 'script-src'))?.[1];

async function run(path: string, env = 'production') {
  vi.stubEnv('NODE_ENV', env);
  vi.resetModules();
  const { default: middleware } = await import('../middleware');
  const res = middleware(new NextRequest(`http://localhost:3000${path}`));
  const csp = res.headers.get('content-security-policy') ?? '';
  // Next forwards request-header overrides to the render as x-middleware-request-*.
  const reqHeader = (k: string) => res.headers.get(`x-middleware-request-${k}`);
  return { res, csp, reqHeader };
}

afterEach(() => vi.unstubAllEnvs());

describe('middleware CSP', () => {
  it('drops script unsafe-inline/eval in production and uses a nonce + strict-dynamic', async () => {
    const { csp } = await run('/vi/dashboard');
    const script = dir(csp, 'script-src');
    expect(script).toMatch(/^script-src 'self' 'nonce-[A-Za-z0-9+/=]{16,}' 'strict-dynamic' 'wasm-unsafe-eval'$/);
    expect(script).not.toContain('unsafe-inline');
    expect(script).not.toMatch(/(?<!wasm-)unsafe-eval/); // wasm-unsafe-eval (Draco/meshopt) is allowed, JS eval is not
  });

  it('issues a fresh nonce per request', async () => {
    const a = nonceOf((await run('/vi/dashboard')).csp);
    const b = nonceOf((await run('/vi/dashboard')).csp);
    expect(a).toBeTruthy();
    expect(a).not.toBe(b);
  });

  it('passes the same nonce and CSP to the render via request headers', async () => {
    const { csp, reqHeader } = await run('/vi/dashboard');
    expect(reqHeader('x-nonce')).toBe(nonceOf(csp));
    expect(reqHeader('content-security-policy')).toBe(csp);
  });

  it('keeps i18n routing (unprefixed path redirects to the default locale) with the CSP', async () => {
    const { res, csp } = await run('/dashboard');
    expect(res.status).toBe(307);
    expect(res.headers.get('location')).toBe('http://localhost:3000/vi/dashboard');
    expect(nonceOf(csp)).toBeTruthy();
  });

  it('also covers non-page paths (API, public files) without locale routing', async () => {
    const { res, csp } = await run('/api/auth/session');
    expect(res.headers.get('location')).toBeNull();
    expect(res.headers.get('x-middleware-rewrite')).toBeNull();
    expect(nonceOf(csp)).toBeTruthy();
  });

  it('keeps unsafe-eval in dev only', async () => {
    expect(dir((await run('/vi', 'development')).csp, 'script-src')).toContain("'unsafe-eval'");
  });
});
