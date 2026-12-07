import createMiddleware from 'next-intl/middleware';
import { NextResponse, type NextRequest } from 'next/server';
// @ts-ignore -- plain .mjs shared with next.config.mjs
import { buildCsp } from '../next.config.headers.mjs';
import { defaultLocale, locales } from './i18n';

const intl = createMiddleware({ locales: [...locales], defaultLocale });
// Locale routing only for pages (the old matcher); API routes and public files just get the CSP.
const isPage = (path: string) => !/^\/(api|_next)(\/|$)|\.[^/]*$/.test(path);

export default function middleware(request: NextRequest) {
  const nonce = btoa(crypto.randomUUID());
  const csp: string = buildCsp({
    prod: process.env.NODE_ENV === 'production',
    nonce,
    upgradeInsecure: process.env.CSP_UPGRADE_INSECURE !== '0', // runtime opt-out, set only by tests/e2e/serve-prod.sh
    apiOrigin: process.env.NEXT_PUBLIC_API_BASE_URL,
    storageOrigin: process.env.NEXT_PUBLIC_STORAGE_ORIGIN,
  });
  // Next reads the nonce from the request CSP and stamps its own scripts; x-nonce is for app code.
  request.headers.set('x-nonce', nonce);
  request.headers.set('content-security-policy', csp);
  // next-intl copies request.headers into its rewrites, so the overrides reach the render.
  const response = isPage(request.nextUrl.pathname)
    ? intl(request)
    : NextResponse.next({ request: { headers: request.headers } });
  response.headers.set('Content-Security-Policy', csp);
  return response;
}

// Hashed build assets need no CSP; every document, API response and public file gets one.
export const config = { matcher: ['/((?!_next/static|_next/image).*)'] };
