"""Parse the append-only episode exclusion ledger.

Raw episode summaries are immutable.  A host interruption can become provable only
after reboot, so the ledger is also the audit-safe place to classify a previously
written outcome row as externally interrupted without rewriting or rerunning it.
"""
from __future__ import annotations

from dataclasses import dataclass
import pathlib

from rcn.schema import INVALID_REASONS


@dataclass(frozen=True)
class Exclusion:
    timestamp: str
    run_id: str
    rule: str
    author: str
    note: str


def read_exclusions(path: pathlib.Path) -> dict[str, Exclusion]:
    """Return exclusions keyed by run ID, rejecting malformed or duplicate entries."""
    if not path.exists():
        return {}
    records: dict[str, Exclusion] = {}
    for line_number, raw in enumerate(path.read_text().splitlines(), 1):
        if not raw.strip() or raw.startswith("#"):
            continue
        parts = [part.strip() for part in raw.split("|", 4)]
        if len(parts) != 5 or any(not part for part in parts[:4]):
            raise ValueError(f"{path}:{line_number}: malformed exclusion entry")
        record = Exclusion(*parts)
        if record.rule not in INVALID_REASONS:
            raise ValueError(
                f"{path}:{line_number}: unknown exclusion rule {record.rule!r}"
            )
        if record.run_id in records:
            raise ValueError(f"{path}:{line_number}: duplicate run_id {record.run_id}")
        records[record.run_id] = record
    return records
