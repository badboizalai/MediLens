"""Projection of a confirmed extraction into clinical facts. Pure: no framework types.

Rules: the user's edit wins over the model value; no region_code means a condition without a
body finding (never guess); is_metastasis only for metastases[] entries not stated as suspected;
no ICD-10 codes are written (LIC-002).
"""

import copy
import re
import unicodedata
from dataclasses import dataclass, field, replace
from datetime import date, datetime
from typing import Any, Final, Protocol
from uuid import UUID

from medilens.core.errors import NotFound

_REGION = re.compile(r"^[a-z][a-z0-9_]*$")
_LOINC = re.compile(r"^\d{1,7}-\d$")
_RANGE = re.compile(r"^\s*(-?\d+(?:\.\d+)?)\s*[-–]\s*(-?\d+(?:\.\d+)?)\s*$")
_TOKEN = re.compile(r"[^.\[\]]+|\[\d+\]")


# shortcut: minimal copy of the ai-gateway guardrails emergency list (BR-041); apps share no code,
# move to a shared package when a third consumer needs it. Matched on diacritic-free text.
EMERGENCY = re.compile(
    r"dau nguc|kho tho|khong tho duoc|ngat xiu|bat tinh|co giat|dot quy|meo mieng|"
    r"yeu (nua nguoi|liet)|chay mau (nhieu|khong cam)|(non|ho) ra mau|"
    r"chest (pain|tightness)|short(ness)? of breath|(can ?not|can't|cant|trouble|difficulty) breath|"
    r"heart attack|severe bleeding|unconscious|seizure|having a stroke"
)


def norm(text: str) -> str:
    """Lowercase, strip diacritics (incl. d-stroke), collapse whitespace."""
    t = unicodedata.normalize("NFKD", text.replace("đ", "d").replace("Đ", "D").lower())
    return re.sub(r"\s+", " ", "".join(c for c in t if not unicodedata.combining(c))).strip()


@dataclass(frozen=True)
class ReportResult:
    emergency: bool
    condition_id: UUID | None = None
    region_code: str | None = None
    laterality: str | None = None


class ProfileNotFound(NotFound):
    """Also used for other users' profiles: existence is never leaked."""

    def __init__(self) -> None:
        super().__init__("Resource not found.")


@dataclass(frozen=True)
class Finding:
    region_code: str
    laterality: str | None
    size_mm: float | None
    is_metastasis: bool


@dataclass(frozen=True)
class ConditionDraft:
    label: str
    unit_code: str
    severity: str | None = None
    status: str | None = None
    stage: str | None = None
    finding: Finding | None = None


@dataclass(frozen=True)
class ObservationDraft:
    name: str
    value: str | None
    unit: str | None
    loinc_code: str | None
    ref_low: float | None
    ref_high: float | None


@dataclass(frozen=True)
class Projection:
    unit_code: str
    encounter_date: date | None
    facility: str | None
    department: str | None
    conditions: list[ConditionDraft] = field(default_factory=list)
    observations: list[ObservationDraft] = field(default_factory=list)


@dataclass(frozen=True)
class FindingView:
    id: UUID
    region_code: str
    laterality: str | None
    severity: str | None
    unit_code: str | None
    is_metastasis: bool
    observed_at: datetime | None
    document_id: UUID | None
    label: str | None
    source: str
    conflict: str | None = None  # BR-044: "preferred" | "superseded" | "unresolved"
    conflicts_with: tuple[UUID, ...] = ()


# BR-044: lower rank wins. Unknown sources rank last.
_PRECEDENCE = {"record": 0, "image_derived": 1, "patient_reported": 2}
# shortcut: family = region_code minus its side token (kidney_r -> kidney); teeth, heart chambers
# and parent/child regions are not compared. Use the region tree when those conflicts matter.
_SIDE_TOKEN = re.compile(r"_(?:l|r|left|right)(?=_|$)")


def _family(v: FindingView) -> str:
    return _SIDE_TOKEN.sub("", v.region_code)


