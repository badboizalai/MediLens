'use client';

import { useTranslations } from 'next-intl';
import { BodyMap2D, type Finding } from '../../core/BodyMap2D';
import { BODY } from '../../core/parseBodySvg';
import { type OrganUnit, toUnitView } from './toUnitView';

export type OrganUnitViewProps = { unit: OrganUnit; findings: Finding[] };

/** Focused 2D view of one organ Unit. Severity is always text plus colour (BR-020); the BR-042 note comes from BodyMap2D. */
export function OrganUnitView({ unit, findings }: OrganUnitViewProps) {
  const t = useTranslations('unitViewer');
  const v = useTranslations('viewer');
  const n = useTranslations('viewerNotes');
  const { map, detail, unmapped } = toUnitView(unit, findings);
  // Kidneys are drawn on the back view, bladder on the front: show each side that has something to draw.
  const onSide = (side: 'front' | 'back') => map.filter((f) => BODY[side].regions.some((r) => r.id === f.region_code));
  const sides = (['front', 'back'] as const).filter((s) => (unit === 'respiratory' ? s === 'front' : onSide(s).length > 0));

  return (
    <section aria-labelledby={`${unit}-title`}>
      <h2 id={`${unit}-title`} className="text-lg font-semibold">{t(`${unit}.title`)}</h2>
      <p className="text-sm">{t(`${unit}.intro`)}</p>
      {(sides.length ? sides : (['front'] as const)).map((side) => <BodyMap2D key={side} findings={onSide(side)} side={side} />)}
      <h3 className="mt-3 text-base font-semibold">{t('detailTitle')}</h3>
      {detail.length === 0 ? (
        <p className="text-sm">{t('detailEmpty')}</p>
      ) : (
        <ul className="list-disc pl-5 text-sm">
          {detail.map((f, i) => (
            <li key={i}>
              {v('item', { region: t(`regions.${f.region_code}`), severity: f.source === 'patient_reported' ? n('patientReported') : v(`severity.${f.severity}`) })}
            </li>
          ))}
        </ul>
      )}
      {unmapped.length > 0 && (
        <section aria-labelledby={`${unit}-unmapped`}>
          <h3 id={`${unit}-unmapped`} className="mt-3 text-base font-semibold">{n('unmapped')}</h3>
          <p className="text-xs text-[var(--ml-color-brand-textMuted)]">{n('unmappedHint')}</p>
          <ul className="list-disc pl-5 text-sm">
            {unmapped.map((f, i) => <li key={i}>{f.label ?? f.region_code}</li>)}
          </ul>
        </section>
      )}
    </section>
  );
}

export const RespiratoryView = (p: Omit<OrganUnitViewProps, 'unit'>) => <OrganUnitView unit="respiratory" {...p} />;
export const KidneyUrologyView = (p: Omit<OrganUnitViewProps, 'unit'>) => <OrganUnitView unit="kidney_urology" {...p} />;

/** Registry: Unit code -> viewer. Dental and oncology keep their own screens. */
export const ORGAN_UNIT_VIEWS = { respiratory: RespiratoryView, kidney_urology: KidneyUrologyView };
