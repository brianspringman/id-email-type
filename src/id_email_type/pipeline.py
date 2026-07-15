"""Read a file, classify its emails, write the result."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from .addresses import parse_address, split_cell
from .classifier import EmailType, classify
from .columns import EmailColumnNotFound, detect_email_column
from .io import CSV_SUFFIXES, csv_io, read_table, suffix_of, xlsx_io

__all__ = ["EMAIL_TYPE_COLUMN", "Summary", "classify_file", "default_output_path"]

EMAIL_TYPE_COLUMN = "email_type"


@dataclass
class Summary:
    """What the run did."""

    input_rows: int = 0
    output_rows: int = 0
    duplicates_removed: int = 0
    email_column: str = ""
    output_path: Path | None = None
    counts: Counter = field(default_factory=Counter)

    @property
    def rows_added(self) -> int:
        return self.output_rows - self.input_rows


def default_output_path(input_path: Path) -> Path:
    """``foo.csv`` -> ``foo.classified.csv``."""
    return input_path.with_name(f"{input_path.stem}.classified{input_path.suffix.lower()}")


def _resolve_email_column(
    headers: Sequence[str], rows: Sequence[Sequence[object]], requested: str | None
) -> int:
    """Find the email column, honouring an explicit --email-column if given."""
    if requested is None:
        return detect_email_column(headers, rows)

    wanted = requested.strip().lower()
    for index, header in enumerate(headers):
        if str(header).strip().lower() == wanted:
            return index

    available = ", ".join(repr(str(h)) for h in headers)
    raise EmailColumnNotFound(f"No column named {requested!r}. Columns found: {available}")


def _resolve_type_column(headers: Sequence[str]) -> tuple[int, list[str]]:
    """Where `email_type` goes, and the resulting header row.

    Re-running on an already-classified file overwrites the existing column
    rather than appending a second one, so runs are idempotent.
    """
    for index, header in enumerate(headers):
        if str(header).strip().lower() == EMAIL_TYPE_COLUMN:
            return index, list(headers)
    return len(headers), [*headers, EMAIL_TYPE_COLUMN]


def _group_row(cell: object) -> tuple[list[tuple[object, EmailType]], int]:
    """Expand one cell into its ``(value, type)`` pairs, plus a duplicate count.

    A cell with no usable address yields exactly one pair: the original value,
    typed `unknown`. The row survives -- it just doesn't get a verdict.
    """
    text = "" if cell is None else str(cell)

    seen: set[str] = set()
    pairs: list[tuple[object, EmailType]] = []
    duplicates = 0

    for token in split_cell(text):
        parsed = parse_address(token)
        if parsed is None:
            continue
        normalized = f"{parsed[0]}@{parsed[1]}"
        if normalized in seen:
            duplicates += 1
            continue
        seen.add(normalized)
        pairs.append((token, classify(token)))

    if not pairs:
        return [(cell, EmailType.UNKNOWN)], duplicates
    return pairs, duplicates


def classify_file(
    input_path: Path,
    output_path: Path | None = None,
    sheet: str | None = None,
    email_column: str | None = None,
    in_place: bool = False,
) -> Summary:
    """Classify ``input_path``, writing to ``output_path``.

    Never modifies the source unless ``in_place`` is set.
    """
    input_path = Path(input_path)
    if not input_path.is_file():
        raise FileNotFoundError(f"No such file: {input_path}")

    suffix = suffix_of(input_path)
    headers, rows = read_table(input_path, sheet)

    if not headers:
        raise EmailColumnNotFound(f"{input_path.name} has no header row -- nothing to classify.")

    email_index = _resolve_email_column(headers, rows, email_column)
    type_index, out_headers = _resolve_type_column(headers)

    groups: list[list[tuple[object, EmailType]]] = []
    summary = Summary(
        input_rows=len(rows),
        email_column=str(headers[email_index]),
        counts=Counter(),
    )

    for row in rows:
        cell = row[email_index] if email_index < len(row) else None
        pairs, duplicates = _group_row(cell)
        summary.duplicates_removed += duplicates
        summary.counts.update(email_type for _, email_type in pairs)
        groups.append(pairs)

    summary.output_rows = sum(len(group) for group in groups)

    if in_place:
        destination = input_path
    elif output_path is not None:
        destination = Path(output_path)
    else:
        destination = default_output_path(input_path)
    summary.output_path = destination

    if suffix in CSV_SUFFIXES:
        width = max(len(out_headers), type_index + 1)
        expanded = []
        for row, group in zip(rows, groups, strict=True):
            base = list(row) + [""] * (width - len(row))
            for value, email_type in group:
                new_row = list(base)
                new_row[email_index] = "" if value is None else value
                new_row[type_index] = email_type.value
                expanded.append(new_row)
        csv_io.write(destination, out_headers, expanded)
    else:
        payload = [[(value, email_type.value) for value, email_type in group] for group in groups]
        xlsx_io.write(input_path, destination, sheet, payload, email_index, type_index)

    return summary
