import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';
import { describe, expect, it } from 'vitest';
// @ts-expect-error plain .mjs without types
import { buildCsp } from '../../next.config.headers.mjs';

// R17-04. FE-SEC-04: no PHI in URL queries, path segments, analytics or RUM.
// Source scan (like web-storage-and-html.sec.test.ts): adding a query key, a PHI-named path
// variable, or an analytics SDK/script must change this test, so it is reviewed.
const SRC = join(__dirname, '..');
const ROOT = join(SRC, '..');

function sources(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) return sources(p);
    return /\.(ts|tsx)$/.test(name) && !/\.test\.tsx?$/.test(name) ? [p] : [];
  });
}
const files = sources(SRC).map((p) => ({ rel: relative(SRC, p), text: readFileSync(p, 'utf8') }));

const ALLOWED_QUERY_KEYS = new Set(['cursor']); // only keys used today; opaque / non-PHI
// Whole word parts (camelCase/snake split) so `context`/`denote` do not false-positive.
const PHI_WORD =
  /^(name|dob|birth|diagnos\w*|finding\w*|note\w*|text|phone|email|address|ocr|value|symptom\w*|medic\w*|ssn|cccd|insurance)$/;
const isPhi = (s: string) =>
  s.replace(/([a-z])([A-Z])/g, '$1 $2').toLowerCase().split(/[^a-z]+/).some((w) => PHI_WORD.test(w));

describe('FE-SEC-04: no PHI in URLs', () => {
  it('scans a real tree', () => expect(files.length).toBeGreaterThan(50));

  it('query-string keys are allowlisted and non-PHI', () => {
    const keys = new Set<string>();
    for (const f of files) {
      for (const m of f.text.matchAll(/[?&]([A-Za-z_][\w-]*)=/g)) keys.add(m[1]!);
      for (const m of f.text.matchAll(/searchParams\.(?:get|has|set|append)\(\s*['"]([^'"]+)['"]/g))
        keys.add(m[1]!);
    }
    expect([...keys].filter((k) => !ALLOWED_QUERY_KEYS.has(k))).toEqual([]);
    expect([...keys].filter(isPhi)).toEqual([]);
  });

  it('URLSearchParams / useSearchParams / router query strings are not used', () => {
    const hits = files.filter((f) =>
      /\bURLSearchParams\b|useSearchParams|router\.(push|replace)\([^)]*\?/.test(f.text),
    );
    expect(hits.map((f) => f.rel)).toEqual([]);
  });

  // Scans template literals only; string concatenation is not covered.
  it('path segments interpolate opaque ids only (no PHI-named variables)', () => {
    const urlLike = /`[^`\n]*(?:\/v1\/|\/shared\/|\/documents\/|\/profiles\/|\/sign-in)[^`\n]*`/g;
    const bad: string[] = [];
    for (const f of files)
      for (const m of f.text.matchAll(urlLike))
        for (const v of m[0].matchAll(/\$\{([^}]+)\}/g))
          if (isPhi(v[1]!)) bad.push(`${f.rel}: ${v[1]}`);
    expect(bad).toEqual([]);
  });
});

describe('FE-SEC-04: no analytics / RUM', () => {
  const VENDORS =
    /google-analytics|googletagmanager|gtag\(|@vercel\/analytics|@vercel\/speed-insights|web-vitals|reportWebVitals|sentry|datadog|posthog|mixpanel|segment\.(com|io)|amplitude|hotjar|fullstory|logrocket|newrelic|clarity\.ms|plausible|matomo|sendBeacon|next\/script|<script/i;

  it('no analytics/RUM SDK, beacon or third-party script in app code', () => {
    expect(files.filter((f) => VENDORS.test(f.text)).map((f) => f.rel)).toEqual([]);
  });

  it('no analytics/RUM dependency in package.json', () => {
    const pkg = JSON.parse(readFileSync(join(ROOT, 'package.json'), 'utf8'));
    const deps = Object.keys({ ...pkg.dependencies, ...pkg.devDependencies });
    expect(deps.filter((d) => VENDORS.test(d))).toEqual([]);
  });

  it('CSP allows only self + API/storage origins (no analytics host)', () => {
    const csp = buildCsp({ prod: true, nonce: 'n', apiOrigin: 'https://api.test', storageOrigin: 'https://s3.test' });
    const dir = (n: string): string[] =>
      csp.split('; ').find((d: string) => d.startsWith(n + ' '))!.split(' ').slice(1);
    expect(dir('connect-src')).toEqual(["'self'", 'https://api.test', 'https://s3.test']);
    expect(dir('script-src').filter((s) => /^https?:/.test(s))).toEqual([]);
  });
});
