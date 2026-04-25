# OAuth Bot Mode Design

## Goal

Allow the Telegram bot and folder watcher to extract documents using either Claude CLI (oauth, no API credits) or the Anthropic API (api), controlled by `DOCKET_MODE` in `.env` — matching how `/scan` already works.

## Motivation

Enable side-by-side comparison of extraction accuracy between oauth (Claude CLI subscription) and api (Anthropic API) modes by uploading the same document via Telegram and switching `.env` between runs.

---

## Architecture

A new module `src/extractor.py` becomes the single extraction entry point for all runtime paths (bot, watcher). It reads `DOCKET_MODE` from `.env` and dispatches to the appropriate backend. `src/processor.py` is unchanged — it remains the API backend.

```
Telegram upload / folder watcher
        │
        ▼
src/extractor.py :: extract_document(file_path, config)
        │
        ├── DOCKET_MODE=oauth → claude --print subprocess → parse_claude_response()
        └── DOCKET_MODE=api  → process_document(file_path, api_key)  [existing]
        │
        ▼
DocumentResult  →  organizer / exporter / tracker  [unchanged]
```

---

## Components

### `src/extractor.py`

**`extract_document(file_path: Path, config: Config) -> DocumentResult`**

1. Loads `.env` with `python-dotenv` (`load_dotenv()`)
2. Reads `DOCKET_MODE` from environment, defaults to `"oauth"`
3. **oauth path:**
   - Builds prompt: `f"Read {file_path}\n\n{EXTRACTION_PROMPT}"` (imports `EXTRACTION_PROMPT` from `src.processor`)
   - Runs: `subprocess.run([CLAUDE_BIN, "--print", prompt], capture_output=True, text=True, timeout=120)`
   - Raises `RuntimeError` if return code is non-zero
   - Parses stdout with `parse_claude_response()` (imports from `src.processor`)
4. **api path:**
   - Calls `process_document(file_path, config.anthropic_api_key)` (imports from `src.processor`)

**Constants:**
- `CLAUDE_BIN = "/Users/andrew/.local/bin/claude"`

---

### `start.py` (watcher)

Replace:
```python
result = process_document(file_path, config.anthropic_api_key)
```
With:
```python
result = extract_document(file_path, config)
```

Update import: `from src.extractor import extract_document`

---

### `src/bot.py` (Telegram)

Replace:
```python
result = process_document(tmp_path, config.anthropic_api_key)
```
With:
```python
result = extract_document(tmp_path, config)
```

Update import: `from src.extractor import extract_document`

---

## Error Handling

- Non-zero `claude --print` exit code → `RuntimeError("claude subprocess failed: <stderr>")`
- JSON parse failure → existing `ValueError` from `parse_claude_response()`, propagates up unchanged
- Both callers (`start.py`, `bot.py`) already have try/except around extraction — no new handling needed

---

## Testing

- `test_extract_document_oauth_mode`: mock `subprocess.run`, assert it's called with `CLAUDE_BIN` and `--print`, assert returned `DocumentResult` matches parsed JSON
- `test_extract_document_api_mode`: mock `process_document`, assert it's called with `api_key`, assert result passes through
- `test_extract_document_defaults_to_oauth`: call without setting `DOCKET_MODE`, assert subprocess path is taken
- `test_extract_document_subprocess_failure`: mock non-zero return code, assert `RuntimeError` is raised

Existing tests for `process_document`, `bot.py`, and `start.py` do not need changes.

---

## What Does Not Change

- `src/processor.py` — untouched
- `CLAUDE.md` — `/scan` oauth path already works inline; no change needed
- `src/organizer.py`, `src/exporter.py`, `src/tracker.py` — untouched
- Config schema — no new fields
