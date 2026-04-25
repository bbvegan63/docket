import pytest
from unittest.mock import MagicMock
from src.config import Config
from src.bot import _is_allowed, _build_preview_keyboard

@pytest.fixture
def config():
    return Config(
        inbox_folder="/tmp/inbox", output_folder="/tmp/finances",
        telegram_bot_token="fake-token", telegram_allowed_users=["alice"],
        google_sheet_id="", auto_watch=True, anthropic_api_key="sk-fake",
    )

def test_is_allowed_listed_user(config):
    update = MagicMock()
    update.effective_user.username = "alice"
    assert _is_allowed(update, config) is True

def test_is_allowed_unlisted_user(config):
    update = MagicMock()
    update.effective_user.username = "mallory"
    assert _is_allowed(update, config) is False

def test_build_preview_keyboard_has_four_buttons():
    kb = _build_preview_keyboard("msg-123")
    assert len(kb.inline_keyboard) == 4

def test_build_preview_keyboard_callback_data_includes_key():
    kb = _build_preview_keyboard("msg-123")
    callbacks = [btn.callback_data for row in kb.inline_keyboard for btn in row]
    assert any("msg-123:full" == c for c in callbacks)
    assert any("msg-123:discard" == c for c in callbacks)
    assert any("msg-123:file_only" == c for c in callbacks)
    assert any("msg-123:preview" == c for c in callbacks)
