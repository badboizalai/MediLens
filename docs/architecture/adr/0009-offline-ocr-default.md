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


## 2026-12-07 addendum (R16-10): quality-gated unclip, measured, default stays OFF

**Question.** Use `det_db_unclip_ratio` 2.0 only when the worker's existing quality check says the page is not degraded (`quality_score` from `ocr/gate.py`, threshold `CLEAN_MIN_QUALITY` 0.7; below it, 1.5), so the v1 degraded regression disappears.

**Implementation.** `unclip_ratio(quality, gated)` in `apps/worker/src/medilens_worker/ocr/gate.py`; `PaddleVietOcrEngine(gated_unclip=...)` builds a second detector (2.0) and picks per page. Flag `MEDILENS_OCR_GATED_UNCLIP=1` (code default `GATED_UNCLIP_DEFAULT = False`). Unit tests cover both branches (`apps/worker/tests/ocr/test_adapters_unit.py`). The 0.7 threshold was fixed before the eval from the quality-score gap on the golden pages (blur-failing pages <= 0.55, sharp pages >= 0.77); it was not tuned on CER.

**Measured** (VietOCR pipeline, CPU, raw golden images, synthetic; CER %, point [95% CI], paired bootstrap over documents, 1000 resamples, seed 20261207). Baseline and 2.0 reproduce the R15-05 numbers exactly.

