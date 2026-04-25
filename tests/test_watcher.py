from pathlib import Path
from unittest.mock import MagicMock
from watchdog.events import FileCreatedEvent
from src.watcher import InboxHandler, SUPPORTED_EXTENSIONS


def test_handler_calls_callback_for_pdf():
    callback = MagicMock()
    handler = InboxHandler(callback)
    event = FileCreatedEvent("/tmp/inbox/statement.pdf")
    handler.on_created(event)
    callback.assert_called_once_with(Path("/tmp/inbox/statement.pdf"))


def test_handler_calls_callback_for_jpg():
    callback = MagicMock()
    handler = InboxHandler(callback)
    event = FileCreatedEvent("/tmp/inbox/receipt.jpg")
    handler.on_created(event)
    callback.assert_called_once_with(Path("/tmp/inbox/receipt.jpg"))


def test_handler_ignores_unsupported_extension():
    callback = MagicMock()
    handler = InboxHandler(callback)
    event = FileCreatedEvent("/tmp/inbox/document.docx")
    handler.on_created(event)
    callback.assert_not_called()


def test_handler_ignores_directories():
    callback = MagicMock()
    handler = InboxHandler(callback)
    event = FileCreatedEvent("/tmp/inbox/subfolder")
    event.is_directory = True
    handler.on_created(event)
    callback.assert_not_called()


def test_all_supported_extensions_trigger_callback():
    for ext in SUPPORTED_EXTENSIONS:
        callback = MagicMock()
        handler = InboxHandler(callback)
        event = FileCreatedEvent(f"/tmp/inbox/file{ext}")
        handler.on_created(event)
        callback.assert_called_once()
