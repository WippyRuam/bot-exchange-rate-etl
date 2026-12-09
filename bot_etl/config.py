"""Project configuration and local token loading."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOT_API_BASE_URL = "https://gateway.api.bot.or.th"


def read_key():
    value = os.environ.get("api_key", "").strip()
    path = ROOT / ".env"
    if not value and path.exists():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            key, separator, val = line.partition("=")
            if separator and key.strip() == "api_key":
                value = val.strip().strip("\"'")
                break
    if not value:
        raise ValueError("Missing api_key: add api_key=YOUR_TOKEN to .env or your environment.")
    return value
