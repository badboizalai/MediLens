# Architecture Decision Records

File numbers are sequential; the plan ID (plan §16.3) is kept in each title.

| File | Plan ID | Title | Status |
| --- | --- | --- | --- |
| [0001](0001-monorepo-and-skill-pack.md) | n/a | Monorepo with in-repo Claude skills and router agent | Accepted |
| [0002](0002-modular-monolith.md) | ADR-001 | Modular monolith with an AI worker | Proposed |
| [0003](0003-hybrid-ocr.md) | ADR-006 | Hybrid OCR (local + cloud/LLM vision baseline) | Proposed |
| [0004](0004-region-and-bedrock.md) | ADR-012 | AWS region and Bedrock model availability | Proposed |
| [0005](0005-worker-api-handoff.md) | n/a (S6-T53) | Worker to API hand-off of document status and extraction results | Accepted |
| [0006](0006-rls-system-access-definer-functions.md) | n/a (CHORE-02) | System access to RLS tables via SECURITY DEFINER functions | Accepted |
| [0007](0007-imaging-storage.md) | ADR-020 (S21-T204) | Imaging storage for v2 CT: S3 + Orthanc vs HealthImaging | Proposed |
| [0008](0008-bundle-size-budget.md) | n/a (R11-02) | Web bundle-size budget and lazy-chunk rule | Accepted (AI, owner may revert) |
| [0009](0009-offline-ocr-default.md) | n/a (R15-05) | Offline OCR default stays Paddle det + VietOCR; detector tuning rejected | Accepted (AI, owner may revert) |
| [0016](0016-phi-service-owns-phi-db-and-cmk.md) | n/a (R18-02) | phi-service owns the PHI DB and PHI CMK (SEC-AR-01) | Accepted (AI, owner may revert) |

Template: `.claude/skills/medilens-solution-architect/assets/adr-template.md`. `VERIFY:` marks facts to check before acceptance.
