// @vitest-environment jsdom
// S18-T177: the 30 synthetic special-anatomy cases (tests/special-anatomy/cases.json) through planVariants and the 2D markup.
// Expected values are "per spec - pending CSO review" (docs/ux/special-anatomy-spec.md); the CSO may change them (plan 27.6).
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { render } from '@testing-library/react';
import { NextIntlClientProvider } from 'next-intl';
import { describe, expect, it } from 'vitest';
import en from '../../../../messages/en.json';
import type { AnatomyDto } from '@/lib/api/anatomy';
import { BodyMap2D, type Finding } from '../core/BodyMap2D';
import { SpecialAnatomyPanel } from '../SpecialAnatomyPanel';
import { type Profile, planVariants } from '../variants';

type Expected = {
  templateId: string; scale: { height: number; width: number }; ghost: string[]; glyphs: unknown[]; listOnly: unknown[];
  variants: string[]; legend: string[]; prefer2d: boolean; checkFindings: string[];
};
type Case = { id: string; profile: Profile; anatomy: AnatomyDto; findings: Finding[]; expected: Expected };
const { cases } = JSON.parse(readFileSync(resolve(process.cwd(), '../../tests/special-anatomy/cases.json'), 'utf8')) as { cases: Case[] };

const html = (ui: React.ReactElement) =>
  render(<NextIntlClientProvider locale="en" messages={en}>{ui}</NextIntlClientProvider>).container.innerHTML.replace(/></g, '>\n<');

describe('special-anatomy set', () => {
  it('has 30 cases with unique ids', () => {
    expect(cases).toHaveLength(30);
    expect(new Set(cases.map((c) => c.id)).size).toBe(30);
  });

  describe.each(cases)('$id', (c) => {
    const plan = planVariants(c.profile, c.anatomy);
    const e = c.expected;
    it('planVariants matches expected (per spec - pending CSO review)', () => {
      expect(plan.templateId).toBe(e.templateId);
      expect(plan.scale.height).toBeCloseTo(e.scale.height);
      expect(plan.scale.width).toBeCloseTo(e.scale.width);
      expect(plan.ghost).toEqual(e.ghost);
      expect(plan.glyphs).toEqual(e.glyphs);
      expect(plan.listOnly).toEqual(e.listOnly);
      expect(plan.variants).toEqual(e.variants);
      expect(plan.legend).toEqual(e.legend);
      expect(plan.prefer2d).toBe(e.prefer2d);
    });
    it('findings on a ghosted organ are flagged for re-check (spec 3.2 - pending CSO review)', () => {
      expect(c.findings.filter((f) => plan.ghost.includes(f.region_code)).map((f) => f.region_code)).toEqual(e.checkFindings);
    });
    it('2D markup snapshot', () =>
      expect(
        html(
          <>
            <SpecialAnatomyPanel plan={plan} />
            <BodyMap2D side="front" findings={c.findings} statuses={plan.statuses} />
          </>,
        ),
      ).toMatchSnapshot());
  });
});
