# FHIR R4 export vs the HL7 validator (R10-11, 2026-12-05)

Export builder: `apps/api/src/medilens/modules/clinical/application/fhir_export.py` (S25-T241).
All bundles are synthetic.

## How to reproduce

```
uv run python tools/fhir/validate_export.py            # default terminology server
uv run python tools/fhir/validate_export.py --tx n/a   # offline
```

The script builds 4 bundles (dental, cardiology, oncology, empty profile) from `build_bundle` with no
database, downloads `validator_cli.jar` to a scratch dir outside the repo, and runs it in
`eclipse-temurin:21-jre` with `-version 4.0.1`. Nothing is committed from the download.

## Run

- Validator: FHIR Validation tool 7.0.9 (Git# 9fbe4d18dbb8), FHIR 4.0.1, base profiles only.
- Terminology server: default `https://tx.fhir.org`, reachable (LOINC `10230-1` validated; no `-tx n/a` needed).

| Bundle | Errors before -> after | Warnings before -> after | Info |
|---|---|---|---|
| dental | 0 -> 0 | 3 -> 3 | 1 |
| cardiology | 0 -> 0 | 7 -> 7 | 3 |
| oncology | 0 -> 0 | 5 -> 5 | 2 |
| empty | 0 -> 0 | 1 -> 1 | 0 |

The export already passed with 0 errors, so no change to `fhir_export.py` was needed.

## Remaining warnings and why they stay

- `dom-6` (no narrative, best-practice): a generated narrative would repeat free-text labels as
  HTML for no clinical gain; consumers get structured data. Revisit if a receiving system requires it.
- Unknown CodeSystems `.../CodeSystem/region-code` and `.../data-source` (warning/info): they are
  MediLens-own systems; the validator cannot resolve them without a published CodeSystem. Publishing
  them is a follow-up (region_code is the contract, see CLAUDE.md).
- Observation "should have a performer" (best-practice): MediLens does not know the performer of a
  confirmed record value, and inventing one would be wrong.
- No ICD-10 (LIC-002) and no SNOMED CT (not licensed) codes are emitted; LOINC only where known.
