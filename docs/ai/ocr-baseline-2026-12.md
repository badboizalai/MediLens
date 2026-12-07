# Offline OCR baseline (2026-12) [R13-08]

Local, CPU-only, **synthetic-only** baseline: PaddleOCR and the VietOCR pipeline (PaddleOCR detection + VietOCR `vgg_transformer` recognition, as the worker uses them). No LLM, no paid API, no GPU. All pages are generator output (no real patient data). Numbers are optimistic versus real Vietnamese records and are for ranking and regression only, not release claims.

- Datasets: `ml/eval/golden-v0` (85 pages, seed 20260101, profile v0) and `ml/eval/golden-v1` (255 pages, seed 20261001, profile v1, 150 records; content and rendering as v0). References are regenerated from the generator (`bakeoff.make_reference --profile v1`), not copied from images.
- Code commit: `e3d03c3` (main) plus this PR's WER and `--profile` additions to `ml/eval/ocr_bakeoff`.
- Metrics: CER and WER, micro-averaged, NFC-normalised, whitespace collapsed (`bakeoff/metrics.py`). Cell format: CER / WER, %.
- Host: x86_64 WSL2, CPU only, `OMP_NUM_THREADS=6`, host shared with other jobs (latency is indicative). Python 3.10.22. Wall time: golden-v0 3m45s, golden-v1 9m59s (both engines, incl. warm-up).
- "Doc type" = clinical Unit of the record (dental, cardiology, oncology); the generator has one template per Unit.

## Overall

| Set | Engine | CER | WER | Latency mean / p95 (s/page) |
|---|---|---|---|---|
| golden-v0 (85) | paddle | 15.63 | 70.54 | 0.38 / 0.50 |
| golden-v0 (85) | vietocr | 4.40 | 8.99 | 2.11 / 2.89 |
| golden-v1 (255) | paddle | 15.18 | 69.61 | 0.39 / 0.51 |
| golden-v1 (255) | vietocr | 4.56 | 9.72 | 1.89 / 2.76 |

## By language (CER / WER)

| Set | Engine | VI | EN |
|---|---|---|---|
| v0 | paddle | 18.28 / 77.19 | 4.97 / 35.89 |
| v0 | vietocr | 4.82 / 9.01 | 2.71 / 8.85 |
| v1 | paddle | 17.60 / 75.82 | 5.45 / 37.22 |
| v1 | vietocr | 4.83 / 9.69 | 3.45 / 9.89 |

## By doc type / Unit (CER / WER)

| Set | Engine | dental | cardiology | oncology |
|---|---|---|---|---|
| v0 | paddle | 17.27 / 76.23 | 14.20 / 68.18 | 16.55 / 68.66 |
| v0 | vietocr | 4.79 / 6.78 | 4.24 / 11.02 | 4.28 / 7.81 |
| v1 | paddle | 15.80 / 74.50 | 13.79 / 65.96 | 16.60 / 70.32 |
| v1 | vietocr | 4.16 / 6.22 | 5.15 / 13.05 | 4.07 / 8.28 |

## By image variant (CER / WER)

| Set | Engine | clean | degraded | handwriting* | perspective |
|---|---|---|---|---|---|
| v0 | paddle | 12.35 / 61.62 | 22.63 / 89.19 | 15.31 / 70.00 | 13.21 / 64.45 |
| v0 | vietocr | 2.85 / 5.37 | 7.61 / 15.14 | 3.12 / 12.00 | 4.64 / 10.19 |
| v1 | paddle | 12.27 / 61.26 | 21.06 / 86.06 | 17.51 / 77.04 | 12.24 / 62.05 |
| v1 | vietocr | 2.79 / 5.68 | 8.44 / 17.17 | 3.39 / 13.88 | 4.12 / 8.25 |

*Handwriting is typeface jitter, not pen strokes.

## By quality (CER / WER)

| Set | Engine | good | medium | poor |
|---|---|---|---|---|
| v0 | paddle | 12.10 / 60.30 | 16.09 / 72.96 | 21.09 / 82.57 |
| v0 | vietocr | 2.79 / 5.84 | 5.03 / 10.45 | 5.75 / 10.83 |
| v1 | paddle | 12.42 / 61.77 | 16.48 / 73.41 | 17.38 / 75.48 |
| v1 | vietocr | 3.07 / 7.05 | 5.22 / 10.84 | 5.84 / 12.14 |

## Reading the numbers

- Comparison with earlier synthetic CER: golden-v0 CER reproduces `ml/eval/ocr_bakeoff/REPORT.md` and `docs/ai/eval-report-v1.md` exactly (paddle 15.63 %, vietocr 4.40 %), so the pipeline is stable. golden-v1 is the same generator content with a different seed, so it is a replication of the same distribution, not independent evidence; its CER is within about 0.5 points of v0.
- Paddle's very high VI WER (about 76 %) comes from dropped diacritics and merged words (for example "Benh vien Thu Nghiem"), so almost every Vietnamese word differs by at least one character. Its CER understates the downstream effect on word-level matching.
- VietOCR WER is about 2x its CER; it meets the 5 % printed-CER target on this synthetic set only. That says nothing about real photos, stamps or true handwriting.
- Pages within a record share text and are not independent; the handwriting and perspective groups are small (5 pages per set in v0). No confidence intervals were computed.
- Not run: llm-vision (no API key, by design for this task); real-like data (none available).

