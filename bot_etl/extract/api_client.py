"""Reusable JSON HTTP client with bounded retries."""
import json
import logging
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def get_json(base_url, endpoint, *, params, headers, timeout=30):
    if not endpoint.startswith("/") or endpoint.startswith("//") or "?" in endpoint or "#" in endpoint or "\\" in endpoint:
        raise ValueError("Endpoint must be an absolute URL path without a host or query.")
    url = base_url.rstrip("/") + endpoint
    query = urlencode(params)
    request = Request(f"{url}?{query}" if query else url, headers=headers)
    for attempt in range(3):
        delay = 2 ** attempt
        try:
            with urlopen(request, timeout=timeout) as response:
                payload = json.load(response)
            return payload
        except HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise RuntimeError(f"API returned HTTP {error.code}; check subscription and service status.") from error
            retry_after = error.headers.get("Retry-After") if error.headers else None
            if retry_after:
                try:
                    delay = max(0, int(retry_after))
                except ValueError:
                    try:
                        retry_time = parsedate_to_datetime(retry_after)
                        delay = max(0, (retry_time - datetime.now(timezone.utc)).total_seconds())
                    except (ValueError, TypeError, OverflowError):
                        pass
                if delay > 60:
                    raise RuntimeError("API requested a retry after more than 60 seconds; try again later.") from error
        except (URLError, TimeoutError) as error:
            if attempt == 2:
                raise RuntimeError("Could not reach the API after three attempts.") from error
        except (TypeError, json.JSONDecodeError) as error:
            raise ValueError("Unexpected API response.") from error
        logging.warning("API request failed; retrying in %.1f seconds (attempt %d/3)", delay, attempt + 2)
        sleep(delay)
