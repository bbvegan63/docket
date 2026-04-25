import pytest
from pathlib import Path

FIXTURES_DIR = Path(__file__).parent.parent / "fixtures"

@pytest.fixture
def fixtures_dir():
    return FIXTURES_DIR

@pytest.fixture
def sample_pdf():
    return FIXTURES_DIR / "sample_statement.pdf"

@pytest.fixture
def tmp_config_path(tmp_path):
    return tmp_path / "config.json"

@pytest.fixture
def tmp_output_folder(tmp_path):
    folder = tmp_path / "finances"
    folder.mkdir()
    return folder
