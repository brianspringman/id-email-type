"""Refresh the vendored personal-domain list from upstream.

Run this by hand (quarterly is plenty — the list moves slowly), review the
printed diff, then commit. The diff matters: an unreviewed refresh can *add* a
false positive like att.com and silently flip real business addresses to
personal. Read what changed before you commit it.

    python scripts/refresh_domains.py

Upstream is Kikobeats/free-email-domains (MIT), which is itself a maintained
merge of the HubSpot CSV, Castle, and disposable-email-domains, refreshed by a
daily GitHub Actions cron.

Deliberately not on the okutbay gist, which has broader coverage but no license
at all, and lists att.com / verizon.com / comcast.com as free-email domains --
which would classify those companies' employees as personal.
"""

from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / "src" / "id_email_type" / "data"
DOMAINS_FILE = DATA_DIR / "personal_domains.txt"
LICENSE_FILE = DATA_DIR / "LICENSE.free-email-domains"

DOMAINS_URL = "https://raw.githubusercontent.com/Kikobeats/free-email-domains/master/domains.json"
LICENSE_URL = "https://raw.githubusercontent.com/Kikobeats/free-email-domains/master/LICENSE.md"

HEADER = """\
# Public/free email-service domains -- an address on one of these is `personal`.
#
# VENDORED, DO NOT HAND-EDIT. Regenerate with: python scripts/refresh_domains.py
# Project-local additions belong in overrides.txt, which is layered on top so an
# upstream refresh can never clobber them.
#
# Source:  https://github.com/Kikobeats/free-email-domains
# License: MIT -- see LICENSE.free-email-domains in this directory.
"""


def _fetch(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "id-email-type/refresh"})
    with urllib.request.urlopen(request, timeout=60) as response:  # noqa: S310 - pinned https
        return response.read().decode("utf-8", "replace")


def _read_existing() -> set[str]:
    if not DOMAINS_FILE.is_file():
        return set()
    return {
        line.strip().lower()
        for line in DOMAINS_FILE.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    }


def main() -> int:
    try:
        fetched = json.loads(_fetch(DOMAINS_URL))
        license_text = _fetch(LICENSE_URL)
    except Exception as exc:  # noqa: BLE001 - a refresh is manual; report and stop
        print(f"error: refresh failed, vendored list left untouched: {exc}", file=sys.stderr)
        return 1

    domains = {str(d).strip().lower() for d in fetched if str(d).strip()}
    if not domains:
        print("error: upstream returned an empty list; refusing to write", file=sys.stderr)
        return 1

    previous = _read_existing()
    added = sorted(domains - previous)
    removed = sorted(previous - domains)

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    DOMAINS_FILE.write_text(HEADER + "\n".join(sorted(domains)) + "\n", encoding="utf-8")
    LICENSE_FILE.write_text(license_text, encoding="utf-8")

    print(f"{len(domains)} domains written to {DOMAINS_FILE.name} (was {len(previous)})")
    print(f"  +{len(added)} added, -{len(removed)} removed")
    for domain in added[:40]:
        print(f"  + {domain}")
    if len(added) > 40:
        print(f"  ... and {len(added) - 40} more added")
    for domain in removed[:40]:
        print(f"  - {domain}")
    if len(removed) > 40:
        print(f"  ... and {len(removed) - 40} more removed")
    if added or removed:
        print("\nReview the diff above before committing.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
