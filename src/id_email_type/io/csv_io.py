"""CSV reading and writing."""

from __future__ import annotations

import csv
from collections.abc import Sequence
from pathlib import Path

__all__ = ["read", "write"]

# utf-8-sig on read strips a BOM if Excel put one there; on write it adds one
# back, so the output opens cleanly in Excel instead of mangling accents.
_ENCODING = "utf-8-sig"


def read(path: Path) -> tuple[list[str], list[list[str]]]:
    """Return ``(headers, rows)``. An empty file yields ``([], [])``."""
    with path.open(newline="", encoding=_ENCODING) as handle:
        rows = list(csv.reader(handle))

    if not rows:
        return [], []

    headers = [cell.strip() for cell in rows[0]]
    return headers, rows[1:]


def write(path: Path, headers: Sequence[str], rows: Sequence[Sequence[object]]) -> None:
    """Write ``headers`` + ``rows``, padding short rows to the header width."""
    width = len(headers)
    with path.open("w", newline="", encoding=_ENCODING) as handle:
        writer = csv.writer(handle)
        writer.writerow(headers)
        for row in rows:
            padded = list(row) + [""] * (width - len(row))
            writer.writerow(["" if cell is None else cell for cell in padded])