## Reproduce

```
cd ml/eval/ocr_bakeoff
uv sync --python 3.10 --extra-index-url https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match
export OMP_NUM_THREADS=6
uv run python -m bakeoff --engines paddle,vietocr --golden ../golden-v0 --out /tmp/v0.json --report /tmp/v0.md
uv run python -m bakeoff.make_reference --golden ../golden-v1 --profile v1 --out /tmp/v1.ref.jsonl
uv run python -m bakeoff --engines paddle,vietocr --golden ../golden-v1 --reference /tmp/v1.ref.jsonl --out /tmp/v1.json --report /tmp/v1.md
```

Raw per-page results were written to `/tmp` and are not committed; engine weights are downloaded by the engines and not stored in the repo.

## Run 15 (R15-05): detector tuning, rejected

Goal: lower VietOCR-pipeline CER locally (CPU, cached models). Decision record: `docs/architecture/adr/0009-offline-ocr-default.md`. Synthetic and local, same host and metrics as above.

- Re-run (baseline reproduced exactly: v0 4.40 %, v1 4.56 %). Candidate `det_db_unclip_ratio` 1.5 (default) -> 2.0: overall v0 4.40 -> 2.88, v1 4.56 -> 3.69. Every subset improved except **v1 degraded: 8.44 -> 9.16**, so the no-subset-regression rule fails and the default is unchanged.
- Also tried: unclip 1.75 (v0 3.41, v1 3.63; degraded worse on both sets), and the worker crop+deskew preprocess with 2.0 (v0 4.18 -> 2.77, no subset worse, v0 only). Earlier exploration on v0 (looser thresholds 2.95, padding 6 px 3.24, beam 4.28, autocontrast 4.61, unclip 2.5/3.0 worse) is in the ADR table.
- Paddle-only variants (2x up-scale, autocontrast, looser detector, drop_score 0) stayed far above VietOCR, so routing is unchanged.
- Open follow-up: adopt 2.0 if the owner accepts the degraded-subset trade, or apply it only to non-degraded pages.


## Run 16 (R16-10): quality-gated unclip, default stays OFF

Decision record and full table with 95% CIs per subset: `docs/architecture/adr/0009-offline-ocr-default.md` (2026-12-07 addendum). Summary (CER %, VietOCR pipeline, CPU, synthetic, seed 20261207, 1000 paired bootstrap resamples over documents):

| Subset | n docs/pages | Baseline 1.5 | Unclip 2.0 | Gated | Gated - baseline [95% CI] |
| --- | --- | --- | --- | --- | --- |
| v0 overall | 50/85 | 4.40 | 2.88 | 3.14 | -1.26 [-1.76, -0.82] |
| v0 variant=clean | 50/50 | 2.85 | 0.83 | 0.83 | -2.02 [-2.39, -1.73] |
| v0 variant=degraded | 25/25 | 7.61 | 7.11 | 7.99 | 0.37 [-0.40, 1.06] **worse** |
| v1 overall | 150/255 | 4.56 | 3.69 | 3.64 | -0.92 [-1.09, -0.75] |
| v1 variant=clean | 150/150 | 2.79 | 1.01 | 1.01 | -1.78 [-1.96, -1.60] |
| v1 variant=degraded | 75/75 | 8.44 | 9.16 | 8.99 | 0.55 [0.23, 0.91] **worse** |

- Gate = worker `quality_score` >= 0.7 routes to unclip 2.0, else 1.5. Overall gain kept (v0 -1.26, v1 -0.92 points), but v1 degraded regresses (+0.55, CI excludes 0), so the default is unchanged and the gate is behind `MEDILENS_OCR_GATED_UNCLIP` (OFF).
- Cause: the score measures blur/exposure only; the degraded pages that 2.0 hurts are not blurry, so the gate sends them to 2.0.
- Commands and bootstrap tool (`bakeoff.bootstrap`, `BAKEOFF_UNCLIP=1.5|2.0|gated`) are in the ADR addendum. Confidence intervals now exist for these comparisons (the earlier caveat "no confidence interval was computed" no longer applies to unclip).

## Run 17 (R17-18): degradation-aware gate, default still OFF

- Added `Metrics.residual` (median-filter residual std) and `MIN_RESIDUAL = 5.5` (chosen on v0, validated on v1). Degraded-variant regression of the gate: v1 +0.55 [0.23, 0.91] -> +0.07 [-0.01, 0.19]; v0 +0.37 -> 0.00. Overall v0 -1.33, v1 -1.06. Small-n subsets (handwriting, perspective) still have CI upper bounds above 0, so the CI rule fails and the flag stays OFF. Details and commands: ADR-0009 addendum R17-18.
