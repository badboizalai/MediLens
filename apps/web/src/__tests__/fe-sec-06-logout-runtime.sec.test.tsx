// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react';
import { delay, http, HttpResponse } from 'msw';
import { setupServer } from 'msw/node';
import { NextIntlClientProvider } from 'next-intl';
import { afterAll, afterEach, beforeAll, describe, expect, it } from 'vitest';
import en from '../../messages/en.json';
import { ProgressScreen } from '@/features/documents/ProgressScreen';

// R17-17. FE-SEC-06 (runtime): sign-out is a server action that redirects, so the authenticated
// route tree unmounts. What the next session sees must be an empty cache. Route-scoped QueryClients
// (useState) make that true; a module-global or persisted client would show the old data at once.
const ID = '00000000-0000-4000-8000-000000000001';
let reply: 'failed' | 'hang' = 'failed';
const server = setupServer(
  http.get('*/v1/documents/:id', async () => {
    if (reply === 'hang') await delay('infinite');
    return HttpResponse.json({ id: ID, profile_id: '11111111-1111-4111-8111-111111111111', status: 'failed' });
  }),
);
beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

const mount = () =>
  render(
    <NextIntlClientProvider locale="en" messages={en}>
      <ProgressScreen documentId={ID} pollMs={10} />
    </NextIntlClientProvider>,
  );

describe('FE-SEC-06 runtime: nothing survives sign-out', () => {
  it('a fresh mount after sign-out starts with an empty cache and no web storage', async () => {
    reply = 'failed';
    mount(); // session A: query data lands in the route-owned cache
    expect(await screen.findByText(en.progress.failed.body)).toBeTruthy();

    cleanup(); // sign-out redirect: the authenticated tree unmounts
    reply = 'hang'; // session B's first request never resolves, so only a surviving cache could render data
    mount();
    expect(screen.getByText(en.progress.loading)).toBeTruthy();
    expect(screen.queryByText(en.progress.failed.body)).toBeNull();
    expect(localStorage.length).toBe(0);
    expect(sessionStorage.length).toBe(0);
  });
});
