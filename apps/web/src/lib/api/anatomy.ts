import { z } from '@/lib/zod';
import { ApiError } from './client';

/** GET /v1/profiles/{id}/anatomy (patient module). Enums mirror apps/api patient/domain/models.py. */
const item = { source: z.enum(['record', 'patient_reported']), since_year: z.nullish(z.number()) };
const anatomy = z.object({
  organ_status: z.array(z.object({ ...item, region_code: z.string(), status: z.enum(['present', 'resected', 'transplanted', 'absent_congenital', 'partial']) })),
  devices: z.array(z.object({ ...item, region_code: z.string(), kind: z.enum(['implant', 'stent', 'pacemaker', 'icd', 'joint_replacement', 'dental_implant', 'other']) })),
  variants: z.array(z.object({ ...item, code: z.enum(['situs_inversus', 'single_kidney', 'horseshoe_kidney', 'dextrocardia', 'other']) })),
});
export type AnatomyDto = z.infer<typeof anatomy>;

export async function getAnatomy(profileId: string): Promise<AnatomyDto> {
  const res = await fetch(`${process.env.NEXT_PUBLIC_API_BASE_URL ?? ''}/v1/profiles/${encodeURIComponent(profileId)}/anatomy`, { credentials: 'include' });
  if (!res.ok) {
    const problem = (await res.json().catch(() => ({}))) as { title?: string }; // title only, never detail
    throw new ApiError(res.status, problem.title);
  }
  return anatomy.parse(await res.json());
}
