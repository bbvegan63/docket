#!/usr/bin/env python3
"""CLI wrapper for api mode: process a document and print JSON to stdout."""
import json
import sys
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import load_config
from src.processor import process_document


def main() -> None:
    if len(sys.argv) != 2:
        print("Usage: python scripts/run_processor.py <file_path>", file=sys.stderr)
        sys.exit(1)

    file_path = Path(sys.argv[1])
    if not file_path.exists():
        print(f"File not found: {file_path}", file=sys.stderr)
        sys.exit(1)

    config = load_config()
    if not config.anthropic_api_key:
        print("Error: anthropic_api_key not set in ~/.docket/config.json", file=sys.stderr)
        sys.exit(1)

    result = process_document(file_path, api_key=config.anthropic_api_key)
    data = asdict(result)
    data["summary_markdown"] = data.pop("raw_summary")
    print(json.dumps(data, ensure_ascii=False))


if __name__ == "__main__":
    main()
