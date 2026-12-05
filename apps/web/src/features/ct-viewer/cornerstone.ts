import { loadSyntheticStack } from './synthetic';
import type { LoadStack } from './types';

/**
 * Lazy Cornerstone3D entry (ADR-0008 group `static/chunks/cornerstone*`): the library is only reached through this
 * dynamic import. BR-042: core only, no tools package, so no measurement/annotation is possible.
 * shortcut: pixels stay the synthetic stack until a de-identified DICOM source exists; swap `loadSyntheticStack` then.
 */
export const loadCornerstoneStack: LoadStack = async () => {
  const cornerstone = await import('@cornerstonejs/core');
  await cornerstone.init();
  return loadSyntheticStack();
};
