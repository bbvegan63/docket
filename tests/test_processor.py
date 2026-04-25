import json
import pytest
from src.processor import Transaction, DocumentResult, parse_claude_response

def test_transaction_defaults():
    t = Transaction(date="2026-01-06", merchant="Netflix", amount=73.00, currency="HKD")
    assert t.foreign_amount is None
    assert t.foreign_currency is None

def test_document_result_defaults():
    r = DocumentResult(
        type="statement", issuer="Amex", date="2026-02-02",
        currency="HKD", total=3652.35, language="Chinese",
    )
    assert r.confidence == "high"
    assert r.transactions == []
    assert r.period_start is None

def test_parse_claude_response_full():
    raw = json.dumps({
        "type": "statement",
        "issuer": "American Express",
        "date": "2026-02-02",
        "period_start": "2026-01-03",
        "period_end": "2026-02-02",
        "currency": "HKD",
        "total": 3652.35,
        "language": "Chinese",
        "confidence": "high",
        "transactions": [
            {"date": "2026-01-07", "merchant": "Netflix", "amount": 73.00,
             "currency": "HKD", "foreign_amount": None, "foreign_currency": None}
        ],
        "summary_markdown": "# Amex\nTotal: HKD 3652.35"
    })
    result = parse_claude_response(raw)
    assert result.type == "statement"
    assert result.total == 3652.35
    assert len(result.transactions) == 1
    assert result.transactions[0].merchant == "Netflix"
    assert result.raw_summary == "# Amex\nTotal: HKD 3652.35"

def test_parse_claude_response_low_confidence():
    raw = json.dumps({
        "type": "receipt", "issuer": "Unknown", "date": "2026-01-01",
        "period_start": None, "period_end": None, "currency": "HKD",
        "total": 0.0, "language": "English", "confidence": "low",
        "transactions": [], "summary_markdown": "Unreadable"
    })
    result = parse_claude_response(raw)
    assert result.confidence == "low"

def test_parse_claude_response_invalid_json_raises():
    with pytest.raises(ValueError, match="Could not parse"):
        parse_claude_response("not json at all")

from unittest.mock import MagicMock
from src.processor import process_document

MOCK_AMEX_JSON = json.dumps({
    "type": "statement", "issuer": "American Express", "date": "2026-02-02",
    "period_start": "2026-01-03", "period_end": "2026-02-02",
    "currency": "HKD", "total": 3652.35, "language": "Chinese", "confidence": "high",
    "transactions": [
        {"date": "2026-01-07", "merchant": "Netflix", "amount": 73.00,
         "currency": "HKD", "foreign_amount": None, "foreign_currency": None}
    ],
    "summary_markdown": "# Amex\nTotal: HKD 3652.35"
})

def test_process_pdf_calls_claude_and_returns_result(sample_pdf, mocker):
    mock_client = MagicMock()
    mock_client.messages.create.return_value = MagicMock(
        content=[MagicMock(text=MOCK_AMEX_JSON)]
    )
    mocker.patch("src.processor.anthropic.Anthropic", return_value=mock_client)

    result = process_document(sample_pdf, api_key="sk-ant-fake")

    assert result.type == "statement"
    assert result.total == 3652.35
    mock_client.messages.create.assert_called_once()

def test_process_image_calls_claude_with_image_content(tmp_path, mocker):
    img = tmp_path / "receipt.jpg"
    img.write_bytes(b"\xff\xd8\xff" + b"\x00" * 100)

    mock_client = MagicMock()
    mock_client.messages.create.return_value = MagicMock(
        content=[MagicMock(text=json.dumps({
            "type": "receipt", "issuer": "Starbucks", "date": "2026-01-10",
            "period_start": None, "period_end": None,
            "currency": "HKD", "total": 58.00, "language": "English", "confidence": "high",
            "transactions": [{"date": "2026-01-10", "merchant": "Starbucks", "amount": 58.00,
                               "currency": "HKD", "foreign_amount": None, "foreign_currency": None}],
            "summary_markdown": "# Starbucks\nTotal: HKD 58.00"
        }))]
    )
    mocker.patch("src.processor.anthropic.Anthropic", return_value=mock_client)

    result = process_document(img, api_key="sk-ant-fake")
    assert result.type == "receipt"
    assert result.issuer == "Starbucks"

def test_process_unsupported_extension_raises(tmp_path, mocker):
    doc = tmp_path / "file.docx"
    doc.write_bytes(b"content")
    mocker.patch("src.processor.anthropic.Anthropic", return_value=MagicMock())
    with pytest.raises(ValueError, match="Unsupported file type"):
        process_document(doc, api_key="sk-ant-fake")
