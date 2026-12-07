"""NFR-04 end to end on a local stack: API upload -> SQS -> real worker process -> needs_review.

Per document, from the start of the presign request to the first poll that sees a terminal status:
  POST presign -> PUT to the object store -> POST complete -> outbox relay -> SQS jobs queue ->
  worker (validate, preprocess, classify, OCR, extract) -> SQS api-events -> consumer -> API status.
Real: API (uvicorn, RLS role), Postgres, outbox relay, api-events consumer, worker process, SQS and S3
protocol (moto server, in-memory), real CPU OCR (PaddleOCR+VietOCR) unless --fake-ocr.
Stub: the LLM (CannedGateway from nfr04_pipeline.py; no Bedrock, no ai-gateway), the IdP (DAST
JWKS fixture; the API still validates tokens), worker status/idempotency stores (in-memory).
LOCAL numbers on one machine, NOT staging. Needs docker, uv, ~3 GB free RAM and the worker `ocr` extra.

  uv run --project apps/worker --extra ocr --with torchvision python tests/perf/nfr04_stack.py \
    --docs 30 --interval 30   # 30 s between arrivals = 120 docs/hour; then --interval 0 (burst)
"""

import argparse
import json
import os
import platform
import statistics
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

import boto3
import cv2
import numpy as np
from nfr04_pipeline import LINES, pct, synthetic_page
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[2]
OUT = Path("/tmp/medilens-nfr04")  # tokens and logs: outside the repo, never commit
PG = "postgresql+psycopg://medilens:medilens_dev@127.0.0.1:5433/medilens"  # superuser: setup only
APP = "postgresql+psycopg://dast_app:dast_app@127.0.0.1:5433/medilens"  # RLS subject
S3 = "http://127.0.0.1:5555"
API = "http://127.0.0.1:8011"
BUCKETS = ("medilens-quarantine", "medilens-phi")
TERMINAL = {"needs_review", "failed", "needs_retake", "rejected", "confirmed"}
COMPOSE = ["docker", "compose", "-p", "medilens-perf", "-f", str(ROOT / "tests/dast/compose.yml")]
procs: list[subprocess.Popen] = []


def spawn(name: str, cmd: list[str], cwd: Path = ROOT, **env: str) -> None:
    log = open(OUT / f"{name}.log", "wb")  # noqa: SIM115 - lives as long as the process
    e = {**os.environ, "AWS_ACCESS_KEY_ID": "perf", "AWS_SECRET_ACCESS_KEY": "perf", **env}
    procs.append(subprocess.Popen(cmd, cwd=cwd, env=e, stdout=log, stderr=subprocess.STDOUT))


def wait_http(url: str, secs: int = 120) -> None:
    for _ in range(secs * 2):
        try:
            urllib.request.urlopen(url, timeout=2)
            return
        except Exception:  # noqa: BLE001 - not up yet
            time.sleep(0.5)
    sys.exit(f"{url} did not come up; see {OUT}/*.log")


