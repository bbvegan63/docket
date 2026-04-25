import hashlib
import json
from datetime import datetime
from pathlib import Path

def _log_path(output_folder: Path) -> Path:
    log = output_folder / ".docsinbox" / "processed.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    return log

def _file_hash(file_path: Path) -> str:
    return hashlib.md5(file_path.read_bytes()).hexdigest()

def _load_log(output_folder: Path) -> list[dict]:
    path = _log_path(output_folder)
    if not path.exists():
        return []
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]

def is_processed(file_path: Path, output_folder: Path) -> bool:
    h = _file_hash(file_path)
    return any(entry["hash"] == h for entry in _load_log(output_folder))

def mark_processed(file_path: Path, doc_type: str, filed_path: Path, output_folder: Path) -> None:
    entry = {
        "hash": _file_hash(file_path),
        "original": str(file_path),
        "filed_path": str(filed_path),
        "doc_type": doc_type,
        "processed_at": datetime.now().isoformat(),
    }
    with open(_log_path(output_folder), "a") as f:
        f.write(json.dumps(entry) + "\n")

def get_recent(n: int, output_folder: Path) -> list[dict]:
    return _load_log(output_folder)[-n:]
