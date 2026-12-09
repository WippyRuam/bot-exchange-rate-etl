"""Extract BOT observations for a requested date window."""
from bot_etl.config import BOT_API_BASE_URL
from bot_etl.sources import DAILY_REFERENCE_RATE_PATH
from bot_etl.extract.api_client import get_json


def fetch_window(key, start, end):
    payload = get_json(BOT_API_BASE_URL, DAILY_REFERENCE_RATE_PATH, params={"start_period": start.isoformat(), "end_period": end.isoformat()},
                       headers={"Authorization": key, "Accept": "application/json"})
    try:
        rows = payload["result"]["data"]["data_detail"]
        if not isinstance(rows, list):
            raise TypeError("data_detail is not a list")
        return rows
    except (KeyError, TypeError) as error:
        raise ValueError("Unexpected BOT API response structure.") from error
