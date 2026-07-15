"""File-format dispatch. Suffix picks the backend."""

from __future__ import annotations

from pathlib import Path

from . import csv_io, xlsx_io

__all__ = ["CSV_SUFFIXES", "XLSX_SUFFIXES", "UnsupportedFormat", "read_table", "suffix_of"]

CSV_SUFFIXES = frozenset({".csv"})
XLSX_SUFFIXES = frozenset({".xlsx", ".xlsm"})


class UnsupportedFormat(ValueError):
    """The file isn't a format we read."""


def suffix_of(path: Path) -> str:
    """Lowercased suffix, validated against what we support."""
    suffix = path.suffix.lower()
    if suffix in CSV_SUFFIXES or suffix in XLSX_SUFFIXES:
        return suffix

    supported = ", ".join(sorted(CSV_SUFFIXES | XLSX_SUFFIXES))
    raise UnsupportedFormat(
        f"Can't read {path.name!r}: {suffix or 'no suffix'} is not supported. "
        f"Expected one of: {supported}"
    )


def read_table(path: Path, sheet: str | None = None) -> tuple[list[str], list[list[object]]]:
    """Read any supported file into ``(headers, rows)``."""
    suffix = suffix_of(path)
    if suffix in CSV_SUFFIXES:
        if sheet is not None:
            raise UnsupportedFormat("--sheet only applies to xlsx files; a CSV has one table.")
        return csv_io.read(path)
    return xlsx_io.read(path, sheet)
