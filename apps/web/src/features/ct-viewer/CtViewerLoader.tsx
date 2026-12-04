'use client';

import { QueryClientProvider } from '@tanstack/react-query';
import dynamic from 'next/dynamic';
import { useState } from 'react';
import { newClient } from '../timeline/api';
import { useCtViewerEnabled } from './flag';
import { loadSyntheticStack } from './synthetic';

// Lazy chunk: nothing of the viewer ships in the main bundle. Skeleton uses the synthetic stack until the Cornerstone adapter lands.
const CtSliceViewer = dynamic(() => import('./CtSliceViewer').then((m) => m.CtSliceViewer), { ssr: false });

function Gate() {
  return useCtViewerEnabled() ? <CtSliceViewer loadStack={loadSyntheticStack} /> : null;
}

export function CtViewerLoader() {
  const [client] = useState(newClient);
  return (
    <QueryClientProvider client={client}>
      <Gate />
    </QueryClientProvider>
  );
}
