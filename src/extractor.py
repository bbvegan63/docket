import os
import subprocess
from pathlib import Path
from dotenv import load_dotenv
from src.config import Config
from src.processor import EXTRACTION_PROMPT, DocumentResult, parse_claude_response, process_document

_ENV_FILE = Path(__file__).parent.parent / ".env"
load_dotenv(_ENV_FILE)

CLAUDE_BIN = "/Users/andrew/.local/bin/claude"


def extract_document(file_path: Path, config: Config) -> DocumentResult:
    mode = os.environ.get("DOCKET_MODE", "oauth")
    if mode == "api":
        return process_document(file_path, config.anthropic_api_key)
    prompt = f"Read {file_path}\n\n{EXTRACTION_PROMPT}"
    completed = subprocess.run(
        [CLAUDE_BIN, "--print", "--dangerously-skip-permissions", prompt],
        capture_output=True, text=True, timeout=120,
    )
    if completed.returncode != 0:
        raise RuntimeError(f"claude subprocess failed: {completed.stderr}")
    return parse_claude_response(completed.stdout)
