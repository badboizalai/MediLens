import Link from 'next/link';
import { useLocale, useTranslations } from 'next-intl';

export default function NotFound() {
  const t = useTranslations('notFound');
  const locale = useLocale();
  return (
    <main className="p-8">
      <h1 className="text-2xl font-semibold">{t('title')}</h1>
      <p className="mt-2">{t('body')}</p>
      <p className="mt-4">
        <Link href={`/${locale}`} className="underline">
          {t('home')}
        </Link>
      </p>
    </main>
  );
}
