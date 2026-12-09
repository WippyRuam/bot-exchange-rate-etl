"""Reference-rate table definition and write operation."""
from bot_etl.load.sqlite_loader import execute_batch


def save_rates(path, rows):
    return execute_batch(
        path,
        create_sql="CREATE TABLE IF NOT EXISTS exchange_rates (period TEXT PRIMARY KEY, rate TEXT NOT NULL)",
        write_sql="INSERT INTO exchange_rates (period, rate) VALUES (?, ?) ON CONFLICT(period) DO UPDATE SET rate = excluded.rate WHERE rate != excluded.rate",
        rows=rows,
    )
