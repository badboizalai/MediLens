# Performance Budgets

| Metric | Budget | Measured by | Enforced |
| --- | --- | --- | --- |
| First-load JS (per route) | ≤ 180 KB gzip | `make bundle-check` | CI fail |
| Each lazy chunk | ≤ 150 KB gzip | `make bundle-check` | CI fail |
| CT `cornerstone*` chunk group | ≤ 1000 KB gzip | `make bundle-check` | CI fail |
| Codec wasm | ≤ 700 KB | manual | review |
| LCP (p75 real users) | ≤ 2.5 s | web-vitals → CloudWatch RUM | alert |
| INP (p75) | ≤ 200 ms | RUM | alert |
| CLS (p75) | ≤ 0.1 | RUM | alert |
| Lighthouse (public pages) | ≥ 90 perf, ≥ 95 a11y | Lighthouse CI | CI fail |
| GLB size | ≤ 5 MB compressed | check_glb_regions.py | CI fail |
| Model load on 4G | ≤ 3 s | Playwright with throttling | report |
| FPS | ≥ 50 desktop, ≥ 30 mid-range mobile | manual + perf overlay | release check |
| Draw calls | ≤ 100 | renderer.info | dev check |

JS bundle numbers follow [ADR-0008](../../../../docs/architecture/adr/0008-bundle-size-budget.md); run `make bundle-check` after a web build.
