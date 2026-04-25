# Docket

Personal document inbox. Accepts financial statements, receipts, invoices, tax docs (PDF or image).
Organizes into `YYYY/MM/type/`, extracts data to CSV and Google Sheets, saves a markdown summary alongside each file.

Config: `~/.docket/config.json` — run `python configure.py` to set up.

## Mode

Read `.env` at the project root to get `DOCKET_MODE`:

| Value | How extraction works | Requires |
|---|---|---|
| `oauth` (default) | Claude reads the file directly and extracts data using its own intelligence | Claude CLI/Desktop session |
| `api` | Python calls the Anthropic API via `src/processor.py` | API credits in `~/.docket/config.json` |

Both modes feed the same Python pipeline (organizer, exporter, tracker), so output is directly comparable.

---

## /scan

Process all new files in the configured inbox folder.

**Setup (both modes):**
1. Read `.env` — get `DOCKET_MODE` (default: `oauth`)
2. Load config with `load_config()` from `src/config.py`
3. Set `output_folder = Path(config.output_folder)`
4. List files in `config.inbox_folder` matching extensions: `.pdf .jpg .jpeg .png .webp`
5. For each file: check `is_processed(file, output_folder)` from `src/tracker.py` — skip if true

**Extraction — if DOCKET_MODE=oauth:**

6. Use the Read tool to read the file
7. Extract these fields from the document content:
   - `type`: `statement` / `receipt` / `tax` / `invoice` / `bank` / `unknown`
   - `issuer`: institution or merchant name
   - `date`: YYYY-MM-DD (document date or period end date)
   - `period_start`, `period_end`: YYYY-MM-DD or `None`
   - `currency`: 3-letter code (e.g. `HKD`, `USD`)
   - `total`: numeric total amount (no currency symbol)
   - `language`: detected language
   - `confidence`: `high` or `low` (low if image is blurry or fields are unclear)
   - `transactions`: list of line items — each has `date`, `merchant`, `amount`, `currency`, `foreign_amount`, `foreign_currency`
   - `raw_summary`: complete markdown summary (title, period, total, transactions table if applicable)
8. Construct and run the pipeline in Python:

```python
from src.processor import DocumentResult, Transaction
from src.organizer import organize_document
from src.exporter import append_to_csv, sync_to_sheets
from src.tracker import mark_processed
from src.config import load_config
from pathlib import Path

config = load_config()
output_folder = Path(config.output_folder)

result = DocumentResult(
    type="<extracted>",
    issuer="<extracted>",
    date="<extracted YYYY-MM-DD>",
    currency="<extracted>",
    total=<extracted float>,
    language="<extracted>",
    period_start="<extracted or None>",
    period_end="<extracted or None>",
    confidence="<high or low>",
    raw_summary="<extracted markdown>",
    transactions=[
        Transaction(date="YYYY-MM-DD", merchant="name", amount=0.00,
                    currency="HKD", foreign_amount=None, foreign_currency=None),
        # one entry per transaction
    ],
)

filed_path = organize_document(Path("<inbox file path>"), result, output_folder)
append_to_csv(result, filed_path, output_folder)
sync_to_sheets(result, filed_path, config)
mark_processed(filed_path, result.type, filed_path, output_folder)
print(f"Filed: {filed_path.relative_to(output_folder)}")
print(f"Transactions: {len(result.transactions)}")
```

**Extraction — if DOCKET_MODE=api:**

6. Run: `python scripts/run_processor.py <file_path>`
7. Parse the printed JSON as a `DocumentResult`
8. Run the same pipeline (organize, CSV, sheets, tracker) as above

**Report (both modes):**
- For each file: `filename → filed path (type, N transactions)`
- Any errors or skipped files

---

## /scan <filename>

Process a single named file. Same steps as `/scan` but for one file only.
Look in `config.inbox_folder` first, then current directory.

---

## /status

Show the last 10 processed files.
Call `get_recent(10, output_folder)` from `src/tracker.py`.
Format: `filename (type) → filed_path — processed_at`

---

## /find <keyword>

Search for keyword across:
1. All `.md` files under `config.output_folder`
2. `config.output_folder/exports/expenses.csv` (merchant and issuer columns)

Return matching filenames and the line/summary that matched.

---

## /summary <YYYY-MM>

Monthly digest. Read `config.output_folder/exports/expenses.csv`.
Filter rows where `date` starts with `YYYY-MM`.
Show:
- Total by doc_type with count and sum
- Top 10 merchants by amount
- Grand total

---

## /export

Regenerate `exports/expenses.csv` from scratch by reading all `.md` summary files,
then sync to Google Sheets.
Warn if `config.google_sheet_id` is empty.
