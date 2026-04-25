import html
import logging
import tempfile
from pathlib import Path

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (Application, CallbackQueryHandler, CommandHandler,
                           MessageHandler, filters)

from src.config import Config
from src.exporter import append_to_csv, sync_to_sheets
from src.organizer import organize_document
from src.extractor import extract_document
from src.tracker import get_recent, mark_processed

logger = logging.getLogger(__name__)


def _esc(s) -> str:
    return html.escape(str(s or ""))


def _is_allowed(update: Update, config: Config) -> bool:
    return update.effective_user.username in config.telegram_allowed_users


def _build_preview_keyboard(session_key: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ File & extract", callback_data=f"{session_key}:full")],
        [InlineKeyboardButton("📁 File only",      callback_data=f"{session_key}:file_only")],
        [InlineKeyboardButton("📋 Preview transactions", callback_data=f"{session_key}:preview")],
        [InlineKeyboardButton("🗑️ Discard",         callback_data=f"{session_key}:discard")],
    ])


async def start_command(update: Update, context) -> None:
    await update.message.reply_text(
        "👋 <b>Welcome to Docket!</b>\n\n"
        "Send me a PDF or photo of a financial document.\n\n"
        "/status — recently processed files\n"
        "/summary — this month's digest\n"
        "/help — show this message",
        parse_mode="HTML",
    )


async def status_command(update: Update, context) -> None:
    config: Config = context.bot_data["config"]
    if not _is_allowed(update, config):
        return
    recent = get_recent(10, Path(config.output_folder))
    if not recent:
        await update.message.reply_text("No documents processed yet.")
        return
    lines = ["<b>Recent</b>\n"]
    for r in reversed(recent):
        dt = r.get("processed_at", "")[:10]
        doc_type = r.get("doc_type", "?")
        name = Path(r.get("filed_path", r.get("original", "?"))).name
        lines.append(f"<code>{_esc(dt)}</code>  {_esc(doc_type)}  —  {_esc(name)}")
    await update.message.reply_text("\n".join(lines), parse_mode="HTML")


async def summary_command(update: Update, context) -> None:
    import csv
    from datetime import date
    from src.renderer import render_summary
    config: Config = context.bot_data["config"]
    if not _is_allowed(update, config):
        return
    if context.args:
        prefix = context.args[0]
    else:
        now = date.today()
        prefix = f"{now.year}-{now.month:02d}"
    csv_path = Path(config.output_folder) / "exports" / "expenses.csv"
    if not csv_path.exists():
        await update.message.reply_text("No expenses recorded yet.")
        return
    with open(csv_path, newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r.get("date", "").startswith(prefix)]
    if not rows:
        await update.message.reply_text(f"No expenses for {prefix}.")
        return

    currency = rows[0].get("currency", "")
    by_type: dict[str, tuple[int, float]] = {}
    merchants: dict[str, float] = {}
    for r in rows:
        count, total = by_type.get(r["doc_type"], (0, 0.0))
        by_type[r["doc_type"]] = (count + 1, total + float(r.get("amount") or 0))
        m = r.get("merchant") or r.get("issuer") or "?"
        merchants[m] = merchants.get(m, 0.0) + float(r.get("amount") or 0)

    grand_count = sum(c for c, _ in by_type.values())
    grand_total = sum(t for _, t in by_type.values())
    merchants_sorted = sorted(merchants.items(), key=lambda x: -x[1])

    img_bytes = render_summary(prefix, currency, by_type, merchants_sorted, grand_count, grand_total)
    await update.message.reply_photo(photo=img_bytes)


