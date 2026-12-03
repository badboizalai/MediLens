'use client';

import dynamic from 'next/dynamic';
import { loadSyntheticStack } from './synthetic';

// Lazy chunk: nothing of the viewer ships in the main bundle. Skeleton uses the synthetic stack until the Cornerstone adapter lands.
const CtSliceViewer = dynamic(() => import('./CtSliceViewer').then((m) => m.CtSliceViewer), { ssr: false });

export function CtViewerLoader() {
  return <CtSliceViewer loadStack={loadSyntheticStack} />;
}