def merge_sources(views: list[FindingView]) -> list[FindingView]:
    """BR-044: flag findings whose sources disagree; the higher-precedence one is preferred.
    Nothing is dropped (safety): losers stay, marked superseded; equal precedence is never
    decided arbitrarily, both are marked unresolved. Order and non-conflicting items unchanged.

    Patient text has no codes, so across sources the organ is the only comparable signal: two
    sources disagree when neither names a place the other names for that organ. Within one
    source the label must also match (bilateral findings of one record are not a conflict)."""
    places: dict[tuple[str, str], set[tuple[str, str | None]]] = {}
    for v in views:
        places.setdefault((v.source, _family(v)), set()).add((v.region_code, v.laterality))

    def disagree(a: FindingView, b: FindingView) -> bool:
        pa, pb, fam = (a.region_code, a.laterality), (b.region_code, b.laterality), _family(a)
        if pa == pb or fam != _family(b):
            return False
        if a.source == b.source:
            return norm(a.label or "") == norm(b.label or "")
        return pa not in places[(b.source, fam)] and pb not in places[(a.source, fam)]

    rank = {v.id: _PRECEDENCE.get(v.source, len(_PRECEDENCE)) for v in views}
    out = []
    for v in views:
        others = [o for o in views if o.id != v.id and disagree(v, o)]
        if not others:
            out.append(v)
            continue
        best = min(rank[o.id] for o in others)
        flag = (
            "superseded"
            if best < rank[v.id]
            else "unresolved"
            if best == rank[v.id]
            else "preferred"
        )
        out.append(replace(v, conflict=flag, conflicts_with=tuple(o.id for o in others)))
    return out


CT_DISCLAIMER_KEY: Final = "ct_illustration_not_radiology_read"  # HZ-028: on every CT response


@dataclass(frozen=True)
class CtFindingView:
    region_code: str
    laterality: str | None
    label: str | None
    document_id: UUID  # the confirmed radiology-report document
    mesh_ref: str | None  # None: draw on the template region (CS-072), never a guessed place
    source: str = "image_derived"


def link_ct_findings(
    reports: list[tuple[UUID, dict[str, Any], dict[str, str]]], mesh_regions: frozenset[str]
) -> tuple[list[CtFindingView], list[str]]:
    """Confirmed CT report runs -> (drawable findings, resected region codes).

    BR-042: the place is the region_code the report text names, never anything from voxels.
    "absent" is not drawn; "resected" marks the organ, and the mesh never draws it (CS-017)."""
    found: list[CtFindingView] = []
    resected: set[str] = set()
    for doc_id, raw, overrides in reports:
        if not isinstance(raw.get("findings"), list):
            continue  # not a CT report
        raw = copy.deepcopy(raw)
        for path, v in overrides.items():
            _set(raw, path, v)
        for f in raw["findings"]:
            code = (f.get("region") or {}).get("region_code")
            if f.get("provenance") != "report" or not isinstance(code, str):
                continue
            if not _REGION.match(code):
                continue
            if f.get("assertion") == "resected":
                resected.add(code)
            elif f.get("assertion") == "present":
                found.append(
                    CtFindingView(
                        code, f.get("laterality"), _str(_val(f.get("text"))), doc_id, code
                    )
                )
    drawable = mesh_regions - resected
    views = [
        replace(v, mesh_ref=v.region_code if v.region_code in drawable else None) for v in found
    ]
    return views, sorted(resected)


@dataclass(frozen=True)
class ObservationView:
    id: UUID
    name: str
    value: str | None
    unit: str | None
    loinc_code: str | None
    ref_low: float | None
    ref_high: float | None
    observed_at: datetime | None
    document_id: UUID | None


class ClinicalRepository(Protocol):
    def resolve(self, subject: str) -> UUID | None:
        """The caller's user id; binds the transaction's RLS scope to their profiles."""

    def owns(self, user_id: UUID, profile_id: UUID) -> bool: ...

    def load_run(self, run_id: UUID) -> tuple[UUID, dict[str, Any], dict[str, str]] | None:
        """(profile_id, raw_output, {field_path: user_value})."""

    def add_reported(
        self,
        profile_id: UUID,
        label: str,
        region_code: str | None,
        laterality: str | None,
        observed_at: datetime | None,
    ) -> UUID: ...

    def replace(self, run_id: UUID, profile_id: UUID, projection: Projection) -> None: ...
    def findings(self, profile_id: UUID, after: UUID | None, limit: int) -> list[FindingView]: ...
    def observations(self, profile_id: UUID, limit: int) -> list[ObservationView]: ...
    def ct_reports(
        self, profile_id: UUID, report_id: UUID | None
    ) -> list[tuple[UUID, dict[str, Any], dict[str, str]]]:
        """Confirmed runs as (document_id, raw_output, {field_path: user_value})."""

    def mesh_regions(self, profile_id: UUID, series_id: UUID) -> frozenset[str]:
        """Region codes of the confirmed, segmentation-made mesh of that CT series; else empty."""


