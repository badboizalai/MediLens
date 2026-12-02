import type { ReactNode } from 'react';
import { NextIntlClientProvider } from 'next-intl';
import { getMessages, getTranslations } from 'next-intl/server';
import type { Metadata } from 'next';
import { WebMcpProvider } from '@/lib/webmcp/WebMcpProvider';
import { ThemeStyle } from '@/components/ui';
import { Header } from './_header';
import '@/styles/globals.css';

// WCAG 2.4.2: every page needs a title (axe document-title); per-page titles are tracked in docs/qa/a11y-report.md.
export async function generateMetadata(): Promise<Metadata> {
  const t = await getTranslations('home');
  return { title: t('title') };
}

export default async function RootLayout({
  children,
  params,
}: {
  children: ReactNode;
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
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
