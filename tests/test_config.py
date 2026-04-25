import pytest
from src.config import Config, load_config, save_config, default_config_path

def test_config_dataclass():
    c = Config(
        inbox_folder="/tmp/inbox",
        output_folder="/tmp/finances",
        telegram_bot_token="token123",
        telegram_allowed_users=["alice"],
        google_sheet_id="sheet123",
        auto_watch=True,
        anthropic_api_key="sk-ant-123",
    )
    assert c.inbox_folder == "/tmp/inbox"
    assert c.auto_watch is True

def test_save_and_load_roundtrip(tmp_config_path):
    c = Config(
        inbox_folder="/tmp/inbox",
        output_folder="/tmp/finances",
        telegram_bot_token="token123",
        telegram_allowed_users=["alice", "bob"],
        google_sheet_id="sheet123",
        auto_watch=True,
        anthropic_api_key="sk-ant-123",
    )
    save_config(c, tmp_config_path)
    loaded = load_config(tmp_config_path)
    assert loaded.inbox_folder == "/tmp/inbox"
    assert loaded.telegram_allowed_users == ["alice", "bob"]

def test_load_config_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_config(tmp_path / "nonexistent.json")

def test_default_config_path_contains_docket():
    assert ".docket" in str(default_config_path())
