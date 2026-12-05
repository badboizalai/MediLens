'use client';

import { QueryClientProvider } from '@tanstack/react-query';
import dynamic from 'next/dynamic';
import { useState } from 'react';
import { newClient } from '../timeline/api';
import { useCtViewerEnabled } from './flag';
import { loadCornerstoneStack } from './cornerstone';

// Lazy chunk: nothing of the viewer ships in the main bundle. Cornerstone3D loads on demand inside cornerstone.ts; pixels are still synthetic.
const CtSliceViewer = dynamic(() => import('./CtSliceViewer').then((m) => m.CtSliceViewer), { ssr: false });

function Gate() {
  return useCtViewerEnabled() ? <CtSliceViewer loadStack={loadCornerstoneStack} /> : null;
}

export function CtViewerLoader() {
  const [client] = useState(newClient);
  return (
    <QueryClientProvider client={client}>
      <Gate />
    </QueryClientProvider>
  );
}
