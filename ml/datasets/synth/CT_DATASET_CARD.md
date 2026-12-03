# Dataset Card - CT datasets (synthetic test set + candidate external sets)

Status: draft, S21-T207. No dataset has been downloaded. REG co-sign not claimed. Register rows: LIC-012..LIC-018 in `data/license-register.csv`.

| Field | Synthetic DICOM (LIC-018) | Candidates: TotalSegmentator/IDC (LIC-012, 014), weights (LIC-015), TCIA (LIC-016), MSD CT (LIC-013, 017) |
| --- | --- | --- |
| Purpose | Test CT intake, de-identification and mesh pipeline plumbing | Reference for organ segmentation used to build illustration meshes only |
| Scope limit | Illustration only (BR-042): no detection, measurement, diagnosis or prognosis | Same; segmentation output is never presented as a finding |
| Source / licence | Own, generated in code | Per register; all `needs-verification` |
| PHI status | None by construction: fictional name/IDs, synthetic UIDs, no burned-in text | Public does not mean de-identified. PS3.15 de-id (tags, UIDs, private tags, burned-in text, NIfTI headers) and QA are mandatory before any use |
| Versioning | Semver; generator seed + commit recorded per release; regenerated deterministically, not committed as binaries | Pin exact record/version/DOI (IDC version, Zenodo record, TCIA collection version); record checksums in a manifest at download time |
| Allowed uses | Unit/integration tests, de-id regression | Nothing until the register decision is `approved`; any model trained on NC/SA data needs a REG ruling before shipping |
| Prohibited | Presenting as evidence of real-CT performance | Download before verification; redistribution; re-identification attempts; Restricted/DUA data without REG approval |
| Known gaps | Simple geometry, no real anatomy/noise/scanner variation; results are optimistic | Adult CT bias, scanner/site skew, no Vietnamese population coverage; labels partly machine-assisted |
| To verify | n/a | Exact URLs/versions, weight licences per task and commercial use, TCIA per-collection licence/DUA, MSD share-alike effect on models/meshes, attribution texts |
| Created by / date | data-curator, 2026-12-03, S21-T207 | same |
| Retention | repository lifetime (synthetic) | delete local copies on licence change; follow `next_review` in the register |
