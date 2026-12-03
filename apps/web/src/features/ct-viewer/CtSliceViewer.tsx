'use client';

import { useEffect, useRef, useState } from 'react';
import { useTranslations } from 'next-intl';
import type { LoadStack, SliceStack } from './types';

type State = { status: 'loading' } | { status: 'error' } | { status: 'ready'; stack: SliceStack };

export function CtSliceViewer({ loadStack }: { loadStack: LoadStack }) {
  const t = useTranslations('ctViewer');
  const [state, setState] = useState<State>({ status: 'loading' });
  const [index, setIndex] = useState(0);
  const canvas = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    let live = true;
    loadStack().then(
      (stack) => live && setState({ status: 'ready', stack }),
      () => live && setState({ status: 'error' }),
    );
    return () => {
      live = false;
    };
  }, [loadStack]);

  const stack = state.status === 'ready' ? state.stack : null;
  useEffect(() => {
    const ctx = canvas.current?.getContext('2d');
    if (stack && ctx) stack.draw(index, ctx);
  }, [stack, index]);

  const disclaimer = <p className="text-sm text-neutral-600">{t('disclaimer')}</p>;
  if (state.status === 'loading') return <div><p role="status">{t('loading')}</p>{disclaimer}</div>;
  if (state.status === 'error') return <div><p role="alert">{t('error')}</p>{disclaimer}</div>;
  if (state.stack.count === 0) return <div><p role="status">{t('empty')}</p>{disclaimer}</div>;

  const last = state.stack.count - 1;
  const go = (i: number) => setIndex(Math.min(last, Math.max(0, i)));
  return (
    <section aria-label={t('title')} className="space-y-3">
      {disclaimer}
      <canvas
        ref={canvas}
        width={state.stack.width}
        height={state.stack.height}
        role="img"
        aria-label={t('canvasLabel', { n: index + 1, total: state.stack.count })}
        tabIndex={0}
        className="w-full max-w-md rounded bg-black focus-visible:outline focus-visible:outline-2"
        onWheel={(e) => go(index + Math.sign(e.deltaY))}
        onKeyDown={(e) => {
          if (e.key === 'ArrowUp' || e.key === 'ArrowDown') {
            e.preventDefault();
            go(index + (e.key === 'ArrowDown' ? 1 : -1));
          }
        }}
      />
      <label className="flex items-center gap-3 text-sm">
        <span>{t('slider')}</span>
        <input type="range" min={1} max={state.stack.count} value={index + 1} onChange={(e) => go(Number(e.target.value) - 1)} />
        <output aria-live="polite">{t('sliceOf', { n: index + 1, total: state.stack.count })}</output>
      </label>
    </section>
  );
}
