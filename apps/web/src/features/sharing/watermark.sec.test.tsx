// @vitest-environment jsdom
// SEC-DP-09: the shared view overlays a watermark derived from the viewing user and the share.
import { QueryClientProvider } from '@tanstack/react-query';
import { cleanup, render, screen } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { setupServer } from 'msw/node';
import { NextIntlClientProvider } from 'next-intl';
import { createElement } from 'react';
import { afterAll, afterEach, beforeAll, describe, expect, it, vi } from 'vitest';
import en from '../../../messages/en.json';
import { newClient } from '../timeline/api';
import { SharedView } from './SharingScreens';

vi.mock('../viewer/BodyViewer', () => ({ BodyViewer: () => createElement('div') }));

let sub = 'abcdef12-0000-4000-8000-000000000000';
const server = setupServer(
  http.get('*/v1/me', () => HttpResponse.json({ sub })),
  http.get('*/v1/shared/:id', () => HttpResponse.json({ share_id: '33333333-3333-4333-8333-333333333333', scope: 'findings:read', expires_at: '2031-03-04T05:06:00Z', status: 'active' })),
  http.get('*/v1/shared/:id/findings', () => HttpResponse.json({ findings: [{ region_code: 'heart', laterality: null, severity: 'mild', unit_code: null, is_metastasis: false, observed_at: null, label: null }], next_cursor: null })),
);
beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
afterEach(() => { server.resetHandlers(); cleanup(); });
afterAll(() => server.close());

function mount(shareId: string) {
  return render(
    <QueryClientProvider client={newClient()}>
      <NextIntlClientProvider locale="en" messages={en}>
        <SharedView shareId={shareId} />
      </NextIntlClientProvider>
    </QueryClientProvider>,
  );
}

async function watermarkFor(viewer: string, shareId: string) {
  sub = viewer;
  mount(shareId);
  const text = (await screen.findByTestId('watermark')).textContent ?? '';
  cleanup();
  return text;
}

describe('SEC-DP-09 dynamic watermark', () => {
  it('differs per viewer and per share, so a leaked screenshot is traceable', async () => {
    const a = await watermarkFor('aaaaaaaa-0000-4000-8000-000000000000', '11111111-1111-4111-8111-111111111111');
    const b = await watermarkFor('bbbbbbbb-0000-4000-8000-000000000000', '11111111-1111-4111-8111-111111111111');
    const c = await watermarkFor('aaaaaaaa-0000-4000-8000-000000000000', '22222222-2222-4222-8222-222222222222');
    expect(a).toContain('aaaaaaaa');
    expect(b).toContain('bbbbbbbb');
    expect(b).not.toContain('aaaaaaaa');
    expect(c).toContain('22222222');
    expect(c).not.toContain('11111111');
  });
});

// R17-09: what code can prove. A baked-in, server-side watermark is NOT in scope here (owner action).
describe('SEC-DP-09 overlay cannot be skipped by the shared view', () => {
  it('sits over the viewer in the same container, click-through, and no raw image is shown outside it', async () => {
    sub = 'aaaaaaaa-0000-4000-8000-000000000000';
    const { container } = mount('11111111-1111-4111-8111-111111111111');
    const mark = await screen.findByTestId('watermark');
    const wrap = mark.parentElement!;
    expect(wrap.children).toHaveLength(2); // [viewer, watermark]: later sibling, so painted above
    expect(mark).toBe(wrap.lastElementChild);
    expect(mark.className).toMatch(/\bz-10\b/);
    expect(mark.className).toMatch(/pointer-events-none/);
    expect(container.querySelectorAll('img, video, picture')).toHaveLength(0); // only the viewer, which the overlay covers
  });

  it('still renders (with the share id) when the viewer identity cannot be loaded', async () => {
    server.use(http.get('*/v1/me', () => new HttpResponse(null, { status: 500 })));
    mount('44444444-4444-4444-8444-444444444444');
    expect((await screen.findByTestId('watermark')).textContent).toContain('44444444');
  });
});
