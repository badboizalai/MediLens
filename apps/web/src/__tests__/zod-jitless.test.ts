import { expect, it, vi } from 'vitest';
import '../instrumentation-client';
import { z } from '@/lib/zod';

it('parses objects without calling new Function (CSP has no unsafe-eval)', () => {
  const spy = vi.spyOn(globalThis, 'Function');
  expect(z.object({ a: z.string() }).parse({ a: 'x' })).toEqual({ a: 'x' });
  expect(spy).not.toHaveBeenCalled();
  spy.mockRestore();
});
