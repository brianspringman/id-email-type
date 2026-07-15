"""Classify email addresses as business or personal, by domain."""

from .addresses import parse_address, split_cell
from .classifier import EmailType, classify
from .domains import is_personal_domain, personal_domains
from .pipeline import Summary, classify_file

__version__ = "0.1.0"

__all__ = [
    "EmailType",
    "Summary",
    "__version__",
    "classify",
    "classify_file",
    "is_personal_domain",
    "parse_address",
    "personal_domains",
    "split_cell",
]
