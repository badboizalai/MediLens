import { z } from '@/lib/zod';
import { call } from '@/lib/api/client';

/** Version of regulatory/legal/consent.md the UI texts are taken from; sent with every grant. */
export const TERMS_VERSION = 'consent-v0.1-draft';

export const CONSENT_TYPES = [
  { type: 'health_data_processing', required: true },
  { type: 'ai_processing_overseas', required: true },
  { type: 'data_donation', required: false },
  { type: 'product_analytics', required: false },
] as const;
export type ConsentType = (typeof CONSENT_TYPES)[number]['type'];

/** Must equal CONFIRM_PHRASE in apps/api identity/domain/dsr.py. */
export const DELETE_PHRASE = 'DELETE MY ACCOUNT';

const consentOut = z.object({ type: z.string(), withdrawn_at: z.nullable(z.string()) });
const enc = encodeURIComponent;

/** Types currently agreed to (newest record not withdrawn). */
export async function listActiveConsents(): Promise<Set<string>> {
  const rows = z.array(consentOut).parse(await call('/v1/me/consents', { method: 'GET' }));
  return new Set(rows.filter((r) => r.withdrawn_at === null).map((r) => r.type));
}

export const grantConsent = (type: ConsentType) =>
  call(`/v1/me/consents/${enc(type)}`, { method: 'POST', body: JSON.stringify({ terms_version: TERMS_VERSION }) });

export const withdrawConsent = (type: ConsentType) => call(`/v1/me/consents/${enc(type)}/withdraw`, { method: 'POST' });

export const exportMyData = () => call('/v1/me/export', { method: 'GET' });

export const deleteAccount = () =>
  call('/v1/me', { method: 'DELETE', body: JSON.stringify({ confirmation: DELETE_PHRASE }) });

export const isAiConsentRequired = (e: unknown) =>
  typeof e === 'object' && e !== null && (e as { status?: number; type?: string }).status === 403 &&
  /ai-consent-required$/.test((e as { type?: string }).type ?? '');

export const signOutAllDevices = () => call('/v1/me/sessions/revoke', { method: 'POST' });
