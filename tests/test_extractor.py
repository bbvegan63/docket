import json
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch

from src.extractor import extract_document, CLAUDE_BIN
from src.processor import DocumentResult
from src.config import Config

MOCK_JSON = json.dumps({
    "type": "receipt", "issuer": "Starbucks", "date": "2026-01-10",
    "period_start": None, "period_end": None,
    "currency": "HKD", "total": 58.00, "language": "English", "confidence": "high",
    "transactions": [{"date": "2026-01-10", "merchant": "Starbucks", "amount": 58.00,
                       "currency": "HKD", "foreign_amount": None, "foreign_currency": None}],
    "summary_markdown": "# Starbucks\nTotal: HKD 58.00"
})

@pytest.fixture
def config():
    return Config(
        inbox_folder="/tmp/inbox",
        output_folder="/tmp/output",
        telegram_bot_token="fake-token",
        telegram_allowed_users=[],
        google_sheet_id="",
        anthropic_api_key="sk-ant-fake",
    )


def test_extract_document_oauth_mode(tmp_path, config, monkeypatch):
    monkeypatch.setenv("DOCKET_MODE", "oauth")
    f = tmp_path / "receipt.pdf"
    f.write_bytes(b"pdf")
    mock_proc = MagicMock(returncode=0, stdout=MOCK_JSON, stderr="")
    with patch("src.extractor.subprocess.run", return_value=mock_proc) as mock_run:
        result = extract_document(f, config)
    args = mock_run.call_args[0][0]
    assert args[0] == CLAUDE_BIN
    assert args[1] == "--print"
    assert args[2] == "--dangerously-skip-permissions"
    assert str(f) in args[3]
    assert result.issuer == "Starbucks"


def test_extract_document_api_mode(tmp_path, config, monkeypatch):
    monkeypatch.setenv("DOCKET_MODE", "api")
    f = tmp_path / "receipt.pdf"
    f.write_bytes(b"pdf")
    with patch("src.extractor.process_document") as mock_pd:
        mock_pd.return_value = MagicMock(spec=DocumentResult)
        result = extract_document(f, config)
    mock_pd.assert_called_once_with(f, "sk-ant-fake")
    assert result is mock_pd.return_value


def test_extract_document_defaults_to_oauth(tmp_path, config, monkeypatch):
    monkeypatch.delenv("DOCKET_MODE", raising=False)
    f = tmp_path / "receipt.pdf"
    f.write_bytes(b"pdf")
    mock_proc = MagicMock(returncode=0, stdout=MOCK_JSON, stderr="")
    with patch("src.extractor.subprocess.run", return_value=mock_proc) as mock_run:
        result = extract_document(f, config)
    args = mock_run.call_args[0][0]
    assert args[0] == CLAUDE_BIN
    assert result.issuer == "Starbucks"


def test_extract_document_subprocess_failure(tmp_path, config, monkeypatch):
    monkeypatch.setenv("DOCKET_MODE", "oauth")
    f = tmp_path / "receipt.pdf"
    f.write_bytes(b"pdf")
    mock_proc = MagicMock(returncode=1, stdout="", stderr="fatal error")
    with patch("src.extractor.subprocess.run", return_value=mock_proc):
        with pytest.raises(RuntimeError, match="claude subprocess failed"):
            extract_document(f, config)
