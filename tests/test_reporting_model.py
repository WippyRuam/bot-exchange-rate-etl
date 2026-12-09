from contextlib import closing
from datetime import date
from decimal import Decimal
from pathlib import Path
import sqlite3
import tempfile
import unittest

from bot_etl.load.reference_rate import save_rates


class ReportingModelTests(unittest.TestCase):
    def test_existing_history_is_mapped_and_reruns_update_without_duplicates(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'history.db'
            with closing(sqlite3.connect(path)) as db, db:
                db.execute('CREATE TABLE exchange_rates (period TEXT PRIMARY KEY, rate TEXT NOT NULL)')
                db.executemany('INSERT INTO exchange_rates VALUES (?, ?)', [('2025-01-02', '35.0000000'), ('2026-01-05', '34.0000000')])
            self.assertEqual(save_rates(path, [(date(2026, 1, 5), Decimal('34.1234567'))]), 1)
            self.assertEqual(save_rates(path, [(date(2026, 1, 5), Decimal('34.1234567'))]), 0)
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(db.execute('SELECT count(*) FROM currency_pair_master').fetchone()[0], 1)
                self.assertEqual(db.execute('SELECT count(*) FROM rate_source_master').fetchone()[0], 1)
                rows = db.execute('SELECT period, rate, base_currency, quote_currency FROM exchange_rates_denormalized ORDER BY period').fetchall()
                self.assertEqual(rows, [('2025-01-02', '35.0000000', 'USD', 'THB'), ('2026-01-05', '34.1234567', 'USD', 'THB')])
                self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(), [])
                refs = {row[2] for row in db.execute('PRAGMA foreign_key_list(exchange_rates)')}
                self.assertEqual(refs, {'currency_pair_master', 'rate_source_master'})
                self.assertEqual(db.execute('SELECT period, pair_id, source_id FROM exchange_rates ORDER BY period').fetchall(), [('2025-01-02', 1, 1), ('2026-01-05', 1, 1)])
                db.execute('PRAGMA foreign_keys=ON')
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute("INSERT INTO exchange_rates (period, rate, pair_id, source_id) VALUES ('2026-03-01', '35', 999, 1)")

    def test_invalid_batch_rolls_back_reporting_and_raw_data(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'test.db'
            save_rates(path, [('2026-01-01', '35')])
            with self.assertRaises(sqlite3.IntegrityError):
                save_rates(path, [('2026-01-02', '36'), ('2026-01-03', None)])
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(db.execute('SELECT count(*) FROM exchange_rates_denormalized').fetchone()[0], 1)
                self.assertEqual(db.execute('SELECT count(*) FROM exchange_rates').fetchone()[0], 1)
