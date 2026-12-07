'use client';

import dynamic from 'next/dynamic';
import { useTranslations } from 'next-intl';
import { useState } from 'react';
import { useCtViewerEnabled } from '../ct-viewer/flag';
import { KNOWN_REGIONS } from '../ct-viewer/regions';

export type CompareMode = 'template' | 'personal' | 'side-by-side';
const MODES: [CompareMode, 'template' | 'personal' | 'sideBySide'][] = [
  ['template', 'template'],
  ['personal', 'personal'],
  ['side-by-side', 'sideBySide'],
];

const Scene3D = dynamic(() => import('./core3d/Scene3D'), { ssr: false });
const noop = () => {};

/** Template vs CT-derived model (BR-042: labelled, no numbers, no scale). Flag-gated; stub output never shown (HZ-036). */
export function CompareView({ url, stub }: { url?: string; stub?: boolean }) {
  const t = useTranslations('ctCompare');
  const [mode, setMode] = useState<CompareMode>('side-by-side');
  const enabled = useCtViewerEnabled();
  if (!enabled || !url || stub) return null;
  const pane = (kind: 'template' | 'personal') => (
    <figure key={kind} className="min-w-0 flex-1">
      <div role="img" aria-label={t(kind === 'template' ? 'canvasTemplate' : 'canvasPersonal')} className="h-80 w-full rounded-lg bg-[var(--ml-color-brand-surface)] ring-1 ring-[var(--ml-color-brand-border)]">
        {kind === 'template' ? (
          <Scene3D model="body" regions={[]} selected={null} onPick={noop} />
        ) : (
          <Scene3D model="body" regions={[]} selected={null} onPick={noop} alt={{ url, known: KNOWN_REGIONS, onUnknown: noop }} />
        )}
      </div>
      <figcaption className="mt-1 text-sm font-medium">{t(kind === 'template' ? 'templateLabel' : 'personalLabel')}</figcaption>
    </figure>
  );
  return (
    <section aria-label={t('title')} className="max-w-3xl">
      <h2 className="text-lg font-semibold">{t('title')}</h2>
      <p role="note" className="text-sm font-medium">{t('disclaimer')}</p>
      <p className="text-xs text-[var(--ml-color-brand-textMuted)]">{t('approx')}</p>
      <div role="radiogroup" aria-label={t('mode')} className="mt-2 flex gap-2">
        {MODES.map(([m, key]) => (
          <button
            key={m}
            type="button"
            role="radio"
            aria-checked={mode === m}
            onClick={() => setMode(m)}
            className={`min-h-target min-w-target rounded-md px-3 text-sm ring-1 ring-[var(--ml-color-brand-border)] ${mode === m ? 'font-semibold underline' : ''}`}
          >
            {t(key)}
          </button>
        ))}
      </div>
      <div className="mt-2 flex flex-col gap-2 sm:flex-row">
        {mode !== 'personal' && pane('template')}
        {mode !== 'template' && pane('personal')}
      </div>
    </section>
  );
}
