'use client';

import dynamic from 'next/dynamic';
import { useTranslations } from 'next-intl';
import { useRef, useState } from 'react';
import { CompareView } from '../viewer/CompareView';
import { keyAction, type CameraApi } from '../viewer/core3d/logic';
import { KNOWN_REGIONS } from './regions';
import { useCtViewerEnabled } from './flag';

export type CtMeshSource = { url: string; studyId: string; studyDate?: string; stub: boolean };

// Lazy chunk: three.js and the GLB load only when a real CT mesh is shown.
// Budget: GLB must load in < 5 s on 4G (~1.6 Mbit/s effective, i.e. <= ~1 MB); enforced by the worker size cap, not here.
const Scene3D = dynamic(() => import('../viewer/core3d/Scene3D'), { ssr: false });
const noop = () => {};

/**
 * CT-derived mesh illustration (BR-042). One study only (HZ-034): keyed by study id so a new source remounts.
 * Stub output is never rendered (HZ-036). Neutral colour: no severity, no measurement tools.
 */
export function CtMeshPanel({ source }: { source?: CtMeshSource }) {
  const enabled = useCtViewerEnabled();
  if (!enabled || !source) return null;
  // Keyed so unknown-part count and camera reset with each study.
  return (
    <>
      <Panel key={source.studyId} source={source} />
      <CompareView url={source.url} stub={source.stub} />
    </>
  );
}

function Panel({ source }: { source: CtMeshSource }) {
  const t = useTranslations('ctMesh');
  const tu = useTranslations('viewerUi.controls');
  const cameraRef = useRef<CameraApi | null>(null);
  const [unknown, setUnknown] = useState<string[]>([]);
  return (
    <section
      aria-label={t('title')}
      className="max-w-3xl"
      onKeyDown={(e) => {
        const a = e.ctrlKey || e.metaKey || e.altKey ? null : keyAction(e.key);
        if (a?.type === 'rotate') {
          e.preventDefault();
          cameraRef.current?.rotate(a.dir);
        }
      }}
    >
      <h2 className="text-lg font-semibold">{t('title')}</h2>
      <p role="note" className="text-sm font-medium">{t('disclaimer')}</p>
      <p className="text-xs text-[var(--ml-color-brand-textMuted)]">
        {t('study', { id: source.studyId, date: source.studyDate ?? t('noDate') })}
      </p>
      {source.stub ? (
        <p role="status" className="mt-2 text-sm">{t('stub')}</p>
      ) : (
        <>
          <div role="img" aria-label={t('canvas')} className="mt-2 h-96 w-full rounded-lg bg-[var(--ml-color-brand-surface)] ring-1 ring-[var(--ml-color-brand-border)]">
            <Scene3D model="body" regions={[]} selected={null} onPick={noop} alt={{ url: source.url, known: KNOWN_REGIONS, onUnknown: setUnknown }} cameraRef={cameraRef} />
          </div>
          {/* WCAG 2.5.7: rotation without dragging */}
          <div role="group" aria-label={tu('label')} className="mt-2 flex gap-2">
            {([['rotateLeft', '↺', -1], ['rotateRight', '↻', 1]] as const).map(([key, glyph, dir]) => (
              <button key={key} type="button" aria-label={tu(key)} title={tu(key)} className="min-h-target min-w-target rounded-md px-3 text-sm ring-1 ring-[var(--ml-color-brand-border)]" onClick={() => cameraRef.current?.rotate(dir)}>
                <span aria-hidden="true">{glyph}</span>
              </button>
            ))}
          </div>
          {unknown.length > 0 && <p role="status" className="mt-1 text-xs">{t('unknown', { n: unknown.length })}</p>}
        </>
      )}
    </section>
  );
}
