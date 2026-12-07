import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';
import { describe, expect, it } from 'vitest';

// R16-08. FE-SEC-06 (structural): no client state outlives a route, so sign-out (which navigates
// away) leaves nothing to clear. Fails if someone adds a module-level QueryClient or a global store;
// that change must then also clear it on sign-out.
const SRC = join(__dirname, '..');

function sources(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) return sources(p);
    return /\.(ts|tsx)$/.test(name) && !/\.test\.tsx?$/.test(name) ? [p] : [];
  });
}
const files = sources(SRC).map((p) => ({ rel: relative(SRC, p), text: readFileSync(p, 'utf8') }));

describe('FE-SEC-06 no state outlives the route', () => {
  it('scans a real tree', () => expect(files.length).toBeGreaterThan(50));

  it('no global store libraries or persisted query cache', () => {
    const hits = files.filter((f) =>
      /from ['"](zustand|jotai|redux|@reduxjs\/toolkit|@tanstack\/(query-persist-client|react-query-persist-client))/.test(
        f.text,
      ),
    );
    expect(hits.map((f) => f.rel)).toEqual([]);
  });

  it('every QueryClient is created inside a component useState initialiser', () => {
    const topLevel = /^(export )?(const|let) \w+ = (new QueryClient|newClient)\(/m;
    expect(files.filter((f) => topLevel.test(f.text)).map((f) => f.rel)).toEqual([]);
    const creators = files.filter(
      (f) => /new QueryClient\(|newClient\b/.test(f.text) && !/useState\(/.test(f.text),
    );
    expect(creators.map((f) => f.rel)).toEqual(['features/timeline/api.ts']); // the factory itself
  });
});
