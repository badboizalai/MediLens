import { describe, expect, it } from 'vitest';
import { toUnitView } from './toUnitView';

const f = (region_code: string, severity: 'mild' | 'severe' = 'mild') => ({ region_code, severity });

describe('toUnitView', () => {
  it('collapses lobes to their lung on the map but keeps the lobe in detail (laterality kept)', () => {
    const v = toUnitView('respiratory', [f('lung_r_upper'), f('lung_l_lower', 'severe')]);
    expect(v.map.map((x) => x.region_code)).toEqual(['lung_r', 'lung_l']);
    expect(v.detail.map((x) => x.region_code)).toEqual(['lung_r_upper', 'lung_l_lower']);
  });

  it('keeps an imprecise parent code (whole lung) as is', () => {
    const v = toUnitView('respiratory', [f('lung_l')]);
    expect(v.map).toEqual(v.detail);
  });

  it('lists ureters in detail only: there is no ureter shape on the map', () => {
    const v = toUnitView('kidney_urology', [f('ureter_l'), f('bladder'), f('kidney_r')]);
    expect(v.map.map((x) => x.region_code)).toEqual(['bladder', 'kidney_r']);
    expect(v.detail).toHaveLength(3);
  });

  it('sends other-Unit, laterality-less and unknown codes to unmapped', () => {
    const v = toUnitView('respiratory', [f('kidney_l'), f('lung'), f('heart')]);
    expect(v.map).toEqual([]);
    expect(v.unmapped.map((x) => x.region_code)).toEqual(['kidney_l', 'lung', 'heart']);
  });
});
