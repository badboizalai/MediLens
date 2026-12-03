# Threat Model v2 (CT): DICOM intake, de-identification, imaging store, segmentation, meshes (2026-12-03)

Task S21-T205. Owner: security-engineer. Reviewers: medical-imaging-engineer, regulatory-privacy-officer.
Method: STRIDE per element, same as `threat-model.md` (v1). Score = L x I (1-5 each; 15+ High, 8-14 Medium, below 8 Low).
Sources: `threat-model.md` (v1, open item O-09), `security-requirements.md` (SEC codes), ADR-0007 imaging storage (Proposed, PR #244), sprint plan S21-S22 rows, DICOM PS3.15 Annex E (Basic Application Level Confidentiality Profile).
Review this model when ADR-0007 is accepted or changed, when a real CT store or GPU provider is chosen, and before the v2 release gate.

## 1. Scope and assumptions
- In scope: v2 CT flow from the browser to the viewer: presigned multipart upload of a series ZIP (up to 1 GB), malware scan, safe unzip, pydicom parse, de-identification (PS3.15 Basic profile plus burned-in text check), de-identified store (S3 plus Orthanc as private DICOMweb, per ADR-0007), segmentation (stub first, TotalSegmentator on GPU later), mesh/GLB export, slice and 3D viewer.
- Out of scope: v1 flows (see `threat-model.md`), registration to template and CT report linking (S23+; add when designed), FHIR export.
- BR-042 holds for CT: segmentation and meshes illustrate anatomy only. No detection, measurement or "finding" is produced from pixels. Clinical misreading is the clinical-safety-officer's hazard log (CT hazard log task), not repeated here.
- Feature flag: all CT endpoints and workers sit behind one CT feature flag (AppConfig), default off in every environment.
- Maturity level A (synthetic or public CT only, for example TCIA / TotalSegmentator data cleared in the License Register). No real patient CT may enter any environment until gate G3-P and section 8 conditions are met.
- Data classes: C4 raw DICOM (headers and pixels hold identity and health data), de-identified DICOM (still C4: pixels can re-identify), masks, meshes and GLB (C4, derived from the patient's body); C3 the mapping from study to profile and the original-to-new UID map; C2 job metadata, audit.
- Task ids for owners come from the sprint plan: S21-T202 DICOM spike (parse, ordering), S21-T203 de-identification, S21-T204 imaging storage ADR, S21-T206a presigned multipart ZIP upload, S21-T206b safe unzip worker, S22-T211 slice viewer, S22-T212 TotalSegmentator GPU worker, S22-T213 GPU serving scale-to-zero, S22-T214 label to region_code map, S22-T215 mesh/GLB export, S22-T216 CT meshes in 3D viewer. The T206a/T206b split is assumed (upload vs unzip); new follow-ups use ids CT-Oxx (section 7).

## 2. Assets
| Asset | Class | Why it matters |
| --- | --- | --- |
| Raw DICOM series in quarantine | C4 | Headers carry name, birth date, patient ID, institution, dates; pixels may carry burned-in text |
| De-identified DICOM (S3, Orthanc) | C4 | Still health data; head CT pixels can rebuild a recognisable face |
| UID map (original to replacement UIDs), study-to-profile link | C3 | Joins de-identified data back to a person or hospital record |
| Masks, meshes, GLB | C4 | Patient-specific anatomy; head meshes can re-identify |
| Orthanc index DB | C4 | Holds tag values and study metadata; one more store for DSR |
| GPU budget, storage budget | cost | Denial of wallet; GPU minutes are the most expensive unit in the system |
| `kms/phi` keys, presigned URLs, Orthanc credentials | key | Confidentiality and crypto-shredding |

## 3. DFD 1: CT intake (upload to de-identified store)
```mermaid
flowchart LR
  subgraph TB1[Internet zone]
    U[Patient browser]
  end
  subgraph TB2[Edge and app zone]
    E[CloudFront + WAF]
    B[BFF / Core API, CT flag check]
  end
  subgraph TB3[Ingestion zone]
    QB[(S3 quarantine-ct, multipart, short TTL)]
    SC[Malware scan]
    UZ[Safe unzip worker, sandbox, no network]
    P[pydicom parser, sandbox]
    D[De-id: PS3.15 Basic + burned-in OCR check]
  end
  subgraph TB4[PHI zone, imaging]
    PS[PHI Service / imaging service]
    IS[(S3 imaging, de-identified, KMS)]
    O[Orthanc, private, index DB]
    UM[(UID map + study-profile link, C3)]
  end
  SQ[[SQS job queue]]
  U -->|1 request upload: size, part count| E --> B
  B -->|2 presigned UploadPart URLs, 5 min| U
  U -->|3 PUT parts, Complete| QB
  QB --> SC --> UZ --> P --> D
  D -->|4 de-identified instances| PS
  PS --> IS
  PS --> O
  PS --> UM
  PS -->|5 job id only| SQ
  D -.->|burned-in hit / parse fail / limits: reject or quarantine for review| PS
```
Trust boundaries: TB1/TB2 (authenticated, CT flag checked server side), TB2/TB3 (quarantine readable only by scanner, unzip and parse roles), TB3/TB4 (only de-identified output crosses; only PHI/imaging service writes `imaging` and Orthanc, SEC-AR-01, SEC-AR-08). Everything inside a ZIP and every DICOM byte is attacker-controlled data.

### 3.1 Threats: upload and quarantine
| ID | Element | STRIDE | Threat | L | I | Score | Controls | Residual | Owner |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C-01 | Browser to BFF (CT presign) | S, E | Presign for another profile, or CT upload while CT flag is off (flag-off bypass via direct API call or old client) | 3 | 5 | 15 | SEC-AZ-01/02, SEC-AZ-03 RLS; flag checked server side on every CT endpoint and in every CT worker (not only in the UI); authz test incl. "flag off returns 404" | Low | S21-T206a |
| C-02 | Multipart upload | T, D | Declared size lies; parts exceed 1 GB total; thousands of tiny parts; incomplete uploads left to fill storage | 4 | 3 | 12 | SEC-DP-05 per-part presign with content-length, server sets max part count and total size, verify size on Complete, SEC-AP-08 per-user pending cap, lifecycle AbortIncompleteMultipartUpload 1 d | Low | S21-T206a |
| C-03 | Presigned part URLs | I, T | URL leak lets another party overwrite parts | 3 | 3 | 9 | SEC-DP-05 TTL 5 min, key bound to upload id, SEC-DP-06 no URLs in logs, checksum per part | Low | S21-T206a |
| C-04 | Upload | R | User denies uploading a CT series | 2 | 3 | 6 | SEC-LG-01 audit event on create and complete | Low | S21-T206a |
| C-05 | Malware scan | T, E | Scanner misses payload inside ZIP or a DICOM preamble polyglot (128-byte preamble can hold a PE/ELF header) | 3 | 4 | 12 | SEC-AP-07, SEC-AR-09; scan ZIP and, after unzip, each member; DICOM preamble zeroed on rewrite; never execute or open with OS handlers | Medium: zero-day and polyglots evade scanners; sandbox is the backstop | S21-T206b |
| C-06 | Scan to unzip | T | TOCTOU: object replaced after scan | 2 | 4 | 8 | SEC-AP-07a promote by VersionId + checksum, quarantine denies overwrite after scan | Low | S21-T206b |
| C-07 | Quarantine-ct bucket | I | Raw DICOM (full PHI) kept too long, public, or readable by other roles | 2 | 5 | 10 | SEC-DP-02/04, SEC-AR-01, lifecycle delete after processing and at most 24 h, delete on reject, age alarm; raw never copied out of quarantine | Low | S21-T206a |

### 3.2 Threats: safe unzip and DICOM parse
| ID | Element | STRIDE | Threat | L | I | Score | Controls | Residual | Owner |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C-10 | Unzip worker | D | Zip bomb: high compression ratio or overlapping entries expand to many GB, fill disk/memory | 4 | 4 | 16 | Read central directory first; caps on total uncompressed size (for example 2x upload limit), per-entry size, compression ratio, entry count; stream with byte counter and stop at cap, never trust declared sizes; tmpfs/ephemeral disk quota; zip-bomb test (plan acceptance "zip bomb is blocked") | Low | S21-T206b |
| C-11 | Unzip worker | D, E | Nested ZIPs (zip inside zip) recurse into a bomb | 3 | 4 | 12 | No recursion: nested archives rejected (or one level max, counted in the same caps); test | Low | S21-T206b |
| C-12 | Unzip worker | T, E | Path traversal (`../`, absolute paths, drive letters, NUL) or symlink / hardlink entries write outside the work dir or read host files | 3 | 5 | 15 | Never `extractall`; generate own file names (index), ignore member paths; reject symlink, hardlink, device and non-regular entries; worker runs non-root, read-only root FS, no network (SEC-AR-03); traversal and symlink tests | Low | S21-T206b |
| C-13 | Unzip / parse | D | Huge slice count or frame count (100k files, multi-frame with giant dimensions) exhausts CPU, memory, downstream GPU | 3 | 4 | 12 | Caps: max instances per series and per upload, max Rows x Columns x frames, max bits; checked from headers before pixel decode; job timeout and memory limit | Low | S21-T206b |
| C-14 | pydicom parser | T, E | Malformed DICOM triggers parser bug (pydicom or pixel codec CVEs: JPEG 2000, JPEG-LS, RLE decoders in pylibjpeg/GDCM/OpenJPEG), crash or code execution | 3 | 5 | 15 | Parse in sandboxed process with no network, no credentials beyond one job, seccomp/non-root; pinned versions with SCA alerts and SEC-IN-07 image scan; only needed transfer syntaxes enabled, others rejected; fuzz corpus in CT test set; `dcmread` with `force=False` | Medium: native codec CVEs appear; patch SLA (W7) applies | S21-T202 |
| C-15 | pydicom parser | D, I | Deferred reads (`defer_size`) or lazy pixel access re-open the file later, after the sandbox or from a swapped path; huge VR lengths allocate memory | 2 | 4 | 8 | Read fully inside the sandbox from an immutable local copy; reject element lengths above cap; no deferred reads across process boundaries | Low | S21-T202 |
| C-16 | Parser output to logs | I | Exception messages, tag dumps or file names print PatientName, IDs, dates into logs or error tracking | 4 | 4 | 16 | SEC-DP-06 redaction middleware; log only job id, counts and tag keywords (never values); catch parser errors and log a fixed code; log-scan test with synthetic DICOM carrying fake PHI (`scan_log_for_pii.py`) | Low | S21-T202 |

### 3.3 Threats: de-identification
| ID | Element | STRIDE | Threat | L | I | Score | Controls | Residual | Owner |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C-20 | Header de-id | I | Standard identifying tags survive (PatientName, PatientID, BirthDate, AccessionNumber, InstitutionName, ReferringPhysician, dates/times, OtherPatientIDs, nested sequences) | 3 | 5 | 15 | SEC-AR-08: PS3.15 Annex E Basic profile applied by allowlist (keep only tags needed for geometry and display), recurse into sequences, dates removed or shifted per study; test asserts no tag outside the allowlist remains | Low | S21-T203 |
| C-21 | Private tags | I | Vendor private tags hold names, IDs or free text (often undocumented) | 4 | 4 | 16 | Remove all private tags (Basic profile default; no "retain safe private" option in v2); curves, overlays and free-text comments removed | Low | S21-T203 |
| C-22 | UIDs | I | StudyInstanceUID / SeriesInstanceUID / SOPInstanceUID or FrameOfReferenceUID let a hospital PACS join the study back to the patient; UID root reveals institution | 3 | 4 | 12 | Replace every UID (incl. references inside sequences) with a new UID under the MediLens root, consistent within the upload; UID map stored only in TB4 (C3), never in Orthanc or logs | Low | S21-T203 |
| C-23 | Burned-in annotations | I | Name, ID, date or hospital printed in pixels (scouts, secondary captures, screen saves, dose reports) | 3 | 5 | 15 | BurnedInAnnotation attribute is not trusted; reject SOP classes that commonly carry text (secondary capture, dose report) for v2; OCR check on every series (sample plus scout/localizer slices); any hit sends the series to reject (not auto-mask) in v2; test with synthetic burned-in samples | Medium: OCR misses small, rotated or low-contrast text | S21-T203 |
| C-24 | Re-identification from head CT | I | 3D face reconstruction from head/neck CT (or from the derived skin mesh) recognisable by face matching | 3 | 5 | 15 | Defacing step before store for any series whose body part or geometry includes the head (new CT-O01); never build or export a skin/face surface mesh; label map excludes face/skin (S22-T214) | Medium until defacing is built and tested; if not built, head CT is out of v2 scope | medical-imaging-engineer (CT-O01) |
| C-25 | De-id step | T, R | De-id silently skipped or partial (code path error, new modality) and raw data reaches the store | 2 | 5 | 10 | Fail closed: store accepts only instances with a de-id marker (DeidentificationMethod / PatientIdentityRemoved = YES) written by the de-id step, and re-checks the allowlist on write; profile version recorded per study | Low | S21-T203 |
| C-26 | Rare/unique metadata | I | Rare combination (age, sex, scanner, region, exact date) singles out a person even after de-id | 2 | 3 | 6 | Remove dates and device serials; keep age bands only if needed; data never used for ML without separate consent (data curator) | Low | S21-T203 |

## 4. DFD 2: store, segmentation, meshes, viewer
```mermaid
flowchart LR
  subgraph TB1[Internet zone]
    U[Patient browser: slice viewer, 3D viewer]
  end
  subgraph TB2[App zone]
    B[BFF / Core API: authz, DICOMweb proxy, CT flag]
  end
  subgraph TB4[PHI zone, imaging]
    O[Orthanc, private, DICOMweb]
    IS[(S3 imaging: de-id DICOM, masks, GLB)]
  end
  subgraph TB5[GPU zone, no internet route]
    G[Segmentation worker: stub, later TotalSegmentator]
    M[Mesh worker: marching cubes, decimate, GLB]
  end
  SQ[[SQS]]
  U -->|QIDO/WADO via API only| B -->|service credential, scoped study| O
  O --> IS
  SQ -->|job id| G
  G -->|read study by job| IS
  G -->|masks| IS
  G --> M -->|GLB per region_code| IS
  B -->|short signed URL for owned GLB| U
```
Trust boundaries: TB1/TB2 (browser never reaches Orthanc; API checks ownership per study), TB2/TB4 (Orthanc accepts only the API service identity), TB4/TB5 (GPU workers read only the study named in the job, no internet egress, SEC-AR-03).

### 4.1 Threats: imaging store and DICOMweb
| ID | Element | STRIDE | Threat | L | I | Score | Controls | Residual | Owner |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C-30 | Orthanc exposure | S, I | Orthanc REST/DICOMweb or DIMSE port reachable from internet or the whole VPC; default credentials; Orthanc Explorer UI open | 3 | 5 | 15 | Private subnet, security group allows only the API task; DIMSE disabled; remote access and Explorer off; credentials in Secrets Manager (SEC-IN-08), SEC-IN-04; Terraform review | Low | CT-O02 (Orthanc Terraform, ADR-0007 follow-up) |
| C-31 | DICOMweb proxy | E, I | IDOR: user changes StudyInstanceUID / SeriesUID in a WADO/QIDO URL to read another user's study; QIDO search without study filter lists everyone | 4 | 5 | 20 | API maps the user's own opaque study id to UIDs server side; client never sends raw UIDs; QIDO always scoped to owned studies (or disabled); SEC-AZ-02 user A vs B returns 404 test for every proxied route; SEC-AZ-03 RLS on study table | Low | S22-T211 |
| C-32 | DICOMweb proxy | T | Client uses proxy to STOW (write) or DELETE in Orthanc | 2 | 4 | 8 | Proxy allowlists GET WADO-RS / QIDO-RS paths only; Orthanc user for API is read-only for viewer path | Low | S22-T211 |
| C-33 | S3 imaging bucket | I | Over-broad IAM; GLB or slices served by public URL | 2 | 5 | 10 | SEC-DP-02/04, SEC-AR-01, signed URLs short TTL only after ownership check | Low | S21-T204 |
| C-34 | Share and DSR | I | CT data outlives revoke or erasure (Orthanc index, masks, GLB, CloudFront cache, versions) | 3 | 4 | 12 | ADR-0007 DSR list extended into the erasure job with test; SEC-DP-08 / SEC-AR-06 crypto-shred decision; CT not shareable in v2 unless BR-030/031 checks cover it | Medium until DSR job covers every imaging store | CT-O03 (data-engineer) |
| C-35 | Orthanc service | D | Large WADO requests (full series, many frames) exhaust Orthanc | 3 | 2 | 6 | SEC-AP-08 rate limits per user at API; frame-level requests; Orthanc task limits | Low | S22-T211 |

### 4.2 Threats: segmentation and GPU workers
| ID | Element | STRIDE | Threat | L | I | Score | Controls | Residual | Owner |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C-40 | GPU queue | D | Cost exhaustion: many uploads or retries keep GPUs busy (denial of wallet) | 4 | 4 | 16 | SEC-AP-08 daily CT quota per user (small, for example a few series/day); one active GPU job per user; max retries then DLQ; job timeout; budget alarm and kill switch via CT flag; scale-to-zero with max capacity cap | Low | S22-T213 |
| C-41 | GPU worker identity | E, I | Worker reads studies not in its job, or reaches internet (model weights fetched at runtime, exfiltration) | 2 | 5 | 10 | Job carries ids only, worker re-checks via imaging service; SEC-AR-03 no NAT; model weights baked into a scanned image (SEC-IN-07), no runtime downloads; IAM scoped to imaging prefixes | Low | S22-T212 |
| C-42 | Job message | T | Tampered job points at another study or path | 2 | 5 | 10 | SQS KMS (SEC-DP-02), ids only, ownership re-check, as v1 U-10 | Low | S22-T212 |
| C-43 | Segmentation model / container | T | Malicious or tampered weights or third-party package in the image (supply chain; pickle loading) | 2 | 4 | 8 | Pin and checksum weights; licence and source in License Register (data curator); image scan SEC-IN-07; load with safe loaders where available | Low | S22-T212 |
| C-44 | Off-region GPU | I | GPU capacity unavailable in ap-southeast-1, team moves work to another region or a third-party GPU provider without OTIA | 2 | 5 | 10 | Any processing outside the assessed region or provider needs an updated overseas-transfer impact assessment (OTIA) and vendor assessment (SEC-AI-06 style) before use; SCP region allowlist | Low if SCP holds; Medium if region changes | CT-O04 (regulatory-privacy-officer) |
| C-45 | Stub to real model switch | R, T | Real model output shipped without review; outputs read as clinical findings | 2 | 4 | 8 | Model version recorded per mask (SEC-AI-09 style); BR-042 wording in viewer; CSO CT hazard log | Low (clinical part owned by CSO) | S22-T212 |

### 4.3 Threats: meshes, GLB and viewer
| ID | Element | STRIDE | Threat | L | I | Score | Controls | Residual | Owner |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C-50 | Mesh export | I | Skin/face surface or head mesh re-identifies the patient (see C-24) | 3 | 5 | 15 | Export only internal organ labels mapped to region_code (S22-T214 allowlist); no skin/body-outline mesh; head series require defacing first (CT-O01) | Medium until CT-O01 | S22-T215 |
| C-51 | GLB content | I, T | GLB metadata (extras, node names, asset.generator) carries UIDs, file names or tag values | 3 | 3 | 9 | Mesh names = region_code only; strip extras; generator string fixed; test that GLB holds no DICOM UID or tag value | Low | S22-T215 |
| C-52 | GLB delivery | E, I | GLB of another user fetched by guessing key or reusing signed URL | 3 | 4 | 12 | Random object keys, signed URL after ownership check, short TTL, SEC-AZ-02 test | Low | S22-T216 |
| C-53 | Viewer | T | Crafted GLB / DICOM frame exploits loader or decoder in browser (Draco, image codecs) | 2 | 3 | 6 | Only server-generated GLB is served (no user GLB upload); SEC-AP-04 CSP; loaders pinned | Low | S22-T216 |
| C-54 | Viewer wording | T | Illustration read as diagnosis or measurement (BR-042) | 3 | 4 | 12 | No measure tools in v2 viewer; disclaimer; CSO CT hazard log | Medium (clinical hazard owned by CSO) | clinical-safety-officer |

## 5. Cross-cutting threats
| ID | Threat | Controls | Residual | Owner |
| --- | --- | --- | --- | --- |
| C-60 | PHI in logs, traces, metrics, DLQ messages and error tracking across all CT workers | SEC-DP-06; DLQ holds job ids only; CT log-scan in CI with synthetic PHI-bearing DICOM | Low | S21-T202 |
| C-61 | Flag-off bypass: workers still consume queued CT jobs, or API routes stay mounted, after the flag is turned off | Flag checked in API and at job start; flag off drains to DLQ, no processing; test per route and worker | Low | S21-T206a |
| C-62 | Real CT enters dev/staging (team tests with a hospital CD) | SEC-DP-07; `imaging/dicom-real` gitignored and denied; synthetic/public test set only (CT test strategy); propose a pre-commit check that blocks `.dcm` outside synthetic fixtures (CT-O06) | Medium: human behaviour | security-engineer |
| C-63 | OTIA and DPIA not updated for CT (new data type, new stores, possible new region) | DPIA and OTIA amendment before real CT, in G0-R (CT) re-run | Medium until signed | CT-O04 (regulatory-privacy-officer) |

## 6. Mitigation coverage of the requested specific threats
| Specific threat | Threat ids |
| --- | --- |
| Zip bomb, nested zips, path traversal, symlinks, huge slice count | C-10, C-11, C-12, C-13 |
| Malformed DICOM, pydicom/codec CVEs, deferred reads | C-14, C-15 |
| Private tags and UIDs leaking identity | C-20, C-21, C-22 |
| Burned-in annotations | C-23 |
| Re-identification from 3D face reconstruction (defacing) | C-24, C-50 |
| DICOMweb auth / IDOR | C-30, C-31, C-32 |
| Cost-exhaustion DoS on GPU | C-40 |
| PHI in logs | C-16, C-60 |
| OTIA for off-region processing | C-44, C-63 |
| Flag-off bypass | C-01, C-61 |

## 7. New requirements and open items
| ID | Item | Type | Owner | Target | Status |
| --- | --- | --- | --- | --- | --- |
| CT-O01 | Defacing for head/neck CT before store and mesh; or declare head CT out of v2 scope (C-24, C-50) | New requirement (propose SEC-AR-08a) | medical-imaging-engineer | before real CT | Open |
| CT-O02 | Orthanc Terraform private only, DIMSE and Explorer off, read-only API user (C-30, C-32) | Follow-up of ADR-0007 | cloud-devops-engineer | S22 | Open |
| CT-O03 | DSR erasure job covers every imaging store in ADR-0007 list, with test (C-34) | Follow-up | data-engineer | before real CT | Open |
| CT-O04 | DPIA and OTIA amendment for CT; any off-region or third-party GPU needs a new assessment first (C-44, C-63) | Compliance | regulatory-privacy-officer | G0-R (CT) | Open |
| CT-O05 | Add safe-unzip caps (size, ratio, entry count, no nesting, no links) to SEC-AP-07 / SEC-AR-09 text (C-10..C-13) | New requirement (propose SEC-AP-07b) | security-engineer | S21 | Open |
| CT-O06 | CT security test set: zip bomb, nested zip, traversal, symlink, malformed DICOM fuzz corpus, fake-PHI headers, private tags, burned-in samples, IDOR on DICOMweb proxy, flag-off (all synthetic) | Test | qa-engineer (CT test strategy) | S21-S22 | Open |

Proposed SEC codes are not yet in `security-requirements.md`; add them there in a separate PR when accepted.

## 8. Residual risk summary and decision
No threat is rated High after controls. Medium residuals: C-05 (scanner evasion), C-14 (native codec CVEs), C-23 (OCR miss on burned-in text), C-24 and C-50 (face re-identification until CT-O01), C-34 (DSR coverage until CT-O03), C-44 and C-63 (OTIA/DPIA), C-54 (clinical wording, CSO), C-62 (human handling of real CT).

Decision: proceed with conditions. CT development continues on synthetic or licence-cleared public data only, behind the CT flag (default off). Real patient CT is blocked until CT-O01, CT-O03 and CT-O04 are closed, the CT test set (CT-O06) passes, and G3-P covers the CT endpoints. All controls are Planned unless a test exists; this document does not claim they are implemented.
