import pytest

from id_email_type.columns import EmailColumnNotFound, detect_email_column


def test_obvious_header():
    headers = ["email", "agent_name"]
    rows = [["a@x.com", "A"], ["b@y.com", "B"]]
    assert detect_email_column(headers, rows) == 0


@pytest.mark.parametrize(
    "title",
    ["Email", "E-Mail", "email_address", "Agent E-Mail Address", "primary email", "Contact Email"],
)
def test_header_variants_match_fuzzily(title):
    headers = [title, "name"]
    rows = [["a@x.com", "A"]]
    assert detect_email_column(headers, rows) == 0


def test_content_beats_a_misleading_title():
    """A column named `email_status` holding 'verified'/'bounced' is not the
    email column, however much its name says otherwise."""
    headers = ["email_status", "Column3"]
    rows = [["verified", "a@x.com"], ["bounced", "b@y.com"], ["verified", "c@z.com"]]
    assert detect_email_column(headers, rows) == 1


def test_unnamed_column_full_of_addresses_wins():
    headers = ["", "name"]
    rows = [["a@x.com", "A"], ["b@y.com", "B"]]
    assert detect_email_column(headers, rows) == 0


def test_title_decides_when_two_columns_both_hold_addresses():
    headers = ["referrer", "email"]
    rows = [["ref@x.com", "a@x.com"], ["ref@y.com", "b@y.com"]]
    assert detect_email_column(headers, rows) == 1


def test_messy_column_still_detected():
    """The email column is exactly where blanks and junk collect. A strict
    purity threshold would disqualify the real column on a real file."""
    headers = ["email", "name"]
    rows = [["a@x.com", "A"], ["", "B"], ["n/a", "C"], ["b@y.com", "D"], ["", "E"]]
    assert detect_email_column(headers, rows) == 0


def test_header_only_file_falls_back_to_title():
    assert detect_email_column(["email", "name"], []) == 0


def test_no_email_column_raises_clearly():
    headers = ["name", "phone"]
    rows = [["A", "555-1234"]]
    with pytest.raises(EmailColumnNotFound, match="No column looks like"):
        detect_email_column(headers, rows)


def test_no_headers_raises():
    with pytest.raises(EmailColumnNotFound):
        detect_email_column([], [])


def test_all_blank_email_column_with_a_good_title():
    """No content signal at all -- the title is the only evidence left."""
    headers = ["email", "name"]
    rows = [["", "A"], [None, "B"]]
    assert detect_email_column(headers, rows) == 0


def test_ragged_rows_do_not_crash():
    headers = ["email", "name", "phone"]
    rows = [["a@x.com"], ["b@y.com", "B"], []]
    assert detect_email_column(headers, rows) == 0
