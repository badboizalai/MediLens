// Security headers, kept apart from next.config.mjs so tests and src/middleware.ts can import them.
// The CSP carries a per-request nonce, so src/middleware.ts sets it; next.config sets the rest.

const origin = (url) => {
  try {
    return url ? new URL(url).origin : '';
  } catch {
    return '';
  }
};

/** @param {{ prod: boolean, nonce: string, upgradeInsecure?: boolean, apiOrigin?: string, storageOrigin?: string }} o */
// upgradeInsecure=false is only for serving prod over plain http locally (e2e); WebKit would rewrite http://localhost to https.
export function buildCsp({ prod, nonce, apiOrigin, storageOrigin, upgradeInsecure = true }) {
  return [
    "default-src 'self'",
    // Next stamps the nonce on its scripts; 'strict-dynamic' trusts the chunks they load.
    // 'wasm-unsafe-eval' lets the Draco/meshopt WebAssembly decoders compile (no JS eval). 'unsafe-eval' is dev only (React refresh).
    `script-src 'self' 'nonce-${nonce}' 'strict-dynamic' 'wasm-unsafe-eval'${prod ? '' : " 'unsafe-eval'"}`,
    // React style attributes and ThemeStyle's <style> need it; nonces cannot cover style attributes.
    "style-src 'self' 'unsafe-inline'",
    ['img-src', "'self'", 'data:', 'blob:', origin(storageOrigin)].filter(Boolean).join(' '), // GLB textures; presigned page images
    "font-src 'self'",
    // API origin from env; storage origin for presigned PUTs; dev adds HMR websocket.
    ['connect-src', "'self'", origin(apiOrigin), origin(storageOrigin), prod ? '' : 'ws: http://localhost:*']
      .filter(Boolean)
      .join(' '),
    "worker-src 'self' blob:", // Draco/meshopt decoders
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
    ...(prod && upgradeInsecure ? ['upgrade-insecure-requests'] : []),
  ].join('; ');
}

export function buildSecurityHeaders() {
  return [
    { key: 'X-Frame-Options', value: 'DENY' },
    { key: 'X-Content-Type-Options', value: 'nosniff' },
    { key: 'Referrer-Policy', value: 'strict-origin-when-cross-origin' },
    { key: 'Strict-Transport-Security', value: 'max-age=63072000; includeSubDomains' },
    // Camera only for same-origin capture; everything else off.
    { key: 'Permissions-Policy', value: 'camera=(self), microphone=(), geolocation=(), payment=(), usb=()' },
    { key: 'Cross-Origin-Opener-Policy', value: 'same-origin' },
  ];
}
