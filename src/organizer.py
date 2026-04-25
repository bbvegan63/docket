import re
import shutil
from pathlib import Path
from src.processor import DocumentResult

TYPE_TO_FOLDER = {
    "statement": "statements",
    "receipt": "receipts",
    "tax": "tax",
    "invoice": "invoices",
    "bank": "bank",
    "unknown": "unprocessed",
}


def _slugify(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s-]", "", text)
    text = re.sub(r"\s+", "-", text.strip())
    return text[:20].rstrip("-")


def build_output_filename(result: DocumentResult, suffix: str) -> str:
    date_part = result.period_end or result.date
    issuer_slug = _slugify(result.issuer)
    currency = result.currency.lower()
    amount = str(int(result.total))
    if result.type == "statement":
        year_month = date_part[:7]
        return f"{year_month}-{issuer_slug}-{currency}{amount}{suffix}"
    return f"{date_part}-{issuer_slug}-{currency}{amount}{suffix}"


def build_output_path(result: DocumentResult, output_folder: Path) -> Path:
    date_part = result.period_end or result.date
    year, month = date_part[:4], date_part[5:7]
    folder_name = TYPE_TO_FOLDER.get(result.type, "unprocessed")
    return output_folder / year / month / folder_name


def organize_document(source_path: Path, result: DocumentResult, output_folder: Path) -> Path:
    dest_dir = build_output_path(result, output_folder)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_path = dest_dir / build_output_filename(result, source_path.suffix)
    shutil.move(str(source_path), dest_path)
    dest_path.with_suffix(".md").write_text(result.raw_summary, encoding="utf-8")
    return dest_path
