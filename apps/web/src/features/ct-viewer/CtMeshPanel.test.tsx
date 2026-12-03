// @vitest-environment jsdom
import { act, cleanup, render, screen } from '@testing-library/react';
import { NextIntlClientProvider } from 'next-intl';
import { useEffect } from 'react';
import { BoxGeometry, Group, Mesh } from 'three';
import { axe } from 'vitest-axe';
import { afterEach, describe, expect, it, vi } from 'vitest';
import en from '../../../messages/en.json';
import vi_ from '../../../messages/vi.json';
import { KNOWN } from '../viewer/core/BodyMap2D';
import { hideUnknown } from '../viewer/core3d/logic';
import { CtMeshPanel, type CtMeshSource } from './CtMeshPanel';

// WebGL is unavailable in jsdom; the mock reports one unmapped mesh like Scene3D would.
vi.mock('../viewer/core3d/Scene3D', () => ({
  default: function Scene({ alt }: { alt: { url: string; onUnknown: (n: string[]) => void } }) {
    useEffect(() => alt.onUnknown(['mystery_part']), []); // eslint-disable-line react-hooks/exhaustive-deps
    return <div data-testid="scene" data-url={alt.url} />;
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
