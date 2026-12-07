# api-client
TypeScript client generated from the API OpenAPI schema (`make api-client`).

Commands (offline, no running API; needs uv + pnpm):
- `make api-client` regenerates `src/schema.d.ts` from the FastAPI app (`tools/api/dump_openapi.py`, openapi-typescript pinned in the Makefile).
- `make api-client-check` fails if the committed schema drifts from the spec.
