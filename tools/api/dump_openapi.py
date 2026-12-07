"""Print the API OpenAPI spec as stable JSON (offline: no server, no DB)."""

import json

from medilens.main import app

print(json.dumps(app.openapi(), indent=2, sort_keys=True))
