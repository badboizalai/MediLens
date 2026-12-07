'use client';

import { useTranslations } from 'next-intl';
import type { VariantPlan } from './variants';

// Shape cue per legend entry (never colour only, BR-020); the text label always sits beside it.
const SHAPE = (k: string) => (k === 'ghost' ? '◌' : k === 'partial' ? '◐' : k === 'transplanted' ? '⇄' : k === 'approximate' ? '≈' : '◆');
const muted = 'text-[var(--ml-color-brand-textMuted)]';

/** Text equivalent of every template/status/device/variant treatment: note, banner, legend and list (spec 3.1-3.4). */
export function SpecialAnatomyPanel({ plan }: { plan: VariantPlan }) {
  const t = useTranslations('viewerSpecial');
  const r = useTranslations('viewer');
  const region = (c: string) => (r.has(`regions.${c}`) ? r(`regions.${c}`) : c);
  const year = (y?: number | null) => (y ? String(y) : 'none');
  const scaled = plan.templateId !== 'default' || plan.scale.height !== 1 || plan.scale.width !== 1;
  const device = (g: { kind: string; region_code: string; approximate?: boolean }) =>
    `${t('deviceItem', { region: region(g.region_code), device: t(`device.${g.kind}`) })}${g.approximate ? `, ${t('approximateTag')}` : ''}`;
  const items = [
    ...plan.statuses.map((s) => t(`status.${s.status}`, { region: region(s.region_code), year: year(s.since_year) })),
    ...plan.glyphs.map(device),
    ...plan.listOnly.map((d) => t('deviceListOnly', { region: region(d.region_code), device: t(`device.${d.kind}`) })),
    ...plan.variants.map((v) => t(`variant.${v}`)),
  ];

  return (
    <section aria-labelledby="special-title" className="my-2 text-sm" data-testid="special-anatomy">
      <p className={`text-xs ${muted}`}>
        {plan.templateId === 'default' ? t('template.fallback') : t('template.note', { group: t(`template.group.${plan.templateId}`) })}
      </p>
      {scaled && <p className={`text-xs ${muted}`}>{t('template.scaled')}</p>}
      {plan.variants.length > 0 && <p role="note" className="mt-1 rounded-md p-2 ring-1 ring-[var(--ml-color-brand-border)]">{t('variant.banner')}</p>}
      {items.length > 0 && (
        <>
          <h3 id="special-title" className="mt-2 text-sm font-semibold">{t('title')}</h3>
          <ul className="m-0 list-disc pl-5">{items.map((x, i) => <li key={i}>{x}</li>)}</ul>
        </>
      )}
      {plan.legend.length > 0 && (
        <>
          <h3 className="mt-2 text-sm font-semibold">{t('legend.title')}</h3>
          <ul className="m-0 flex list-none flex-wrap gap-3 p-0">
            {plan.legend.map((k) => (
              <li key={k}>
                <span aria-hidden="true">{SHAPE(k)}</span> {k.startsWith('device.') ? t(k) : t(`legend.${k}`)}
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}
