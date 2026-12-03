import { notFound } from 'next/navigation';
import { getTranslations } from 'next-intl/server';
import { CtViewerLoader } from '@/features/ct-viewer/CtViewerLoader';
import { ctViewerEnabled } from '@/features/ct-viewer/flag';
import type { Metadata } from 'next';

export async function generateMetadata(): Promise<Metadata> {
  const t = await getTranslations('ctViewer');
  return { title: t('title') };
}

export default async function CtViewerPage() {
  if (!ctViewerEnabled()) notFound();
  const t = await getTranslations('ctViewer');
  return (
    <main className="mx-auto max-w-3xl p-4 md:p-8">
      <h1 className="mb-4 text-2xl font-semibold">{t('title')}</h1>
      <CtViewerLoader />
    </main>
  );
}
