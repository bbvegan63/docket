# Docket — Design Spec
**Date:** 2026-04-23
**Status:** Approved

## Overview

A personal document processing pipeline that accepts financial statements and receipts (PDF or image), extracts key data with Claude AI, and files everything into an organized folder structure. Three entry points: drop a file in a folder, use Claude CLI/Desktop commands, or send via Telegram when away from desk. Runs locally on Mac; designed to port to cloud/team later.

---

## Architecture

Three entry points feed one processing engine:

```
DROP FILE IN FOLDER        CLAUDE CLI/DESKTOP         TELEGRAM (remote)
        │                          │                          │
        ▼                          ▼                          ▼
  Folder Watcher           /scan slash command         Telegram Bot
        │                          │                          │
        └──────────────────────────┴──────────────────────────┘
                                   │
                           Document Processor
                           (Claude AI reads file,
                            extracts key data)
                                   │
                   ┌───────────────┼───────────────┐
                   ▼               ▼               ▼
            Organized file    CSV / Google     Markdown
            YYYY/MM/type/      Sheet log       summary
```

---

## Folder Structure

```
finances/                          ← configurable root, point at any folder
│
├── inbox/                         ← drop zone for new files
├── unprocessed/                   ← files Claude could not read clearly
│
├── 2026/
│   ├── 02/
│   │   ├── statements/
│   │   │   ├── 2026-02-amex-hkd3652.pdf
│   │   │   └── 2026-02-amex-hkd3652.md    ← summary alongside each file
│   │   ├── receipts/
│   │   │   ├── 2026-02-06-base44-usd50.jpg
│   │   │   └── 2026-02-06-base44-usd50.md
│   │   └── tax/
│   │       └── 2026-02-form5500.pdf
│   └── 01/
│       └── ...
│
├── exports/
│   ├── expenses.csv               ← running log, all documents appended
│   └── expenses-2026-02.csv       ← monthly slice
│
└── .docsinbox/
    ├── config.json                ← folder path, tokens, credentials
    └── processed.log              ← tracks already-processed files
```

Document types supported: `statements`, `receipts`, `tax`, `invoices`, `bank`

---

## Document Processor

Handles PDFs and images. Multi-language (no restriction), multi-currency (no restriction).

**Extracted fields (all document types):**

| Field | Description |
|---|---|
| `type` | statement / receipt / tax / invoice / bank |
| `issuer` | merchant or institution name |
| `date` | document date or period end |
| `period` | date range if applicable |
| `currency` | primary currency |
| `total` | total amount |
| `language` | detected language |
| `transactions` | line items if applicable |
| `foreign_amounts` | original foreign currency amounts if converted |

**Output per document:**

1. File renamed and moved to `YYYY/MM/type/`
2. Markdown summary saved alongside (same name, `.md` extension)
3. Row(s) appended to `exports/expenses.csv`
4. Google Sheet updated
5. Entry added to `.docsinbox/processed.log`

**Sample markdown summary:**

```markdown
# Amex Statement — Feb 2026
Period: Jan 3 – Feb 2, 2026
Total due: HKD 3,652.35

| Date   | Merchant      | HKD      | Foreign     |
|--------|---------------|----------|-------------|
| Jan 6  | BASE44        | 397.23   | USD 50.00   |
| Jan 7  | Netflix       | 73.00    |             |
| Jan 11 | NordVPN       | 1,169.00 |             |
| Jan 13 | Dropbox       | 953.53   | USD 119.88  |
```

**Deduplication:** `processed.log` stores file hash + path. Re-dropped files are skipped unless `/scan --force` is used.

---

## Telegram Bot

Private bot — only the configured Telegram username can interact with it.

**Interactive flow:**

```
User sends file →
Bot previews document (type, issuer, total) →
Bot offers choices:
  1. File it + extract all data
  2. File it only
  3. Show transactions first
  4. Discard

User replies with number →
Bot processes and confirms with filed path + counts
```

**For unclear images:**

```
Bot: Image quality is low — I can see this may be a receipt but
     cannot read the amount clearly.
     1. Try again with a clearer photo
     2. File as-is under receipts/unprocessed/
     3. Discard
```

**Bot commands:**

| Command | Action |
|---|---|
| `/start` | Welcome message and instructions |
| `/status` | Show last 5 processed files |
| `/summary` | Monthly digest for current month |
| `/help` | List all commands |

---

## Claude CLI / Desktop Commands

Defined in `CLAUDE.md` at the root of the finances folder. Claude always has project context when opened in this folder.

| Command | Action |
|---|---|
| `/scan` | Process all new files in inbox/ |
| `/scan <filename>` | Process one specific file |
| `/status` | Show recently processed files |
| `/find <keyword>` | Search summaries and CSV |
| `/summary 2026-02` | Monthly digest for given month |
| `/export` | Regenerate CSV and Google Sheet from all files |

**Sample `/summary` output:**

```
## February 2026 Summary

Statements:  2 files    HKD 3,652.35
Receipts:    5 files    HKD 2,140.00
             ──────────────────────
Total:       7 files    HKD 5,792.35

Top merchants:
  NordVPN         HKD 1,169.00
  Dropbox         HKD   953.53
  HKTV Shopping   HKD   551.40
```

---

## Configuration

Single file: `.docsinbox/config.json`

```json
{
  "inbox_folder": "~/Documents/finances/inbox",
  "output_folder": "~/Documents/finances",
  "telegram_bot_token": "...",
  "telegram_allowed_users": ["your-telegram-username"],
  "google_sheet_id": "...",
  "auto_watch": true
}
```

---

## Setup (one-time)

```bash
pip install -r requirements.txt   # install dependencies
python setup.py                   # guided config wizard
python start.py                   # launch watcher + bot
```

`setup.py` adds `start.py` to Mac login items so it starts automatically on boot.

---

## Components

| File | Purpose |
|---|---|
| `start.py` | Entry point — launches watcher and bot together |
| `watcher.py` | Monitors inbox/ for new files using watchdog |
| `bot.py` | Telegram bot — handles uploads and commands |
| `processor.py` | Claude AI document reading and data extraction |
| `organizer.py` | File renaming, moving, folder creation |
| `exporter.py` | CSV append and Google Sheet sync |
| `setup.py` | One-time guided configuration wizard |
| `CLAUDE.md` | Slash command definitions for Claude CLI/Desktop |
| `requirements.txt` | Python dependencies |

---

## Cloud / Team Migration Path

The system is designed so `start.py` runs identically on a server. To migrate:

1. Copy project to server
2. Update `config.json`: point `output_folder` to shared Google Drive or S3
3. Add team members to `telegram_allowed_users` array
4. Run `python start.py` on server — Telegram bot token stays the same

No core logic changes required.

---

## Dependencies

- `watchdog` — folder monitoring
- `python-telegram-bot` — Telegram bot
- `anthropic` — Claude API for document processing
- `gspread` + `google-auth` — Google Sheets sync
- `pypdf` — PDF pre-processing fallback
- `Pillow` — image pre-processing

---

## Out of Scope (this version)

- Web UI
- Multi-user permissions beyond Telegram allowlist
- Automatic bank account sync
- Budget alerts or spending analysis
