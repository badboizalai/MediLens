"""NFR-04 local measurement: uploaded -> needs_review through the real worker pipeline.

Real: the worker runner, registry, state machine, validate, OpenCV preprocess/quality gate, extraction
service (prompt, JSON parse, schema check, cite-check, region mapping), finalize and event emit.
Stubbed (nothing paid or heavy runs locally): the OCR engine (FakeOcrEngine, canned lines) and the LLM
(a gateway client returning canned valid JSON). In-memory queue, status repo and page store.
So the numbers are worker overhead plus CPU image work, NOT OCR/LLM latency and NOT staging.

  uv run --project apps/worker --with 'opencv-python-headless>=4.9' --with 'numpy<2' \
    python tests/perf/nfr04_pipeline.py --docs 25
"""

import argparse
import json
import statistics
import time
import uuid

import cv2
import numpy as np
from medilens_worker.extraction import deps
from medilens_worker.extraction.service import Completion
from medilens_worker.ocr import service
from medilens_worker.ocr.engine import FakeOcrEngine
from medilens_worker.pipeline.idempotency import InMemoryIdempotencyStore
from medilens_worker.pipeline.runner import handle
from medilens_worker.pipeline.state import DocStatus, StatusRepo
from medilens_worker.queue.events import InMemoryEventSink
from medilens_worker.queue.memory import InMemoryQueue

LINES = ["Benh nhan kham rang.", "Rang 36 sau o mat nhai."]


class CannedGateway:
    def __init__(self, delay_s: float) -> None:
        self.delay_s = delay_s

    def complete(self, prompt: str, *, max_output_tokens: int = 4096) -> Completion:
        time.sleep(self.delay_s)
        v = {"value": "36", "confidence": 0.95, "source": {"page": 1, "quote": LINES[1]}}
        body = {"encounter": {}, "teeth": [{"fdi": v, "condition": "caries"}]}
        return Completion(json.dumps(body), "stub-model", 0.0)


def synthetic_page(seed: int) -> bytes:
    """Fake text page that passes the quality gate; the seed changes the content."""
    img = np.full((1400, 1000, 3), 255, np.uint8)
    for i in range(30):
        cv2.putText(
            img,
            f"Line {i} abc {seed} XYZ",
            (60, 80 + 40 * i),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9,
            (0, 0, 0),
            2,
        )
    return cv2.imencode(".png", img)[1].tobytes()


def pct(xs: list[float], q: float) -> float:
    s = sorted(xs)
    return s[min(len(s) - 1, round(q * (len(s) - 1)))]


def run(n: int, burst: bool, llm_delay: float) -> list[float]:
    store = service.InMemoryPageStore()
    q, statuses, idem, events = (
        InMemoryQueue(),
        StatusRepo(),
        InMemoryIdempotencyStore(),
        InMemoryEventSink(),
    )
    service.configure(store=store, engine=FakeOcrEngine(LINES))
    runs: dict = {}
    deps.configure(
        deps.ExtractDeps(
            load_pages=lambda d: [p.text for p in store.ocr_pages(d)],
            client=CannedGateway(llm_delay),
            save_run=lambda r: runs.__setitem__(r.document_id, r),
            load_run=runs.get,
            emit=events,
        )
    )
    ids = [str(uuid.uuid4()) for _ in range(n)]
    done: dict[str, float] = {}
    start: dict[str, float] = {}

    def submit(doc: str, i: int) -> None:
        key = f"quarantine/{uuid.uuid4()}/{doc}"
        store.uploads[key] = synthetic_page(i)
        start[doc] = time.monotonic()
        q.send(
            json.dumps(
                {
                    "type": "document.validate",
                    "documentId": doc,
                    "attempt": 1,
                    "storageKey": key,
                    "mime": "image/png",
                }
            )
        )

    def drain() -> None:
        while (m := q.receive()) is not None:
            handle(q, m, statuses, idem, events=events)
            for doc in start:
                if doc not in done and statuses.get(doc) == DocStatus.NEEDS_REVIEW:
                    done[doc] = time.monotonic() - start[doc]

    if burst:  # all enqueued at t0, one worker: latency includes queue wait
        for i, doc in enumerate(ids):
            submit(doc, i)
        drain()
    else:  # one at a time: pure service time
        for i, doc in enumerate(ids):
            submit(doc, i)
            drain()
    assert len(done) == n and not q.dlq, f"{len(done)}/{n} reached needs_review, dlq={len(q.dlq)}"
    return [done[d] for d in ids]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--docs", type=int, default=25)
    ap.add_argument(
        "--llm-delay", type=float, default=0.0, help="seconds the stub LLM sleeps per call"
    )
    a = ap.parse_args()
    assert a.docs >= 20, "NFR-04 needs N>=20"
    for name, burst in (
        ("sequential (service time)", False),
        ("burst, 1 worker (incl. queue wait)", True),
    ):
        xs = run(a.docs, burst, a.llm_delay)
        print(
            f"{name}: n={a.docs} p50={pct(xs, 0.5):.3f}s p95={pct(xs, 0.95):.3f}s max={max(xs):.3f}s "
            f"mean={statistics.mean(xs):.3f}s within_2min={sum(x < 120 for x in xs) / a.docs:.0%}"
        )
