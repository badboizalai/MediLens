// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react';
import { NextIntlClientProvider } from 'next-intl';
import { axe } from 'vitest-axe';
import { afterEach, describe, expect, it, vi } from 'vitest';
import en from '../../../messages/en.json';
import vi_ from '../../../messages/vi.json';
import { CtSliceViewer } from './CtSliceViewer';
import { ctViewerEnabled } from './flag';
import { syntheticStack } from './synthetic';
import type { LoadStack } from './types';

const view = (loadStack: LoadStack, locale: 'en' | 'vi' = 'en') =>
  render(
    <NextIntlClientProvider locale={locale} messages={locale === 'en' ? en : vi_}>
      <CtSliceViewer loadStack={loadStack} />
    </NextIntlClientProvider>,
  );
const ok = (n = 5): LoadStack => {
  const s = syntheticStack(n, 8);
  return () => Promise.resolve(s);
};

describe('CtSliceViewer', () => {
  it('shows disclaimer and slice index, changes slice by keyboard, wheel and slider (clamped)', async () => {
    view(ok());
    const img = await screen.findByRole('img');
    expect(screen.getByText('Illustration only — not a medical image reading.')).toBeInTheDocument();
    expect(screen.getByText('Slice 1 of 5')).toBeInTheDocument();
    fireEvent.keyDown(img, { key: 'ArrowUp' });
    expect(screen.getByText('Slice 1 of 5')).toBeInTheDocument();
    fireEvent.keyDown(img, { key: 'ArrowDown' });
    expect(screen.getByText('Slice 2 of 5')).toBeInTheDocument();
    fireEvent.wheel(img, { deltaY: 100 });
    expect(screen.getByText('Slice 3 of 5')).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText('Slice'), { target: { value: '5' } });
    expect(screen.getByText('Slice 5 of 5')).toBeInTheDocument();
    fireEvent.wheel(img, { deltaY: 100 });
    expect(screen.getByText('Slice 5 of 5')).toBeInTheDocument();
  });

  it('has loading, error and empty states', async () => {
    view(() => new Promise(() => {}));
    expect(screen.getByRole('status')).toHaveTextContent('Loading slices...');
    cleanup();
    view(() => Promise.reject(new Error('x')));
    expect(await screen.findByRole('alert')).toHaveTextContent('could not be loaded');
    cleanup();
    view(ok(0));
    expect(await screen.findByText('There are no slices to show.')).toBeInTheDocument();
  });

  it('renders Vietnamese', async () => {
    view(ok(), 'vi');
    expect(await screen.findByText('Lát 1 / 5')).toBeInTheDocument();
  });

  it('has no axe violations', async () => {
    const { container } = view(ok());
    await screen.findByRole('img');
    await act(async () => {});
    expect(await axe(container)).toHaveNoViolations();
  });
});

describe('ctViewerEnabled', () => {
  afterEach(() => vi.unstubAllEnvs());
  it('is off by default and on only for "true"', () => {
    expect(ctViewerEnabled()).toBe(false);
    vi.stubEnv('NEXT_PUBLIC_CT_VIEWER_ENABLED', 'true');
    expect(ctViewerEnabled()).toBe(true);
  });
});
