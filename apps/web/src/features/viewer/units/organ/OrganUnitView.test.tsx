// @vitest-environment jsdom
import { render, screen } from '@testing-library/react';
import { NextIntlClientProvider } from 'next-intl';
import { axe } from 'vitest-axe';
import { describe, expect, it } from 'vitest';
import en from '../../../../../messages/en.json';
import vi from '../../../../../messages/vi.json';
import { KidneyUrologyView, RespiratoryView } from './OrganUnitView';

const wrap = (ui: React.ReactNode, locale: 'en' | 'vi' = 'en') =>
  render(<NextIntlClientProvider locale={locale} messages={locale === 'en' ? en : vi}>{ui}</NextIntlClientProvider>);

const resp = [
  { region_code: 'lung_r_upper', severity: 'moderate' as const },
  { region_code: 'lung_l', severity: 'mild' as const },
  { region_code: 'lung', severity: 'mild' as const, label: 'Lung, side unclear' },
];
const uro = [
  { region_code: 'kidney_l', severity: 'monitor' as const },
  { region_code: 'ureter_r', severity: 'severe' as const },
  { region_code: 'bladder', severity: 'reference' as const },
];

describe('organ unit viewers (visual)', () => {
  it('respiratory: lobe collapses to its lung on the map, text names the lobe, unmapped listed', async () => {
    const { container } = wrap(<RespiratoryView findings={resp} />);
    expect(container.querySelector('[data-region="lung_r"]')).toHaveAttribute('data-severity', 'moderate');
    expect(container.querySelector('[data-region="lung_l"]')).toHaveAttribute('data-severity', 'mild');
    expect(screen.getByText('Right lung, upper lobe: Moderate')).toBeInTheDocument();
    expect(screen.getByText('Lung, side unclear')).toBeInTheDocument();
    expect(screen.getByText(/not medical advice/)).toBeInTheDocument();
    expect(container.innerHTML.replace(/></g, '>\n<')).toMatchSnapshot();
    expect(await axe(container)).toHaveNoViolations();
  });

  it('kidney_urology: ureter is text only, kidney and bladder are drawn', async () => {
    const { container } = wrap(<KidneyUrologyView findings={uro} />);
    expect(container.querySelector('[data-region="kidney_l"]')).toBeTruthy();
    expect(container.querySelector('[data-region="bladder"]')).toBeTruthy();
    expect(container.querySelector('[data-region="ureter_r"]')).toBeNull();
    expect(screen.getAllByText('Right ureter: Severe').length).toBe(1);
    expect(container.innerHTML.replace(/></g, '>\n<')).toMatchSnapshot();
    expect(await axe(container)).toHaveNoViolations();
  });

  it('renders in Vietnamese', () => {
    wrap(<KidneyUrologyView findings={uro} />, 'vi');
    expect(screen.getByRole('heading', { name: 'Thận và đường tiết niệu' })).toBeInTheDocument();
    expect(screen.getByText(/Niệu quản phải/)).toBeInTheDocument();
  });
});
