import { describe, expect, it } from 'vitest';
// @ts-ignore -- plain .mjs shared with next.config.mjs
import { buildCsp, buildSecurityHeaders } from '../../next.config.headers.mjs';

const prod = { prod: true, apiOrigin: 'https://api.medilens.test/v1', storageOrigin: 'https://s3.test', nonce: 'abc123' };
const dir = (csp: string, name: string) => csp.split('; ').find((d) => d.startsWith(name)) ?? '';

describe('CSP', () => {
  const csp: string = buildCsp(prod);

  it('is locked down in production', () => {
    expect(dir(csp, 'default-src')).toBe("default-src 'self'");
    expect(dir(csp, 'script-src')).toBe("script-src 'self' 'nonce-abc123' 'strict-dynamic' 'wasm-unsafe-eval'");
    expect(dir(csp, 'object-src')).toBe("object-src 'none'");
    expect(dir(csp, 'frame-ancestors')).toBe("frame-ancestors 'none'");
    expect(dir(csp, 'base-uri')).toBe("base-uri 'self'");
  });

  it('connect-src is self + API origin + storage origin only', () => {
    expect(dir(csp, 'connect-src')).toBe("connect-src 'self' https://api.medilens.test https://s3.test");
  });

  it('keeps the 3D viewer working (blob workers, data/blob textures)', () => {
    expect(dir(csp, 'worker-src')).toContain('blob:');
    expect(dir(csp, 'img-src')).toContain('blob:');
  });

  it('img-src allows the storage origin for presigned page images', () => {
    expect(dir(csp, 'img-src')).toBe("img-src 'self' data: blob: https://s3.test");
  });

  it('dev relaxes eval and HMR only', () => {
    const dev: string = buildCsp({ prod: false, nonce: 'n' });
    expect(dir(dev, 'script-src')).toBe("script-src 'self' 'nonce-n' 'strict-dynamic' 'wasm-unsafe-eval' 'unsafe-eval'");
    expect(dir(dev, 'connect-src')).toContain('ws:');
  });

  it('upgrade-insecure-requests: on by default in prod, off with opt-out, never in dev', () => {
    expect(csp.split('; ')).toContain('upgrade-insecure-requests');
    expect(buildCsp({ ...prod, upgradeInsecure: false }).split('; ')).not.toContain('upgrade-insecure-requests');
    expect(buildCsp({ prod: false, nonce: 'n' }).split('; ')).not.toContain('upgrade-insecure-requests');
  });

  it('ignores a malformed API origin', () => {
    expect(dir(buildCsp({ prod: true, nonce: 'n', apiOrigin: 'not a url' }), 'connect-src')).toBe("connect-src 'self'");
  });
});

describe('response headers', () => {
  const h = Object.fromEntries(
    (buildSecurityHeaders() as { key: string; value: string }[]).map((x) => [x.key, x.value]),
  );

  it('leaves the CSP to the middleware (per-request nonce, no duplicate header)', () => {
    expect(h['Content-Security-Policy']).toBeUndefined();
  });

  it('sets the required set', () => {
    expect(h['X-Content-Type-Options']).toBe('nosniff');
    expect(h['Referrer-Policy']).toBe('strict-origin-when-cross-origin');
    expect(h['Strict-Transport-Security']).toContain('max-age=');
    expect(h['Cross-Origin-Opener-Policy']).toBe('same-origin');
    expect(h['Permissions-Policy']).toContain('camera=(self)');
    expect(h['Permissions-Policy']).toContain('microphone=()');
  });
});
