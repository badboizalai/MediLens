import { z } from '@/lib/zod';

/**
 * Typed client for the upload flow (BR-010), matching apps/api document router:
 *   POST /v1/profiles/{profile_id}/documents  {content_type,size_bytes} -> presigned PUT (one document per file)
 *   PUT  <upload_url>                          -> bytes go straight to storage
 *   POST /v1/documents/{id}/complete           -> DocumentOut, starts processing
 *   GET  /v1/documents/{id}                    -> DocumentOut (+ retake_reason from the worker)
 */

export const RETAKE_REASONS = ['blurry', 'too_dark', 'not_a_document'] as const;
export type RetakeReason = (typeof RETAKE_REASONS)[number];

const createResponse = z.object({
  document_id: z.uuid(),
  upload_url: z.url(),
  method: z._default(z.string(), 'PUT'),
  headers: z._default(z.record(z.string(), z.string()), {}),
  expires_in: z.number(),
});
const documentOut = z.object({
  id: z.uuid(),
  profile_id: z.uuid(),
  status: z.string(),
  // Set by the worker together with status "needs_retake" (codes from the quality gate).
  retake_reason: z.nullish(z.enum(RETAKE_REASONS)),
});
export type DocumentOut = z.infer<typeof documentOut>;
export type UploadTarget = z.infer<typeof createResponse>;

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly title?: string,
    readonly type?: string, // Problem Details `type`; ends with the error slug, e.g. ai-consent-required
  ) {
    super(title ?? `HTTP ${status}`);
  }
}

const base = () => process.env.NEXT_PUBLIC_API_BASE_URL ?? '';

export async function call(path: string, init: RequestInit): Promise<unknown> {
  const res = await fetch(`${base()}${path}`, {
    ...init,
    credentials: 'include',
    headers: { 'Content-Type': 'application/json', ...init.headers },
  });
  if (!res.ok) {
    // RFC 7807 Problem Details: keep only the title, never the detail.
    const problem = (await res.json().catch(() => ({}))) as { title?: string; type?: string };
    throw new ApiError(res.status, problem.title, problem.type);
  }
  return res.status === 204 ? undefined : res.json();
}

/** One document per file (one page = one document). */
export async function createDocument(profileId: string, file: { content_type: string; size_bytes: number }) {
  const body = await call(`/v1/profiles/${encodeURIComponent(profileId)}/documents`, {
    method: 'POST',
    body: JSON.stringify(file),
  });
  return createResponse.parse(body);
}

export async function putToPresignedUrl(target: UploadTarget, file: Blob, signal?: AbortSignal) {
  const res = await fetch(target.upload_url, { method: target.method, body: file, headers: target.headers, signal });
  if (!res.ok) throw new ApiError(res.status);
}

export async function completeDocument(documentId: string) {
  return documentOut.parse(await call(`/v1/documents/${encodeURIComponent(documentId)}/complete`, { method: 'POST' }));
}

/** Status read; not on main yet. Shape is DocumentOut plus an optional retake_reason. */
export async function getDocument(documentId: string) {
  return documentOut.parse(await call(`/v1/documents/${encodeURIComponent(documentId)}`, { method: 'GET' }));
}
