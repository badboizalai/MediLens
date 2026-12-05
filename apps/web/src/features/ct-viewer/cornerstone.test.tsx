// @vitest-environment jsdom
import { cleanup, render, screen, waitFor } from '@testing-library/react';
import { NextIntlClientProvider } from 'next-intl';
import { afterEach, describe, expect, it, vi } from 'vitest';
import en from '../../../messages/en.json';
import { CtViewerLoader } from './CtViewerLoader';
import { loadCornerstoneStack } from './cornerstone';

const init = vi.hoisted(() => vi.fn(() => Promise.resolve(true)));
const loaded = vi.hoisted(() => vi.fn());
// The factory runs only when the dynamic import() is evaluated, so `loaded` proves the lazy path.
vi.mock('@cornerstonejs/core', () => {
  loaded();
  return { init };
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.clearAllMocks();
});

describe('loadCornerstoneStack', () => {
  it('is not loaded until called, then inits core once and returns a stack', async () => {
    expect(loaded).not.toHaveBeenCalled();
    const stack = await loadCornerstoneStack();
    expect(loaded).toHaveBeenCalledTimes(1);
    expect(init).toHaveBeenCalledTimes(1);
    expect(stack.count).toBeGreaterThan(0);
  });

  it('rejects when core init fails (viewer shows its error state)', async () => {
    init.mockRejectedValueOnce(new Error('no webgl'));
    await expect(loadCornerstoneStack()).rejects.toThrow('no webgl');
  });
});

const mount = (flag: boolean) => {
  vi.stubGlobal('fetch', vi.fn(() => Promise.resolve(Response.json({ ct_viewer: flag }))));
  return render(
    <NextIntlClientProvider locale="en" messages={en}>
      <CtViewerLoader />
    </NextIntlClientProvider>,
  );
};

describe('CtViewerLoader', () => {
  it('flag OFF: renders nothing and never touches Cornerstone', async () => {
    const { container } = mount(false);
    await waitFor(() => expect(fetch).toHaveBeenCalled());
    expect(container).toBeEmptyDOMElement();
    expect(loaded).not.toHaveBeenCalled();
  });
});
