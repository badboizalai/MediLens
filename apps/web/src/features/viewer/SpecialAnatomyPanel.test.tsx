// @vitest-environment jsdom
import { render, screen } from '@testing-library/react';
import { NextIntlClientProvider } from 'next-intl';
import { axe } from 'vitest-axe';
import { describe, expect, it } from 'vitest';
import en from '../../../messages/en.json';
import vi_ from '../../../messages/vi.json';
import { BodyMap2D } from './core/BodyMap2D';
import { SpecialAnatomyPanel } from './SpecialAnatomyPanel';
import { planVariants } from './variants';

const rec = { source: 'record' as const };
// Synthetic "special anatomy" case: every state at once.
const plan = planVariants({ sex: 'female', ageYears: 9 }, {
  organ_status: [
    { ...rec, region_code: 'kidney_l', status: 'resected', since_year: 2020 },
    { ...rec, region_code: 'liver', status: 'transplanted' },
    { ...rec, region_code: 'lung_r', status: 'partial' },
  ],
  devices: [
    { ...rec, kind: 'pacemaker', region_code: 'heart' },
    { ...rec, kind: 'stent', region_code: 'cor_lad' },
    { ...rec, kind: 'other', region_code: 'heart_lv' },
  ],
  variants: [{ ...rec, code: 'single_kidney' }],
});
const wrap = (ui: React.ReactNode, locale: 'en' | 'vi' = 'en') => (
  <NextIntlClientProvider locale={locale} messages={locale === 'en' ? en : vi_}>{ui}</NextIntlClientProvider>
);

describe('SpecialAnatomyPanel', () => {
  it('labels every state in text, adds the scaled-template note and a legend', async () => {
    const { container } = render(wrap(<SpecialAnatomyPanel plan={plan} />));
    for (const text of [
      'Illustration for group: child',
      'not your exact body',
      'Left kidney: removed (per your record, 2020)',
      'Liver: transplanted (per your record)',
      'pacemaker / ICD (per your record)',
      'Dotted outline: not present (per record)',
      'Approximate location: shown at the nearest organ',
      'one kidney (per your record)',
    ]) expect(container).toHaveTextContent(text);
    expect(screen.getByRole('note')).toHaveTextContent('Your anatomy differs from the model');
    expect(await axe(container)).toHaveNoViolations();
  });
  it('renders in Vietnamese', () => {
    const { container } = render(wrap(<SpecialAnatomyPanel plan={plan} />, 'vi'));
    expect(container).toHaveTextContent('Hình minh họa theo nhóm: trẻ em');
    expect(container).toHaveTextContent('đã cắt bỏ (theo hồ sơ, 2020)');
  });
});

describe('BodyMap2D organ status', () => {
  it('draws a resected organ as a dotted, unfilled, labelled ghost', () => {
    const { container } = render(wrap(<BodyMap2D side="back" findings={[]} statuses={plan.statuses} />));
    const el = container.querySelector('[data-state="resected"]') as SVGElement;
    expect(el).toHaveAttribute('aria-label', 'Left kidney: removed (per your record, 2020)');
    expect(el.style.fill).toBe('none');
    expect(el.style.strokeDasharray).toBe('2 2');
  });
});
