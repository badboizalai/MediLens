import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { NextIntlClientProvider, type AbstractIntlMessages } from 'next-intl';
import en from '../../../messages/en.json';
import vi_ from '../../../messages/vi.json';
import NotFound from './not-found';

const html = (locale: string, messages: AbstractIntlMessages) =>
  renderToStaticMarkup(
    <NextIntlClientProvider locale={locale} messages={messages}>
      <NotFound />
    </NextIntlClientProvider>,
  );

describe('NotFound', () => {
  it('renders English copy and a link home', () => {
    const out = html('en', en);
    expect(out).toContain('Page not found');
    expect(out).toContain('href="/en"');
  });

  it('renders Vietnamese copy and a link home', () => {
    const out = html('vi', vi_);
    expect(out).toContain('Không tìm thấy trang');
    expect(out).toContain('href="/vi"');
  });
});
