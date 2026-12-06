import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';
import { describe, expect, it } from 'vitest';
import { buildAuthConfig } from '@/lib/auth/config';

// R13-04. SEC-ID-05 / FE-SEC-01 (no tokens in browser storage), SEC-AP-03 (no raw HTML sinks),
// SEC-ID-05 (Auth.js cookie defaults: HttpOnly, SameSite, Secure in prod are not overridden).
const SRC = join(__dirname, '..');

function sources(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) return sources(p);
    return /\.(ts|tsx)$/.test(name) && !/\.test\.tsx?$/.test(name) ? [p] : [];
  });
}

const files = sources(SRC).map((p) => ({ rel: relative(SRC, p), text: readFileSync(p, 'utf8') }));

describe('web source hygiene', () => {
  it('scans a real tree', () => expect(files.length).toBeGreaterThan(50));

  it('SEC-ID-05: no localStorage, sessionStorage or document.cookie in app code', () => {
    const hits = files.filter((f) =>
      /\b(localStorage|sessionStorage)\b|document\.cookie/.test(f.text),
    );
    expect(hits.map((f) => f.rel)).toEqual([]);
  });

  it('SEC-AP-03: dangerouslySetInnerHTML only in the allowlisted design-token <style>', () => {
    const hits = files.filter((f) => f.text.includes('dangerouslySetInnerHTML')).map((f) => f.rel);
    expect(hits).toEqual(['components/ui/index.tsx']);
    const ui = files.find((f) => f.rel === 'components/ui/index.tsx')!.text;
    expect(ui).toContain('__html: cssVariables()'); // static theme CSS, never user or LLM text
  });

  it('SEC-AP-03: no eval / new Function / document.write / innerHTML assignment', () => {
    const hits = files.filter((f) =>
      /\beval\(|new Function\(|document\.write\(|\.innerHTML\s*=/.test(f.text),
    );
    expect(hits.map((f) => f.rel)).toEqual([]);
  });
});

describe('auth session config', () => {
  const cfg = buildAuthConfig({
    AUTH_OIDC_ISSUER: 'https://idp.test',
    AUTH_OIDC_CLIENT_ID: 'c',
  } as unknown as NodeJS.ProcessEnv);

  it('SEC-ID-05: session lives in the Auth.js cookie, short-lived, defaults not weakened', () => {
    expect(cfg.session?.strategy).toBe('jwt');
    expect(cfg.session?.maxAge).toBeLessThanOrEqual(30 * 60);
    expect(cfg.cookies).toBeUndefined(); // custom cookie options would drop HttpOnly/Secure/SameSite defaults
    expect(cfg.useSecureCookies).not.toBe(false);
  });

  it('SEC-ID-01: authorization code flow with PKCE and state, never implicit', () => {
    const p = (cfg.providers as unknown as Array<Record<string, any>>)[0];
    expect(p.checks).toEqual(expect.arrayContaining(['pkce', 'state']));
    expect(p.authorization.params.response_type).toBe('code');
  });
});
