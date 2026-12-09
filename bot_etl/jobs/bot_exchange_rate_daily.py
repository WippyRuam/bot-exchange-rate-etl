"""Orchestrate extraction, validation and loading for BOT reference rates."""
from datetime import timedelta
from bot_etl.extract.bot import fetch_window
from bot_etl.transform.reference_rate import validate_rate
from bot_etl.load.reference_rate import save_rates


def collect_latest(key, end, count=20):
    observations = {}
    for _ in range(24):
        start = end - timedelta(days=30)
        for item in fetch_window(key, start, end):
            period, rate = validate_rate(item, start, end)
            if period in observations and observations[period] != rate:
                raise ValueError(f"BOT returned conflicting rates for {period}.")
            observations[period] = rate
        if len(observations) >= count:
            return sorted(observations.items())[-count:]
        end = start - timedelta(days=1)
    raise ValueError(f"Could not find {count} observations within 24 date windows.")


def run(key, end, database_path):
    rows = collect_latest(key, end)
    return rows, save_rates(database_path, rows)