def start_stack(fake_ocr: bool, llm_delay: float) -> dict[str, str]:
    os.environ.update(AWS_ACCESS_KEY_ID="perf", AWS_SECRET_ACCESS_KEY="perf")
    OUT.mkdir(exist_ok=True)
    subprocess.run([*COMPOSE, "up", "-d", "--wait", "postgres"], check=True)
    mig = {**os.environ, "DATABASE_URL": PG}
    subprocess.run(
        ["uv", "run", "alembic", "upgrade", "head"], cwd=ROOT / "apps/api", env=mig, check=True
    )
    spawn(
        "moto",
        ["uvx", "--from", "moto[server,s3,sqs]", "moto_server", "-H", "127.0.0.1", "-p", "5555"],
    )
    wait_http(S3 + "/moto-api/")
    spawn(
        "auth",
        ["uv", "run", "--project", "apps/api", "python", "tests/dast/auth_fixture.py", str(OUT)],
    )
    for _ in range(120):
        if (OUT / "subs.json").exists() and (OUT / "token_a").exists():
            break
        time.sleep(0.5)
    time.sleep(1)  # JWKS server bind
    with create_engine(PG).begin() as c:
        c.execute(text("CREATE ROLE dast_app LOGIN PASSWORD 'dast_app' IN ROLE app_rw"))
        # the consumer calls SECURITY DEFINER functions only api_events_consumer may execute
        c.execute(
            text("CREATE ROLE perf_consumer LOGIN PASSWORD 'perf' IN ROLE api_events_consumer")
        )
        u = c.execute(
            text("INSERT INTO identity.users (external_sub) VALUES (:s) RETURNING id"),
            {"s": json.loads((OUT / "subs.json").read_text())["a"]},
        ).scalar_one()
        for kind in ("health_data_processing", "ai_processing_overseas"):
            c.execute(
                text(
                    "INSERT INTO identity.consents (user_id, type, terms_version, given_at) "
                    "VALUES (:u, :t, 'v1', now())"
                ),
                {"u": u, "t": kind},
            )
        profile = c.execute(
            text("INSERT INTO identity.patient_profiles (owner_user_id) VALUES (:u) RETURNING id"),
            {"u": u},
        ).scalar_one()
    s3, sqs = (
        boto3.client("s3", endpoint_url=S3, region_name="ap-southeast-1"),
        boto3.client("sqs", endpoint_url=S3, region_name="ap-southeast-1"),
    )
    for b in BUCKETS:
        s3.create_bucket(
            Bucket=b, CreateBucketConfiguration={"LocationConstraint": "ap-southeast-1"}
        )
        s3.put_bucket_versioning(
            Bucket=b, VersioningConfiguration={"Status": "Enabled"}
        )  # SEC-AP-07a VersionId pin
    q = {
        n: sqs.create_queue(QueueName=n)["QueueUrl"]
        for n in ("jobs", "jobs-dlq", "events", "events-dlq")
    }
    common = {"AWS_ENDPOINT_URL": S3, "AWS_DEFAULT_REGION": "ap-southeast-1"}
    api_env = {
        **common,
        "DATABASE_URL": APP,
        "MEDILENS_S3_ENDPOINT_URL": S3,
        "MEDILENS_OIDC_ISSUER": "http://127.0.0.1:8099/realms/medilens",
        "MEDILENS_OIDC_JWKS_URL": "http://127.0.0.1:8099/jwks",
        "UPLOAD_REQUESTS_PER_MINUTE": "1000",  # the default 10/min per user is an abuse cap, not NFR-04
        "UPLOAD_DAILY_QUOTA": "100000",
    }
    api_dir = ROOT / "apps/api"
    py = ["uv", "run", "--project", "apps/api", "python", "-m"]
    spawn(
        "api", ["uv", "run", "uvicorn", "medilens.main:app", "--port", "8011"], api_dir, **api_env
    )
    spawn(
        "relay", [*py, "medilens.shared.outbox_relay"], ROOT, **api_env, WORKER_QUEUE_URL=q["jobs"]
    )
    spawn(
        "consumer",
        [*py, "medilens.shared.api_events_consumer"],
        ROOT,
        **{**api_env, "DATABASE_URL": APP.replace("dast_app:dast_app", "perf_consumer:perf")},
        API_EVENTS_QUEUE_URL=q["events"],
        RESULTS_BUCKET=BUCKETS[1],
    )
    wait_http(API + "/openapi.json")
    spawn(  # a real, separate worker process; `ocr` extra = real CPU OCR
        "worker",
        [
            "uv",
            "run",
            "--project",
            "apps/worker",
            "--extra",
            "ocr",
            "--with",
            "torchvision",
            "python",
            "tests/perf/stack_worker.py",
        ],
        ROOT,
        **common,
        ENV="local",
        WORKER_QUEUE_URL=q["jobs"],
        WORKER_DLQ_URL=q["jobs-dlq"],
        API_EVENTS_QUEUE_URL=q["events"],
        WORKER_PAGES_BUCKET=BUCKETS[1],
        WORKER_RAW_BUCKET=BUCKETS[0],
        EXTRACTION_RESULTS_BUCKET=BUCKETS[1],
        WORKER_OCR_ENGINE="fake" if fake_ocr else "paddle-vietocr",
        WORKER_LLM_DELAY=str(llm_delay),
    )
    return {"profile": str(profile), "token": (OUT / "token_a").read_text(), **q}


