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

async function watermarkFor(viewer: string, shareId: string) {
  sub = viewer;
  render(
    <QueryClientProvider client={newClient()}>
      <NextIntlClientProvider locale="en" messages={en}>
        <SharedView shareId={shareId} />
      </NextIntlClientProvider>
    </QueryClientProvider>,
  );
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
