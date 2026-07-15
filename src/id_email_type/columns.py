"""Work out which column holds the email addresses.

The column's title varies between files, so both the title and the cell
contents get a vote -- and contents win. A column literally full of addresses is
the email column whatever it's called; a column named "Email Status" holding
"verified"/"bounced" is not.
"""

from __future__ import annotations

from collections.abc import Sequence

from .addresses import parse_address, split_cell

__all__ = ["EmailColumnNotFound", "detect_email_column"]

# Candidate titles. Scored by fuzzy similarity, so near-misses like
# "Agent E-Mail Address" or "primary_email" match without being listed.
_TITLE_CANDIDATES = ("email", "e-mail", "email address", "mail", "contact email")

# A column must have addresses in at least this share of its non-empty cells
# before content alone can claim it. Set low because the email column is exactly
# where blanks and junk collect -- demanding near-purity would disqualify the
# real column on a messy file.
_CONTENT_THRESHOLD = 0.30

# With no usable rows (header-only file), fall back to the title. Higher bar,
# since a title is weak evidence on its own.
_TITLE_THRESHOLD = 75.0

# Content dominates: a column has to look *much* better by title to beat a
# column that actually contains addresses.
_CONTENT_WEIGHT = 100.0


class EmailColumnNotFound(ValueError):
    """No column looked like it held email addresses."""


def _title_score(title: str | None) -> float:
    """Fuzzy-match a header against the candidate titles. 0-100."""
    if not isinstance(title, str) or not title.strip():
        return 0.0

    from rapidfuzz import fuzz

    cleaned = title.strip().lower().replace("_", " ").replace("-", " ")
    return max(fuzz.token_set_ratio(cleaned, candidate) for candidate in _TITLE_CANDIDATES)


def _content_score(values: Sequence[object]) -> float:
    """Share of non-empty cells in a column that parse as an address. 0-1."""
    non_empty = 0
    with_address = 0

    for value in values:
        if value is None:
            continue
        text = str(value).strip()
        if not text:
            continue
        non_empty += 1
        if any(parse_address(token) is not None for token in split_cell(text)):
            with_address += 1

    if non_empty == 0:
        return 0.0
    return with_address / non_empty


def detect_email_column(headers: Sequence[object], rows: Sequence[Sequence[object]]) -> int:
    """Return the index of the email column.

    Raises :class:`EmailColumnNotFound` when nothing qualifies -- a clear error
    beats guessing a column and silently classifying the wrong field.
    """
    if not headers:
        raise EmailColumnNotFound("The file has no header row, so there is no column to pick.")

    width = len(headers)
    scored = []

    for index in range(width):
        column = [row[index] if index < len(row) else None for row in rows]
        content = _content_score(column)
        title = _title_score(headers[index])
        scored.append((content, title, index))

    # Any column with real addresses in it wins, ranked by how densely.
    with_content = [s for s in scored if s[0] >= _CONTENT_THRESHOLD]
    if with_content:
        best = max(with_content, key=lambda s: (s[0] * _CONTENT_WEIGHT + s[1], -s[2]))
        return best[2]

    # No content signal anywhere -- an empty or header-only file. Trust the title.
    best_by_title = max(scored, key=lambda s: (s[1], -s[2]))
    if best_by_title[1] >= _TITLE_THRESHOLD:
        return best_by_title[2]

    titles = ", ".join(repr(str(h)) for h in headers)
    raise EmailColumnNotFound(
        f"No column looks like email addresses. Columns found: {titles}. "
        f"Pass --email-column to name one explicitly."
    )
