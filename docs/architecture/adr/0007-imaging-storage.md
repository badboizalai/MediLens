# ADR-020: Imaging storage for v2 CT (S3 + Orthanc vs AWS HealthImaging)

- **Status:** Proposed (a human accepts)
- **Date:** 2026-12-03
- **Deciders:** Solution Architect (reviewers: security-engineer, cloud-devops-engineer, regulatory-privacy-officer)
- **Related:** BR-042; NFR-01; ADR-0002, ADR-0004 (ADR-012); S21-T204 (plan §16.3 ADR-020)

## Context
v2 accepts CT series as a ZIP of up to 1 GB. Forces:
- De-identification (DICOM PS3.15) runs before anything is stored beyond a short quarantine; raw uploads are never kept long term.
- The slice viewer needs either DICOMweb (WADO-RS/QIDO-RS) or pre-rendered static slices.
- Segmentation workers (GPU, TotalSegmentator) must read whole volumes, so they want a plain object or file read path.
- Region is ap-southeast-1 (ADR-0004), data encrypted with KMS, with a defined retention period.
- A data subject request (DSR) must delete the user's imaging across every store, including derived data.
- AWS HealthImaging is not offered in Singapore (project-context; ADR-0004). VERIFY at decision time: the current HealthImaging region list.
- Law 91/2025/QH15 and Decree 356/2025/ND-CP require an overseas-transfer impact assessment (OTIA). Hosting in Singapore already counts as an overseas transfer; a second region adds a second recipient/location to assess. VERIFY the exact filing deadline and scope with the regulatory officer.
- BR-042: the viewer illustrates only; it does no automated detection or measurement.

## Options considered
1. **S3 only, with pre-rendered slices.** De-identified DICOM in S3 (SSE-KMS); a worker renders slices (PNG/WebP, fixed window presets) to S3, served via CloudFront signed URLs.
   - Pros: fewest components, no always-on server, lowest ops. Workers read objects directly.
   - Cons: no real DICOMweb; window/level is limited to the presets rendered in advance; an extra rendering step and a second copy of the data to delete; a later move to a standard viewer (OHIF/Cornerstone3D) needs rework.
2. **S3 + Orthanc on ECS Fargate as DICOMweb server.** Orthanc with the S3 storage plugin (VERIFY plugin support and maturity) and a PostgreSQL index; API proxies DICOMweb after authorization.
   - Pros: same region and same residency posture as the rest of the stack; standard DICOMweb for Cornerstone3D/OHIF; free window/level in the client; workers can still read from S3 or via DICOMweb.
   - Cons: one more stateful service to patch, back up and monitor; the Orthanc index is another store the DSR job must clean; must be kept private behind the API (no direct exposure); sizing is "estimate needed".
3. **AWS HealthImaging in a supported region.** Managed DICOMweb and image-frame access.
   - Pros: managed scaling, no server to run (VERIFY features at decision time).
   - Cons: not available in Singapore; needs another region and so a separate OTIA scope, extra transfer and latency for VN users; split residency from the rest of the data; a different deletion API; cost is "estimate needed" and likely the highest of the three; vendor lock-in.

## Decision drivers
- Residency / OTIA: a single region (ap-southeast-1) keeps one transfer assessment.
- Cost: relative only. Option 1 is lowest, option 2 moderate (compute plus storage), option 3 is "estimate needed" and expected highest. No prices are asserted here.
- Ops load: option 1 low, option 2 medium, option 3 low for ops but high for compliance.
- Viewer compatibility: options 2 and 3 are standard DICOMweb; option 1 is custom.
- Deletion: fewer stores and one region make the DSR job simpler and easier to verify.

## Decision
Proposed: **Option 2, S3 + Orthanc on ECS Fargate in ap-southeast-1.** S3 (SSE-KMS, de-identified DICOM only) is the system of record. Orthanc is a private DICOMweb layer in front of it for the slice viewer. This keeps all imaging in one region and one OTIA scope while giving a standard viewer path. Option 1 is the fallback if Orthanc ops cost proves too high for the v2 scope (the viewer then ships fixed window presets). HealthImaging is rejected for now because of region availability; re-check at decision time.

## Consequences
- Positive: single region and OTIA scope; standard DICOMweb viewer; workers keep direct S3 reads.
- Negative / trade-offs: an Orthanc service to operate (patching, backup, scaling to zero is not trivial); its index database is sensitive-data-bearing.
- DSR erasure job must now cover, per user/study:
  - quarantine and raw upload objects in S3 (should already be expired by lifecycle; verify);
  - de-identified DICOM objects in S3, including all object versions and delete markers (versioning on);
  - Orthanc index entries and any Orthanc cache/temp files, plus its PostgreSQL index rows;
  - derived artefacts: segmentation masks, meshes/GLB, pre-rendered slices and thumbnails;
  - CloudFront cached objects (invalidate; signed URLs expire) and any presigned URL records;
  - the DB mapping rows (study to user, region_code links) and event/audit records that hold identifiers (retain only non-identifying audit proof of deletion);
  - backups: AWS Backup / replication copies expire on their own schedule; document the lag, or crypto-shred by deleting a per-user KMS data key (decision needed, security reviewer);
  - ML datasets: confirm no imaging entered training sets without separate consent (data curator).
- Follow-up tasks:
  - Terraform for the Orthanc service, private only (cloud-devops).
  - Retention period and S3 lifecycle rules (regulatory + data engineer).
  - Threat model for Orthanc and the DICOMweb proxy; authorization test on each endpoint (security).
  - Extend the DSR job and its test (data engineer).
  - Cost estimate for all three options (estimate needed).

## Exit strategy
DICOM stays in S3 as plain objects, so Orthanc can be replaced by pre-rendered slices (option 1) by removing the service and adding a render job. Moving to HealthImaging would be an import job plus a new OTIA and DSR path; cost is "estimate needed".

## Revisit when
- HealthImaging becomes available in ap-southeast-1 (VERIFY at decision time).
- Orthanc ops burden or incidents exceed what the team can carry.
- Volume or study size grows beyond the sizing estimate.
- Regulatory guidance changes the OTIA or retention requirements.
