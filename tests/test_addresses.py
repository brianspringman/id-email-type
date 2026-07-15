"""Addresses here are anonymized. Domains are real and load-bearing; local parts
and names are not -- these tests care about structure and domain, never identity,
so no real contact data needs to live in the repo. Line references point at the
working dataset, which is gitignored.
"""

import pytest

from id_email_type.addresses import parse_address, split_cell


def test_single_address():
    assert split_cell("agent@kw.com") == ["agent@kw.com"]


def test_semicolon_separated_pair():
    """Shape of line 519: a work address and a personal one in one cell."""
    assert split_cell("first@weichert.com;second@windstream.net") == [
        "first@weichert.com",
        "second@windstream.net",
    ]


def test_three_addresses():
    """Shape of line 1348 -- the first two are identical; deduping is downstream."""
    cell = "alias@fivestreet.me;alias@fivestreet.me;person@aol.com"
    assert split_cell(cell) == [
        "alias@fivestreet.me",
        "alias@fivestreet.me",
        "person@aol.com",
    ]


def test_stray_quote_token_is_dropped_not_kept_as_a_row():
    """Shape of line 1360, which parses to `agent@fmrealty.com;""` -- that second
    token is not an address and must not become a row."""
    assert split_cell('agent@fmrealty.com;""') == ["agent@fmrealty.com"]


@pytest.mark.parametrize("cell", [None, "", "   ", "\t", ";;;", ' " " ', 42, [], object()])
def test_unusable_cells_yield_no_tokens(cell):
    assert split_cell(cell) == []


def test_whitespace_and_comma_separators():
    assert split_cell("a@x.com, b@y.com") == ["a@x.com", "b@y.com"]
    assert split_cell("a@x.com b@y.com") == ["a@x.com", "b@y.com"]


def test_angle_brackets_are_stripped():
    assert split_cell("<a@x.com>") == ["a@x.com"]


def test_parse_normalizes_case_and_padding():
    assert parse_address("  Agent.Name@KW.com ") == ("agent.name", "kw.com")


@pytest.mark.parametrize(
    "token",
    [None, "", "   ", "junk", "@nolocal.com", "nodomain@", "a@b", "two@@ats.com", 42, object()],
)
def test_parse_returns_none_for_unusable(token):
    assert parse_address(token) is None


def test_parse_keeps_plus_and_dots():
    assert parse_address("first.last+tag@example.co.uk") == ("first.last+tag", "example.co.uk")