def _set(root: Any, path: str, value: str) -> None:
    node = root
    try:
        for t in _TOKEN.findall(path):
            node = node[int(t[1:-1])] if t[0] == "[" else node[t]
        if isinstance(node, dict) and "source" in node:
            node["value"] = value
    except (KeyError, IndexError, TypeError):
        pass  # stale path: ignore rather than fail the confirm


def _val(node: Any) -> Any:
    return node.get("value") if isinstance(node, dict) else None


def _num(v: Any) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _str(v: Any) -> str | None:
    return None if v is None or str(v).strip() == "" else str(v).strip()


def _date(v: Any) -> date | None:
    try:
        return date.fromisoformat(v)
    except (TypeError, ValueError):
        return None


def _finding(
    item: dict[str, Any], laterality: str | None, size: float | None, meta: bool
) -> Finding | None:
    code = (item.get("region") or {}).get("region_code")
    if isinstance(code, str) and _REGION.match(code):
        return Finding(code, laterality, size, meta)
    return None  # unmapped: kept as a condition only


def project(raw: dict[str, Any], overrides: dict[str, str]) -> Projection | None:
    """None when the result is not a known Unit. `raw` is mutated: pass a copy."""
    for path, v in overrides.items():
        _set(raw, path, v)
    enc = raw.get("encounter") or {}
    conds: list[ConditionDraft] = []
    obs: list[ObservationDraft] = []
    if "teeth" in raw:
        unit = "dental"
        for t in raw["teeth"]:
            fdi, kind = _str(_val(t.get("fdi"))), t.get("condition")
            if fdi and kind:
                conds.append(
                    ConditionDraft(
                        f"{kind} (FDI {fdi})",
                        unit,
                        severity=t.get("severity"),
                        finding=_finding(t, None, None, False),
                    )
                )
    elif "diagnoses" in raw:
        unit = "cardiology"
        for d in raw["diagnoses"]:
            text = _str(_val(d.get("text")))
            if text:
                lat = d.get("laterality")
                conds.append(
                    ConditionDraft(
                        text,
                        unit,
                        severity=d.get("severity"),
                        finding=_finding(d, lat, None, False),
                    )
                )
        for o in raw.get("observations", []):
            name = _str(_val(o.get("name")))
            if not name:
                continue
            rng = _RANGE.match(_str(_val(o.get("reference_range"))) or "")
            loinc = o.get("loinc_hint")
            obs.append(
                ObservationDraft(
                    name,
                    _str(_val(o.get("value"))),
                    _str((o.get("value") or {}).get("unit")),
                    loinc if isinstance(loinc, str) and _LOINC.match(loinc) else None,
                    float(rng[1]) if rng else None,
                    float(rng[2]) if rng else None,
                )
            )
    elif "primary" in raw:
        unit = "oncology"
        p = raw["primary"]
        label = _str(_val(p.get("histology"))) or _str(_val(p.get("site")))
        if label:
            conds.append(
                ConditionDraft(
                    label,
                    unit,
                    stage=_str(_val((raw.get("tnm") or {}).get("stage"))),
                    finding=_finding(p, p.get("laterality"), _num(_val(p.get("size_mm"))), False),
                )
            )
        for m in raw.get("metastases", []):
            site = _str(_val(m.get("site")))
            if site:
                stated = m.get("stated_as")
                conds.append(
                    ConditionDraft(
                        f"metastasis: {site}",
                        unit,
                        status=stated,
                        finding=_finding(m, None, None, stated != "suspected"),
                    )
                )
    else:
        return None
    return Projection(
        unit,
        _date(_val(enc.get("date"))),
        _str(_val(enc.get("facility"))),
        _str(_val(enc.get("department"))),
        conds,
        obs,
    )
