import pytest

from id_email_type.io.xlsx_io import SheetNotFound
from id_email_type.pipeline import classify_file

openpyxl = pytest.importorskip("openpyxl")


def build_workbook(path, rows, sheet_title="Sheet1", extra_sheet=False):
    from openpyxl import Workbook

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = sheet_title
    for row in rows:
        worksheet.append(row)
    if extra_sheet:
        workbook.create_sheet("Other")
    workbook.save(path)
    return path


def read_grid(path, sheet=None):
    from openpyxl import load_workbook

    workbook = load_workbook(path)
    worksheet = workbook[sheet] if sheet else workbook.worksheets[0]
    return [list(row) for row in worksheet.iter_rows(values_only=True)]


def test_appends_column_and_classifies(tmp_path):
    src = build_workbook(
        tmp_path / "in.xlsx",
        [["email", "agent_name"], ["agent@kw.com", "Agent One"], ["a@gmail.com", "Agent Two"]],
    )
    grid = read_grid(classify_file(src).output_path)

    assert grid[0] == ["email", "agent_name", "email_type"]
    assert grid[1] == ["agent@kw.com", "Agent One", "business"]
    assert grid[2] == ["a@gmail.com", "Agent Two", "personal"]


def test_source_workbook_untouched(tmp_path):
    src = build_workbook(tmp_path / "in.xlsx", [["email", "name"], ["a@gmail.com", "A"]])
    before = src.read_bytes()

    summary = classify_file(src)

    assert summary.output_path.name == "in.classified.xlsx"
    assert src.read_bytes() == before


def test_column_lands_last_on_a_wide_sheet(tmp_path):
    headers = [f"c{i}" for i in range(12)] + ["email"]
    row = [f"v{i}" for i in range(12)] + ["a@gmail.com"]
    src = build_workbook(tmp_path / "wide.xlsx", [headers, row])

    grid = read_grid(classify_file(src).output_path)

    assert grid[0][-1] == "email_type"
    assert len(grid[0]) == 14
    assert grid[1][-1] == "personal"


def test_existing_formatting_and_formulas_survive(tmp_path):
    """The openpyxl-over-pandas claim, made executable. A DataFrame round-trip
    would drop the bold, the number format, and the formula."""
    from openpyxl import Workbook
    from openpyxl.styles import Font

    path = tmp_path / "styled.xlsx"
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.append(["email", "name", "zip", "total"])
    worksheet.append(["a@gmail.com", "A", "01234", "=LEN(A2)"])
    worksheet["A1"].font = Font(bold=True)
    worksheet["C2"].number_format = "@"
    worksheet.column_dimensions["B"].width = 42
    workbook.save(path)

    out = classify_file(path).output_path

    from openpyxl import load_workbook

    result = load_workbook(out)
    sheet = result.worksheets[0]
    assert sheet["A1"].font.bold is True
    assert sheet["C2"].number_format == "@"
    assert sheet["C2"].value == "01234"  # not coerced to int 1234
    assert sheet["D2"].value == "=LEN(A2)"  # still a formula, not its result
    assert sheet.column_dimensions["B"].width == 42
    assert sheet["E1"].value == "email_type"
    assert sheet["E2"].value == "personal"


def test_split_rows_carry_their_source_formatting(tmp_path):
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Font

    path = tmp_path / "split.xlsx"
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.append(["email", "name"])
    worksheet.append(["first@weichert.com;second@windstream.net", "Split Person"])
    worksheet["B2"].font = Font(bold=True)
    workbook.save(path)

    out = classify_file(path).output_path
    sheet = load_workbook(out).worksheets[0]

    assert sheet["A2"].value == "first@weichert.com"
    assert sheet["A3"].value == "second@windstream.net"
    assert sheet["B2"].value == "Split Person"
    assert sheet["B3"].value == "Split Person"
    assert sheet["C2"].value == "business"
    assert sheet["C3"].value == "personal"
    # insert_rows leaves new cells unstyled; the copy is what fixes that.
    assert sheet["B3"].font.bold is True


def test_rows_below_a_split_are_not_clobbered(tmp_path):
    src = build_workbook(
        tmp_path / "in.xlsx",
        [
            ["email", "name"],
            ["a@x.com;b@gmail.com", "Split"],
            ["c@kw.com", "After"],
        ],
    )
    grid = read_grid(classify_file(src).output_path)

    assert len(grid) == 4
    assert grid[3] == ["c@kw.com", "After", "business"]


def test_named_sheet(tmp_path):
    src = build_workbook(
        tmp_path / "in.xlsx", [["email", "name"], ["a@gmail.com", "A"]], extra_sheet=True
    )
    out = classify_file(src, sheet="Sheet1").output_path
    assert read_grid(out, "Sheet1")[1][-1] == "personal"


def test_missing_sheet_raises_clearly(tmp_path):
    src = build_workbook(tmp_path / "in.xlsx", [["email", "name"], ["a@gmail.com", "A"]])
    with pytest.raises(SheetNotFound, match="No sheet named"):
        classify_file(src, sheet="Nope")


def test_blank_cells_do_not_crash(tmp_path):
    src = build_workbook(
        tmp_path / "in.xlsx", [["email", "name"], [None, "A"], ["", "B"], ["a@gmail.com", None]]
    )
    grid = read_grid(classify_file(src).output_path)

    assert grid[1][-1] == "unknown"
    assert grid[2][-1] == "unknown"
    assert grid[3][-1] == "personal"


def test_sheet_argument_rejected_for_csv(tmp_path):
    from id_email_type.io import UnsupportedFormat

    src = tmp_path / "in.csv"
    src.write_text("email,name\na@gmail.com,A\n", encoding="utf-8")
    with pytest.raises(UnsupportedFormat, match="only applies to xlsx"):
        classify_file(src, sheet="Sheet1")
