import { notFound } from 'next/navigation';

// Unknown paths under a valid locale render the dynamic [locale]/not-found (so scripts get the CSP nonce).
export default function CatchAll() {
  notFound();
}
