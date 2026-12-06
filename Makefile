.DEFAULT_GOAL := help
COMPOSE := docker compose -f infra/docker-compose.yml $(if $(wildcard .env),--env-file .env)

help: ## Show targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "  \033[36m%-16s\033[0m %s\n",$$1,$$2}'

setup: ## First-time setup (env file, deps, hooks)
	@test -f .env || cp .env.example .env
	uv sync --all-packages
	pnpm install
	pre-commit install

up: ## Start local stack (postgres, redis, minio, keycloak, mailpit)
	$(COMPOSE) up -d
down: ## Stop local stack
	$(COMPOSE) down
api-dev: ## Run API with reload
	cd apps/api && uv run uvicorn medilens.main:app --reload --port 8000
web-dev: ## Run web dev server
	pnpm dev
worker-dev: ## Run worker
	cd apps/worker && ENV=local uv run python -m medilens_worker.main
migrate: ## Apply DB migrations
	cd apps/api && uv run alembic upgrade head
API_SCHEMA = packages/api-client/src/schema.d.ts
OPENAPI_TS = pnpm dlx openapi-typescript@7.13.0
api-client: ## Regenerate TS client schema from the API app (offline, no server)
	cd apps/api && uv run python ../../tools/api/dump_openapi.py > ../../.openapi.json
	$(OPENAPI_TS) .openapi.json -o $(API_SCHEMA)
	rm -f .openapi.json
api-client-check: ## Fail if the committed api-client schema drifts from the API spec
	cd apps/api && uv run python ../../tools/api/dump_openapi.py > ../../.openapi.json
	$(OPENAPI_TS) .openapi.json -o .schema.check.d.ts
	rm -f .openapi.json
	diff -u $(API_SCHEMA) .schema.check.d.ts > .schema.check.diff || { cat .schema.check.diff; rm -f .schema.check.*; echo "api-client schema drift: run make api-client"; exit 1; }
	rm -f .schema.check.*

lint: ## Lint Python + TS + skills
	uv run ruff check . && uv run ruff format --check .
	pnpm lint
	$(MAKE) skills-check
api-lint: ## Architecture rules (import-linter)
	cd apps/api && uv run lint-imports
format: ## Auto-format
	uv run ruff check --fix . && uv run ruff format .
	pnpm format
typecheck: ## Type checks
	pnpm typecheck
test: ## Run all unit tests
	uv run pytest
	pnpm test
bundle-size: ## Per-route first-load JS from a built apps/web (run pnpm --filter @medilens/web build first)
	python3 tools/web/bundle_size.py
bundle-check: ## Fail if apps/web build exceeds the ADR-0008 bundle budgets (build first)
	python3 tools/web/bundle_size.py --max-first-load-kb 180 --max-lazy-kb 150 --lazy-allow 'static/chunks/cornerstone*=1000'

coverage: ## Coverage: API (overall + domain layers) and web
	uv run pytest apps/api --cov=medilens --cov-report=term --cov-report=json:coverage-api.json
	python3 -c "import json;f=json.load(open('coverage-api.json'))['files'];d=[v['summary'] for k,v in f.items() if '/domain/' in k.replace(chr(92),'/')];c=sum(x['covered_lines'] for x in d);n=sum(x['num_statements'] for x in d);print(f'API domain layers: {c}/{n} = {100*c/max(n,1):.1f}%')"
	pnpm --filter @medilens/web exec vitest run --coverage
i18n-check: ## VI/EN message parity (RG-21)
	python3 .claude/skills/medilens-technical-writer/scripts/i18n_check.py apps/web/messages/vi.json apps/web/messages/en.json
e2e: ## Playwright E2E
	pnpm --filter @medilens/web e2e
