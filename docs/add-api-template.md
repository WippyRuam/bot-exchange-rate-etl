# Template: add an API pipeline

This guide shows how to add an API without copying the HTTP and SQLite connection code. The example API, response shape, and data below are **fictional**. Replace them with the real provider's documentation and verify the endpoint, authentication, data types, pagination, and rate limits before using it.

The existing BOT reference-rate job remains the required assignment workflow. Adding another job does not automatically register it with the CLI or schedule it.

## 1. Decide what the new source needs

Before writing code, record:

- Base URL, endpoint path, HTTP method, query parameters, and authentication method.
- Response structure, pagination or date-window limits, and rate limits.
- The meaning and type of each field, the primary key, update/correction policy, and missing-value rules.
- Where credentials come from, where data is stored, and how the job is scheduled and monitored.

Use the existing `get_json()` for compatible GET/JSON APIs and `execute_batch()` for SQLite batch writes. If a provider needs different behavior, extend or add a focused adapter rather than forcing its data into the BOT reference-rate format.

## 2. Add source settings

For another BOT endpoint, reuse `BOT_API_BASE_URL` from `bot_etl/config.py` and add its endpoint path to `bot_etl/sources.py`. For another provider, define its base URL separately in configuration.

```python
# bot_etl/sources.py — example only; replace this path
EXAMPLE_ITEMS_PATH = "/v1/items"
```

The shared client expects an endpoint path beginning with `/`, without a host or query string. Pass query parameters using `params`. Keep actual credentials in an environment variable or ignored `.env` file; never hard-code or log them. A separate provider may need a separate credential and loading rule.

## 3. Extract

Create a source-specific module such as `bot_etl/extract/example_items.py`. This fictional API returns `{"items": [{"id": "A1", "value": "42"}]}`:

```python
# bot_etl/extract/example_items.py — fictional API
from bot_etl.extract.api_client import get_json
from bot_etl.sources import EXAMPLE_ITEMS_PATH

EXAMPLE_BASE_URL = "https://example.invalid"


def fetch_items(token):
    payload = get_json(
        EXAMPLE_BASE_URL,
        EXAMPLE_ITEMS_PATH,
        params={},
        headers={"Authorization": token, "Accept": "application/json"},
    )
    try:
        items = payload["items"]
    except (KeyError, TypeError) as error:
        raise ValueError("Unexpected example API response") from error
    if not isinstance(items, list):
        raise ValueError("Expected a list of items")
    return items
```

Replace the response mapping and authentication header with the provider's real contract. Handle pagination or date windows in the appropriate source/job logic; `get_json()` does not do that automatically.

## 4. Transform

Validate source data before writing it. Define how to handle empty or invalid batches rather than silently inventing values.

```python
# bot_etl/transform/example_items.py — fictional schema

def transform_items(items):
    rows = []
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Invalid item")
        item_id, value = item.get("id"), item.get("value")
        if not isinstance(item_id, str) or not item_id or not isinstance(value, str):
            raise ValueError("Invalid item fields")
        rows.append((item_id, value))
    return rows
```

## 5. Load

Define the table and update policy for this dataset. The SQLite utility handles the connection and transaction; SQL values use placeholders rather than string interpolation.

```python
# bot_etl/load/example_items.py — fictional schema
from bot_etl.load.sqlite_loader import execute_batch


def save_items(path, rows):
    return execute_batch(
        path,
        create_sql="CREATE TABLE IF NOT EXISTS example_items (id TEXT PRIMARY KEY, value TEXT NOT NULL)",
        write_sql=(
            "INSERT INTO example_items (id, value) VALUES (?, ?) "
            "ON CONFLICT(id) DO UPDATE SET value = excluded.value "
            "WHERE value != excluded.value"
        ),
        rows=rows,
    )
```

For schema changes to an existing database, design and test a migration. `CREATE TABLE IF NOT EXISTS` does not migrate an existing table.

## 6. Coordinate the job

```python
# bot_etl/jobs/example_items.py — fictional job
from bot_etl.extract.example_items import fetch_items
from bot_etl.transform.example_items import transform_items
from bot_etl.load.example_items import save_items


def run(token, database_path):
    items = fetch_items(token)
    rows = transform_items(items)
    return save_items(database_path, rows)
```

This `run()` is a Python function, not a command that is automatically available. To run it, add an explicit CLI entry or a separate entry point that obtains the token and database path, then call `run()`. Configure a scheduler separately if needed; avoid placing credentials in command-line arguments.

## 7. Test and operate

- Mock the API response; test valid and malformed data, authentication/errors, and pagination or date windows when applicable.
- Use a temporary SQLite database to test inserts, reruns, corrections, and rollback on failure.
- Run `uv run python -m unittest discover -s tests -v`. Perform a live check separately only when access is available and appropriate.
- Decide how to schedule the job, capture failures and stale data, and back up the database. The example does not implement those services.