```
cd ml/eval/ocr_bakeoff   # env: uv sync --frozen --extra preprocess; OMP_NUM_THREADS=6, CPU only
uv run python -m bakeoff.make_reference --golden ../golden-v0 --profile v0 --out /tmp/v0.ref.jsonl
uv run python -m bakeoff.make_reference --golden ../golden-v1 --profile v1 --out /tmp/v1.ref.jsonl
for g in v0 v1; do for m in 1.5 2.0 gated; do
  BAKEOFF_UNCLIP=$m uv run python -m bakeoff --engines vietocr --golden ../golden-$g \
    --reference /tmp/$g.ref.jsonl --out /tmp/$g-$m.json --report /tmp/$g-$m.md
done; done
uv run python -m bakeoff.bootstrap /tmp/v1-1.5.json /tmp/v1-gated.json --seed 20261207 --n 1000
```
(`bakeoff.bootstrap`: paired bootstrap over documents, 1000 resamples, seed 20261207, 95% percentile interval; all pages of a document are resampled together, same draw for both runs. Note: vocr.vn's TLS certificate has expired, so the VietOCR config download fails; the runs used the cached `vgg-transformer.yml`/`base.yml` and the cached `vgg_transformer.pth` weights, same model as before.)

**golden-v0**

| Subset | docs/pages | Baseline 1.5 | Unclip 2.0 everywhere | Gated | Gated - baseline |
| --- | --- | --- | --- | --- | --- |
| overall | 50/85 | 4.40 [3.57, 5.34] | 2.88 [1.89, 3.90] | 3.14 [2.10, 4.23] | -1.26 [-1.76, -0.82] |
| lang=en | 10/16 | 2.71 [1.64, 3.86] | 1.44 [0.70, 2.57] | 1.46 [0.72, 2.57] | -1.25 [-2.02, -0.66] |
| lang=vi | 40/69 | 4.82 [3.84, 5.86] | 3.23 [2.06, 4.37] | 3.55 [2.36, 4.77] | -1.27 [-1.95, -0.74] |
| unit=cardiology | 17/32 | 4.24 [2.92, 5.70] | 3.53 [1.86, 5.23] | 3.66 [2.02, 5.37] | -0.58 [-1.09, -0.14] |
| unit=dental | 17/30 | 4.79 [3.43, 6.58] | 2.30 [1.15, 3.57] | 2.87 [1.46, 4.55] | -1.92 [-2.54, -1.35] |
| unit=oncology | 16/23 | 4.28 [2.91, 5.88] | 2.28 [1.05, 3.53] | 2.44 [1.03, 4.02] | -1.83 [-2.94, -0.98] |
| quality=good | 25/30 | 2.79 [2.18, 3.56] | 0.78 [0.54, 1.02] | 0.78 [0.54, 1.02] | -2.01 [-2.90, -1.37] |
| quality=medium | 18/41 | 5.03 [3.85, 6.26] | 3.97 [2.41, 5.63] | 4.21 [2.74, 5.79] | -0.81 [-1.49, -0.26] |
| quality=poor | 7/14 | 5.75 [3.26, 8.82] | 3.85 [2.33, 5.59] | 4.67 [2.55, 7.37] | -1.08 [-1.73, -0.64] |
| variant=clean | 50/50 | 2.85 [2.49, 3.30] | 0.83 [0.59, 1.13] | 0.83 [0.59, 1.13] | -2.02 [-2.39, -1.73] |
| variant=degraded | 25/25 | 7.61 [5.15, 10.63] | 7.11 [4.54, 10.39] | 7.99 [5.21, 11.44] | 0.37 [-0.40, 1.06] **worse** |
| variant=handwriting | 5/5 | 3.12 [2.49, 3.75] | 2.15 [0.95, 3.15] | 2.15 [0.95, 3.15] | -0.97 [-2.25, -0.05] |
| variant=perspective | 5/5 | 4.64 [2.04, 7.73] | 2.41 [0.88, 4.20] | 2.41 [0.88, 4.20] | -2.23 [-5.92, 0.97] |

**golden-v1**

| Subset | docs/pages | Baseline 1.5 | Unclip 2.0 everywhere | Gated | Gated - baseline |
| --- | --- | --- | --- | --- | --- |
| overall | 150/255 | 4.56 [3.95, 5.21] | 3.69 [2.97, 4.39] | 3.64 [2.98, 4.31] | -0.92 [-1.09, -0.75] |
| lang=en | 30/49 | 3.45 [2.49, 4.57] | 3.21 [1.87, 4.80] | 2.70 [1.68, 3.86] | -0.74 [-1.14, -0.38] |
| lang=vi | 120/206 | 4.83 [4.16, 5.53] | 3.80 [3.02, 4.59] | 3.87 [3.08, 4.67] | -0.97 [-1.15, -0.79] |
| unit=cardiology | 50/88 | 5.15 [4.00, 6.43] | 4.85 [3.47, 6.29] | 4.62 [3.33, 5.94] | -0.53 [-0.76, -0.34] |
| unit=dental | 50/87 | 4.16 [3.50, 4.84] | 2.51 [1.83, 3.20] | 2.64 [1.94, 3.35] | -1.52 [-1.89, -1.22] |
| unit=oncology | 50/80 | 4.07 [3.26, 5.08] | 3.06 [2.16, 4.04] | 3.11 [2.19, 4.18] | -0.96 [-1.29, -0.68] |
| quality=good | 75/92 | 3.07 [2.73, 3.44] | 1.45 [1.16, 1.75] | 1.45 [1.16, 1.75] | -1.62 [-1.88, -1.37] |
| quality=medium | 53/113 | 5.22 [4.24, 6.38] | 4.83 [3.67, 6.14] | 4.74 [3.63, 5.95] | -0.48 [-0.75, -0.21] |
| quality=poor | 22/50 | 5.84 [3.94, 7.74] | 5.26 [3.26, 7.44] | 5.23 [3.45, 7.06] | -0.61 [-0.82, -0.43] |
| variant=clean | 150/150 | 2.79 [2.55, 3.04] | 1.01 [0.83, 1.21] | 1.01 [0.83, 1.21] | -1.78 [-1.96, -1.60] |
| variant=degraded | 75/75 | 8.44 [6.65, 10.43] | 9.16 [6.92, 11.41] | 8.99 [7.01, 11.05] | 0.55 [0.23, 0.91] **worse** |
| variant=handwriting | 15/15 | 3.39 [2.81, 4.00] | 3.07 [2.52, 3.65] | 3.07 [2.52, 3.65] | -0.32 [-0.72, 0.05] |
| variant=perspective | 15/15 | 4.12 [2.74, 5.67] | 3.88 [2.54, 5.34] | 3.88 [2.54, 5.34] | -0.24 [-0.91, 0.27] |

**Result.** Gated gives the overall gain (v0 4.40 -> 3.14, v1 4.56 -> 3.64) and every subset except one is not worse. The exception is the `degraded` variant: v0 7.61 -> 7.99 (+0.37, CI [-0.40, 1.06] overlaps 0) and v1 8.44 -> 8.99 (+0.55, CI [0.23, 0.91], excludes 0, so a real regression on the better-powered set). 2.0 everywhere is also worse on v1 degraded (+0.72, CI [-0.14, 1.52]).

**Why the gate does not work.** The existing quality score only measures blur and exposure. Splitting the degraded pages by it (CER, 1.5 vs 2.0): v0 score < 0.7 (15 pages) 6.65 vs 5.11, v1 score < 0.7 (40 pages) 9.11 vs 9.44; v0 score >= 0.7 (10 pages) 8.89 vs 9.76, v1 score >= 0.7 (35 pages) 7.77 vs 8.88. The pages that regress under 2.0 are the degraded ones the score calls fine (their degradation is not blur), and those are exactly the pages the gate routes to 2.0. Blurry pages (which the gate keeps on 1.5) are not hurt by 2.0 on v0. Note that pages with blur < 100 never reach OCR in production (BR-011 retake), so the gate effectively only sees the not-blurry ones.

**Decision.** Rule (no subset point estimate worse than baseline) fails, so the default is NOT changed: unclip stays 1.5, the gate stays behind `MEDILENS_OCR_GATED_UNCLIP` and defaults OFF. Unclip 2.0 remains rejected as a default.

**Open.** A degradation detector for non-blur degradation (noise, shadow, low contrast) would be needed for the gate to isolate the harmful pages; out of scope here. Owner may still enable the flag knowingly (overall -0.9 to -1.3 CER points for a +0.4 to +0.6 point degraded regression). All numbers synthetic, local, CPU-only.