E2E_PW_IMAGE ?= mcr.microsoft.com/playwright:v1.55.1-noble
E2E_PORT ?= 3100
E2E_PROJECTS ?= chromium firefox webkit android-pixel7 ios-iphone14
E2E_WORKERS ?= 4
# Keep E2E_PW_IMAGE equal to @playwright/test in apps/web. More than ~4 workers cause page.goto timeouts (R11-04).
e2e-docker: ## Playwright E2E, all engines, in the official Playwright image (no sudo, no host browsers)
	@AUTH_SECRET=e2e-only-synthetic-secret-not-for-real-use NEXT_PUBLIC_API_BASE_URL= AUTH_OIDC_ISSUER=http://127.0.0.1:9/e2e AUTH_OIDC_CLIENT_ID=e2e AUTH_OIDC_CLIENT_SECRET=e2e \
	  setsid bash tests/e2e/serve-prod.sh $(E2E_PORT) > /tmp/e2e-web.log 2>&1 & srv=$$!; \
	trap 'kill -- -$$srv 2>/dev/null' EXIT; \
	n=0; until bash -c "exec 3<>/dev/tcp/localhost/$(E2E_PORT)" 2>/dev/null; do n=$$((n+1)); [ $$n -lt 300 ] && kill -0 $$srv 2>/dev/null || { tail /tmp/e2e-web.log; exit 1; }; sleep 2; done; \
	fail=0; \
	for p in $(E2E_PROJECTS); do \
	  docker run --rm --network host --ipc=host --user "$$(id -u):$$(id -g)" -e HOME=/tmp -e NODE_PATH=/work/apps/web/node_modules \
	    -e E2E_BASE_URL=http://localhost:$(E2E_PORT) -v "$$PWD":/work -w /work $(E2E_PW_IMAGE) \
	    apps/web/node_modules/.bin/playwright test -c tests/e2e/playwright.config.ts --project=$$p --workers=$(E2E_WORKERS) --reporter=line --output=/tmp/pw-out > /tmp/e2e-$$p.log 2>&1; \
	  rc=$$?; tail -n 8 /tmp/e2e-$$p.log | sed "s/^/[$$p] /"; [ $$rc -eq 0 ] || fail=1; \
	done; exit $$fail
load: ## k6 load test
	k6 run tests/load/smoke.js

perf-nfr04-stack: ## NFR-04 end to end on a local stack (docker, ~3 GB RAM, ~25 min; see docs/qa/csp-nfr04-2026-12.md)
	uv run --project apps/worker --extra ocr python tests/perf/nfr04_stack.py --docs 30 --interval 30 --burst

skills-check: ## Validate skills/agents and refresh catalog
	python3 tools/validate_skills.py
	python3 tools/build_skill_index.py
skills-sync: ## Sync canonical project-context into all skills
	python3 tools/sync_skill_context.py
skills-package: ## Zip each skill into dist/skills
	tools/package_skills.sh
tf-check: ## terraform fmt + init -backend=false + validate (no creds)
	@export AWS_EC2_METADATA_DISABLED=true; terraform fmt -check -recursive -diff infra/terraform && for d in infra/terraform/modules/* infra/terraform/envs/* infra/terraform/org; do echo "== $$d"; (cd $$d && terraform init -backend=false -input=false >/dev/null && terraform validate) || exit 1; done
iac-scan: ## tflint + checkov over infra/terraform (docker + uvx, no creds)
	docker run --rm -v $(CURDIR)/infra/terraform:/data -w /data ghcr.io/terraform-linters/tflint --recursive
	uvx checkov --config-file infra/terraform/.checkov.yaml -d infra/terraform
governance: ## Run the CI governance checks locally
	python3 tools/validate_skills.py
	uv run --with jsonschema python tools/check_contracts.py
	@tests=$$(ls .claude/skills/*/scripts/test_*.py 2>/dev/null); \
	if [ -n "$$tests" ]; then uv run --with pytest pytest $$tests; else echo "no skill script tests found"; fi
	python3 .claude/skills/medilens-clinical-safety-officer/scripts/hazard_risk_check.py safety/hazard-log.csv
	python3 .claude/skills/medilens-data-curator/scripts/license_register_check.py data/license-register.csv
	@paths=""; for p in regulatory docs/ux apps/web/messages; do [ -e "$$p" ] && paths="$$paths $$p"; done; \
	[ -z "$$paths" ] || python3 .claude/skills/medilens-regulatory-privacy-officer/scripts/claims_lint.py $$paths

.PHONY: help setup up down api-dev web-dev worker-dev migrate api-client api-client-check lint api-lint format typecheck test e2e e2e-docker load skills-check skills-sync skills-package governance coverage i18n-check tf-check bundle-check iac-scan perf-nfr04-stack
