'use client';

import { useCallback, useEffect, useState } from 'react';
import { useTranslations } from 'next-intl';
import { Alert, Button, Card } from '@/components/ui';
import {
  CONSENT_TYPES,
  DELETE_PHRASE,
  deleteAccount,
  exportMyData,
  grantConsent,
  listActiveConsents,
  signOutAllDevices,
  withdrawConsent,
  type ConsentType,
} from './api';

const field = 'min-h-target rounded-md px-2 ring-1 ring-[var(--ml-color-brand-border)]';

/** `onDeleted` signs the user out (server action from the page). */
export function PrivacySettings({ onDeleted }: { onDeleted: () => void | Promise<void> }) {
  const t = useTranslations('privacy');
  const [active, setActive] = useState<Set<string> | null>(null);
  const [loadFailed, setLoadFailed] = useState(false);
  const [failed, setFailed] = useState(false);
  const [typed, setTyped] = useState('');
  const [deleting, setDeleting] = useState(false);
  const [signingOut, setSigningOut] = useState(false);

  const load = useCallback(() => {
    listActiveConsents().then(setActive, () => setLoadFailed(true));
  }, []);
  useEffect(load, [load]);

  const run = async (fn: () => Promise<unknown>, after?: () => void) => {
    setFailed(false);
    try {
      await fn();
      after?.();
    } catch {
      setFailed(true);
    }
  };

  const toggle = (type: ConsentType, on: boolean) =>
    run(() => (on ? withdrawConsent(type) : grantConsent(type)), load);

  const download = () =>
    run(async () => {
      const data = await exportMyData();
      const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' }));
      const a = document.createElement('a');
      a.href = url;
      a.download = 'medilens-my-data.json';
      a.click();
      URL.revokeObjectURL(url);
    });

  const remove = async () => {
    setDeleting(true);
    await run(async () => {
      await deleteAccount();
      await onDeleted();
    });
    setDeleting(false);
  };

  const signOutAll = async () => {
    setSigningOut(true);
    await run(async () => {
      await signOutAllDevices();
      await onDeleted();
    });
    setSigningOut(false);
  };

  return (
    <div className="grid gap-6">
      {(failed || loadFailed) && (
        <Alert tone="danger">
          <p role="alert">{loadFailed ? t('settings.loadError') : t('settings.actionError')}</p>
        </Alert>
      )}

      <Card>
        <h2 className="ml-card__title">{t('settings.consentsTitle')}</h2>
        {active && (
          <ul className="grid gap-4">
            {CONSENT_TYPES.map(({ type }) => {
              const on = active.has(type);
              return (
                <li key={type} className="flex flex-wrap items-start gap-3">
                  <div className="grow basis-64">
                    <p className="font-semibold">{t(`consent.types.${type}.label`)}</p>
                    <p>{t(`consent.types.${type}.withdraw`)}</p>
                    <p>{on ? t('settings.on') : t('settings.off')}</p>
                  </div>
                  <Button variant="secondary" onClick={() => toggle(type, on)}>
                    {on ? t('settings.withdraw') : t('settings.grant')}
                    <span className="sr-only"> — {t(`consent.types.${type}.label`)}</span>
                  </Button>
                </li>
              );
            })}
          </ul>
        )}
      </Card>

      <Card>
        <h2 className="ml-card__title">{t('settings.exportTitle')}</h2>
        <p className="mb-3">{t('settings.exportText')}</p>
        <Button variant="secondary" onClick={download}>
          {t('settings.exportButton')}
        </Button>
      </Card>

      <Card>
        <h2 className="ml-card__title">{t('settings.signOutAllTitle')}</h2>
        <p className="mb-3">{t('settings.signOutAllText')}</p>
        <Button variant="secondary" disabled={signingOut} onClick={signOutAll}>
          {signingOut ? t('settings.signingOut') : t('settings.signOutAllButton')}
        </Button>
      </Card>

      <Card>
        <h2 className="ml-card__title">{t('settings.deleteTitle')}</h2>
        <Alert tone="warning">
          <p>{t('settings.deleteWarning')}</p>
        </Alert>
        <label className="mt-3 grid gap-1">
          {t('settings.deleteLabel', { phrase: DELETE_PHRASE })}
          <input className={field} value={typed} onChange={(e) => setTyped(e.target.value)} autoComplete="off" />
        </label>
        <div className="mt-3">
          <Button disabled={typed !== DELETE_PHRASE || deleting} onClick={remove}>
            {deleting ? t('settings.deleting') : t('settings.deleteButton')}
          </Button>
        </div>
      </Card>
    </div>
  );
}
