import pytest

from id_email_type.cli import main


def write_csv(path, text="email,name\na@gmail.com,A\nb@kw.com,B\n"):
    path.write_text(text, encoding="utf-8")
    return path


def test_happy_path(tmp_path, capsys):
    src = write_csv(tmp_path / "in.csv")
    assert main([str(src)]) == 0

    out = capsys.readouterr().out
    assert "personal" in out
    assert (tmp_path / "in.classified.csv").is_file()


def test_output_flag(tmp_path):
    src = write_csv(tmp_path / "in.csv")
    dest = tmp_path / "custom.csv"
    assert main([str(src), "--output", str(dest)]) == 0
    assert dest.is_file()


def test_missing_file_is_an_error_not_a_traceback(tmp_path, capsys):
    assert main([str(tmp_path / "nope.csv")]) == 1
    assert "error:" in capsys.readouterr().err


def test_no_email_column_is_an_error_not_a_traceback(tmp_path, capsys):
    src = write_csv(tmp_path / "in.csv", "name,phone\nA,555\n")
    assert main([str(src)]) == 1
    assert "error:" in capsys.readouterr().err


def test_unsupported_format_is_an_error_not_a_traceback(tmp_path, capsys):
    src = tmp_path / "in.json"
    src.write_text("{}", encoding="utf-8")
    assert main([str(src)]) == 1
    assert "error:" in capsys.readouterr().err


def test_in_place_conflicts_with_output(tmp_path, capsys):
    src = write_csv(tmp_path / "in.csv")
    assert main([str(src), "--in-place", "--output", str(tmp_path / "x.csv")]) == 2
    assert "conflict" in capsys.readouterr().err


def test_split_and_dedupe_are_reported(tmp_path, capsys):
    src = write_csv(
        tmp_path / "in.csv",
        "email,name\na@x.com;a@x.com;b@gmail.com,A\n",
    )
    assert main([str(src)]) == 0

    out = capsys.readouterr().out
    assert "Split 1 extra row" in out
    assert "Dropped 1 duplicate" in out


def test_empty_input_does_not_divide_by_zero(tmp_path, capsys):
    """Header-only: output_rows is 0, and the percentage maths must not blow up."""
    src = write_csv(tmp_path / "in.csv", "email,name\n")
    assert main([str(src)]) == 0
    assert "0.0%" in capsys.readouterr().out


@pytest.mark.parametrize("flag", ["--help"])
def test_help(capsys, flag):
    with pytest.raises(SystemExit) as exc:
        main([flag])
    assert exc.value.code == 0
