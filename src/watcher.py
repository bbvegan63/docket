from pathlib import Path
from typing import Callable
from watchdog.events import FileSystemEventHandler, FileCreatedEvent
from watchdog.observers import Observer
from src.processor import SUPPORTED_EXTENSIONS


class InboxHandler(FileSystemEventHandler):
    def __init__(self, on_new_file: Callable[[Path], None]):
        self._on_new_file = on_new_file

    def on_created(self, event: FileCreatedEvent) -> None:
        if event.is_directory:
            return
        path = Path(event.src_path)
        if path.suffix.lower() in SUPPORTED_EXTENSIONS:
            self._on_new_file(path)


class InboxWatcher:
    def __init__(self, inbox_folder: Path, on_new_file: Callable[[Path], None]):
        self._folder = inbox_folder
        self._handler = InboxHandler(on_new_file)
        self._observer = Observer()

    def start(self) -> None:
        self._observer.schedule(self._handler, str(self._folder), recursive=False)
        self._observer.start()

    def stop(self) -> None:
        self._observer.stop()
        self._observer.join()
