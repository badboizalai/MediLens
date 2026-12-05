import type { ReactNode } from 'react';
import { notFound } from 'next/navigation';
import { NextIntlClientProvider } from 'next-intl';
import { locales } from '@/i18n';
import { getMessages, getTranslations } from 'next-intl/server';
import type { Metadata } from 'next';
import { WebMcpProvider } from '@/lib/webmcp/WebMcpProvider';
import { ThemeStyle } from '@/components/ui';
import { Header } from './_header';
import '@/styles/globals.css';

// WCAG 2.4.2: home gets the default; each page's generateMetadata supplies "<Page> · MediLens".
export async function generateMetadata(): Promise<Metadata> {
  const t = await getTranslations('home');
  return { title: { default: t('title'), template: `%s · ${t('title')}` } };
}

export default async function RootLayout({
  children,
  params,
}: {
  children: ReactNode;
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  if (!(locales as readonly string[]).includes(locale)) notFound();
  const messages = await getMessages();
  return (
    <html lang={locale}>
      <head>
        <ThemeStyle />
      </head>
      <body>
        <NextIntlClientProvider messages={messages}>
          <WebMcpProvider />
          <Header />
          {children}
        </NextIntlClientProvider>
      </body>
    </html>
  );
}
