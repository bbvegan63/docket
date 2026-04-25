import csv
import pytest
from pathlib import Path
from unittest.mock import MagicMock
from src.config import Config
from src.processor import DocumentResult, Transaction
from src.exporter import append_to_csv, export_monthly_csv, sync_to_sheets

@pytest.fixture
def statement_result():
    return DocumentResult(
        type="statement", issuer="American Express", date="2026-02-02",
        currency="HKD", total=3652.35, language="Chinese",
        period_end="2026-02-02", raw_summary="# Amex",
        transactions=[
            Transaction(date="2026-01-07", merchant="Netflix", amount=73.00, currency="HKD"),
            Transaction(date="2026-01-06", merchant="BASE44", amount=397.23, currency="HKD",
                        foreign_amount=50.00, foreign_currency="USD"),
        ]
    )

@pytest.fixture
def config_with_sheets():
    return Config(
        inbox_folder="/tmp/inbox", output_folder="/tmp/finances",
        telegram_bot_token="", telegram_allowed_users=[],
        google_sheet_id="sheet-abc-123", auto_watch=True, anthropic_api_key="",
    )

@pytest.fixture
def config_no_sheets():
    return Config(
        inbox_folder="/tmp/inbox", output_folder="/tmp/finances",
        telegram_bot_token="", telegram_allowed_users=[],
        google_sheet_id="", auto_watch=True, anthropic_api_key="",
    )

def test_append_to_csv_creates_file(tmp_output_folder, statement_result):
    filed = tmp_output_folder / "test.pdf"
    append_to_csv(statement_result, filed, tmp_output_folder)
    assert (tmp_output_folder / "exports" / "expenses.csv").exists()

def test_append_to_csv_writes_one_row_per_transaction(tmp_output_folder, statement_result):
    filed = tmp_output_folder / "test.pdf"
    append_to_csv(statement_result, filed, tmp_output_folder)
    rows = list(csv.DictReader((tmp_output_folder / "exports" / "expenses.csv").open()))
    assert len(rows) == 2
    assert rows[0]["merchant"] == "Netflix"
    assert rows[1]["foreign_amount"] == "50.0"

def test_append_to_csv_appends_on_second_call(tmp_output_folder, statement_result):
    filed = tmp_output_folder / "test.pdf"
    append_to_csv(statement_result, filed, tmp_output_folder)
    append_to_csv(statement_result, filed, tmp_output_folder)
    rows = list(csv.DictReader((tmp_output_folder / "exports" / "expenses.csv").open()))
    assert len(rows) == 4

def test_export_monthly_csv_filters_by_month(tmp_output_folder, statement_result):
    filed = tmp_output_folder / "test.pdf"
    append_to_csv(statement_result, filed, tmp_output_folder)
    monthly = export_monthly_csv(2026, 1, tmp_output_folder)
    rows = list(csv.DictReader(monthly.open()))
    assert len(rows) == 2
    assert all(r["date"].startswith("2026-01") for r in rows)

def test_sync_to_sheets_appends_rows(tmp_output_folder, statement_result, config_with_sheets, mocker):
    mock_gc = MagicMock()
    mock_sheet = MagicMock()
    mock_gc.open_by_key.return_value.sheet1 = mock_sheet
    mocker.patch("src.exporter.gspread.service_account", return_value=mock_gc)

    sync_to_sheets(statement_result, tmp_output_folder / "test.pdf", config_with_sheets)

    mock_sheet.append_rows.assert_called_once()
    assert len(mock_sheet.append_rows.call_args[0][0]) == 2

def test_sync_to_sheets_skips_when_no_sheet_id(tmp_output_folder, statement_result, config_no_sheets, mocker):
    mock_gc = MagicMock()
    mocker.patch("src.exporter.gspread.service_account", return_value=mock_gc)
    sync_to_sheets(statement_result, tmp_output_folder / "test.pdf", config_no_sheets)
    mock_gc.open_by_key.assert_not_called()
