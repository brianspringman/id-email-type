"""Which domains count as a public/free email service.

Membership here is the entire classification rule: on the list means `personal`,
off it means `business`. So a domain we fail to list doesn't error -- it quietly
labels a real person `business`. Coverage is the product.
"""

from __future__ import annotations

from functools import lru_cache
from importlib import resources

__all__ = ["ISP_PARENTS", "is_personal_domain", "personal_domains"]

# Consumer ISPs that mint regional subdomains faster than any list tracks them.
# Road Runner (Time Warner, now Spectrum) used dozens -- carolina, triad, ec,
# nc, austin -- and no published list has them all; `rr.com` itself is on every
# list, so matching the parent catches the ones nobody has enumerated yet.
#
# Keep this SMALL and explicit. A general "is any ancestor on the list?" rule
# would let upstream additions flip domains on our behalf: the vendored list
# contains cox.com, so any *.cox.com subdomain would silently become personal.
# Adding a parent here should be a deliberate, reviewed decision.
ISP_PARENTS = frozenset({"rr.com"})

_DOMAINS_FILE = "personal_domains.txt"
_OVERRIDES_FILE = "overrides.txt"


def _read_domain_file(filename: str) -> set[str]:
    """Parse one domain-per-line file, skipping comments and blanks.

    A missing or unreadable file yields an empty set rather than raising: the
    overrides file is optional, and a partial list is better than a crash.
    """
    try:
        text = resources.files(__package__).joinpath("data", filename).read_text(encoding="utf-8")
    except (FileNotFoundError, OSError, ModuleNotFoundError):
        return set()

    domains = set()
    for line in text.splitlines():
        entry = line.strip().lower()
        if entry and not entry.startswith("#"):
            domains.add(entry)
    return domains


@lru_cache(maxsize=1)
def personal_domains() -> frozenset[str]:
    """The vendored list merged with project-local overrides."""
    return frozenset(_read_domain_file(_DOMAINS_FILE) | _read_domain_file(_OVERRIDES_FILE))


def is_personal_domain(domain: str | None) -> bool:
    """True if ``domain`` belongs to a public email service.

    Missing, blank, and non-string input is not personal -- but it isn't
    business either, so callers must screen for those before asking. See
    :func:`id_email_type.classifier.classify`.
    """
    if not isinstance(domain, str):
        return False

    cleaned = domain.strip().lower().rstrip(".")
    if not cleaned:
        return False

    if cleaned in personal_domains():
        return True

    return any(cleaned.endswith(f".{parent}") for parent in ISP_PARENTS)
