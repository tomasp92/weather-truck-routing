"""HTTP with a timeout and simple retries, shared by the external API clients."""

import time

import requests

from routing.exceptions import UpstreamError

HEADERS = {"User-Agent": "weather-truck-routing-demo"}
RETRY_STATUSES = {429, 500, 502, 503, 504}


def request_json(
    method: str, url: str, *, service: str, attempts: int = 3, timeout: float = 25, **kwargs
) -> tuple[int, dict | list]:
    """Return (status, body). Raise UpstreamError once retries run out."""
    for attempt in range(attempts):
        if attempt:
            time.sleep(attempt)
        try:
            response = requests.request(method, url, headers=HEADERS, timeout=timeout, **kwargs)
            if response.status_code not in RETRY_STATUSES:
                return response.status_code, response.json()
        except (requests.RequestException, ValueError):
            pass
    raise UpstreamError(f"The {service} service is not responding. Please try again in a minute.")
