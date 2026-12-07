import { createRequire } from 'node:module';
import path from 'node:path';
import { expect, test, type Page } from '@playwright/test';
import { DOC_ID, mockApi, PROFILE_ID } from './fixtures/api';
import { signInAs } from './fixtures/session';

// R13-09: keyboard-only and assistive-tech paths of the body viewer (2D map + 3D accessible alternative) and the review screen.
// Stands in for manual checks; real screen readers (NVDA/VoiceOver) were not run, so "announced" = accessible name / live region in the DOM.
const axeSource = (createRequire(path.resolve(__dirname, '../../apps/web/package.json'))('axe-core') as { source: string }).source;
const TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
const json = (body: unknown) => ({ status: 200, contentType: 'application/json', body: JSON.stringify(body) });
const finding = (region_code: string, severity: string) => ({
  region_code, laterality: null, severity, unit_code: null, is_metastasis: false,
  observed_at: '2026-01-02T00:00:00Z', document_id: DOC_ID, label: null,
});
const FINDINGS = [finding('heart', 'mild'), finding('liver', 'moderate'), finding('brain', 'severe')];
const NOTE = /illustration to help you understand, not medical advice/;

async function setup(page: Page, context: Parameters<typeof signInAs>[0], baseURL: string) {
  await signInAs(context, baseURL);
  await mockApi(page, { statuses: ['needs_review'] });
  await page.route('**/v1/profiles/*/findings*', (r) => r.fulfill(json({ findings: FINDINGS, observations: [], next_cursor: null })));
  await page.route('**/v1/profiles/*/anatomy', (r) => r.fulfill(json({ organ_status: [], devices: [], variants: [] })));
}

async function axeBad(page: Page) {
  await page.evaluate(axeSource);
  const v = (await page.evaluate(
    (tags) =>
      (window as any).axe
        .run(document, { runOnly: { type: 'tag', values: tags } })
        .then((r: any) => r.violations.map((x: any) => ({ id: x.id, impact: x.impact, n: x.nodes.map((n: any) => n.target.join(' ')) }))),
    TAGS,
  )) as { id: string; impact: string; n: string[] }[];
  return v.filter((x) => x.impact === 'serious' || x.impact === 'critical').map((x) => `${x.impact} ${x.id}: ${x.n.join(' | ')}`);
}

const hasFocusRing = (page: Page) =>
  page.evaluate(() => {
    const cs = getComputedStyle(document.activeElement!);
    return (cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) > 0) || cs.boxShadow !== 'none';
  });

async function openBody(page: Page, mode: '2d' | '3d') {
  await page.goto(`/en/profiles/${PROFILE_ID}/body`);
  await page.locator('h1').first().waitFor();
  const toggle = page.getByRole('button', { name: /Switch to (2D map|3D view)/ });
  await toggle.waitFor();
  const want = mode === '2d' ? 'Switch to 3D view' : 'Switch to 2D map';
  if ((await toggle.textContent()) !== want) await toggle.click();
  await page.waitForLoadState('networkidle');
}

test.describe('R13-09 body viewer 2D map', () => {
  test.beforeEach(async ({ page, context, baseURL }) => {
    await setup(page, context, baseURL!);
    await openBody(page, '2d');
  });

  test('every region is reachable by Tab, named with label + severity, with a visible focus ring', async ({ page }) => {
    const expected = { heart: /Heart.*mild/i, liver: /Liver.*moderate/i, brain: /Brain.*severe/i };
    const seen = new Map<string, string>();
    for (let i = 0; i < 80 && seen.size < 3; i++) {
      await page.keyboard.press('Tab');
      const info = await page.evaluate(() => {
        const el = document.activeElement as HTMLElement;
        return { region: el.getAttribute('data-region'), name: el.getAttribute('aria-label') ?? '' };
      });
      if (info.region) {
        seen.set(info.region, info.name);
        expect(await hasFocusRing(page), `focus ring on ${info.region}`).toBe(true);
      }
    }
    for (const [code, re] of Object.entries(expected)) expect(seen.get(code), code).toMatch(re);
  });

  test('BR-042 note is visible; axe has no serious/critical', async ({ page }) => {
    await expect(page.getByText(NOTE).first()).toBeVisible();
    expect(await axeBad(page)).toEqual([]);
  });

  test('side toggle works with Space and Enter and reports state via aria-pressed', async ({ page }) => {
    const back = page.getByRole('button', { name: 'Back', exact: true });
    await back.focus();
    await page.keyboard.press('Space');
    await expect(back).toHaveAttribute('aria-pressed', 'true');
    const front = page.getByRole('button', { name: 'Front', exact: true });
    await front.focus();
    await page.keyboard.press('Enter');
    await expect(front).toHaveAttribute('aria-pressed', 'true');
  });

  test('a focused region shows its label as a tooltip (1.4.13)', async ({ page }) => {
    const heart = page.locator('[data-region="heart"]');
    await heart.focus();
    await expect(page.getByRole('tooltip')).toContainText(/Heart/);
  });
});

// R15-04: headless Firefox in the official docker image has no WebGL (AllowWebgl2:false), so the viewer falls back to the 2D map
// and the 3D accessible-alternative list never renders. Environment limit, not a product defect: skip the list tests on Firefox only
// (never weakened; on chromium and webkit a missing WebGL must fail, not skip) and assert the fallback instead.
const hasWebgl = (page: Page) => page.evaluate(() => !!document.createElement('canvas').getContext('webgl2'));

