// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { NextIntlClientProvider } from 'next-intl';
import { axe } from 'vitest-axe';
import { afterEach, describe, expect, it, vi } from 'vitest';
import en from '../../../messages/en.json';
import vi_ from '../../../messages/vi.json';
import { CompareView } from './CompareView';

const flag = vi.hoisted(() => ({ on: false }));
vi.mock('../ct-viewer/flag', () => ({ useCtViewerEnabled: () => flag.on }));
vi.mock('./core3d/Scene3D', () => ({
  default: ({ alt }: { alt?: { url: string } }) => <div data-testid="scene" data-kind={alt ? 'personal' : 'template'} />,
}));

const view = (props: { url?: string; stub?: boolean } = { url: '/synthetic.glb' }, locale: 'en' | 'vi' = 'en') =>
  render(
    <NextIntlClientProvider locale={locale} messages={locale === 'en' ? en : vi_}>
      <CompareView {...props} />
    </NextIntlClientProvider>,
  );
const kinds = () => screen.queryAllByTestId('scene').map((e) => e.getAttribute('data-kind'));

afterEach(() => {
  cleanup();
  flag.on = false;
});

describe('CompareView', () => {
  it('renders nothing when the flag is off, without a url, or for stub output', () => {
    expect(view().container).toBeEmptyDOMElement();
    cleanup();
    flag.on = true;
    expect(view({}).container).toBeEmptyDOMElement();
    cleanup();
    expect(view({ url: '/x.glb', stub: true }).container).toBeEmptyDOMElement();
  });

  describe('flag on', () => {
    it('defaults to side by side with text labels, disclaimer and approximation notice', async () => {
      flag.on = true;
      view();
      expect(await screen.findAllByTestId('scene')).toHaveLength(2);
      expect(kinds()).toEqual(['template', 'personal']);
      expect(screen.getByText('Template body (generic, not you)')).toBeInTheDocument();
      expect(screen.getByText('Your CT-based model')).toBeInTheDocument();
      expect(screen.getByRole('note')).toHaveTextContent('Illustration, not a radiology read');
      expect(screen.getByText(/approximate/)).toBeInTheDocument();
    });

    it('switches modes with the toggle', async () => {
      flag.on = true;
      view();
      fireEvent.click(screen.getByRole('radio', { name: 'Template' }));
      expect(await screen.findAllByTestId('scene')).toHaveLength(1);
      expect(kinds()).toEqual(['template']);
      fireEvent.click(screen.getByRole('radio', { name: 'Your scan' }));
      expect(screen.getByRole('radio', { name: 'Your scan' })).toHaveAttribute('aria-checked', 'true');
      expect(await screen.findByText('Your CT-based model')).toBeInTheDocument();
      expect(screen.queryByText('Template body (generic, not you)')).toBeNull();
    });

    it('has no axe violations (EN and VI)', async () => {
      flag.on = true;
      const { container } = view();
      expect((await axe(container)).violations).toEqual([]);
      cleanup();
      const vn = view(undefined, 'vi');
      expect((await axe(vn.container)).violations).toEqual([]);
    });
  });
});
