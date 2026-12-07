import { z } from '@/lib/zod';
import { call } from './client';

/** GET /v1/flags: client-safe feature flags, read at runtime (no build-time env). */
const flags = z.object({ ct_viewer: z.boolean() });

export async function getFlags() {
  return flags.parse(await call('/v1/flags', { method: 'GET' }));
}
