"""CloudWatch EMF line, same shape as ai-gateway `emit_metrics` (docs/mlops/cost-dashboard.md).

Numbers only, never document text or ids. Needs the log handler to write the bare message.
"""

import json
import logging
import time

log = logging.getLogger("medilens.worker")


def emit_metrics(**metrics: float) -> None:
    log.info(json.dumps({
        "_aws": {"Timestamp": int(time.time() * 1000), "CloudWatchMetrics": [{
            "Namespace": "MediLens/Worker", "Dimensions": [["Service"]],
            "Metrics": [{"Name": k} for k in metrics]}]},
        "Service": "worker", **metrics}))  # fmt: skip
