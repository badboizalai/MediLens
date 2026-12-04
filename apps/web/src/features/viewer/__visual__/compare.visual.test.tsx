// @vitest-environment jsdom
// S23-T228: markup snapshots (no browser) of CompareView's three modes, CT flag on, VI and EN disclaimer visible.
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { NextIntlClientProvider } from 'next-intl';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import en from '../../../../messages/en.json';
import vi_ from '../../../../messages/vi.json';
import { CompareView } from '../CompareView';

const flag = vi.hoisted(() => ({ on: false }));
vi.mock('../../ct-viewer/flag', () => ({ useCtViewerEnabled: () => flag.on }));
vi.mock('../core3d/Scene3D', () => ({
  default: ({ alt }: { alt?: { url: string } }) => <div data-testid="scene" data-kind={alt ? 'personal' : 'template'} />,
}));

beforeEach(() => {
  flag.on = true;
});
afterEach(() => {
  cleanup();
  flag.on = false;
});

describe('CompareView snapshots (flag on)', () => {
  for (const locale of ['en', 'vi'] as const) {
    for (const mode of ['side-by-side', 'template', 'personal'] as const) {
      it(`${locale}: ${mode}`, async () => {
        const { container } = render(
          <NextIntlClientProvider locale={locale} messages={locale === 'en' ? en : vi_}>
            <CompareView url="/synthetic.glb" />
          </NextIntlClientProvider>,
        );
        if (mode !== 'side-by-side') {
          const label = (locale === 'en' ? en : vi_).ctCompare[mode === 'template' ? 'template' : 'personal'];
          fireEvent.click(screen.getByRole('radio', { name: label }));
        }
        await screen.findAllByTestId('scene');
        expect(screen.getByRole('note')).toHaveTextContent((locale === 'en' ? en : vi_).ctCompare.disclaimer);
        expect(container.innerHTML.replace(/></g, '>\n<')).toMatchSnapshot();
      });
    }
  }
});
