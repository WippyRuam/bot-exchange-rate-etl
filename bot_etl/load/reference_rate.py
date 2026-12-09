"""Reference-rate schema, master data and atomic reporting refresh."""
from datetime import date
from decimal import Decimal
from bot_etl.load.sqlite_loader import transaction


def save_rates(path, rows):
    with transaction(path) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS currency_pair_master (
            pair_id INTEGER PRIMARY KEY, base_currency TEXT NOT NULL,
            quote_currency TEXT NOT NULL, unit TEXT NOT NULL,
            UNIQUE(base_currency, quote_currency))""")
        db.execute("""CREATE TABLE IF NOT EXISTS rate_source_master (
            source_id INTEGER PRIMARY KEY, source_name TEXT NOT NULL,
            rate_type TEXT NOT NULL, endpoint_path TEXT NOT NULL UNIQUE)""")
        db.execute("""CREATE TABLE IF NOT EXISTS exchange_rates_denormalized (
            period TEXT NOT NULL, rate TEXT NOT NULL,
            pair_id INTEGER NOT NULL REFERENCES currency_pair_master(pair_id),
            source_id INTEGER NOT NULL REFERENCES rate_source_master(source_id),
            base_currency TEXT NOT NULL, quote_currency TEXT NOT NULL, unit TEXT NOT NULL,
            source_name TEXT NOT NULL, rate_type TEXT NOT NULL,
            PRIMARY KEY(period, pair_id, source_id))""")
        db.execute("""INSERT INTO currency_pair_master (pair_id, base_currency, quote_currency, unit)
            VALUES (1, 'USD', 'THB', 'THB per 1 USD')
            ON CONFLICT(pair_id) DO UPDATE SET base_currency=excluded.base_currency,
            quote_currency=excluded.quote_currency, unit=excluded.unit""")
        db.execute("""INSERT INTO rate_source_master (source_id, source_name, rate_type, endpoint_path)
            VALUES (1, 'Bank of Thailand', 'Weighted-average interbank reference rate',
            '/Stat-ReferenceRate/v2/DAILY_REF_RATE/')
            ON CONFLICT(source_id) DO UPDATE SET source_name=excluded.source_name,
            rate_type=excluded.rate_type, endpoint_path=excluded.endpoint_path""")
        columns = {row[1] for row in db.execute("PRAGMA table_info(exchange_rates)")}
        if columns == {"period", "rate"}:
            dependencies = db.execute("""SELECT name FROM sqlite_master
                WHERE tbl_name = 'exchange_rates' AND type IN ('index', 'trigger') AND sql IS NOT NULL""").fetchall()
            if dependencies:
                raise ValueError("Cannot migrate exchange_rates with custom indexes or triggers; migrate manually.")
            db.execute("ALTER TABLE exchange_rates RENAME TO exchange_rates_legacy")
        elif columns and columns != {"period", "rate", "pair_id", "source_id"}:
            raise ValueError("Unexpected exchange_rates schema; migrate manually.")
        db.execute("""CREATE TABLE IF NOT EXISTS exchange_rates (
            period TEXT NOT NULL, rate TEXT NOT NULL,
            pair_id INTEGER NOT NULL REFERENCES currency_pair_master(pair_id),
            source_id INTEGER NOT NULL REFERENCES rate_source_master(source_id),
            PRIMARY KEY(period, pair_id, source_id))""")
        if columns == {"period", "rate"}:
            db.execute("""INSERT INTO exchange_rates (period, rate, pair_id, source_id)
                SELECT period, rate, 1, 1 FROM exchange_rates_legacy""")
            db.execute("DROP TABLE exchange_rates_legacy")
        before = db.total_changes
        db.executemany("""INSERT INTO exchange_rates (period, rate, pair_id, source_id) VALUES (?, ?, 1, 1)
            ON CONFLICT(period, pair_id, source_id) DO UPDATE SET rate=excluded.rate WHERE rate != excluded.rate""",
            ((period.isoformat() if isinstance(period, date) else period,
              str(rate) if isinstance(rate, Decimal) else rate) for period, rate in rows))
        changed = db.total_changes - before
        db.execute("""INSERT INTO exchange_rates_denormalized
            (period, rate, pair_id, source_id, base_currency, quote_currency, unit, source_name, rate_type)
            SELECT r.period, r.rate, p.pair_id, s.source_id, p.base_currency, p.quote_currency,
                   p.unit, s.source_name, s.rate_type
            FROM exchange_rates AS r
            JOIN currency_pair_master AS p ON p.pair_id = r.pair_id
            JOIN rate_source_master AS s ON s.source_id = r.source_id
            WHERE 1
            ON CONFLICT(period, pair_id, source_id) DO UPDATE SET
                rate=excluded.rate, base_currency=excluded.base_currency,
                quote_currency=excluded.quote_currency, unit=excluded.unit,
                source_name=excluded.source_name, rate_type=excluded.rate_type
            WHERE rate != excluded.rate OR base_currency != excluded.base_currency
               OR quote_currency != excluded.quote_currency OR unit != excluded.unit
               OR source_name != excluded.source_name OR rate_type != excluded.rate_type""")
        return changed
