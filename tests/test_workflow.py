from contextlib import closing
import sqlite3
import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from bot_etl.jobs.bot_exchange_rate_daily import collect_latest
from bot_etl.load.reference_rate import save_rates


class WorkflowTests(unittest.TestCase):
    def test_collects_twenty_latest_across_windows(self):
        responses = [
            [{"period": f"2026-12-{day:02d}", "rate": str(day)} for day in range(1, 16)],
            [{"period": f"2026-11-{day:02d}", "rate": str(day)} for day in range(1, 16)],
        ]
        with patch("bot_etl.jobs.bot_exchange_rate_daily.fetch_window", side_effect=responses) as fetch:
            result = collect_latest("secret", date(2026, 12, 31))
        self.assertEqual(len(result), 20)
        self.assertEqual(result[-1], (date(2026, 12, 15), Decimal("15")))
        self.assertEqual(fetch.call_count, 2)

    def test_save_is_idempotent_and_preserves_precision(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rates.db"
            rows = [(date(2026, 12, 1), Decimal("35.1234567"))]
            self.assertEqual(save_rates(path, rows), 1)
            self.assertEqual(save_rates(path, rows), 0)
            with closing(sqlite3.connect(path)) as connection:
                self.assertEqual(connection.execute("SELECT period, rate FROM exchange_rates").fetchall(), [("2026-12-01", "35.1234567")])


if __name__ == "__main__":
    unittest.main()