async def handle_upload(update: Update, context) -> None:
    config: Config = context.bot_data["config"]
    if not _is_allowed(update, config):
        await update.message.reply_text("Not authorized.")
        return
    await update.message.reply_text("⏳ Reading document…")
    if update.message.document:
        tg_file = await update.message.document.get_file()
        suffix = Path(tg_file.file_path).suffix or ".pdf"
    elif update.message.photo:
        tg_file = await update.message.photo[-1].get_file()
        suffix = ".jpg"
    else:
        await update.message.reply_text("Please send a PDF or image.")
        return
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        await tg_file.download_to_drive(tmp.name)
        tmp_path = Path(tmp.name)
    try:
        result = extract_document(tmp_path, config)
    except Exception as e:
        await update.message.reply_text(f"❌ Could not read document: {_esc(str(e))}")
        tmp_path.unlink(missing_ok=True)
        return

    session_key = str(update.message.message_id)
    context.bot_data[session_key] = {"result": result, "tmp_path": str(tmp_path)}

    warn = "⚠️ <b>Low confidence</b> — fields may be inaccurate.\n\n" if result.confidence == "low" else ""
    period_line = ""
    if result.period_start and result.period_end:
        period_line = f"\nPeriod   {_esc(result.period_start)} → {_esc(result.period_end)}"
    preview = (
        f"{warn}"
        f"📄 <b>{_esc(result.issuer)}</b>\n"
        f"<code>"
        f"Type     {_esc(result.type)}\n"
        f"Date     {_esc(result.date)}{period_line}\n"
        f"Total    {_esc(result.currency)} {result.total:,.2f}\n"
        f"Lines    {len(result.transactions)} transaction{'s' if len(result.transactions) != 1 else ''}"
        f"</code>\n\n"
        "What would you like to do?"
    )
    await update.message.reply_text(preview, parse_mode="HTML",
                                     reply_markup=_build_preview_keyboard(session_key))


async def handle_callback(update: Update, context) -> None:
    query = update.callback_query
    await query.answer()
    config: Config = context.bot_data["config"]
    session_key, action = query.data.rsplit(":", 1)
    session = context.bot_data.get(session_key)
    if not session:
        await query.edit_message_text("Session expired. Please re-send the file.")
        return
    result = session["result"]
    tmp_path = Path(session["tmp_path"])
    output_folder = Path(config.output_folder)

    if action == "discard":
        tmp_path.unlink(missing_ok=True)
        del context.bot_data[session_key]
        await query.edit_message_text("🗑️ Discarded.")
        return

    if action == "preview":
        if result.transactions:
            from src.renderer import render_transactions
            img_bytes = render_transactions(result)
            await query.message.reply_photo(
                photo=img_bytes,
                caption=f"📋 <b>{_esc(result.issuer)}</b>  ·  {len(result.transactions)} transactions",
                parse_mode="HTML",
            )
        else:
            await query.message.reply_text("No transactions to preview.")
        return

    filed_path = organize_document(tmp_path, result, output_folder)
    mark_processed(filed_path, result.type, filed_path, output_folder)

    if action == "full":
        append_to_csv(result, filed_path, output_folder)
        sync_to_sheets(result, filed_path, config)
        txn_count = len(result.transactions) or 1
        sheets_line = "\n✅ Google Sheet updated" if config.google_sheet_id else ""
        msg = (
            f"✅ Filed → <code>{_esc(str(filed_path.relative_to(output_folder)))}</code>\n"
            f"✅ {txn_count} row(s) added to CSV{sheets_line}"
        )
    else:
        msg = f"✅ Filed → <code>{_esc(str(filed_path.relative_to(output_folder)))}</code>"

    del context.bot_data[session_key]
    await query.edit_message_text(msg, parse_mode="HTML")


def build_application(config: Config) -> Application:
    app = Application.builder().token(config.telegram_bot_token).build()
    app.bot_data["config"] = config
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("help", start_command))
    app.add_handler(CommandHandler("status", status_command))
    app.add_handler(CommandHandler("summary", summary_command))
    app.add_handler(MessageHandler(filters.Document.ALL | filters.PHOTO, handle_upload))
    app.add_handler(CallbackQueryHandler(handle_callback))
    return app


def run_bot(config: Config) -> None:
    build_application(config).run_polling()
