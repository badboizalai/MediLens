"""Worker process for nfr04_stack.py: the real `medilens_worker.main` loop (SQS, S3, OCR, extraction).

Only the LLM client is swapped for CannedGateway (same canned JSON as nfr04_pipeline.py), so no
Bedrock and no ai-gateway process is needed. Env: WORKER_LLM_DELAY seconds the stub sleeps per call.
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from medilens_worker import main as worker_main  # noqa: E402
from nfr04_pipeline import CannedGateway  # noqa: E402

worker_main.HttpGatewayClient = lambda *_: CannedGateway(  # type: ignore[assignment]
    float(os.environ.get("WORKER_LLM_DELAY", "0"))
)
worker_main.main()
