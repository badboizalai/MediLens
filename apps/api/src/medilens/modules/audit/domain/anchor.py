"""Daily audit-chain head anchor (SEC-AR-05): kept outside the DB so a re-chained tail is caught."""

from dataclasses import dataclass
from datetime import date
from typing import Protocol


@dataclass(frozen=True)
class Anchor:
    day: date
    seq: int
    head_hash: str


class AnchorStore(Protocol):
    def latest(self) -> Anchor | None:
        """The anchor with the newest day, or None when none was written yet."""
        ...

    def put_if_absent(self, anchor: Anchor) -> bool:
        """Write the anchor for its day; False when that day is already anchored (never overwrite)."""
        ...
