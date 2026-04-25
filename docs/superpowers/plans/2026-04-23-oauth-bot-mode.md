# OAuth Bot Mode Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let the Telegram bot and folder watcher use either Claude CLI (oauth) or Anthropic API (api) for extraction, controlled by `DOCKET_MODE` in `.env`.

**Architecture:** New `src/extractor.py` module reads `DOCKET_MODE` from `.env` and dispatches to a `claude --print` subprocess (oauth) or the existing `process_document()` call (api). `start.py` and `src/bot.py` each swap one import and one call.

**Tech Stack:** Python 3.11, python-dotenv, subprocess (stdlib), pytest, pytest-mock

---

## File Map

| File | Change |
|---|---|
| `requirements.txt` | Add `python-dotenv>=1.0.0` |
| `src/extractor.py` | **Create** — `extract_document(file_path, config)` |
| `tests/test_extractor.py` | **Create** — 4 tests |
| `start.py` | Swap import + call (2 lines) |
| `src/bot.py` | Swap import + call (2 lines) |

---

## Task 1: `src/extractor.py`

**Files:**
- Modify: `requirements.txt`
- Create: `src/extractor.py`
- Create: `tests/test_extractor.py`

- [ ] **Step 1: Add python-dotenv to requirements.txt**

Open `requirements.txt` and add one line after the existing entries:

```
python-dotenv>=1.0.0
```

Install it:

```bash
pip install python-dotenv
```

Expected: installs without error.

- [ ] **Step 2: Write the failing tests**

Create `tests/test_extractor.py`:

```python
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
    assert str(f) in args[2]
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
    with patch("src.extractor.subprocess.run", return_value=mock_proc):
        result = extract_document(f, config)
    assert result.issuer == "Starbucks"


def test_extract_document_subprocess_failure(tmp_path, config, monkeypatch):
    monkeypatch.setenv("DOCKET_MODE", "oauth")
    f = tmp_path / "receipt.pdf"
    f.write_bytes(b"pdf")
    mock_proc = MagicMock(returncode=1, stdout="", stderr="fatal error")
    with patch("src.extractor.subprocess.run", return_value=mock_proc):
        with pytest.raises(RuntimeError, match="claude subprocess failed"):
            extract_document(f, config)
```

- [ ] **Step 3: Run the tests to confirm they fail**

```bash
cd /Users/andrew/backup/work/github/docket && pytest tests/test_extractor.py -v
```

Expected: `ModuleNotFoundError: No module named 'src.extractor'` — all 4 fail.

- [ ] **Step 4: Create `src/extractor.py`**

```python
import os
import subprocess
from pathlib import Path
from dotenv import load_dotenv
from src.config import Config
from src.processor import EXTRACTION_PROMPT, DocumentResult, parse_claude_response, process_document

CLAUDE_BIN = "/Users/andrew/.local/bin/claude"
_ENV_FILE = Path(__file__).parent.parent / ".env"


def extract_document(file_path: Path, config: Config) -> DocumentResult:
    load_dotenv(_ENV_FILE)
    mode = os.environ.get("DOCKET_MODE", "oauth")
    if mode == "api":
        return process_document(file_path, config.anthropic_api_key)
    prompt = f"Read {file_path}\n\n{EXTRACTION_PROMPT}"
    completed = subprocess.run(
        [CLAUDE_BIN, "--print", prompt],
        capture_output=True, text=True, timeout=120,
    )
    if completed.returncode != 0:
        raise RuntimeError(f"claude subprocess failed: {completed.stderr}")
    return parse_claude_response(completed.stdout)
```

- [ ] **Step 5: Run the tests to confirm they pass**

```bash
pytest tests/test_extractor.py -v
```

Expected: 4 tests PASS.

- [ ] **Step 6: Run the full test suite to check for regressions**

```bash
pytest --ignore=tests/test_bot.py -v
```

(test_bot.py requires a Telegram token — skip it here; it hasn't changed.)

Expected: all tests PASS.

- [ ] **Step 7: Commit**

```bash
git add requirements.txt src/extractor.py tests/test_extractor.py
git commit -m "feat: add extractor module with DOCKET_MODE dispatch"
```

---

## Task 2: Update Callers

**Files:**
- Modify: `start.py:4-5` and `start.py:20`
- Modify: `src/bot.py:12` and `src/bot.py:104`

- [ ] **Step 1: Update `start.py`**

Replace the `process_document` import (line 4):

```python
from src.extractor import extract_document
```

Replace the call inside `handle_new_file` (line 20):

```python
result = extract_document(file_path, config)
```

The full updated `start.py` looks like this:

```python
from pathlib import Path
from src.config import load_config
from src.exporter import append_to_csv, sync_to_sheets
from src.organizer import organize_document
from src.extractor import extract_document
from src.tracker import is_processed, mark_processed
from src.watcher import InboxWatcher
from src.bot import run_bot


def _make_file_handler(config):
    output_folder = Path(config.output_folder)

    def handle_new_file(file_path: Path) -> None:
        if is_processed(file_path, output_folder):
            print(f"Skip (already processed): {file_path.name}")
            return
        print(f"Processing: {file_path.name}")
        try:
            result = extract_document(file_path, config)
            filed_path = organize_document(file_path, result, output_folder)
            append_to_csv(result, filed_path, output_folder)
            sync_to_sheets(result, filed_path, config)
            mark_processed(filed_path, result.type, filed_path, output_folder)
            print(f"Filed: {filed_path.relative_to(output_folder)}")
        except Exception as e:
            print(f"Error processing {file_path.name}: {e}")

    return handle_new_file


def main() -> None:
    config = load_config()
    inbox = Path(config.inbox_folder)
    inbox.mkdir(parents=True, exist_ok=True)
    print(f"Docket starting — watching: {inbox}")

    watcher = None
    if config.auto_watch:
        watcher = InboxWatcher(inbox, _make_file_handler(config))
        watcher.start()
        print("Folder watcher active.")

    print("Telegram bot starting (Ctrl+C to stop)...")
    try:
        run_bot(config)
    finally:
        if watcher:
            watcher.stop()


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Update `src/bot.py`**

Replace the `process_document` import (line 12):

```python
from src.extractor import extract_document
```

Replace the call inside `handle_upload` (line 104):

```python
result = extract_document(tmp_path, config)
```

- [ ] **Step 3: Run the full test suite**

```bash
pytest --ignore=tests/test_bot.py -v
```

Expected: all tests PASS.

- [ ] **Step 4: Commit**

```bash
git add start.py src/bot.py
git commit -m "feat: wire start.py and bot.py to use extractor with DOCKET_MODE"
```
