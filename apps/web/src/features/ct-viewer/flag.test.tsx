// @vitest-environment jsdom
import { QueryClientProvider } from '@tanstack/react-query';
import { cleanup, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { newClient } from '../timeline/api';
import { useCtViewerEnabled } from './flag';

const Probe = () => <p>{useCtViewerEnabled() ? 'on' : 'off'}</p>;
const view = () =>
  render(
    <QueryClientProvider client={newClient()}>
      <Probe />
    </QueryClientProvider>,
  );
const respond = (res: Response) => vi.stubGlobal('fetch', vi.fn(() => Promise.resolve(res)));

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe('useCtViewerEnabled', () => {
  it('is off while loading', () => {
    vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})));
    view();
    expect(screen.getByText('off')).toBeInTheDocument();
  });

  it('is on when the API says true', async () => {
    respond(Response.json({ ct_viewer: true }));
    view();
    expect(await screen.findByText('on')).toBeInTheDocument();
    expect(fetch).toHaveBeenCalledWith(expect.stringContaining('/v1/flags'), expect.anything());
  });

  it('is off when the API says false', async () => {
    respond(Response.json({ ct_viewer: false }));
    view();
    await waitFor(() => expect(fetch).toHaveBeenCalled());
    expect(screen.getByText('off')).toBeInTheDocument();
  });

  it('stays off on an API error or a malformed body', async () => {
    respond(Response.json({ title: 'x' }, { status: 401 }));
    view();
    await waitFor(() => expect(fetch).toHaveBeenCalled());
    expect(screen.getByText('off')).toBeInTheDocument();
    cleanup();
    respond(Response.json({ ct_viewer: 'yes' }));
    view();
    await waitFor(() => expect(fetch).toHaveBeenCalled());
    expect(screen.getByText('off')).toBeInTheDocument();
  });
});
