from contextlib import closing
import io
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bot_etl.extract.api_client import get_json
from bot_etl.load.sqlite_loader import execute_batch


class SharedUtilityTests(unittest.TestCase):
    def test_http_works_with_an_unrelated_json_shape(self):
        with patch('bot_etl.extract.api_client.urlopen', return_value=io.BytesIO(b'{"items": [1, 2]}')) as request:
            result = get_json('https://example.com/', '/items', params={'page': 2}, headers={})
        self.assertEqual(result, {'items': [1, 2]})
        self.assertEqual(request.call_args.args[0].full_url, 'https://example.com/items?page=2')

    def test_http_rejects_an_absolute_endpoint(self):
        with self.assertRaises(ValueError):
            get_json('https://example.com', 'https://other.example/steal', params={}, headers={})

    def test_database_utility_accepts_a_different_table(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'example.db'
            count = execute_batch(path, create_sql='CREATE TABLE items (id INTEGER PRIMARY KEY, label TEXT)',
                                  write_sql='INSERT INTO items VALUES (?, ?)', rows=[(1, 'example')])
            self.assertEqual(count, 1)
            with closing(sqlite3.connect(path)) as connection:
                self.assertEqual(connection.execute('SELECT label FROM items').fetchone(), ('example',))
