"""Command line entry point."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from .classifier import EmailType
from .columns import EmailColumnNotFound
from .io import UnsupportedFormat
from .pipeline import classify_file

__all__ = ["main"]


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="id-email-type",
        description="Add an email_type column ('business' or 'personal') to a csv or xlsx file.",
    )
    parser.add_argument("input", help="The csv or xlsx file to classify.")
    parser.add_argument(
        "-o",
        "--output",
        default=None,
        help="Where to write the result (default: <name>.classified.<ext>).",
    )
    parser.add_argument(
        "--sheet",
        default=None,
        help="Worksheet name, for xlsx files with more than one (default: the first).",
    )
    parser.add_argument(
        "--email-column",
        default=None,
        help="Name the email column explicitly, skipping auto-detection.",
    )
    parser.add_argument(
        "--in-place",
        action="store_true",
        help="Overwrite the input file. Off by default -- splitting rows rewrites "
        "the whole file, so a failure partway through would leave it corrupt.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI. Returns a process exit code."""
    args = _build_parser().parse_args(argv)

    input_path = Path(args.input)
    if args.in_place and args.output:
        print("error: --in-place and --output conflict; pick one.", file=sys.stderr)
        return 2

    try:
        summary = classify_file(
            input_path=input_path,
            output_path=Path(args.output) if args.output else None,
            sheet=args.sheet,
            email_column=args.email_column,
            in_place=args.in_place,
        )
    except (
        FileNotFoundError,
        EmailColumnNotFound,
        UnsupportedFormat,
        ValueError,
        OSError,
    ) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(f"Read {summary.input_rows} row(s) from {input_path.name}")
    print(f"Email column: {summary.email_column!r}")

    for email_type in EmailType:
        count = summary.counts.get(email_type, 0)
        share = (count / summary.output_rows * 100) if summary.output_rows else 0.0
        print(f"  {email_type.value:<8}  {count:>6}  {share:5.1f}%")

    if summary.rows_added:
        print(f"Split {summary.rows_added} extra row(s) from cells holding several addresses.")
    if summary.duplicates_removed:
        print(f"Dropped {summary.duplicates_removed} duplicate address(es) within a row.")

    print(f"Wrote {summary.output_rows} row(s) to {summary.output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
