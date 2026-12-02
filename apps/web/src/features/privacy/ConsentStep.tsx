'use client';

import { useState } from 'react';
import { useTranslations } from 'next-intl';
import { Alert, Button, Card } from '@/components/ui';
import { CONSENT_TYPES, grantConsent, type ConsentType } from './api';

/** Unbundled, unticked opt-in per purpose. Core + AI are required to upload; the rest are optional. */
export function ConsentStep({ onDone }: { onDone: () => void }) {
  const t = useTranslations('privacy.consent');
  const [checked, setChecked] = useState<Set<ConsentType>>(new Set());
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const ready = CONSENT_TYPES.every((c) => !c.required || checked.has(c.type));

  const toggle = (type: ConsentType) => {
    const next = new Set(checked);
    if (!next.delete(type)) next.add(type);
    setChecked(next);
  };
  const submit = async () => {
    setBusy(true);
    setError(null);
    try {
      for (const c of CONSENT_TYPES) if (checked.has(c.type)) await grantConsent(c.type);
      onDone();
    } catch {
      setError(t('error'));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Card>
      <h2 className="ml-card__title">{t('title')}</h2>
      <p className="mb-4">{t('intro')}</p>
      <fieldset className="grid gap-4">
        <legend className="sr-only">{t('title')}</legend>
        {CONSENT_TYPES.map(({ type, required }) => (
          <div key={type} className="flex gap-3">
            <input
              id={`consent-${type}`}
              type="checkbox"
              className="mt-1 size-5 shrink-0"
              checked={checked.has(type)}
              onChange={() => toggle(type)}
              aria-describedby={`consent-${type}-d`}
            />
            <label htmlFor={`consent-${type}`} className="grid gap-1">
              <span className="font-semibold">
                {t(`types.${type}.label`)} <span className="font-normal">({required ? t('required') : t('optional')})</span>
              </span>
              <span id={`consent-${type}-d`}>
                {t(`types.${type}.text`)} {t(`types.${type}.withdraw`)}
              </span>
            </label>
          </div>
        ))}
      </fieldset>
      {!ready && <p className="mt-4">{t('needRequired')}</p>}
      {error && (
        <Alert tone="danger">
          <p role="alert">{error}</p>
        </Alert>
      )}
      <div className="mt-4">
        <Button disabled={!ready || busy} onClick={submit}>
          {t('submit')}
        </Button>
      </div>
    </Card>
  );
}
