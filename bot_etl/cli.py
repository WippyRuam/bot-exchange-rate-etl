"""Command-line interface for the BOT reference-rate pipeline."""
import argparse
import logging
import os
import re
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from bot_etl.config import ROOT, read_key
from bot_etl.jobs.bot_exchange_rate_daily import run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", default=os.environ.get("APPLICANT_NAME", "applicant"), help="English name for the database filename")
    parser.add_argument("--db", type=Path, help="Optional SQLite path (default: .venv/bot_api_daily_<name>.db)")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.name):
        parser.error("--name must contain only English letters, numbers, underscores or hyphens")
    try:
        today = datetime.now(timezone(timedelta(hours=7))).date()
        path = args.db or ROOT / ".venv" / f"bot_api_daily_{args.name}.db"
        rows, changed = run(read_key(), today, path)
        print(f"Fetched {len(rows)} observations ({rows[0][0]} to {rows[-1][0]}); {changed} inserted or updated rows.")
        print(f"Database: {path}")
    except (ValueError, RuntimeError, sqlite3.Error, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0
