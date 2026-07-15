"""Classify a single email address as business or personal."""

from __future__ import annotations

from enum import StrEnum

from .addresses import parse_address
from .domains import is_personal_domain

__all__ = ["EmailType", "classify"]


class EmailType(StrEnum):
    """The value written to the `email_type` column."""

    BUSINESS = "business"
    """A business-specific domain -- anything not a known public service."""

    PERSONAL = "personal"
    """A public email service: gmail, yahoo, a consumer ISP."""

    UNKNOWN = "unknown"
    """Missing, blank, or unparseable. Neither of the above, and saying so is
    the point -- `business` is the catch-all bucket, so folding junk into it
    would make it invisible."""


def classify(email: str | None) -> EmailType:
    """Classify ``email`` by its domain. Never raises."""
    parsed = parse_address(email)
    if parsed is None:
        return EmailType.UNKNOWN

    _, domain = parsed
    return EmailType.PERSONAL if is_personal_domain(domain) else EmailType.BUSINESS
