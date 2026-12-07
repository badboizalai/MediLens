import { z } from '@/lib/zod';

/** GET /v1/profiles/{profile_id}/findings — keyset-paginated; observations come on the first page only. */
const finding = z.object({
  region_code: z.string(),
  laterality: z.nullable(z.string()),
  severity: z.nullable(z.string()),
  unit_code: z.nullable(z.string()),
  is_metastasis: z.boolean(),
  observed_at: z.nullable(z.string()),
  document_id: z.nullable(z.string()),
  label: z.nullable(z.string()),
  source: z.nullish(z.string()),
});
const observation = z.object({
  name: z.string(),
  value: z.nullable(z.string()),
  unit: z.nullable(z.string()),
  loinc_code: z.nullable(z.string()),
  ref_low: z.nullable(z.number()),
  ref_high: z.nullable(z.number()),
  observed_at: z.nullable(z.string()),
  document_id: z.nullable(z.string()),
});
const page = z.object({
  findings: z.array(finding),
  observations: z.array(observation),
  next_cursor: z.nullable(z.string()),
});
export type FindingDto = z.infer<typeof finding>;
export type ObservationDto = z.infer<typeof observation>;
export type FindingsPage = z.infer<typeof page>;

export async function getFindings(profileId: string, cursor?: string): Promise<FindingsPage> {
  const qs = cursor ? `?cursor=${encodeURIComponent(cursor)}` : '';
  const base = process.env.NEXT_PUBLIC_API_BASE_URL ?? '';
  const res = await fetch(`${base}/v1/profiles/${encodeURIComponent(profileId)}/findings${qs}`, { credentials: 'include' });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return page.parse(await res.json());
}
