# Docket

Personal document inbox for financial statements, receipts, invoices, and tax documents (PDF or image). Claude AI reads each file, extracts structured data, and files everything into an organized folder hierarchy with a Markdown summary alongside each document.

## How it works

Three entry points feed one processing engine:

```
DROP FILE IN FOLDER        CLAUDE CLI/DESKTOP         TELEGRAM (remote)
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

## Output structure

```
finances/
├── inbox/                         ← drop zone for new files
├── 2026/
│   └── 04/
│       ├── statements/
│       │   ├── 2026-04-amex-hkd5258.pdf
│       │   └── 2026-04-amex-hkd5258.md   ← summary alongside each file
│       ├── receipts/
│       └── tax/
├── exports/
│   └── expenses.csv               ← running log, all documents appended
└── .docsinbox/
    ├── config.json
    └── processed.log
```

Document types: `statement`, `receipt`, `tax`, `invoice`, `bank`

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python configure.py       # guided config wizard — creates ~/.docket/config.json
```

## Running

```bash
python start.py           # launches folder watcher + Telegram bot
```

`start.py` watches `inbox/` for new files and starts the Telegram bot. Press `Ctrl+C` to stop.

## Extraction modes

Set `DOCKET_MODE` in `.env`:

| Value | How extraction works | Requires |
|---|---|---|
| `oauth` (default) | Claude CLI/Desktop reads the file directly | Active Claude CLI/Desktop session |
| `api` | Python calls the Anthropic API | API key in `~/.docket/config.json` |

Both modes produce identical output.

## Claude CLI commands

When opened in the finances folder, Claude CLI/Desktop supports:

| Command | Action |
|---|---|
| `/scan` | Process all new files in `inbox/` |
| `/scan <filename>` | Process one specific file |
| `/status` | Show last 10 processed files |
| `/find <keyword>` | Search summaries and CSV |
| `/summary 2026-04` | Monthly digest |
| `/export` | Regenerate CSV and sync Google Sheet |

## Telegram bot

Private bot — only configured Telegram usernames can interact with it. Send a document file to start the interactive filing flow. Bot commands: `/status`, `/summary`, `/help`.

## Configuration

`~/.docket/config.json` (created by `configure.py`):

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

## Components

| File | Purpose |
|---|---|
| `start.py` | Entry point — launches watcher and bot |
| `src/watcher.py` | Monitors `inbox/` for new files |
| `src/bot.py` | Telegram bot — handles uploads and commands |
| `src/extractor.py` | Claude AI document reading and data extraction |
| `src/organizer.py` | File renaming, moving, folder creation |
| `src/exporter.py` | CSV append and Google Sheet sync |
| `src/tracker.py` | Deduplication via `processed.log` |
| `src/renderer.py` | Markdown summary generation |
| `configure.py` | One-time guided configuration wizard |

## Dependencies

- `anthropic` — Claude AI document extraction
- `python-telegram-bot` — Telegram bot
- `watchdog` — folder monitoring
- `gspread` + `google-auth` — Google Sheets sync
- `pypdf` — PDF pre-processing
- `Pillow` — image pre-processing

## Testing

```bash
pytest
```
