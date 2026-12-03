"""BR-044: conflicting sources, record > image_derived > patient_reported, never dropped."""

from uuid import UUID, uuid4

from medilens.modules.clinical.domain.models import FindingView, merge_sources

from .conftest import ONCOLOGY, Env, leaf


def fv(region: str, side: str | None, source: str, label: str = "x") -> FindingView:
    return FindingView(uuid4(), region, side, None, None, False, None, None, label, source)


def by_id(views: list[FindingView]) -> dict[UUID, FindingView]:
    return {v.id: v for v in views}


def test_record_beats_patient_reported_br044_example() -> None:
    rec = fv("kidney_r", "right", "record", "synthetic stone")
    pat = fv("kidney_l", "left", "patient_reported", "đau thận trái")
    got = by_id(merge_sources([pat, rec]))
    assert len(got) == 2  # the loser is kept, never dropped
    assert got[rec.id].conflict == "preferred" and got[rec.id].conflicts_with == (pat.id,)
    assert got[pat.id].conflict == "superseded" and got[pat.id].conflicts_with == (rec.id,)


def test_image_derived_beats_patient_reported() -> None:
    img = fv("lung_left_upper", "left", "image_derived")
    pat = fv("lung_right_upper", "right", "patient_reported")
    got = by_id(merge_sources([img, pat]))
    assert got[img.id].conflict == "preferred"
    assert got[pat.id].conflict == "superseded"


def test_same_source_conflict_keeps_both_and_warns() -> None:
    a = fv("kidney_r", "right", "record", "Synthetic Cyst")
    b = fv("kidney_l", "left", "record", "synthetic  cyst")
    got = by_id(merge_sources([a, b]))
    assert got[a.id].conflict == got[b.id].conflict == "unresolved"
    assert got[a.id].conflicts_with == (b.id,)


def test_no_conflict_unchanged() -> None:
    views = [
        fv("kidney_r", "right", "record", "stone"),
        fv("kidney_l", "left", "record", "cyst"),  # bilateral, different findings
        fv("kidney_r", "right", "patient_reported"),  # agrees with the record
        fv("liver", None, "patient_reported"),
    ]
    assert merge_sources(views) == views


def test_api_exposes_mismatch(env: Env) -> None:
    raw = {
        **ONCOLOGY,
        "primary": {
            **ONCOLOGY["primary"],
            "laterality": "right",
            "region": {"region_code": "kidney_r", "confidence": 0.9},
        },
        "metastases": [],
    }
    raw["primary"]["histology"] = leaf("synthetic carcinoma")
    env.run(raw)
    assert env.confirm() == 204
    r = env.client.post(
        f"/v1/profiles/{env.alice_profile}/reported-findings", json={"text": "đau thận trái"}
    )
    assert r.status_code == 201, r.text
    got = env.client.get(f"/v1/profiles/{env.alice_profile}/findings").json()["findings"]
    flags = {f["source"]: (f["region_code"], f["conflict"], f["conflicts_with"]) for f in got}
    ids = {f["source"]: f["id"] for f in got}
    assert flags == {
        "record": ("kidney_r", "preferred", [ids["patient_reported"]]),
        "patient_reported": ("kidney_l", "superseded", [ids["record"]]),
    }
