# Page classifier learning curve (synthetic data) - S20-T195

Decision: **stop collecting synthetic data for the page classifier.** The curve is flat from 50 %. The open gap is *real-OCR evidence*, not more synthetic volume.

## What "training" means here

The shipped classifier (`apps/worker/src/medilens_worker/classify/rules.py`) is rule-based: weighted VI/EN keyword scoring with no trainable parameters, so it has no learning curve. To measure what scales with data we use a **proxy**: a stdlib multinomial Naive Bayes (unigram tokens of the diacritics-stripped text, Laplace smoothing) trained on stratified fractions of the synthetic data. It shows how quickly the 9-type task is learnable from the synthetic distribution; it is not the production model.

## Method

- Data: `synth_gen.pages.generate_pages(20261023)`, the same pages as `ml/eval/classify/REPORT.md`. Train pool = `dev` split (180 pages, 20 per type, 9 types). Held-out = fixed `test` split (180 pages, never used for training).
- Subsets: 10 / 25 / 50 / 100 % of `dev`, **stratified** (round(frac x 20) pages per type: 2 / 5 / 10 / 20), repeated over 5 subset seeds (1-5). The 100 % row has one distinct subset, so its spread is 0 by construction.
- Metrics: macro-F1 and accuracy on the held-out set, mean ± population sd across seeds (same definitions as `run_eval.py`).
- Deterministic, stdlib only, no network. Reproduce: `uv run python ml/eval/classify/learning_curve.py` (runs an assert-based self-check for determinism, stratification and metric sanity first).

## Result

| train fraction | train pages | macro-F1 mean ± sd | accuracy mean ± sd | worst-seed macro-F1 |
|---|---|---|---|---|
| 10% | 18 | 0.990 ± 0.011 | 0.990 ± 0.011 | 0.972 |
| 25% | 45 | 0.999 ± 0.002 | 0.999 ± 0.002 | 0.994 |
| 50% | 90 | 1.000 ± 0.000 | 1.000 ± 0.000 | 1.000 |
| 100% | 180 | 1.000 ± 0.000 | 1.000 ± 0.000 | 1.000 |

For reference the rules classifier scores macro-F1 1.000 on the same held-out split (REPORT.md). Target is >= 0.90.

## Limits (synthetic is not real)

- Templates have 4-5 title variants per type and clean text with no OCR noise; the held-out set shares those templates, so the curve measures template memorisation as much as generalisation. Near-1.0 at 18 pages says the task is easy *on this distribution*.
- Held-out is only 180 pages; one miss = 0.006 accuracy. Spreads over 5 seeds are indicative, not a confidence interval.
- Bag-of-words proxy, not the rules. It says nothing about OCR errors, skewed scans, multi-page documents or layouts unseen in the templates.

## Decision and reasoning

**Stop** adding synthetic pages: more of the same templates cannot move a metric already at the ceiling, and the curve gives no signal of under-fitting after 25 %. If a data-collection effort is funded, spend it on the unmeasured gap: render synth pages to images and run real OCR (see REPORT.md, "Offline OCR baseline"), and on consented real/de-identified pages (data-curator, G1-D) to test generalisation. Revisit "collect more" only if that real-OCR evaluation falls below the 0.90 macro-F1 target, and re-run this script on that data to see whether the curve is still rising.
