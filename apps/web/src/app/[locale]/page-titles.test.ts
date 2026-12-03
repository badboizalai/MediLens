import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

// WCAG 2.4.2: every page (except home, which uses the layout default) defines its own title, distinct per page, in VI and EN.
const walk = (d: string): string[] =>
  readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(join(d, e.name)) : e.name === 'page.tsx' ? [join(d, e.name)] : []));
const pages = walk('src/app').filter((p) => !p.includes('(public)'));
const pick = (src: string) => /generateMetadata[\s\S]*?getTranslations\('([^']+)'\)[\s\S]*?title: t\('([^']+)'\)/.exec(src);
const lookup = (m: unknown, path: string) =>
  path.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown> | undefined)?.[k], m);

describe.each(['en', 'vi'])('page titles (%s)', (locale) => {
  const msgs = JSON.parse(readFileSync(`messages/${locale}.json`, 'utf8'));
  it('every page has a distinct non-empty title', () => {
    expect(pages.length).toBeGreaterThan(8);
    const titles = pages.map((p) => {
      const m = pick(readFileSync(p, 'utf8'));
      expect(m, `${p} lacks generateMetadata`).not.toBeNull();
      return lookup(msgs, `${m![1]}.${m![2]}`);
    });
    titles.forEach((t) => expect(t).toBeTruthy());
    // body and timeline share the profile pages' wording only if keys collide; they must not.
    expect(new Set(titles).size).toBe(titles.length);
  });
});
