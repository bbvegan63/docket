import pytest
from pathlib import Path
from src.processor import DocumentResult, Transaction
from src.organizer import build_output_filename, build_output_path, organize_document

@pytest.fixture
def statement_result():
    return DocumentResult(
        type="statement", issuer="American Express", date="2026-02-02",
        currency="HKD", total=3652.35, language="Chinese",
        period_end="2026-02-02", raw_summary="# Amex\nTotal: HKD 3652.35",
    )

@pytest.fixture
def receipt_result():
    return DocumentResult(
        type="receipt", issuer="Netflix", date="2026-01-07",
        currency="HKD", total=73.00, language="English",
        raw_summary="# Netflix\nTotal: HKD 73.00",
    )

def test_build_output_filename_statement(statement_result):
    name = build_output_filename(statement_result, ".pdf")
    assert name.startswith("2026-02-")
    assert "hkd3652" in name
    assert name.endswith(".pdf")

def test_build_output_filename_receipt(receipt_result):
    name = build_output_filename(receipt_result, ".jpg")
    assert name.startswith("2026-01-07-")
    assert "hkd73" in name
    assert name.endswith(".jpg")

def test_build_output_path_statement(statement_result, tmp_output_folder):
    path = build_output_path(statement_result, tmp_output_folder)
    assert "2026" in str(path)
    assert "02" in str(path)
    assert "statements" in str(path)

def test_build_output_path_receipt(receipt_result, tmp_output_folder):
    path = build_output_path(receipt_result, tmp_output_folder)
    assert "receipts" in str(path)

def test_organize_document_moves_file(statement_result, tmp_path, tmp_output_folder):
    src = tmp_path / "original.pdf"
    src.write_bytes(b"PDF content")
    filed_path = organize_document(src, statement_result, tmp_output_folder)
    assert filed_path.exists()
    assert not src.exists()
    assert "statements" in str(filed_path)

def test_organize_document_writes_markdown_summary(statement_result, tmp_path, tmp_output_folder):
    src = tmp_path / "original.pdf"
    src.write_bytes(b"PDF content")
    filed_path = organize_document(src, statement_result, tmp_output_folder)
    summary = filed_path.with_suffix(".md")
    assert summary.exists()
    assert "Amex" in summary.read_text()

def test_organize_document_unknown_type_goes_to_unprocessed(tmp_path, tmp_output_folder):
    result = DocumentResult(
        type="unknown", issuer="Mystery", date="2026-01-01",
        currency="HKD", total=0.0, language="English", raw_summary="unknown",
    )
    src = tmp_path / "mystery.pdf"
    src.write_bytes(b"content")
    filed_path = organize_document(src, result, tmp_output_folder)
    assert "unprocessed" in str(filed_path)
