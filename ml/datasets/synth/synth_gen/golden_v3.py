"""golden-v3: 200 synthetic text documents per new Unit (respiratory, kidney_urology) = 400 (S19-T184).

    python -m synth_gen.golden_v3 --out ../../eval/golden-v3 [--check]

Same recipe as golden_v2 (strata, noise, helpers reused); gold validates against
ml/schemas/{respiratory,kidney_urology}.v1.json; region codes are existing ones only (lung_l/r,
kidney_l/r, bladder); no ICD-10, no dosing, advice, targets or prognosis (BR-042).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path

from . import content, golden_v2, pages
from .golden_v2 import LANGS, NOISE, PER_UNIT, _dump, _region, _sided, add_noise

SEED = 20261203
VERSION = "3.0.0"
UNITS = ("respiratory", "kidney_urology")
LAYOUTS = {u: ["outpatient_form", "imaging_report", "lab_result"] for u in UNITS}
DEPT = {
    "respiratory": {"vi": "Khoa Hô hấp", "en": "Respiratory Department"},
    "kidney_urology": {"vi": "Khoa Thận - Tiết niệu", "en": "Kidney-Urology Department"},
}
# (vi, en, site vi, site en, region template, sided): imaging-report statements, no cause or advice
DX = {
    "respiratory": [
        ("Nốt mờ nhỏ", "Small opacity", "Phổi", "Lung", "lung_{s}", True),
        ("Tràn dịch màng phổi ít", "Small pleural effusion", "Phổi", "Lung", "lung_{s}", True),
        ("Xẹp một phần nhu mô", "Partial atelectasis", "Phổi", "Lung", "lung_{s}", True),
        ("Thâm nhiễm lan tỏa", "Diffuse infiltrate", "Phổi", "Lung", "lung_{s}", True),
        ("Giãn phế nang", "Emphysematous change", "Phổi", "Lung", "lung_{s}", True),
    ],
    "kidney_urology": [
        ("Nang đơn thuần", "Simple cyst", "Thận", "Kidney", "kidney_{s}", True),
        ("Sỏi nhỏ", "Small stone", "Thận", "Kidney", "kidney_{s}", True),
        ("Ứ nước nhẹ", "Mild hydronephrosis", "Thận", "Kidney", "kidney_{s}", True),
        ("Thành dày", "Thickened wall", "Bàng quang", "Bladder", "bladder", False),
        ("Polyp nhỏ", "Small polyp", "Bàng quang", "Bladder", "bladder", False),
    ],
}  # fmt: skip
# (vi, en, LOINC, unit, lo, hi, decimals, ref range)
OBS = {
    "respiratory": [
        ("FEV1", "FEV1", "20150-9", "L", 1.0, 3.8, 2, "2.5-4.0"),
        ("FVC", "FVC", "19868-9", "L", 1.5, 4.6, 2, "3.0-5.0"),
        ("FEV1/FVC", "FEV1/FVC", "19926-5", "%", 50, 88, 0, "70-85"),
        ("SpO2", "SpO2", "59408-5", "%", 88, 99, 0, "95-100"),
    ],
    "kidney_urology": [
        ("Creatinin huyết thanh", "Serum creatinine", "2160-0", "mg/dL", 0.5, 3.5, 1, "0.6-1.2"),
        ("eGFR", "eGFR", "62238-1", "mL/min/1.73m2", 20, 115, 0, ">90"),
        ("Ure máu", "Serum urea", "3091-6", "mg/dL", 15, 90, 0, "15-45"),
        ("ACR niệu", "Urine ACR", "9318-7", "mg/g", 5, 400, 0, "<30"),
    ],
}  # fmt: skip
PROCS = {
    "respiratory": [("X-quang ngực", "Chest X-ray"), ("CT ngực", "Chest CT"), ("Đo chức năng hô hấp", "Spirometry")],
    "kidney_urology": [("Siêu âm thận", "Kidney ultrasound"), ("Siêu âm bàng quang", "Bladder ultrasound"), ("CT bụng", "Abdominal CT")],
}  # fmt: skip


def build(unit: str, rng: random.Random, lang: str, lines: list[str]) -> dict:
    lab, vi = content.LABELS[lang], lang == "vi"
    fac, dept, d = content.FACILITY[lang], DEPT[unit][lang], content._date(rng).isoformat()
    lines += [fac, f"{lab['dept']}: {dept}", f"{lab['date']}: {d}"]
    enc = {
        "date": content._f(d, d),
        "facility": content._f(fac, fac),
        "department": content._f(dept, dept),
    }
    diagnoses = []
    lines.append(f"{lab['dx']}:")
    for dvi, den, svi, sen, tmpl, sided in rng.sample(DX[unit], rng.randint(1, 3)):
        name, site = (dvi, svi) if vi else (den, sen)
        stext, region, side = _sided(vi, site, sided, tmpl, rng)
        sev = rng.choice([None, *content.SEVERITIES])
        lines.append(
            f"- {name}, {stext}" + (f" - {content.SEVERITY_TEXT[lang][sev]}" if sev else "")
        )
        diagnoses.append(
            {
                "text": content._f(name, name),
                "site": content._f(stext, stext),
                "laterality": golden_v2.SIDE_LAT[side] if side else "midline",
                "severity": sev,
                "region": _region(region),
            }
        )
    observations = []
    lines.append(f"{lab['obs']}:")
    for nvi, nen, loinc, unit_, lo, hi, dec, ref in rng.sample(OBS[unit], rng.randint(2, 4)):
        name, val = (nvi if vi else nen), round(rng.uniform(lo, hi), dec)
        lines.append(f"{name}: {val:g} {unit_}  ({lab['ref']} {ref})")
        observations.append(
            {
                "name": content._f(name, name),
                "value": {**content._f(val, f"{val:g} {unit_}"), "unit": unit_},
                "reference_range": content._f(ref, ref),
                "loinc_hint": loinc,
            }
        )
    out = {"encounter": enc, "diagnoses": diagnoses, "observations": observations}
    procs = rng.sample(PROCS[unit], rng.randint(0, 2))
    if procs:
        lines.append(f"{lab['proc']}:")
        out["procedures"] = []
        for pvi, pen in procs:
            p = pvi if vi else pen
            lines.append(f"- {p}")
            out["procedures"].append(content._f(p, p))
    return out


def plan(seed: int = SEED) -> list[dict]:
    specs = []
    for unit in UNITS:
        rng = random.Random(f"{seed}:plan:{unit}")  # noqa: S311 - deterministic synthetic data
        langs = [x for x, n in LANGS for _ in range(round(PER_UNIT * n / 200))]
        noises = [x for x, n in NOISE for _ in range(n)]
        layouts = [LAYOUTS[unit][i % 3] for i in range(PER_UNIT)]
        for lst in (langs, noises, layouts):
            rng.shuffle(lst)
        specs += [
            {"unit": unit, "lang": a, "noise": b, "layout": c}
            for a, b, c in zip(langs, noises, layouts, strict=True)
        ]
    return specs


def generate_record(index: int, spec: dict, seed: int = SEED) -> tuple[dict, dict]:
    rng = random.Random(f"{seed}:{index}")  # noqa: S311 - deterministic synthetic data
    unit, lang = spec["unit"], spec["lang"]
    lab, patient = content.LABELS[lang], content.make_patient(rng)
    titles = pages.TITLES[spec["layout"]]
    header = [
        f"{rng.choice(titles[:2] if lang == 'vi' else titles[2:4])} ({pages.FOOTER})",
        f"{lab['patient']}: {patient['name']}",
        f"{lab['birth']}: {patient['birth_year']}    {lab['sex']}: "
        f"{lab['female'] if patient['sex'] == 'female' else lab['male']}",
    ]
    lines: list[str] = []
    fields = build(unit, rng, lang, lines)
    doc_id = f"gv3-{index + 1:03d}-{unit}-{lang}"
    strata = {"lang": lang, "layout": spec["layout"], "noise": spec["noise"]}
    text = "\n".join([*header, *lines])
    nrng = random.Random(f"{seed}:{index}:noise")  # noqa: S311 - deterministic synthetic data
    gold = {
        "doc_id": doc_id,
        "unit": unit,
        "quality": spec["noise"],
        "strata": strata,
        "fields": fields,
    }
    doc = {
        "doc_id": doc_id,
        "unit": unit,
        "strata": strata,
        "patient": patient,
        "text_clean": text,
        "text": add_noise(text, spec["noise"], nrng),
        "generator_version": VERSION,
        "seed": seed,
    }
    return gold, doc


def build_all(seed: int = SEED) -> dict[str, str]:
    pairs = [generate_record(i, s, seed) for i, s in enumerate(plan(seed))]
    files = {"gold.jsonl": _dump([g for g, _ in pairs]), "docs.jsonl": _dump([d for _, d in pairs])}
    counts: dict[str, int] = {}
    for g, _ in pairs:
        for key in (g["unit"], *(f"{k}={v}" for k, v in g["strata"].items())):
            counts[key] = counts.get(key, 0) + 1
    manifest = {
        "name": "golden-v3",
        "version": VERSION,
        "seed": seed,
        "docs": len(pairs),
        "sha256": {k: hashlib.sha256(v.encode("utf-8")).hexdigest() for k, v in files.items()},
        "counts": dict(sorted(counts.items())),
    }
    files["manifest.json"] = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    return files


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--check", action="store_true", help="exit 1 if --out differs from a rebuild")
    a = ap.parse_args()
    files = build_all(a.seed)
    if a.check:
        bad = [k for k, v in files.items() if (a.out / k).read_text(encoding="utf-8") != v]
        print("golden-v3 " + ("DIFFERS: " + ", ".join(bad) if bad else "up to date"))
        return 1 if bad else 0
    a.out.mkdir(parents=True, exist_ok=True)
    for k, v in files.items():
        (a.out / k).write_text(v, encoding="utf-8")
    print(f"wrote {len(files)} files to {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
