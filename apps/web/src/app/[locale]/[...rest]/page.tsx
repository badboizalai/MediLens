import { notFound } from 'next/navigation';
import { getTranslations } from 'next-intl/server';
import type { Metadata } from 'next';

export async function generateMetadata(): Promise<Metadata> {
  const t = await getTranslations('notFound');
  return { title: t('title') };
}

// Unknown paths under a valid locale render the dynamic [locale]/not-found (so scripts get the CSP nonce).
export default function CatchAll() {
  notFound();
}
