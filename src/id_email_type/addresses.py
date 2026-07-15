"""Pull email addresses out of a spreadsheet cell.

One cell does not mean one address. Real rows hold several, separated by
semicolons, and some tokens are junk left over from an export.
"""

from __future__ import annotations

import re

__all__ = ["parse_address", "split_cell"]

# Semicolon, comma, or whitespace. A cell that survived a CSV round-trip can
# carry any of them.
_SEPARATORS = re.compile(r"[;,\s]+")

# Deliberately permissive -- rejects obvious junk, but this is not RFC 5322 and
# does not try to be. Exactly one '@', something either side, a dot in the
# domain. `noemail@noemail.com` passes, and should: it is syntactically a real
# address. That it is a placeholder is a data-quality problem, not a parse one.
_ADDRESS = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

_STRIP_CHARS = "\"'<>()[] \t"


def split_cell(cell: str | None) -> list[str]:
    """Split a cell into candidate address tokens, in order.

    Returns ``[]`` for missing, blank, or non-string input. Tokens that are
    empty after stripping are dropped -- one real row's second token is a
    literal ``""``, which is not an address and must not become a row.
    """
    if not isinstance(cell, str):
        return []

    tokens = []
    for raw in _SEPARATORS.split(cell):
        token = raw.strip().strip(_STRIP_CHARS).strip()
        if token:
            tokens.append(token)
    return tokens


def parse_address(token: str | None) -> tuple[str, str] | None:
    """Return a normalized ``(local_part, domain)``, or ``None`` if unusable.

    Never raises. ``None``, blanks, and anything unparseable return ``None``.
    """
    if not isinstance(token, str):
        return None

    cleaned = token.strip().strip(_STRIP_CHARS).strip().lower()
    if not cleaned or not _ADDRESS.match(cleaned):
        return None

    local_part, _, domain = cleaned.rpartition("@")
    if not local_part or not domain:
        return None

    return local_part, domain
