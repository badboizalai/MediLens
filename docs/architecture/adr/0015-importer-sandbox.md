# ADR-0015: Digital importers parse in an rlimited child process (SEC-AR-09)

- **Status:** AI-decided under owner's full authority 2026-12-07, owner may revert
- **Date:** 2026-12-07
- **Deciders:** Security Engineer, backend lens (AI, R17-21)
- **Related:** SEC-AR-09, SEC-AR-03, SEC-AP-07, `docs/security/reviews/2026-10-upload-sec-ap-07.md`

## Decision
`importers/sandbox.py` runs the PDF text-layer, DOCX and FHIR parsers in a `subprocess` child (stdlib only, fresh interpreter, `-s`) after the malware scan has passed. The child:
- receives only the scanned bytes on stdin: no path, URL, document id or credentials (FHIR gets `""`; the parent stamps the id back);
- starts with an env of just `PYTHONPATH`/`PYTHONHASHSEED`: no AWS, DB or gateway secrets;
- has `setrlimit` caps: address space 1 GiB, CPU 20 s, open files 16, file size 0 (no file can be written), core 0; the parent kills it after 30 s wall clock;
- returns JSON on a private fd (stdout is redirected to stderr, which is dropped); output over 8 MiB is refused.

Failure mapping (all `NonRetryable`, reason code only, never content): cap, signal, timeout or memory error is `import_limit_exceeded`; crash or protocol break is `import_failed`; importer rejections (`Rejected`, `DocxRejected`, `FhirRejected`) keep their class and reason.

## Not covered
- **Network:** stdlib cannot isolate it. The network layer is the worker subnet with no NAT/IGW (SEC-AR-03) plus the egress-allowlist SG (SEC-AP-06). No seccomp/namespaces/containers (needs a dependency or a privileged runtime).
- RLIMIT_NPROC is not set (it is per-user, so it could break the worker itself); the child can fork within the cap.
- Linux only (rlimits). The wrapped parsers keep their own in-process caps; the sandbox is defence in depth.
- Per-document spawn costs about 0.2-0.4 s; acceptable at one digital import per document.
