"""xlsx reading and writing, via openpyxl.

Writing mutates the *loaded* workbook and saves it elsewhere, rather than
rebuilding a sheet from values. That's the whole reason for openpyxl over
pandas: untouched cells keep their formatting, formulas, and types. A DataFrame
round-trip would quietly coerce a zip-code column to ints and turn blanks into
NaN -- which collides head-on with treating blanks as a real case.
"""

from __future__ import annotations

from collections.abc import Sequence
from copy import copy
from pathlib import Path

__all__ = ["HEADER_ROW", "read", "write"]

# The header is assumed to be the first row. Files that bury it under title
# banners exist, but guessing which row is the header is a separate problem and
# nothing in the data at hand needs it.
HEADER_ROW = 1


class SheetNotFound(ValueError):
    """The requested sheet isn't in the workbook."""


def _open(path: Path, sheet: str | None):
    from openpyxl import load_workbook

    workbook = load_workbook(path)
    if sheet is None:
        return workbook, workbook.worksheets[0]

    if sheet not in workbook.sheetnames:
        available = ", ".join(repr(name) for name in workbook.sheetnames)
        raise SheetNotFound(f"No sheet named {sheet!r}. This workbook has: {available}")
    return workbook, workbook[sheet]


def read(path: Path, sheet: str | None = None) -> tuple[list[str], list[list[object]]]:
    """Return ``(headers, rows)`` of cell values. Empty sheet yields ``([], [])``."""
    workbook, worksheet = _open(path, sheet)
    try:
        grid = [list(row) for row in worksheet.iter_rows(values_only=True)]
    finally:
        workbook.close()

    if not grid:
        return [], []

    headers = ["" if cell is None else str(cell).strip() for cell in grid[HEADER_ROW - 1]]
    return headers, [list(row) for row in grid[HEADER_ROW:]]


def _copy_row(worksheet, source_row: int, target_row: int, width: int) -> None:
    """Duplicate a row's values and styling.

    openpyxl's insert_rows leaves the new cells unstyled, so split rows would
    otherwise lose their source row's formatting.
    """
    for column in range(1, width + 1):
        source = worksheet.cell(row=source_row, column=column)
        target = worksheet.cell(row=target_row, column=column)
        target.value = source.value
        if source.has_style:
            target._style = copy(source._style)  # noqa: SLF001 - openpyxl's own idiom


def write(
    source_path: Path,
    output_path: Path,
    sheet: str | None,
    groups: Sequence[Sequence[tuple[object, str]]],
    email_column: int,
    email_type_column: int,
) -> None:
    """Append the classification and expand multi-email rows.

    ``groups[i]`` holds the ``(email_cell_value, email_type)`` pairs that source
    row ``i`` expands into -- one pair means the row stays put.
    """
    workbook, worksheet = _open(source_path, sheet)
    try:
        width = max(worksheet.max_column, email_type_column + 1)

        header_cell = worksheet.cell(row=HEADER_ROW, column=email_type_column + 1)
        header_cell.value = "email_type"
        neighbour = worksheet.cell(row=HEADER_ROW, column=max(1, email_type_column))
        if neighbour.has_style and email_type_column > 0:
            header_cell._style = copy(neighbour._style)  # noqa: SLF001

        # Bottom-up: inserting rows shifts everything below, so working
        # backwards keeps the indices of rows we haven't reached yet valid.
        for index in reversed(range(len(groups))):
            group = groups[index]
            if not group:
                continue

            first_row = HEADER_ROW + 1 + index
            extra = len(group) - 1
            if extra > 0:
                worksheet.insert_rows(first_row + 1, amount=extra)
                for offset in range(1, len(group)):
                    _copy_row(worksheet, first_row, first_row + offset, width)

            for offset, (email_value, email_type) in enumerate(group):
                row = first_row + offset
                worksheet.cell(row=row, column=email_column + 1, value=email_value)
                worksheet.cell(row=row, column=email_type_column + 1, value=email_type)

        workbook.save(output_path)
    finally:
        workbook.close()
