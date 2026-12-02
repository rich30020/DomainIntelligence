"""Automated tests for test report export security.

These tests protect the documented behavior of the Domain Intelligence application
and help detect regressions when implementation details are changed.
"""

import csv

from services.report_export_service import ReportExportService


class Obj:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


def test_csv_neutralises_formula_like_cells(tmp_path):
    """Verify expected behavior for csv neutralises formula like cells.
    Arrange the inputs, execute the operation, and assert its observable result.
    """
    result = Obj(
        domain='=HYPERLINK("https://bad.example")',
        status="completed",
        scan_id="scan-1",
        results=[
            Obj(
                module_name="+cmd",
                success=True,
                error="@SUM(1,1)",
                data={"note": "-1+1"},
            )
        ],
    )
    target = tmp_path / "safe.csv"
    ReportExportService().export_csv(result, target)
    with target.open(encoding="utf-8-sig", newline="") as handle:
        row = next(csv.DictReader(handle, delimiter=";"))
    assert row["dominio"].startswith("'=")
    assert row["modulo"].startswith("'+")
    assert row["errore"].startswith("'@")
    # JSON object begins with '{', so Excel does not interpret the cell as a formula.
    assert row["dati_json"].startswith("{")
    assert "-1+1" in row["dati_json"]


def test_csv_neutralises_formulas_after_leading_whitespace():
    """A formula preceded by a tab, CR, LF or spaces must still be neutralised.

    Regression test: the probe previously stripped the literal characters
    backslash, "t", "r" and "n" instead of real whitespace.
    """
    payloads = [
        '\t=HYPERLINK("https://bad.example")',
        "\r=1+1",
        "\n@SUM(1,1)",
        "   +cmd",
    ]
    for payload in payloads:
        assert ReportExportService._safe_csv_cell(payload) == "'" + payload


def test_csv_does_not_alter_text_starting_with_t_r_or_n():
    """Ordinary words that start with t, r or n are not formulas."""
    for value in ("trn=1", "note", "risk"):
        assert ReportExportService._safe_csv_cell(value) == value


def test_csv_keeps_normal_cells_unchanged():
    """Verify expected behavior for csv keeps normal cells unchanged.
    Arrange the inputs, execute the operation, and assert its observable result.
    """
    assert ReportExportService._safe_csv_cell("example.com") == "example.com"
    assert ReportExportService._safe_csv_cell(None) == ""
