import csv
import gspread
from pathlib import Path
from src.processor import DocumentResult

CSV_HEADERS = ["date", "merchant", "amount", "currency", "foreign_amount",
               "foreign_currency", "doc_type", "issuer", "filed_path"]
CREDENTIALS_PATH = Path.home() / ".docket" / "google-credentials.json"


def _rows_from_result(result: DocumentResult, filed_path: Path) -> list[dict]:
    base = {"doc_type": result.type, "issuer": result.issuer, "filed_path": str(filed_path)}
    if result.transactions:
        return [{**base, "date": t.date, "merchant": t.merchant, "amount": t.amount,
                 "currency": t.currency, "foreign_amount": t.foreign_amount,
                 "foreign_currency": t.foreign_currency}
                for t in result.transactions]
    return [{**base, "date": result.date, "merchant": result.issuer,
             "amount": result.total, "currency": result.currency,
             "foreign_amount": None, "foreign_currency": None}]


def _main_csv(output_folder: Path) -> Path:
    path = output_folder / "exports" / "expenses.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def append_to_csv(result: DocumentResult, filed_path: Path, output_folder: Path) -> None:
    csv_path = _main_csv(output_folder)
    write_header = not csv_path.exists() or csv_path.stat().st_size == 0
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_HEADERS)
        if write_header:
            writer.writeheader()
        writer.writerows(_rows_from_result(result, filed_path))


def export_monthly_csv(year: int, month: int, output_folder: Path) -> Path:
    prefix = f"{year}-{month:02d}"
    monthly_path = output_folder / "exports" / f"expenses-{year}-{month:02d}.csv"
    main = _main_csv(output_folder)
    if not main.exists():
        monthly_path.parent.mkdir(parents=True, exist_ok=True)
        monthly_path.write_text(",".join(CSV_HEADERS) + "\n", encoding="utf-8")
        return monthly_path
    with open(main, newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r.get("date", "").startswith(prefix)]
    with open(monthly_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_HEADERS)
        writer.writeheader()
        writer.writerows(rows)
    return monthly_path


def sync_to_sheets(result: DocumentResult, filed_path: Path, config) -> None:
    if not config.google_sheet_id:
        return
    if not CREDENTIALS_PATH.exists():
        print(f"Skipping Google Sheets sync — credentials not found at {CREDENTIALS_PATH}")
        return
    gc = gspread.service_account(filename=str(CREDENTIALS_PATH))
    sheet = gc.open_by_key(config.google_sheet_id).sheet1
    rows = _rows_from_result(result, filed_path)
    sheet.append_rows([[r.get(h) for h in CSV_HEADERS] for r in rows])
