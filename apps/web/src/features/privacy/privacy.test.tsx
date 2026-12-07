// @vitest-environment jsdom
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { http, HttpResponse } from 'msw';
import { setupServer } from 'msw/node';
import { NextIntlClientProvider } from 'next-intl';
import { axe } from 'vitest-axe';
import { afterAll, afterEach, beforeAll, describe, expect, it, vi } from 'vitest';
import en from '../../../messages/en.json';
import vi_ from '../../../messages/vi.json';
import { UploadScreen } from '../documents/UploadScreen';
import { TERMS_VERSION } from './api';
import { ConsentStep } from './ConsentStep';
import { PrivacySettings } from './PrivacySettings';

vi.mock('next/navigation', () => ({ useRouter: () => ({ push: vi.fn() }) }));

const log: string[] = [];
let active = ['health_data_processing', 'ai_processing_overseas'];
const server = setupServer(
  http.get('*/v1/me/consents', () =>
    HttpResponse.json(
      ['health_data_processing', 'ai_processing_overseas', 'data_donation'].map((type) => ({
        type,
        terms_version: TERMS_VERSION,
        given_at: '2026-01-01T00:00:00Z',
        withdrawn_at: active.includes(type) ? null : '2026-02-01T00:00:00Z',
      })),
    ),
  ),
  http.post('*/v1/me/consents/:type/withdraw', ({ params }) => {
    log.push(`withdraw:${String(params.type)}`);
    active = active.filter((a) => a !== params.type);
    return HttpResponse.json({ type: params.type, withdrawn_at: '2026-03-01T00:00:00Z' });
  }),
  http.post('*/v1/me/consents/:type', async ({ params, request }) => {
    const body = (await request.json()) as { terms_version: string };
    log.push(`grant:${String(params.type)}:${body.terms_version}`);
    active.push(String(params.type));
    return HttpResponse.json({});
  }),
  http.post('*/v1/me/sessions/revoke', () => {
    log.push('revoke');
    return new HttpResponse(null, { status: 204 });
  }),
  http.get('*/v1/me/export', () => HttpResponse.json({ ok: true })),
  http.delete('*/v1/me', async ({ request }) => {
    log.push(`delete:${JSON.stringify(await request.json())}`);
    return HttpResponse.json({ receipt_id: '00000000-0000-4000-8000-000000000001' });
  }),
);
beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
afterEach(() => {
  server.resetHandlers();
  log.length = 0;
  active = ['health_data_processing', 'ai_processing_overseas'];
});
afterAll(() => server.close());

const wrap = (ui: React.ReactNode, locale: 'en' | 'vi' = 'en') => (
  <NextIntlClientProvider locale={locale} messages={locale === 'en' ? en : vi_}>
    {ui}
  </NextIntlClientProvider>
);

describe('ConsentStep', () => {
  it('starts unticked, needs the two required purposes, then grants only the ticked ones', async () => {
    const onDone = vi.fn();
    const user = userEvent.setup();
    const { container } = render(wrap(<ConsentStep onDone={onDone} />));
    const boxes = screen.getAllByRole('checkbox') as HTMLInputElement[];
    expect(boxes).toHaveLength(4);
    expect(boxes.every((b) => !b.checked)).toBe(true);
    const submit = screen.getByRole('button', { name: en.privacy.consent.submit });
    expect(submit).toBeDisabled();
    await user.click(boxes[0]!);
    expect(submit).toBeDisabled();
    await user.click(boxes[1]!);
    expect(submit).toBeEnabled();
    expect(await axe(container)).toHaveNoViolations();
    await user.click(submit);
    await waitFor(() => expect(onDone).toHaveBeenCalled());
    expect(log).toEqual([`grant:health_data_processing:${TERMS_VERSION}`, `grant:ai_processing_overseas:${TERMS_VERSION}`]);
  });

  it('explains withdrawal in Vietnamese too', () => {
    render(wrap(<ConsentStep onDone={() => {}} />, 'vi'));
    expect(screen.getAllByText(/Nếu rút lại/, { exact: false }).length).toBeGreaterThan(0);
  });
});

describe('PrivacySettings', () => {
  it('withdraws an agreed purpose and re-grants a withdrawn one', async () => {
    const user = userEvent.setup();
    const { container } = render(wrap(<PrivacySettings onDeleted={() => {}} />));
    await screen.findAllByText(en.privacy.settings.on);
    expect(await axe(container)).toHaveNoViolations();
    await user.click(screen.getByRole('button', { name: /Withdraw.*Process my health records/ }));
    await user.click(await screen.findByRole('button', { name: /Agree again.*Process my health records/ }));
    expect(log).toEqual(['withdraw:health_data_processing', `grant:health_data_processing:${TERMS_VERSION}`]);
  });

  it('deletes only after the exact phrase, then signs out', async () => {
    const onDeleted = vi.fn();
    const user = userEvent.setup();
    render(wrap(<PrivacySettings onDeleted={onDeleted} />));
    const btn = screen.getByRole('button', { name: en.privacy.settings.deleteButton });
    expect(btn).toBeDisabled();
    await user.type(screen.getByLabelText(/DELETE MY ACCOUNT/), 'delete my account');
    expect(btn).toBeDisabled();
    await user.clear(screen.getByLabelText(/DELETE MY ACCOUNT/));
    await user.type(screen.getByLabelText(/DELETE MY ACCOUNT/), 'DELETE MY ACCOUNT');
    await user.click(btn);
    await waitFor(() => expect(onDeleted).toHaveBeenCalled());
    expect(log).toEqual(['delete:{"confirmation":"DELETE MY ACCOUNT"}']);
  });
});

describe('PrivacySettings sign out all devices', () => {
  it.each([
    ['en', en],
    ['vi', vi_],
  ] as const)('revokes sessions then signs out (%s)', async (locale, m) => {
    const onDeleted = vi.fn();
    render(wrap(<PrivacySettings onDeleted={onDeleted} />, locale));
    await userEvent.setup().click(screen.getByRole('button', { name: m.privacy.settings.signOutAllButton }));
    await waitFor(() => expect(onDeleted).toHaveBeenCalled());
    expect(log).toEqual(['revoke']);
  });
});

describe('UploadScreen consent handling', () => {
  it('shows the consent step on 403 ai-consent-required', async () => {
    server.use(
      http.post('*/v1/profiles/:pid/documents', () =>
        HttpResponse.json(
          { type: 'https://medilens.test/problems/ai-consent-required', title: 'AI processing consent required', status: 403 },
          { status: 403 },
        ),
      ),
    );
    const user = userEvent.setup();
    const { container } = render(wrap(<UploadScreen profileId="11111111-1111-4111-8111-111111111111" />));
    await user.upload(container.querySelector('input[type=file]')!, new File(['x'], 'a.pdf', { type: 'application/pdf' }));
    await user.click(screen.getByRole('button', { name: en.upload.submit }));
    expect(await screen.findByRole('heading', { name: en.privacy.consent.title })).toBeInTheDocument();
  });
});
