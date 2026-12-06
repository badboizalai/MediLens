# ADR-0009: Offline OCR default stays Paddle detection + VietOCR (detector tuning rejected)

- **Status:** Accepted (AI-decided under owner's full authority 2026-12-06, owner may revert)
- **Date:** 2026-12-07
- **Deciders:** AI/ML Engineer (AI, R15-05), reviewer MLOps; owner may revert
- **Related:** ADR-0003 (hybrid OCR), `ml/eval/ocr_bakeoff/REPORT.md`, `docs/ai/ocr-baseline-2026-12.md` (Run 15)

## Context
Golden set CER: PaddleOCR alone 15.63 %, production pipeline (Paddle detection + VietOCR `vgg_transformer` recognition, `apps/worker/src/medilens_worker/ocr/adapters.py`) 4.40 % on golden-v0. R15-05 asked whether preprocessing, detector settings or routing give a better local default (CPU only, no paid API, cached models only), with the rule: keep a change only if overall CER improves and no subset gets worse.

## Options tried (VietOCR pipeline, golden-v0 85 pages and golden-v1 255 pages)
| Variant | v0 CER | v1 CER | Subsets worse than baseline |
| --- | --- | --- | --- |
| Baseline (`det_db_unclip_ratio` 1.5, default) | 4.40 | 4.56 | none |
| `det_db_unclip_ratio` 2.0 | 2.88 | 3.69 | none on v0; **v1 degraded 8.44 -> 9.16** |
| `det_db_unclip_ratio` 1.75 | 3.41 | 3.63 | v0: degraded (7.62 vs 7.61), handwriting (4.35 vs 3.12); v1: degraded (8.60) |
| unclip 2.5 / 3.0 (earlier run, v0 only) | 3.62 / 4.51 | n/a | 4 / 8 subsets |
| looser thresholds (thresh 0.2, box 0.4, unclip 2.0), earlier run, v0 | 2.95 | n/a | none (v0 only, not run on v1) |
| crop padding 6 px / 0 px (earlier run, v0) | 3.24 / 3.3 | n/a | 0 / 1 |
| beam search (earlier run, v0) | 4.28 | n/a | 3, and 2x latency |
| autocontrast on line crops (earlier run, v0) | 4.61 | n/a | 11 |
| worker page preprocess (crop+perspective+deskew), v0: baseline / unclip 2.0 | 4.18 / 2.77 | n/a | none |

Paddle alone with the same knobs (up-scaling, autocontrast, looser detector, drop_score 0) did not get near VietOCR; routing stays "Paddle detects, VietOCR reads".

## Before/after per subset, baseline vs unclip 2.0 (CER %, re-run in R15-05)
| Subset | v0 base | v0 2.0 | v1 base | v1 2.0 |
| --- | --- | --- | --- | --- |
| overall | 4.40 | 2.88 | 4.56 | 3.69 |
| lang vi / en | 4.82 / 2.71 | 3.23 / 1.44 | 4.83 / 3.45 | 3.80 / 3.21 |
| dental | 4.79 | 2.30 | 4.16 | 2.51 |
| cardiology | 4.24 | 3.53 | 5.15 | 4.85 |
| oncology | 4.28 | 2.28 | 4.07 | 3.06 |
| clean | 2.85 | 0.83 | 2.79 | 1.01 |
| degraded | 7.61 | 7.11 | 8.44 | **9.16** |
| handwriting | 3.12 | 2.15 | 3.39 | 3.07 |
| perspective | 4.64 | 2.41 | 4.12 | 3.88 |
| quality good / medium / poor | 2.79 / 5.03 / 5.75 | 0.78 / 3.97 / 3.85 | 3.07 / 5.22 / 5.84 | 1.45 / 4.83 / 5.26 |

## Decision
**Keep the current default; do not change the detector.** `det_db_unclip_ratio` 2.0 is a large overall gain (v0 4.40 -> 2.88, v1 4.56 -> 3.69) but fails the no-subset-regression rule: the v1 "degraded" variant gets worse (8.44 -> 9.16). No other variant tried (1.75 included) satisfied the rule on both sets. Code is unchanged; the evidence stays here so a follow-up can pick it up.

## Consequences
- No production behaviour change; CER stays 4.40 % (v0) / 4.56 % (v1).
- Open: the regression is on the degraded subset only (v1 has about 3x the pages of v0, so it is the better-powered signal, but no confidence interval was computed). Owner may accept the trade (overall -0.9 to -1.5 points) and set `det_db_unclip_ratio=2.0` in `PaddleOCR(...)` in the worker adapter and `ml/eval/ocr_bakeoff/bakeoff/engines.py`; a follow-up could try 2.0 only when page quality is not "degraded".
- All numbers are synthetic, local, CPU-only; optimistic versus real records, for ranking only. Variants marked "earlier run" came from the interrupted first attempt of this task and were not re-run (v0 baseline and 2.0 reproduced exactly).

## Exit strategy
One-line constructor argument; reverting or adopting costs minutes.
