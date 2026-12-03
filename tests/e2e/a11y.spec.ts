import { createRequire } from 'node:module';
import path from 'node:path';
import { expect, test, type Page } from '@playwright/test';
import { DOC_ID, mockApi, PROFILE_ID } from './fixtures/api';
import { signInAs } from './fixtures/session';

// TC-A11Y-01 (S12-T118): axe WCAG 2.0/2.1/2.2 A+AA on every main route; fails on serious/critical.
// axe-core is only installed under apps/web (pnpm), so resolve it from there (same trick as fixtures/session.ts).
const axeSource = (
  createRequire(path.resolve(__dirname, '../../apps/web/package.json'))('axe-core') as { source: string }
).source;
// The share watermark is aria-hidden decorative text (1.4.3 exempts pure decoration), so it is excluded.
const TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];

const SHARE_ID = '33333333-3333-4333-8333-333333333333';
const GRANTEE = '44444444-4444-4444-8444-444444444444';
const finding = (region_code: string, severity: string, is_metastasis = false, unit_code: string | null = null) => ({
  region_code, laterality: null, severity, unit_code, is_metastasis,
  observed_at: '2026-01-02T00:00:00Z', document_id: DOC_ID, label: null,
});
const json = (body: unknown) => ({ status: 200, contentType: 'application/json', body: JSON.stringify(body) });

async function mockData(page: Page) {
  const findings = [finding('heart', 'mild'), finding('liver', 'moderate'), finding('brain', 'severe'), finding('tooth_16', 'mild', false, 'dental')];
  await page.route('**/v1/profiles/*/findings*', (r) =>
    r.fulfill(json({ findings, observations: [{ name: 'Hb', value: '12', unit: 'g/dL', loinc_code: null, ref_low: null, ref_high: null, observed_at: null, document_id: DOC_ID }], next_cursor: null })),
  );
  await page.route('**/v1/profiles/*/shares', (r) =>
    r.fulfill(json([{ id: SHARE_ID, profile_id: PROFILE_ID, grantee_user_id: GRANTEE, scope: 'findings:read', expires_at: '2099-01-01T00:00:00Z', revoked_at: null }])),
  );
  await page.route('**/v1/me', (r) => r.fulfill(json({ sub: GRANTEE })));
  await page.route(`**/v1/shared/${SHARE_ID}`, (r) =>
    r.fulfill(json({ share_id: SHARE_ID, scope: 'findings:read', expires_at: '2099-01-01T00:00:00Z', status: 'active' })),
  );
  await page.route(`**/v1/shared/${SHARE_ID}/findings*`, (r) =>
    r.fulfill(json({ findings: findings.slice(0, 2).map(({ document_id: _d, ...f }) => f), next_cursor: null })),
  );
}

const ROUTES = [
  ['home', '/en', false],
  ['sign-in', '/en/sign-in', false],
  ['dashboard', '/en/dashboard', true],
  ['upload', '/en/upload', true],
  ['progress', `/en/documents/${DOC_ID}/progress`, true],
  ['review', `/en/documents/${DOC_ID}/review`, true],
  ['body viewer', `/en/profiles/${PROFILE_ID}/body`, true],
  ['dental', `/en/profiles/${PROFILE_ID}/dental`, true],
  ['timeline', `/en/profiles/${PROFILE_ID}/timeline`, true],
  ['sharing', `/en/profiles/${PROFILE_ID}/sharing`, true],
  ['privacy settings', '/en/settings/privacy', true],
  ['shared view', `/en/shared/${SHARE_ID}`, true],
] as const;

type Violation = { id: string; impact: string; nodes: { target: string[] }[] };

for (const [name, url, auth] of ROUTES) {
  for (const locale of ['en', 'vi']) {
    test(`TC-A11Y-01 axe: ${name} (${locale}) has no serious/critical violations`, async ({ page, context, baseURL }) => {
      if (auth) await signInAs(context, baseURL!);
      await mockApi(page, { statuses: ['needs_review'] });
      await mockData(page);
      await page.goto(url.replace('/en', `/${locale}`));
      await page.locator('h1').first().waitFor();
      await page.waitForLoadState('networkidle');
      // WCAG 2.4.2: a non-empty title; non-home pages carry their own "<Page> · MediLens".
      const title = await page.title();
      expect(title).toContain('MediLens');
      if (name !== 'home') expect(title).toMatch(/\S .*· MediLens$/);
      await page.evaluate(axeSource);
      const violations = (await page.evaluate(
        (tags) =>
          (window as unknown as { axe: { run: (c: unknown, o: unknown) => Promise<{ violations: Violation[] }> } }).axe
            .run({ exclude: [['[data-testid="watermark"]']] } as never, { runOnly: { type: 'tag', values: tags } })
            .then((r) => r.violations),
        TAGS,
      )) as Violation[];
      const bad = violations.filter((v) => v.impact === 'serious' || v.impact === 'critical');
      const summary = bad.map((v) => `${v.impact} ${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(' | ')}`);
      console.log(`AXE ${name} ${locale}: total=${violations.length} serious/critical=${bad.length} ${violations.map((v) => `${v.impact}:${v.id}`).join(',')}`);
      expect(summary, summary.join('\n')).toEqual([]);
    });
  }
}

// Keyboard-only: every route can be tabbed through without a trap, and each stop shows a visible focus indicator (2.1.2, 2.4.7).
for (const [name, url] of ROUTES.filter(([, u]) => u.includes('/profiles/') || u.includes('/upload') || u.includes('/review') || u.includes('/shared/'))) {
  test(`TC-A11Y-02 keyboard: ${name} has no focus trap and visible focus`, async ({ page, context, baseURL }) => {
    await signInAs(context, baseURL!);
    await mockApi(page, { statuses: ['needs_review'] });
    await mockData(page);
    await page.goto(url);
    await page.locator('h1').first().waitFor();
    await page.waitForLoadState('networkidle');
    const seen = new Set<string>();
    let wrapped = false;
    for (let i = 0; i < 120 && !wrapped; i++) {
      await page.keyboard.press('Tab');
      const stop = await page.evaluate(() => {
        const el = document.activeElement as HTMLElement | null;
        // NEXTJS-PORTAL is the dev-only error overlay; reaching it means focus left the page content.
        if (!el || el === document.body || el.tagName === 'NEXTJS-PORTAL') return null;
        const cs = getComputedStyle(el);
        const visible = (cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) > 0) || cs.boxShadow !== 'none';
        const path = (n: Element): string => (n.parentElement ? `${path(n.parentElement)}>${n.tagName}${[...n.parentElement.children].indexOf(n)}` : n.tagName);
        return { id: path(el), visible, desc: `${el.tagName} ${el.getAttribute('aria-label') ?? el.textContent?.slice(0, 30) ?? ''}` };
      });
      if (!stop) { wrapped = true; break; }
      if (seen.has(stop.id)) { wrapped = true; break; }
      seen.add(stop.id);
      expect(stop.visible, `no visible focus indicator on ${stop.desc}`).toBe(true);
    }
    expect(wrapped, 'focus never left the page / revisited an element: possible keyboard trap').toBe(true);
    expect(seen.size).toBeGreaterThan(1);
  });
}
