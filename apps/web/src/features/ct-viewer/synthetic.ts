import type { LoadStack, SliceStack } from './types';

/** In-memory synthetic stack (a growing disc on a neutral grey ramp). Never real DICOM. */
export function syntheticStack(count = 24, size = 128): SliceStack {
  return {
    count,
    width: size,
    height: size,
    draw(index, ctx) {
      const r = ((index + 1) / count) * (size / 2 - 4);
      ctx.fillStyle = '#222';
      ctx.fillRect(0, 0, size, size);
      ctx.fillStyle = '#bbb';
      ctx.beginPath();
      ctx.arc(size / 2, size / 2, r, 0, Math.PI * 2);
      ctx.fill();
    },
  };
}

export const loadSyntheticStack: LoadStack = async () => syntheticStack();
