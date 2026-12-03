import { getLocale, getTranslations } from 'next-intl/server';
import { PrivacySettings } from '@/features/privacy/PrivacySettings';
import { signOut } from '@/lib/auth';
import type { Metadata } from 'next';

export async function generateMetadata(): Promise<Metadata> {
  const t = await getTranslations('privacy.settings');
  return { title: t('title') };
}

export default async function PrivacySettingsPage() {
  const t = await getTranslations('privacy.settings');
  const locale = await getLocale();
  return (
    <main className="mx-auto max-w-3xl p-4 md:p-8">
      <h1 className="mb-4 text-2xl font-semibold">{t('title')}</h1>
      <PrivacySettings
        onDeleted={async () => {
          'use server';
          await signOut({ redirectTo: `/${locale}` });
        }}
      />
    </main>
  );
}
