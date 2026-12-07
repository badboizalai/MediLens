import { expect, test } from '@playwright/test';
import { signInAs } from './fixtures/session';

// R12-05: CT slice viewer smoke on the production build. The flag is OFF for real users; only this test forces it ON
// by mocking GET /v1/flags (no app change). Synthetic slices only. BR-042: the illustration-only label must be visible.
// CSP pattern as in csp.spec.ts (R11-05): securitypolicyviolation events + policy-related console messages.

test('TC-CT-SMOKE-01 CT viewer (flag forced ON) shows the BR-042 label, renders slices, raises no CSP violation', async ({ page, context, baseURL }) => {
  const seen: string[] = [];
  const chunks: string[] = [];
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
  page.on('response', (r) => {
    if (/\/static\/chunks\/cornerstone/.test(r.url())) chunks.push(r.url());
  });
  await signInAs(context, baseURL!);
  await page.route('**/v1/flags', (r) =>
    r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ ct_viewer: true }) }));

  await page.goto('/en/ct-viewer');

  await expect(page.getByText('Illustration only — not a medical image reading.')).toBeVisible();
  const canvas = page.getByRole('img', { name: /^Illustration, slice 1 of \d+/ });
  await expect(canvas).toBeVisible();
  // The viewport actually drew something: more than one distinct pixel value on the canvas.
  const distinct = await canvas.evaluate((el) => {
    const c = el as HTMLCanvasElement;
    const d = c.getContext('2d')!.getImageData(0, 0, c.width, c.height).data;
    const vals = new Set<number>();
    for (let i = 0; i < d.length; i += 4) vals.add(d[i]!);
    return vals.size;
  });
  expect(distinct).toBeGreaterThan(1);
  await expect.poll(() => chunks.length, { message: 'lazy cornerstone chunk was fetched' }).toBeGreaterThan(0);

  await page.waitForLoadState('networkidle');
  seen.push(...(await page.evaluate(() => (window as unknown as { __csp?: string[] }).__csp ?? [])));
  console.log(`CSP ct-viewer smoke: violations=${seen.length}, cornerstone chunks=${chunks.length}`);
  expect(seen, seen.join('\n')).toEqual([]);
});
