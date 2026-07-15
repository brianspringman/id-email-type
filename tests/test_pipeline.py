"""Addresses and names here are anonymized. These tests care about row structure
and domain, never identity, so no real contact data needs to live in the repo.
Line references point at the working dataset, which is gitignored.
"""

import csv

import pytest

from id_email_type.classifier import EmailType
from id_email_type.columns import EmailColumnNotFound
from id_email_type.io import UnsupportedFormat
from id_email_type.pipeline import classify_file, default_output_path


def write_csv(path, text):
    path.write_text(text, encoding="utf-8")
    return path


def read_csv(path):
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.reader(handle))


def test_appends_column_and_classifies(tmp_path):
    src = write_csv(
        tmp_path / "in.csv",
        "email,agent_name\nagent@kw.com,Agent One\nperson@gmail.com,Agent Two\n",
    )
    summary = classify_file(src)
    rows = read_csv(summary.output_path)

    assert rows[0] == ["email", "agent_name", "email_type"]
    assert rows[1] == ["agent@kw.com", "Agent One", "business"]
    assert rows[2] == ["person@gmail.com", "Agent Two", "personal"]


def test_default_output_path_leaves_source_untouched(tmp_path):
    src = write_csv(tmp_path / "in.csv", "email,name\na@kw.com,A\n")
    before = src.read_text(encoding="utf-8")

    summary = classify_file(src)

    assert summary.output_path == default_output_path(src)
    assert summary.output_path.name == "in.classified.csv"
    assert src.read_text(encoding="utf-8") == before


def test_in_place_overwrites_only_when_asked(tmp_path):
    src = write_csv(tmp_path / "in.csv", "email,name\na@kw.com,A\n")
    summary = classify_file(src, in_place=True)

    assert summary.output_path == src
    assert read_csv(src)[0] == ["email", "name", "email_type"]


def test_column_lands_last_regardless_of_width(tmp_path):
    headers = ",".join(f"c{i}" for i in range(12)) + ",email"
    row = ",".join(f"v{i}" for i in range(12)) + ",a@gmail.com"
    src = write_csv(tmp_path / "wide.csv", f"{headers}\n{row}\n")

    rows = read_csv(classify_file(src).output_path)

    assert rows[0][-1] == "email_type"
    assert len(rows[0]) == 14
    assert rows[1][-1] == "personal"


def test_splits_two_emails_repeating_other_fields(tmp_path):
    """Shape of line 519."""
    src = write_csv(
        tmp_path / "in.csv",
        "email,agent_name\nfirst@weichert.com;second@windstream.net,Split Person\n",
    )
    summary = classify_file(src)
    rows = read_csv(summary.output_path)

    assert summary.input_rows == 1
    assert summary.output_rows == 2
    assert rows[1] == ["first@weichert.com", "Split Person", "business"]
    assert rows[2] == ["second@windstream.net", "Split Person", "personal"]


def test_splits_three_emails_and_dedupes(tmp_path):
    """Shape of line 1348 -- the first two tokens are identical."""
    cell = "alias@fivestreet.me;alias@fivestreet.me;person@aol.com"
    src = write_csv(tmp_path / "in.csv", f"email,agent_name\n{cell},Triple Person\n")
    summary = classify_file(src)
    rows = read_csv(summary.output_path)

    assert summary.duplicates_removed == 1
    assert summary.output_rows == 2
    assert [r[0] for r in rows[1:]] == ["alias@fivestreet.me", "person@aol.com"]
    assert [r[2] for r in rows[1:]] == ["business", "personal"]


def test_stray_quote_token_does_not_become_a_row(tmp_path):
    """Shape of line 1360."""
    src = write_csv(
        tmp_path / "in.csv",
        'email,agent_name\n"agent@fmrealty.com;""""",Some Realty\n',
    )
    summary = classify_file(src)
    rows = read_csv(summary.output_path)

    assert summary.output_rows == 1
    assert rows[1] == ["agent@fmrealty.com", "Some Realty", "business"]


@pytest.mark.parametrize("cell", ["", "   ", "not-an-email", "n/a"])
def test_unclassifiable_rows_survive_as_unknown(tmp_path, cell):
    src = write_csv(tmp_path / "in.csv", f"email,agent_name\n{cell},Someone\n")
    summary = classify_file(src)
    rows = read_csv(summary.output_path)

    assert summary.output_rows == 1
    assert rows[1][2] == "unknown"
    assert rows[1][1] == "Someone"


def test_unknown_row_keeps_its_original_cell_value(tmp_path):
    src = write_csv(tmp_path / "in.csv", "email,agent_name\nnot-an-email,Someone\n")
    rows = read_csv(classify_file(src).output_path)
    assert rows[1][0] == "not-an-email"


def test_rerun_overwrites_rather_than_appending_a_second_column(tmp_path):
    src = write_csv(tmp_path / "in.csv", "email,name\na@gmail.com,A\n")
    first = classify_file(src)
    second = classify_file(first.output_path)
    rows = read_csv(second.output_path)

    assert rows[0] == ["email", "name", "email_type"]
    assert rows[0].count("email_type") == 1
    assert rows[1] == ["a@gmail.com", "A", "personal"]


def test_header_only_file(tmp_path):
    src = write_csv(tmp_path / "in.csv", "email,name\n")
    summary = classify_file(src)

    assert summary.input_rows == 0
    assert summary.output_rows == 0
    assert read_csv(summary.output_path) == [["email", "name", "email_type"]]


def test_empty_file_raises_clearly(tmp_path):
    src = write_csv(tmp_path / "in.csv", "")
    with pytest.raises(EmailColumnNotFound, match="no header row"):
        classify_file(src)


def test_missing_file_raises():
    with pytest.raises(FileNotFoundError):
        classify_file("does-not-exist.csv")


def test_unsupported_format_raises_clearly(tmp_path):
    src = tmp_path / "in.json"
    src.write_text("{}", encoding="utf-8")
    with pytest.raises(UnsupportedFormat, match="not supported"):
        classify_file(src)


def test_explicit_email_column(tmp_path):
    src = write_csv(tmp_path / "in.csv", "a,b\na@gmail.com,b@kw.com\n")
    rows = read_csv(classify_file(src, email_column="b").output_path)
    assert rows[1] == ["a@gmail.com", "b@kw.com", "business"]


def test_unknown_explicit_column_raises(tmp_path):
    src = write_csv(tmp_path / "in.csv", "email,name\na@gmail.com,A\n")
    with pytest.raises(EmailColumnNotFound, match="No column named"):
        classify_file(src, email_column="nope")


def test_ragged_rows_do_not_crash(tmp_path):
    src = write_csv(tmp_path / "in.csv", "email,name,phone\na@gmail.com\nb@kw.com,B\n")
    summary = classify_file(src)
    rows = read_csv(summary.output_path)

    assert rows[1] == ["a@gmail.com", "", "", "personal"]
    assert rows[2] == ["b@kw.com", "B", "", "business"]


def test_counts_add_up(tmp_path):
    src = write_csv(
        tmp_path / "in.csv",
        "email,name\na@gmail.com,A\nb@kw.com,B\nnot-an-email,C\nc@carolina.rr.com,D\n",
    )
    summary = classify_file(src)

    assert summary.counts[EmailType.PERSONAL] == 2
    assert summary.counts[EmailType.BUSINESS] == 1
    assert summary.counts[EmailType.UNKNOWN] == 1
    assert sum(summary.counts.values()) == summary.output_rows
