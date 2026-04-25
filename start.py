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
