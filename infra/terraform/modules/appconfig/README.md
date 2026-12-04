# appconfig module

Hosted `feature-flags` profile (`AWS.AppConfig.FeatureFlags`). Flags are set in `envs/prod/appconfig.tf`; new flags default off.
Apps do not read AppConfig yet (`docs/operations/feature-flags.md`); the env/setting named below is what the code reads today.

| Flag | Default | Code reader today |
|---|---|---|
| `beta_invite_only` | on | none yet |
| `ai_fallback_provider` | off | none yet (`ai-provider-fallback.md`) |
| `viewer_3d_enabled` | on | none yet |
| `digital_import_enabled` | off | none yet (proposed; `apps/worker/.../importers`) |
| `data_donation_enabled` | off | none yet (proposed) |
| `anatomy_templates_enabled` | off | none yet (proposed) |
| `units_v15_enabled` | off | none yet (proposed) |
| `model_cascade_enabled` | off | none yet (proposed; thresholds are `AI_GATEWAY_*`) |
| `ct_enabled` | off | `ct_enabled` in `apps/api/src/medilens/core/config.py`; `WORKER_CT_ENABLED` in `apps/worker/src/medilens_worker/imaging/mesh.py` |
| `ct_viewer_enabled` | off | Web CT viewer, read at runtime via `GET /v1/flags` (`apps/web/src/features/ct-viewer/flag.ts`); the old build-time `NEXT_PUBLIC_CT_VIEWER_ENABLED` was removed |
