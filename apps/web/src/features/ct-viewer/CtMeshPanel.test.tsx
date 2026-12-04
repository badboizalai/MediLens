// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react';
import { NextIntlClientProvider } from 'next-intl';
import { useEffect } from 'react';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { BoxGeometry, Group, Mesh } from 'three';
import { axe } from 'vitest-axe';
import { afterEach, describe, expect, it, vi } from 'vitest';
import en from '../../../messages/en.json';
import vi_ from '../../../messages/vi.json';
import { hideUnknown } from '../viewer/core3d/logic';
import { KNOWN_REGIONS as KNOWN } from './regions';
import { CtMeshPanel, type CtMeshSource } from './CtMeshPanel';

const rotate = vi.fn();
// WebGL is unavailable in jsdom; the mock reports one unmapped mesh like Scene3D would.
vi.mock('../viewer/core3d/Scene3D', () => ({
  default: function Scene({ alt, cameraRef }: { alt?: { url: string; onUnknown: (n: string[]) => void }; cameraRef?: { current: unknown } }) {
    useEffect(() => {
      if (!alt || !cameraRef) return; // CompareView panes have no camera ref
      cameraRef.current = { rotate, zoom: vi.fn(), reset: vi.fn() };
      if (alt.url !== '/clean.glb') alt.onUnknown(['mystery_part']);
    }, []); // eslint-disable-line react-hooks/exhaustive-deps
    return <div data-testid={cameraRef ? 'scene' : 'cmp'} data-url={alt?.url} />;
  },
}));

const src: CtMeshSource = { url: '/synthetic.glb', studyId: 'STUDY-A', studyDate: '2026-01-02', stub: false };
const view = (source?: CtMeshSource, locale: 'en' | 'vi' = 'en') =>
  render(
    <NextIntlClientProvider locale={locale} messages={locale === 'en' ? en : vi_}>
      <CtMeshPanel source={source} />
    </NextIntlClientProvider>,
  );

afterEach(() => {
  cleanup();
  rotate.mockClear();
  vi.unstubAllEnvs();
});

describe('CtMeshPanel', () => {
  it('renders nothing when the flag is off (default)', () => {
    const { container } = view(src);
    expect(container).toBeEmptyDOMElement();
  });

  describe('flag on', () => {
    it('shows the disclaimer, study id/date and the scene, EN and VI', async () => {
      vi.stubEnv('NEXT_PUBLIC_CT_VIEWER_ENABLED', 'true');
      view(src);
      expect(screen.getByText('Illustration built from your scan — not a diagnosis')).toBeInTheDocument();
      expect(screen.getByText('Study STUDY-A, 2026-01-02')).toBeInTheDocument();
      expect(await screen.findByTestId('scene')).toHaveAttribute('data-url', '/synthetic.glb');
      cleanup();
      view(src, 'vi');
      expect(screen.getByText('Hình minh họa dựng từ ảnh chụp của bạn — không phải chẩn đoán')).toBeInTheDocument();
    });

    it('shows the compare section for a real mesh, not for stub output', () => {
      vi.stubEnv('NEXT_PUBLIC_CT_VIEWER_ENABLED', 'true');
      view(src);
      expect(screen.getByRole('region', { name: en.ctCompare.title })).toBeInTheDocument();
      cleanup();
      view({ ...src, stub: true });
      expect(screen.queryByRole('region', { name: en.ctCompare.title })).toBeNull();
    });

    it('refuses stub output (HZ-036) but keeps the disclaimer', () => {
      vi.stubEnv('NEXT_PUBLIC_CT_VIEWER_ENABLED', 'true');
      view({ ...src, stub: true });
      expect(screen.queryByTestId('scene')).toBeNull();
      expect(screen.getByRole('status')).toHaveTextContent('not available yet');
      expect(screen.getByRole('note')).toBeInTheDocument();
    });

    it('renders nothing without a source', () => {
      vi.stubEnv('NEXT_PUBLIC_CT_VIEWER_ENABLED', 'true');
      expect(view(undefined).container).toBeEmptyDOMElement();
    });

    it('warns in the UI (not the console) about unmapped meshes', async () => {
      vi.stubEnv('NEXT_PUBLIC_CT_VIEWER_ENABLED', 'true');
      const warn = vi.spyOn(console, 'warn');
      view(src);
      expect(await screen.findByText(/1 part of the model could not be matched/)).toBeInTheDocument();
      expect(warn).not.toHaveBeenCalled();
    });

    it('clears the unmatched-parts message when switching to a clean study', async () => {
      vi.stubEnv('NEXT_PUBLIC_CT_VIEWER_ENABLED', 'true');
      const ui = (source: CtMeshSource) => (
        <NextIntlClientProvider locale="en" messages={en}>
          <CtMeshPanel source={source} />
        </NextIntlClientProvider>
      );
      const { rerender } = render(ui(src));
      expect(await screen.findByText(/could not be matched/)).toBeInTheDocument();
      rerender(ui({ ...src, studyId: 'STUDY-B', url: '/clean.glb' }));
      await screen.findByText('Study STUDY-B, 2026-01-02');
      expect(screen.queryByText(/could not be matched/)).toBeNull();
    });

    it('rotates without dragging: buttons and arrow keys (WCAG 2.5.7)', async () => {
      vi.stubEnv('NEXT_PUBLIC_CT_VIEWER_ENABLED', 'true');
      view(src);
      await screen.findByTestId('scene');
      fireEvent.click(screen.getByRole('button', { name: 'Rotate left' }));
      fireEvent.click(screen.getByRole('button', { name: 'Rotate right' }));
      fireEvent.keyDown(screen.getByRole('region', { name: '3D model built from your CT scan' }), { key: 'ArrowRight' });
      expect(rotate.mock.calls).toEqual([[-1], [1], [1]]);
    });

    it('has no axe violations', async () => {
      vi.stubEnv('NEXT_PUBLIC_CT_VIEWER_ENABLED', 'true');
      const { container } = view(src);
      await screen.findByTestId('scene');
      await act(async () => {});
      expect(await axe(container)).toHaveNoViolations();
    });
  });
});

describe('hideUnknown', () => {
  it('hides meshes whose region_code is not in the region tree and returns their names', () => {
    const [known] = [...KNOWN];
    const g = new Group();
    const mk = (name: string) => Object.assign(new Mesh(new BoxGeometry()), { name });
    const a = mk(known!);
    const b = mk('mystery_part');
    g.add(a, b);
    expect(hideUnknown(g, KNOWN)).toEqual(['mystery_part']);
    expect(a.visible).toBe(true);
    expect(b.visible).toBe(false);
  });
});

describe('KNOWN_REGIONS', () => {
  const yaml = readFileSync(resolve(process.cwd(), '../../data/terminology/region-tree.v1.yaml'), 'utf8');
  const codes = [...yaml.matchAll(/^- region_code: (\S+)/gm)].map((m) => m[1]!).filter((c) => !c.startsWith('tooth_'));

  it('equals the non-tooth region_codes of the region tree, both ways', () => {
    expect([...KNOWN].sort()).toEqual([...codes].sort());
  });

  it('keeps 3D-only regions such as lung_r_upper visible', () => {
    const g = new Group();
    const m = Object.assign(new Mesh(new BoxGeometry()), { name: 'lung_r_upper' });
    g.add(m);
    expect(hideUnknown(g, KNOWN)).toEqual([]);
    expect(m.visible).toBe(true);
  });
});
