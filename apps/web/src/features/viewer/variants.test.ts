import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import type { AnatomyDto } from '@/lib/api/anatomy';
import { PARENT, planVariants } from './variants';

const empty: AnatomyDto = { organ_status: [], devices: [], variants: [] };
const rec = { source: 'record' as const };

describe('planVariants', () => {
  it('uses the default template and no scale without profile data', () => {
    const p = planVariants({}, empty);
    expect(p.templateId).toBe('default');
    expect(p.scale).toEqual({ height: 1, width: 1 });
    expect(p.legend).toEqual([]);
  });
  it('picks template by sex and age; under 18 is child', () => {
    expect(planVariants({ sex: 'male', ageYears: 40 }, empty).templateId).toBe('male');
    expect(planVariants({ sex: 'female', ageYears: 40 }, empty).templateId).toBe('female');
    expect(planVariants({ sex: 'female', ageYears: 9 }, empty).templateId).toBe('child');
    expect(planVariants({ ageYears: 40 }, empty).templateId).toBe('default');
  });
  it('scales by height and weight, clamped to 0.6..1.2', () => {
    expect(planVariants({ sex: 'male', ageYears: 30, heightCm: 1000, weightKg: 1 }, empty).scale).toEqual({ height: 1.2, width: 0.6 });
    const s = planVariants({ sex: 'male', ageYears: 30, heightCm: 157.5 }, empty).scale;
    expect(s.height).toBeCloseTo(0.9);
    expect(s.width).toBe(1);
  });
  it('ghosts resected and congenitally absent organs; transplanted/partial stay visible but labelled', () => {
    const p = planVariants({}, {
      ...empty,
      organ_status: [
        { ...rec, region_code: 'kidney_l', status: 'resected', since_year: 2020 },
        { ...rec, region_code: 'spleen', status: 'absent_congenital' },
        { ...rec, region_code: 'liver', status: 'transplanted' },
        { ...rec, region_code: 'lung_r', status: 'partial' },
        { ...rec, region_code: 'brain', status: 'present' },
      ],
    });
    expect([...p.ghost].sort()).toEqual(['kidney_l', 'spleen']);
    expect(p.statuses.map((s) => s.status).sort()).toEqual(['absent_congenital', 'partial', 'resected', 'transplanted']);
    expect(p.legend).toEqual(expect.arrayContaining(['ghost', 'transplanted', 'partial']));
  });
  it('maps device kinds to glyphs and anchors imprecise locations through the region tree', () => {
    const p = planVariants({}, {
      ...empty,
      devices: [
        { ...rec, kind: 'icd', region_code: 'heart' },
        { ...rec, kind: 'stent', region_code: 'cor_lad' }, // no mesh up the tree: list only
        { ...rec, kind: 'other', region_code: 'heart_lv' }, // heart_lv -> heart mesh, approximate
        { ...rec, kind: 'joint_replacement', region_code: 'organs' }, // group node: never guessed
      ],
    });
    expect(p.glyphs).toEqual([
      { kind: 'pacemaker_icd', region_code: 'heart', anchor: 'heart', approximate: false },
      { kind: 'other_implant', region_code: 'heart_lv', anchor: 'heart', approximate: true },
    ]);
    expect(p.listOnly.map((d) => d.region_code).sort()).toEqual(['cor_lad', 'organs']);
    expect(p.legend).toEqual(expect.arrayContaining(['device.pacemaker_icd', 'device.other_implant', 'approximate']));
  });
  it('variants give a banner; dextrocardia prefers 2D; nothing is ghosted or mirrored', () => {
    const p = planVariants({}, { ...empty, variants: [{ ...rec, code: 'dextrocardia' }, { ...rec, code: 'single_kidney' }] });
    expect(p.variants).toEqual(['dextrocardia', 'single_kidney']);
    expect(p.prefer2d).toBe(true);
    expect(p.ghost).toEqual([]);
  });
});

describe('PARENT table', () => {
  it('matches data/terminology/region-tree.v1.yaml', () => {
    const yaml = readFileSync(new URL('../../../../../data/terminology/region-tree.v1.yaml', import.meta.url), 'utf8');
    const real = Object.fromEntries([...yaml.matchAll(/region_code: (\w+)\n {2}parent: (\w+)/g)].map((m) => [m[1], m[2]]));
    for (const [c, p] of Object.entries(PARENT)) expect(real[c], c).toBe(p);
  });
});
