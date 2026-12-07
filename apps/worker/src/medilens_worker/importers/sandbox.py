"""SEC-AR-09: digital-record parsers run in a throwaway child process, never in the worker.

The child gets only the scanned bytes on stdin (no path/URL/credentials), a minimal environment,
rlimits (address space, CPU, open files, file size 0 = cannot write files) and a wall-clock kill.
It returns JSON on a private fd. Linux only (rlimits). No network isolation here: stdlib cannot
do it; the worker subnet has no NAT/IGW (SEC-AR-03). See ADR 0015. Content is never logged.
"""

from __future__ import annotations

import contextlib
import errno
import importlib
import json
import os
import resource
import subprocess
import sys
from dataclasses import asdict, dataclass

from medilens_worker.pipeline.state import NonRetryable

LIMIT_EXCEEDED = "import_limit_exceeded"  # killed by a cap, timeout or oversized output
FAILED = "import_failed"  # child crashed or broke the protocol
MAX_OUT = 8 * 1024 * 1024  # shortcut: whole result held in memory; stream if outputs grow


@dataclass(frozen=True)
class Limits:
    mem_bytes: int = 1024 * 1024**2  # RLIMIT_AS; headroom for interpreter + pypdf/jsonschema
    cpu_s: int = 20
    nofile: int = 16
    fsize: int = 0  # 0 = any file write fails
    wall_s: float = 30.0


class SandboxFailed(NonRetryable):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def _rejections() -> dict[str, type[NonRetryable]]:
    from medilens_worker.importers.docx import DocxRejected  # noqa: PLC0415
    from medilens_worker.importers.fhir import FhirRejected  # noqa: PLC0415
    from medilens_worker.intake.validate import Rejected  # noqa: PLC0415

    return {c.__name__: c for c in (DocxRejected, FhirRejected, Rejected, SandboxFailed)}


def _apply(
    limits: Limits,
) -> None:  # first statement of the child's _main (preexec_fn is unsafe in a threaded parent)
    for res, val in (
        (resource.RLIMIT_AS, limits.mem_bytes),
        (resource.RLIMIT_CPU, limits.cpu_s),
        (resource.RLIMIT_NOFILE, limits.nofile),
        (resource.RLIMIT_FSIZE, limits.fsize),
        (resource.RLIMIT_CORE, 0),
    ):
        resource.setrlimit(res, (val, val))


def run_sandboxed(target: str, data: bytes, limits: Limits = Limits()) -> object:  # noqa: B008
    """Call `module:function(data)` in a child; return its JSON-serialisable result.

    `target` is chosen by worker code, never by the document."""
    env = {"PYTHONPATH": os.pathsep.join(p for p in sys.path if p), "PYTHONHASHSEED": "0"}
    proc = subprocess.Popen(  # noqa: S603
        [
            sys.executable,
            "-s",
            "-m",
            "medilens_worker.importers.sandbox",
            target,
            json.dumps(asdict(limits)),
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,  # child stderr may echo content; drop it
        env=env,
        close_fds=True,
    )
    try:
        out, _ = proc.communicate(data, timeout=limits.wall_s)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.communicate()
        raise SandboxFailed(LIMIT_EXCEEDED) from None
    except BrokenPipeError:  # child died before reading all input
        proc.kill()
        proc.wait()
        raise SandboxFailed(FAILED) from None
    if len(out) > MAX_OUT:
        raise SandboxFailed(LIMIT_EXCEEDED)
    if proc.returncode != 0:  # signal (SIGKILL/SIGXCPU/SIGSEGV...) or hard crash
        raise SandboxFailed(LIMIT_EXCEEDED if proc.returncode < 0 else FAILED)
    try:
        msg = json.loads(out)
    except ValueError:
        raise SandboxFailed(FAILED) from None
    if "rejected" in msg:
        cls, reason = msg["rejected"]
        raise _rejections().get(cls, SandboxFailed)(reason)
    return msg["ok"]


def _main(target: str, limits: Limits) -> None:
    _apply(limits)  # before stdin or the parser import
    out = os.fdopen(os.dup(1), "wb")
    os.dup2(2, 1)  # stray prints/logs from parsers never reach the result channel
    sys.stdout = sys.stderr
    data = sys.stdin.buffer.read()
    mod, fn = target.split(":")
    try:
        msg: dict = {"ok": getattr(importlib.import_module(mod), fn)(data)}
    except MemoryError:
        msg = {"rejected": ["SandboxFailed", LIMIT_EXCEEDED]}
    except NonRetryable as exc:
        msg = {"rejected": [type(exc).__name__, exc.reason]}
    except OSError as exc:  # Python ignores SIGXFSZ, so the fsize cap surfaces as EFBIG
        msg = {
            "rejected": ["SandboxFailed", LIMIT_EXCEEDED if exc.errno == errno.EFBIG else FAILED]
        }
    except Exception:  # noqa: BLE001  # reason only; the message may quote content
        msg = {"rejected": ["SandboxFailed", FAILED]}
    out.write(json.dumps(msg).encode())
    out.flush()


# child-side entry points: bytes in, plain data out -----------------------------------------

_ME = "medilens_worker.importers.sandbox"


def _pdf(data: bytes) -> dict:
    from medilens_worker.importers import pdf_text  # noqa: PLC0415

    metrics: list[dict] = []
    pdf_text.emit_metrics = lambda **m: metrics.append(m)  # re-emitted by the parent
    return {"pages": pdf_text.extract_text_layer(data), "metrics": metrics}


def _docx(data: bytes) -> list[str]:
    from medilens_worker.importers.docx import extract_docx_text  # noqa: PLC0415

    return extract_docx_text(data)


def _fhir(data: bytes) -> dict:
    from medilens_worker.importers.fhir import map_fhir_bundle  # noqa: PLC0415

    return asdict(map_fhir_bundle(data, ""))  # document_id never enters the sandbox


# parent-side API used by intake/digital.py -------------------------------------------------


def extract_text_layer(data: bytes, limits: Limits = Limits()) -> list[str] | None:  # noqa: B008
    from medilens_worker.metrics import emit_metrics  # noqa: PLC0415

    res = run_sandboxed(f"{_ME}:_pdf", data, limits)
    for m in res["metrics"]:  # type: ignore[index]
        emit_metrics(**m)
    return res["pages"]  # type: ignore[index]


def extract_docx_text(data: bytes, limits: Limits = Limits()) -> list[str]:  # noqa: B008
    return run_sandboxed(f"{_ME}:_docx", data, limits)  # type: ignore[return-value]


def map_fhir_bundle(data: bytes, document_id: str, limits: Limits = Limits()):  # noqa: ANN201, B008
    from medilens_worker.extraction.service import ExtractionRun  # noqa: PLC0415

    run = run_sandboxed(f"{_ME}:_fhir", data, limits)
    return ExtractionRun(**{**run, "document_id": document_id})  # type: ignore[arg-type]


if __name__ == "__main__":
    with contextlib.suppress(BrokenPipeError):
        _main(sys.argv[1], Limits(**json.loads(sys.argv[2])))