test('R15-04 without WebGL the viewer falls back to the 2D map and says so', async ({ page, context, baseURL }) => {
  await setup(page, context, baseURL!);
  test.skip(await hasWebgl(page), 'WebGL available: the 3D tests below cover this browser');
  await page.goto(`/en/profiles/${PROFILE_ID}/body`);
  await page.getByRole('button', { name: 'Switch to 3D view' }).click();
  await expect(page.getByText('Switched to the 2D map because the 3D view could not load.')).toBeVisible();
  await expect(page.locator('[data-region="heart"]')).toHaveAttribute('aria-label', /Heart.*mild/i);
});

test.describe('R13-09 body viewer 3D accessible alternative', () => {
  test.beforeEach(async ({ page, context, baseURL, browserName }) => {
    await setup(page, context, baseURL!);
    test.skip(browserName === 'firefox' && !(await hasWebgl(page)), 'no WebGL in this browser build (headless Firefox in docker); see R15-04 note above');
    await openBody(page, '3d');
  });

  test('region buttons: named, Enter/Space select, live region announces, Escape clears and keeps focus', async ({ page }) => {
    const heart = page.getByRole('button', { name: /Heart.*mild/i });
    await expect(page.getByRole('button', { name: /Liver.*moderate/i })).toBeVisible();
    await expect(page.getByRole('button', { name: /Brain.*severe/i })).toBeVisible();
    await heart.focus();
    expect(await hasFocusRing(page)).toBe(true);
    await page.keyboard.press('Enter');
    await expect(heart).toHaveAttribute('aria-pressed', 'true');
    await expect(page.locator('[aria-live="polite"]').filter({ hasText: /Selected region/ })).toContainText(/Heart.*mild/i);
    await page.keyboard.press('Escape');
    await expect(heart).toHaveAttribute('aria-pressed', 'false');
    await expect(page.locator('[aria-live="polite"]').filter({ hasText: 'No region selected.' })).toBeVisible();
    await expect(heart).toBeFocused(); // 2.4.3: focus stays where the user was
    const liver = page.getByRole('button', { name: /Liver.*moderate/i });
    await liver.focus();
    await page.keyboard.press('Space');
    await expect(liver).toHaveAttribute('aria-pressed', 'true');
  });

  test('camera controls are named buttons; Clear selection keeps focus in the viewer', async ({ page }) => {
    for (const n of ['Rotate left', 'Rotate right', 'Zoom in', 'Zoom out', 'Reset']) {
      await expect(page.getByRole('group').getByRole('button', { name: new RegExp(n, 'i') }).first()).toBeVisible();
    }
    await page.getByRole('button', { name: /Heart.*mild/i }).click();
    const clear = page.getByRole('button', { name: 'Clear selection' });
    await clear.focus();
    await page.keyboard.press('Enter');
    await expect(page.getByText('No region selected.')).toBeVisible();
    const lost = await page.evaluate(() => document.activeElement === document.body);
    expect(lost, 'focus dropped to <body> after Clear selection (WCAG 2.4.3)').toBe(false);
  });

  test('BR-042 note is visible; axe has no serious/critical', async ({ page }) => {
    await expect(page.getByText(NOTE).first()).toBeVisible();
    expect(await axeBad(page)).toEqual([]);
  });
});

test.describe('R13-09 review screen keyboard-only', () => {
  test.beforeEach(async ({ page, context, baseURL }) => {
    await setup(page, context, baseURL!);
  });

  test('edit and confirm the low-confidence field with the keyboard; progress is announced', async ({ page }) => {
    await page.goto(`/en/documents/${DOC_ID}/review`);
    const input = page.getByLabel('lab.glucose');
    await input.waitFor();
    const live = page.locator('p[aria-live="polite"]');
    await expect(live).toContainText('1');
    await page.getByLabel('patient.name').focus();
    for (let i = 0; i < 6 && !(await input.evaluate((el) => el === document.activeElement)); i++) await page.keyboard.press('Tab');
    await expect(input).toBeFocused();
    expect(await hasFocusRing(page)).toBe(true);
    await page.keyboard.press('Control+A');
    await page.keyboard.type('5.9');
    await page.keyboard.press('Tab');
    await expect(page.getByRole('button', { name: /^confirm/i }).first()).toBeFocused();
    await page.keyboard.press('Enter');
    await expect(page.getByText(/✓/)).toBeVisible();
    await expect(live).toContainText('All items checked');
    const all = page.getByRole('button', { name: 'Confirm document' });
    await all.focus();
    await page.keyboard.press('Space');
    await expect(page.getByText('Confirmed.').first()).toBeVisible();
  });

  test('empty value shows an alert linked to the input (3.3.1)', async ({ page }) => {
    await page.goto(`/en/documents/${DOC_ID}/review`);
    const input = page.getByLabel('lab.glucose');
    await input.fill('');
    await page.keyboard.press('Enter');
    await expect(page.getByRole('alert').first()).toBeVisible();
    await expect(input).toHaveAttribute('aria-invalid', 'true');
    await expect(input).toHaveAttribute('aria-describedby', /.+/);
  });

  test('axe has no serious/critical violations', async ({ page }) => {
    await page.goto(`/en/documents/${DOC_ID}/review`);
    await page.getByLabel('lab.glucose').waitFor();
    expect(await axeBad(page)).toEqual([]);
  });
});
