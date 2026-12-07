"""SEC-AR-09: digital importers run in an rlimited child fed only the scanned bytes.
Hostile parsers live in this module and are named by `module:function`. Synthetic data only."""

import json
import os
import sys
import time
from dataclasses import replace
from pathlib import Path

import pytest
from medilens_worker.importers import sandbox
from medilens_worker.importers.docx import DocxRejected, extract_docx_text
from medilens_worker.importers.fhir import map_fhir_bundle as in_process_fhir
from medilens_worker.importers.sandbox import (
    FAILED,
    LIMIT_EXCEEDED,
    Limits,
    SandboxFailed,
    run_sandboxed,
)

sys.path.insert(0, str(Path(__file__).parent))  # sibling test helpers
FIXTURES = Path(__file__).parent / "fixtures"
# small caps keep the suite fast and RAM-light (child dies at 1 GiB of address space at most)
FAST = Limits(cpu_s=2, wall_s=5.0)
ME = __name__


# --- hostile "parsers" (run in the child) ---
def hog(_d: bytes) -> int:
    return len(bytearray(600 * 1024**2))  # > the 384 MiB cap, small enough unsandboxed


def report_rlimits(_d: bytes) -> list:
    import resource  # noqa: PLC0415

    return [resource.getrlimit(r)[0] for r in (resource.RLIMIT_FSIZE, resource.RLIMIT_AS)]


def spin(_d: bytes) -> None:
    while True:
        pass


def sleep(_d: bytes) -> None:
    time.sleep(60)


def write_file(d: bytes) -> str:  # input is an absolute path: a failed open cannot mimic the cap
    with open(d.decode(), "wb") as f:  # noqa: PTH123
        f.write(b"x" * 4096)
        f.flush()
    return "wrote"


def read_env(_d: bytes) -> list[str]:
    return sorted(k for k in os.environ if k not in ("PYTHONPATH", "PYTHONHASHSEED", "LC_CTYPE"))


def echo(d: bytes) -> int:
    print("stray stdout from a parser")
    return len(d)


def crash(_d: bytes) -> None:
    raise ValueError("Nguyen Van Test has diabetes")  # must never surface


def many_files(_d: bytes) -> int:
    return len([open(os.devnull) for _ in range(100)])  # noqa: SIM115, PTH123


def test_memory_hog_is_stopped():
    with pytest.raises(SandboxFailed) as e:
        run_sandboxed(f"{ME}:hog", b"", replace(FAST, mem_bytes=384 * 1024**2))
    assert e.value.reason == LIMIT_EXCEEDED


def test_cpu_loop_is_stopped():
    with pytest.raises(SandboxFailed) as e:
        run_sandboxed(f"{ME}:spin", b"", replace(FAST, cpu_s=1))
    assert e.value.reason == LIMIT_EXCEEDED


def test_wall_clock_kills_a_sleeping_child():
    t0 = time.monotonic()
    with pytest.raises(SandboxFailed) as e:
        run_sandboxed(f"{ME}:sleep", b"", replace(FAST, wall_s=0.5, cpu_s=30))
    assert e.value.reason == LIMIT_EXCEEDED
    assert time.monotonic() - t0 < 5


def test_child_cannot_write_files(tmp_path):
    probe = tmp_path / "probe.bin"
    with pytest.raises(SandboxFailed) as e:
        run_sandboxed(f"{ME}:write_file", str(probe).encode(), FAST)
    assert e.value.reason == LIMIT_EXCEEDED  # SIGXFSZ, not an import/open failure
    assert not probe.exists() or probe.stat().st_size == 0


def test_open_file_cap():
    with pytest.raises(SandboxFailed) as e:
        run_sandboxed(f"{ME}:many_files", b"", replace(FAST, nofile=16))
    assert e.value.reason == FAILED


def test_child_sees_no_secrets(monkeypatch):
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "synthetic-secret")
    monkeypatch.setenv("DATABASE_URL", "postgres://synthetic")
    assert run_sandboxed(f"{ME}:read_env", b"", FAST) == []


def test_result_channel_survives_stray_output_and_data_arrives():
    assert run_sandboxed(f"{ME}:echo", b"abc", FAST) == 3


def test_crash_reason_has_no_content():
    with pytest.raises(SandboxFailed) as e:
        run_sandboxed(f"{ME}:crash", b"", FAST)
    assert e.value.reason == FAILED
    assert "diabetes" not in repr(e.value) + str(e.value)


# --- happy paths and rejection mapping through the real importers ---
def test_fhir_matches_in_process_result():
    data = (FIXTURES / "fhir/cardiology-collection.json").read_bytes()
    assert sandbox.map_fhir_bundle(data, "doc-1").result == in_process_fhir(data, "doc-1").result
    assert sandbox.map_fhir_bundle(data, "doc-1").document_id == "doc-1"


def test_docx_and_rejection_class_survive():
    from test_importers_docx import _docx  # noqa: PLC0415

    data = _docx()
    assert sandbox.extract_docx_text(data) == extract_docx_text(data)
    with pytest.raises(DocxRejected) as e:
        sandbox.extract_docx_text(b"PK\x03\x04 not a docx")
    assert isinstance(e.value.reason, str)


def test_pdf_matches_in_process_and_json_safe():
    from medilens_worker.importers.pdf_text import extract_text_layer  # noqa: PLC0415
    from test_digital_import import make_pdf  # noqa: PLC0415

    data = make_pdf(["Ket luan: binh thuong, khong co bat thuong nao"] * 2)
    got = sandbox.extract_text_layer(data)
    assert got == extract_text_layer(data)
    json.dumps(got)


def test_child_applies_its_own_rlimits():
    lim = replace(FAST, mem_bytes=700 * 1024**2, fsize=0)
    assert run_sandboxed(f"{ME}:report_rlimits", b"", lim) == [0, 700 * 1024**2]
