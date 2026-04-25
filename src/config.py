from dataclasses import dataclass, asdict
from pathlib import Path
import json

@dataclass
class Config:
    inbox_folder: str
    output_folder: str
    telegram_bot_token: str
    telegram_allowed_users: list[str]
    google_sheet_id: str
    auto_watch: bool = True
    anthropic_api_key: str = ""

def default_config_path() -> Path:
    return Path.home() / ".docket" / "config.json"

def load_config(config_path: Path | None = None) -> Config:
    path = Path(config_path or default_config_path())
    if not path.exists():
        raise FileNotFoundError(f"Config not found: {path}. Run configure.py first.")
    with open(path) as f:
        return Config(**json.load(f))

def save_config(config: Config, config_path: Path | None = None) -> None:
    path = Path(config_path or default_config_path())
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(asdict(config), f, indent=2)