def call(
    method: str, url: str, token: str | None, body: bytes | None = None, hdr: dict | None = None
):
    h = {"Authorization": f"Bearer {token}"} if token else {}
    if body is not None and not hdr:
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, method=method, headers={**h, **(hdr or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read()
        return json.loads(data) if data else None


def page(seed: int, fake_ocr: bool) -> bytes:
    """Synthetic page; real OCR needs the canned quote on the page for the cite-check to pass."""
    img = cv2.imdecode(np.frombuffer(synthetic_page(seed), np.uint8), cv2.IMREAD_COLOR)
    for i, line in enumerate(LINES):  # ASCII only: cv2 Hershey fonts
        cv2.putText(img, line, (60, 1300 + 40 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 2)
    return cv2.imencode(".png", img)[1].tobytes()


def run(label: str, n: int, interval: float, ctx: dict, fake_ocr: bool, timeout: float) -> dict:
    tok, start, end, status, errors = ctx["token"], {}, {}, {}, []
    lock = threading.Lock()

    def submit(i: int) -> None:
        png = page(ctx["seed"] + i, fake_ocr)
        t0 = time.monotonic()
        try:
            up = call(
                "POST",
                f"{API}/v1/profiles/{ctx['profile']}/documents",
                tok,
                json.dumps({"content_type": "image/png", "size_bytes": len(png)}).encode(),
            )
            doc = up["document_id"]
            with lock:
                start[doc] = t0
            call("PUT", up["upload_url"], None, png, up["headers"])
            call("POST", f"{API}/v1/documents/{doc}/complete", tok, b"")
        except Exception as e:  # noqa: BLE001
            with lock:
                errors.append(f"doc {i}: {type(e).__name__} {e}")

    t_begin = time.monotonic()
    stop = threading.Event()

    def poll_loop() -> None:
        while not stop.is_set():
            _poll(start, end, status, tok, timeout)
            time.sleep(0.5)

    poller = threading.Thread(target=poll_loop, daemon=True)
    poller.start()
    threads = []
    for i in range(n):  # open loop: arrivals do not wait for earlier documents
        time.sleep(max(0, t_begin + i * interval - time.monotonic()))
        threads.append(threading.Thread(target=submit, args=(i,)))
        threads[-1].start()
    for t in threads:
        t.join()
    while len(end) < n - len(errors):
        time.sleep(0.5)
    stop.set()
    poller.join()
    ctx["seed"] += n
    lat = [end[d] - start[d] for d in end]
    ok = [end[d] - start[d] for d in end if status[d] == "needs_review"]
    wall = max(end.values(), default=t_begin) - t_begin
    sqs = boto3.client("sqs", endpoint_url=S3, region_name="ap-southeast-1")
    dlq = {
        k: int(
            sqs.get_queue_attributes(
                QueueUrl=ctx[k], AttributeNames=["ApproximateNumberOfMessages"]
            )["Attributes"]["ApproximateNumberOfMessages"]
        )
        for k in ("jobs-dlq", "events-dlq")
    }
    res = {
        "label": label,
        "docs": n,
        "interval_s": interval,
        "needs_review": len(ok),
        "terminal_other": {d: status[d] for d in end if status[d] != "needs_review"},
        "never_terminal": len(start) - len(end),
        "submit_errors": errors,
        "dlq": dlq,
        "p50": pct(lat, 0.5) if lat else None,
        "p95": pct(lat, 0.95) if lat else None,
        "max": max(lat, default=None),
        "mean": statistics.mean(lat) if lat else None,
        "within_2min": sum(x < 120 for x in ok) / n,
        "wall_s": wall,
        "throughput_per_h": len(ok) / wall * 3600 if wall else None,
        "arrival_per_h": 3600 / interval if interval else None,
    }
    print(json.dumps(res, indent=1, default=str))
    return res


def _poll(start: dict, end: dict, status: dict, tok: str, timeout: float) -> None:
    for d in list(start):
        if d in end:
            continue
        now = time.monotonic()
        if now - start[d] > timeout:
            end[d], status[d] = now, "timeout"
            continue
        try:
            s = call("GET", f"{API}/v1/documents/{d}", tok)["status"]
        except Exception:  # noqa: BLE001
            continue
        if s in TERMINAL:
            end[d], status[d] = time.monotonic(), s


def host() -> str:
    cpu = next(
        (ln.split(":")[1].strip() for ln in open("/proc/cpuinfo") if ln.startswith("model name")),
        "?",
    )
    mem = next(
        int(ln.split()[1]) // 1024 // 1024
        for ln in open("/proc/meminfo")
        if ln.startswith("MemTotal")
    )
    return f"{cpu}, {os.cpu_count()} logical CPUs, {mem} GB RAM, {platform.platform()}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--docs", type=int, default=30)
    ap.add_argument("--interval", type=float, default=30.0, help="s between arrivals; 30 = 120/h")
    ap.add_argument(
        "--burst", action="store_true", help="also run a second round with all arrivals at once"
    )
    ap.add_argument(
        "--fake-ocr", action="store_true", help="FakeOcrEngine instead of CPU PaddleOCR+VietOCR"
    )
    ap.add_argument("--llm-delay", type=float, default=0.0)
    ap.add_argument("--timeout", type=float, default=600.0, help="per-document give-up, s")
    a = ap.parse_args()
    assert a.docs >= 30 and a.interval <= 36, "NFR-04 run needs N>=30 at >=100 docs/hour"
    print("host:", host())
    try:
        ctx = start_stack(a.fake_ocr, a.llm_delay)
        ctx["seed"] = 1000
        run("warmup (not counted: loads OCR models)", 1, 0, ctx, a.fake_ocr, 300)
        run("paced", a.docs, a.interval, ctx, a.fake_ocr, a.timeout)
        if a.burst:
            run("burst (all at t0, 1 worker)", a.docs, 0, ctx, a.fake_ocr, a.timeout)
    finally:
        for p in reversed(procs):
            p.terminate()
        for p in procs:
            try:
                p.wait(10)
            except subprocess.TimeoutExpired:
                p.kill()
        subprocess.run([*COMPOSE, "down", "-v"], check=False)


if __name__ == "__main__":
    main()
