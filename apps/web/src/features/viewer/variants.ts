import type { AnatomyDto } from '@/lib/api/anatomy';

/** Pure mapping profile + confirmed anatomy -> what the viewer draws (docs/ux/special-anatomy-spec.md). Never infers anything (BR-042). */
export type TemplateId = 'default' | 'male' | 'female' | 'child';
export type Profile = { sex?: 'male' | 'female'; ageYears?: number; heightCm?: number; weightKg?: number };
export type GlyphKind = 'pacemaker_icd' | 'stent' | 'joint_replacement' | 'dental_implant' | 'plate_screw' | 'other_implant';
export type Status = 'resected' | 'absent_congenital' | 'transplanted' | 'partial';
type Device = AnatomyDto['devices'][number];

// Non-tooth part of data/terminology/region-tree.v1.yaml (a test keeps it in sync). Teeth are not in the 3D body: list only.
export const PARENT: Record<string, string> = {
  sys_dental: 'body', jaw_upper: 'sys_dental', jaw_lower: 'sys_dental', sys_cardiovascular: 'body', heart: 'sys_cardiovascular',
  heart_ra: 'heart', heart_la: 'heart', heart_rv: 'heart', heart_lv: 'heart', heart_septum_ias: 'heart', heart_septum_ivs: 'heart',
  valve_aortic: 'heart', valve_mitral: 'heart', valve_tricuspid: 'heart', valve_pulmonary: 'heart',
  coronary_arteries: 'sys_cardiovascular', cor_rca: 'coronary_arteries', cor_lmca: 'coronary_arteries', cor_lad: 'coronary_arteries', cor_lcx: 'coronary_arteries',
  great_vessels: 'sys_cardiovascular', aorta: 'great_vessels', sys_oncology: 'body', organs: 'sys_oncology',
  lung_r: 'organs', lung_l: 'organs', liver: 'organs', brain: 'organs', kidney_r: 'organs', kidney_l: 'organs', stomach: 'organs',
  pancreas: 'organs', colon: 'organs', thyroid: 'organs', bladder: 'organs', spleen: 'organs',
};
/** Organ meshes present in every template (same names as glb/body.glb), minus the `body` shell. */
export const ORGAN_MESHES = new Set(['brain', 'thyroid', 'lung_r', 'lung_l', 'heart', 'liver', 'stomach', 'spleen', 'pancreas', 'kidney_r', 'kidney_l', 'colon', 'bladder']);

const GLYPH: Record<Device['kind'], GlyphKind> = {
  pacemaker: 'pacemaker_icd', icd: 'pacemaker_icd', stent: 'stent', joint_replacement: 'joint_replacement',
  dental_implant: 'dental_implant', implant: 'other_implant', other: 'other_implant',
};
// Reference size per template; proposals from the spec (3.1), artist/CSO set the final numbers.
const REF = { default: [170, 65], male: [175, 70], female: [162, 60], child: [130, 30] } as const;
const clamp = (v: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, v));
const ratio = (v: number | undefined, ref: number) => (v == null ? 1 : clamp(v / ref, 0.6, 1.2));

/** Nearest organ mesh at or above `code` in the region tree; null = no confident place (list only). */
function anchorOf(code: string): string | null {
  for (let c: string | undefined = code; c; c = PARENT[c]) if (ORGAN_MESHES.has(c)) return c;
  return null;
}

export function planVariants(profile: Profile, anatomy: AnatomyDto) {
  const { sex, ageYears } = profile;
  const templateId: TemplateId = ageYears != null && ageYears < 18 ? 'child' : sex && ageYears != null ? sex : 'default';
  const [refH, refW] = REF[templateId];
  const scale = { height: ratio(profile.heightCm, refH), width: ratio(profile.weightKg, refW) };

  const statuses = anatomy.organ_status.filter((s): s is typeof s & { status: Status } => s.status !== 'present');
  const ghost = statuses.filter((s) => s.status === 'resected' || s.status === 'absent_congenital').map((s) => s.region_code);

  const glyphs: { kind: GlyphKind; region_code: string; anchor: string; approximate: boolean }[] = [];
  const listOnly: { kind: GlyphKind; region_code: string }[] = [];
  for (const d of anatomy.devices) {
    const anchor = anchorOf(d.region_code);
    if (anchor) glyphs.push({ kind: GLYPH[d.kind], region_code: d.region_code, anchor, approximate: anchor !== d.region_code });
    else listOnly.push({ kind: GLYPH[d.kind], region_code: d.region_code });
  }

  const variants = anatomy.variants.map((v) => v.code);
  const legend = [
    ...(ghost.length ? ['ghost'] : []),
    ...(statuses.some((s) => s.status === 'transplanted') ? ['transplanted'] : []),
    ...(statuses.some((s) => s.status === 'partial') ? ['partial'] : []),
    ...[...new Set(glyphs.map((g) => `device.${g.kind}`))],
    ...(glyphs.some((g) => g.approximate) ? ['approximate'] : []),
  ];
  return { templateId, scale, ghost, statuses, glyphs, listOnly, variants, legend, prefer2d: variants.some((v) => v === 'situs_inversus' || v === 'dextrocardia') };
}
export type VariantPlan = ReturnType<typeof planVariants>;
