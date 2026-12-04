# Model supply chain (S24-T236)

Owner: medilens-mlops-engineer. Reviewers: security, data-curator. Checker: `tools/model_supply_chain.py`.

## Policy
Every `kind = "model"` entry in `ml/registry/models.toml` declares where it comes from and under what terms. Prompts (`kind = "prompt"`) are in-repo text and are not checked.

| `hosting` | Required fields |
| --- | --- |
| `api` (Anthropic, Bedrock) | `provider`, `model_id` (pinned, no "latest" alias), `licence` |
| `self-hosted` (weights we run, e.g. TotalSegmentator) | `source_url`, `revision` (tag or commit, not `main`/`latest`), `sha256` of the weights file, `licence` (SPDX id or `LicenseRef-...`), `licence_register` (LIC id in `data/license-register.csv`) |

Rules the checker enforces:
- Unknown values are written explicitly: `sha256 = "UNVERIFIED"` (or `revision = "UNVERIFIED"`). This passes **only** when `status = "not-deployed"`. Any other status with an unverified hash or revision fails.
- `sha256` is 64 lowercase hex characters.
- Any `licence_register` value, on any entry, must exist in the licence register.
- Verify mode hashes a local file and compares it with the registered `sha256`. A mismatch, or an entry with no pinned hash, fails.

Not checked here: whether the register row is `approved`. A `needs-verification` row (e.g. LIC-015, TotalSegmentator weights) still blocks product use under gate G1-D; the data curator owns that decision.

## Usage
```
uv run python tools/model_supply_chain.py ml/registry/models.toml
uv run python tools/model_supply_chain.py ml/registry/models.toml --verify <entry-id> <path/to/weights>
```
Exit 0 means clean; exit 1 prints one `FAIL` line per finding. Never download weights just to run the check: verify on the GPU worker build where the file already exists.

## Current state
Only API models are registered (`claude-haiku-5-5`, `claude-sonnet-5-5`, `licence = "LicenseRef-Anthropic-Commercial-Terms"`). The Bedrock model ids and a licence-register row for provider terms are **VERIFY** items. Before TotalSegmentator weights run anywhere, add a `self-hosted` entry with `licence_register = "LIC-015"` and a real hash. The registry test (`apps/ai-gateway/tests/test_registry.py`) accepts statuses `shadow|canary|active|retired` only, so it needs `not-deployed` added first.

## Owner actions
- Wire the checker into CI (`.github/workflows`), on changes to `ml/registry/**` and `data/license-register.csv`.
- Add `not-deployed` to the registry test's allowed statuses when the first self-hosted entry lands.
