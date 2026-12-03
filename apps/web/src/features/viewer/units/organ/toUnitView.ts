import type { Finding } from '../../core/BodyMap2D';

export type OrganUnit = 'respiratory' | 'kidney_urology';

// Region codes per Unit (data/terminology/region-tree.v1.yaml). Value = the code the 2D body map can draw
// for it; null = no shape on the map, so the finding is only listed in text.
// shortcut: hard-coded to the unit YAMLs, upgrade to generated config if a third organ Unit needs it.
const REGIONS: Record<OrganUnit, Record<string, string | null>> = {
  respiratory: {
    lung_r: 'lung_r', lung_l: 'lung_l',
    lung_r_upper: 'lung_r', lung_r_middle: 'lung_r', lung_r_lower: 'lung_r',
    lung_l_upper: 'lung_l', lung_l_lower: 'lung_l',
  },
  kidney_urology: {
    kidney_r: 'kidney_r', kidney_l: 'kidney_l', bladder: 'bladder', ureter_r: null, ureter_l: null,
  },
};

export type UnitView = {
  /** Findings drawn on the 2D map; lobes collapse to their lung (the map has no lobe shapes). */
  map: Finding[];
  /** Findings in this Unit at the precision recorded, listed as text with their severity. */
  detail: Finding[];
  /** Codes outside this Unit or unknown: never drawn, always listed (HZ-002). */
  unmapped: Finding[];
};

export function toUnitView(unit: OrganUnit, findings: Finding[]): UnitView {
  const table = REGIONS[unit];
  const view: UnitView = { map: [], detail: [], unmapped: [] };
  for (const f of findings) {
    if (!(f.region_code in table)) {
      view.unmapped.push(f);
      continue;
    }
    view.detail.push(f);
    const on2d = table[f.region_code];
    if (on2d) view.map.push({ ...f, region_code: on2d });
  }
  return view;
}
