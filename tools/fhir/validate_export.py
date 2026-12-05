"""R10-11: build synthetic FHIR export bundles and run the official HL7 validator in Docker.

Usage: uv run python tools/fhir/validate_export.py [--tx n/a] [--jar PATH]
The jar is downloaded to a scratch dir outside the repo (never committed). Synthetic data only.
"""

import argparse
import json
import subprocess
import tempfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

from medilens.modules.clinical.application.fhir_export import (
    ExportCondition,
    ExportPatient,
    build_bundle,
)
from medilens.modules.clinical.domain.models import ObservationView

VALIDATOR_VERSION = "7.0.9"  # pinned: the version the 2026-12 report measured
JAR_URL = f"https://github.com/hapifhir/org.hl7.fhir.core/releases/download/{VALIDATOR_VERSION}/validator_cli.jar"
AT = datetime(2026, 3, 1, tzinfo=timezone.utc)
NS = UUID("00000000-0000-4000-8000-000000000000")


def _cond(
    n: int, label: str, status: str | None, stage: str | None, sites: tuple
) -> ExportCondition:
    return ExportCondition(UUID(int=n), label, status, "mild", stage, "record", AT, sites)


def _obs(n: int, name: str, value: str, unit: str | None, loinc: str | None) -> ObservationView:
    return ObservationView(UUID(int=n), name, value, unit, loinc, 50.0, 70.0, AT, None)


def bundles() -> dict[str, dict]:
    pat = ExportPatient(1970, "female")
    unit = {
        "dental": ([_cond(1, "synthetic caries", None, None, (("tooth_16", "right"),))], []),
        "cardiology": (
            [_cond(2, "synthetic cardiomyopathy", None, None, (("heart", None),))],
            [_obs(3, "LVEF", "55", "%", "10230-1"), _obs(4, "Rhythm", "sinus", None, None)],
        ),
        "oncology": (
            [
                _cond(5, "synthetic carcinoma", "confirmed", "II", (("lung_left_upper", "left"),)),
                _cond(6, "metastasis: liver", "suspected", None, (("liver", None),)),
            ],
            [],
        ),
        "empty": ([], []),
    }
    return {k: build_bundle(UUID(int=99), pat, c, o, NS) for k, (c, o) in unit.items()}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--tx", default=None, help="terminology server, e.g. n/a (default: validator's)"
    )
    ap.add_argument(
        "--jar", default=str(Path(tempfile.gettempdir()) / "fhir-validator" / "validator_cli.jar")
    )
    a = ap.parse_args()
    jar = Path(a.jar)
    if not jar.exists():
        jar.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(JAR_URL, jar)  # noqa: S310 - fixed https URL
    out = jar.parent / "bundles"
    out.mkdir(exist_ok=True)
    rc = 0
    for name, b in bundles().items():
        (out / f"{name}.json").write_text(json.dumps(b, indent=2))
        cmd = [
            "docker", "run", "--rm", "-v", f"{jar.parent}:/data", "eclipse-temurin:21-jre",
            "java", "-jar", "/data/validator_cli.jar", f"/data/bundles/{name}.json",
            "-version", "4.0.1",
        ]  # fmt: skip
        if a.tx:
            cmd += ["-tx", a.tx]
        print(f"== {name}", flush=True)
        # list argv, no shell; --tx/--jar come from the local dev's own CLI (no trust boundary)
        rc |= subprocess.run(cmd, check=False).returncode  # noqa: S603  # nosemgrep: python.lang.security.audit.dangerous-subprocess-use-tainted-env-args.dangerous-subprocess-use-tainted-env-args
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
