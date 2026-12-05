import { expect, test, type Page } from '@playwright/test';
import { DOC_ID, mockApi, PROFILE_ID } from './fixtures/api';
import { signInAs } from './fixtures/session';

// TC-CSP-01 (R11-05): the nonce CSP (apps/web/src/middleware.ts) raises no violation on any route.
// Meaningful against a production build (NODE_ENV=production drops 'unsafe-eval'); dev also passes but proves less.
// Collects `securitypolicyviolation` events and console messages that mention the policy.

const SHARE_ID = '33333333-3333-4333-8333-333333333333';
const json = (body: unknown) => ({ status: 200, contentType: 'application/json', body: JSON.stringify(body) });
const finding = (region_code: string, severity: string, unit_code: string | null = null) => ({
  region_code, laterality: null, severity, unit_code, is_metastasis: false,
  observed_at: '2026-01-02T00:00:00Z', document_id: DOC_ID, label: null,
});

async function mockData(page: Page) {
  const findings = [finding('heart', 'mild'), finding('liver', 'moderate'), finding('brain', 'severe'), finding('tooth_16', 'mild', 'dental')];
  await page.route('**/v1/profiles/*/findings*', (r) => r.fulfill(json({ findings, observations: [], next_cursor: null })));
  await page.route('**/v1/profiles/*/shares', (r) => r.fulfill(json([])));
  await page.route('**/v1/me', (r) => r.fulfill(json({ sub: 'user-a' })));
  await page.route(`**/v1/shared/${SHARE_ID}`, (r) =>
    r.fulfill(json({ share_id: SHARE_ID, scope: 'findings:read', expires_at: '2099-01-01T00:00:00Z', status: 'active' })));
  await page.route(`**/v1/shared/${SHARE_ID}/findings*`, (r) => r.fulfill(json({ findings: findings.slice(0, 2), next_cursor: null })));
}

const ROUTES = [
  ['home', '/', false],
  ['sign-in', '/sign-in', false],
  ['unknown path (404)', '/no-such-page', false],
  ['dashboard', '/dashboard', true],
  ['upload', '/upload', true],
  ['progress', `/documents/${DOC_ID}/progress`, true],
  ['review', `/documents/${DOC_ID}/review`, true],
  ['body viewer', `/profiles/${PROFILE_ID}/body`, true],
  ['dental', `/profiles/${PROFILE_ID}/dental`, true],
  ['timeline', `/profiles/${PROFILE_ID}/timeline`, true],
  ['sharing', `/profiles/${PROFILE_ID}/sharing`, true],
  ['privacy settings', '/settings/privacy', true],
  ['shared view', `/shared/${SHARE_ID}`, true],
  ['ct viewer', '/ct-viewer', true],
] as const;

for (const [name, path, auth] of ROUTES) {
  for (const locale of ['en', 'vi']) {
    test(`TC-CSP-01 ${name} (${locale}) has no CSP violation`, async ({ page, context, baseURL }) => {
      const seen: string[] = [];
      await page.addInitScript(() =>
        document.addEventListener('securitypolicyviolation', (e) => {
          (window as unknown as { __csp: string[] }).__csp = [
            ...((window as unknown as { __csp?: string[] }).__csp ?? []),
            `${e.violatedDirective} blocked=${e.blockedURI} src=${e.sourceFile}:${e.lineNumber}`,
          ];
        }),
      );
      page.on('console', (m) => {
        if (/content security policy|refused to (load|execute|apply|connect|create)/i.test(m.text())) seen.push(`console: ${m.text()}`);
      });
      if (auth) await signInAs(context, baseURL!);
      await mockApi(page, { statuses: ['needs_review'] });
      await mockData(page);
      await page.goto(`/${locale}${path === '/' ? '' : path}`);
      await page.waitForLoadState('networkidle');
      seen.push(...(await page.evaluate(() => (window as unknown as { __csp?: string[] }).__csp ?? [])));
      console.log(`CSP ${name} ${locale}: violations=${seen.length}`);
      expect(seen, seen.join('\n')).toEqual([]);
    });
  }
}
