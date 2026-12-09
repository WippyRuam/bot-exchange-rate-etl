import unittest
from datetime import date
from unittest.mock import patch
from urllib.error import HTTPError

from bot_etl.extract.bot import fetch_window
from bot_etl.jobs.bot_exchange_rate_daily import collect_latest


class ProductionTests(unittest.TestCase):
    def test_retries_transient_http_failure(self):
        import io
        from unittest.mock import MagicMock
        response = MagicMock()
        response.__enter__.return_value = io.BytesIO(b'{"result":{"data":{"data_detail":[]}}}')
        failure = HTTPError('https://example.com', 503, 'unavailable', {}, None)
        with patch('bot_etl.extract.api_client.urlopen', side_effect=[failure, response]) as request, patch('bot_etl.extract.api_client.sleep'):
            self.assertEqual(fetch_window('token', date(2026, 1, 1), date(2026, 1, 2)), [])
        self.assertEqual(request.call_count, 2)

    def test_rejects_invalid_rate_before_loading(self):
        with patch('bot_etl.jobs.bot_exchange_rate_daily.fetch_window', return_value=[{'period': '2026-01-01', 'rate': 'NaN'}]):
            with self.assertRaises(ValueError):
                collect_latest('token', date(2026, 1, 1))

    def test_retry_after_is_respected(self):
        import io
        from unittest.mock import MagicMock
        response = MagicMock()
        response.__enter__.return_value = io.BytesIO(b'{"result":{"data":{"data_detail":[]}}}')
        failure = HTTPError('https://example.com', 429, 'limited', {'Retry-After': '4'}, None)
        with patch('bot_etl.extract.api_client.urlopen', side_effect=[failure, response]), patch('bot_etl.extract.api_client.sleep') as sleep:
            fetch_window('token', date(2026, 1, 1), date(2026, 1, 2))
        sleep.assert_called_once_with(4)

    def test_corrected_rate_updates_without_duplicate(self):
        import sqlite3
        import tempfile
        from pathlib import Path
        from bot_etl.load.reference_rate import save_rates
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'rates.db'
            save_rates(path, [('2026-01-01', '35.0000000')])
            save_rates(path, [('2026-01-01', '35.1234567')])
            connection = sqlite3.connect(path)
            try:
                self.assertEqual(connection.execute('SELECT period, rate FROM exchange_rates').fetchall(), [('2026-01-01', '35.1234567')])
            finally:
                connection.close()

    def test_batch_rolls_back_on_constraint_failure(self):
        import sqlite3
        import tempfile
        from pathlib import Path
        from bot_etl.load.reference_rate import save_rates
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'rates.db'
            save_rates(path, [('2026-01-01', '35')])
            with self.assertRaises(sqlite3.IntegrityError):
                save_rates(path, [('2026-01-02', '36'), ('2026-01-03', None)])
            connection = sqlite3.connect(path)
            try:
                self.assertEqual(connection.execute('SELECT count(*) FROM exchange_rates').fetchone()[0], 1)
            finally:
                connection.close()
