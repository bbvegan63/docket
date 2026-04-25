import subprocess
import sys
from pathlib import Path
from src.config import Config, save_config, default_config_path


def ask(prompt: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    value = input(f"{prompt}{suffix}: ").strip()
    return value or default


def setup_mac_login_item() -> None:
    start_script = Path(__file__).resolve().parent / "start.py"
    python = sys.executable
    log_dir = Path.home() / ".docket"
    plist = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key><string>com.docket.start</string>
    <key>ProgramArguments</key>
    <array>
        <string>{python}</string>
        <string>{start_script}</string>
    </array>
    <key>RunAtLoad</key><true/>
    <key>StandardOutPath</key><string>{log_dir}/docket.log</string>
    <key>StandardErrorPath</key><string>{log_dir}/docket-error.log</string>
</dict>
</plist>"""
    plist_path = Path.home() / "Library" / "LaunchAgents" / "com.docket.start.plist"
    plist_path.write_text(plist)
    subprocess.run(["launchctl", "load", str(plist_path)], check=False)
    print(f"Login item added — Docket will start automatically on boot.")


def main() -> None:
    print("=== Docket Setup ===\n")
    inbox  = ask("Inbox folder (drop files here)",
                 str(Path.home() / "Documents" / "docket" / "inbox"))
    output = ask("Output folder (organized files go here)",
                 str(Path.home() / "Documents" / "docket"))
    api_key = ask("Anthropic API key (from console.anthropic.com)")
    tg_token = ask("Telegram bot token (from @BotFather, or Enter to skip)", "")
    tg_user  = ask("Your Telegram username without @ (or Enter to skip)", "")
    sheet_id = ask("Google Sheet ID (from Sheet URL, or Enter to skip)", "")

    config = Config(
        inbox_folder=inbox,
        output_folder=output,
        telegram_bot_token=tg_token,
        telegram_allowed_users=[tg_user] if tg_user else [],
        google_sheet_id=sheet_id,
        auto_watch=True,
        anthropic_api_key=api_key,
    )
    save_config(config)
    Path(inbox).mkdir(parents=True, exist_ok=True)
    Path(output).mkdir(parents=True, exist_ok=True)
    print(f"\nConfig saved to {default_config_path()}")
    print("Folders created")

    if ask("\nStart Docket automatically when your Mac boots? (y/n)", "y").lower() == "y":
        setup_mac_login_item()

    print("\nSetup complete! Run:  python start.py")


if __name__ == "__main__":
    main()
