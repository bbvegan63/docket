import pytest
from pathlib import Path
from src.tracker import is_processed, mark_processed, get_recent

def test_new_file_not_processed(tmp_output_folder, tmp_path):
    f = tmp_path / "test.pdf"
    f.write_bytes(b"PDF content")
    assert not is_processed(f, tmp_output_folder)

def test_mark_then_check_processed(tmp_output_folder, tmp_path):
    f = tmp_path / "test.pdf"
    f.write_bytes(b"PDF content")
    mark_processed(f, "statement", tmp_output_folder / "2026/02/statements/test.pdf", tmp_output_folder)
    assert is_processed(f, tmp_output_folder)

def test_different_content_not_deduplicated(tmp_output_folder, tmp_path):
    f1 = tmp_path / "a.pdf"
    f1.write_bytes(b"content A")
    f2 = tmp_path / "b.pdf"
    f2.write_bytes(b"content B")
    mark_processed(f1, "statement", tmp_output_folder / "filed_a.pdf", tmp_output_folder)
    assert not is_processed(f2, tmp_output_folder)

def test_get_recent_returns_last_n(tmp_output_folder, tmp_path):
    for i in range(5):
        f = tmp_path / f"file{i}.pdf"
        f.write_bytes(f"content {i}".encode())
        mark_processed(f, "receipt", tmp_output_folder / f"filed{i}.pdf", tmp_output_folder)
    recent = get_recent(3, tmp_output_folder)
    assert len(recent) == 3
    assert "filed_path" in recent[0]
    assert "doc_type" in recent[0]
