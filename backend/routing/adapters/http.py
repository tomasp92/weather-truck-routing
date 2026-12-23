"""HTTP with a timeout and simple retries, shared by the external API clients."""

import logging
import time
from urllib.parse import urlsplit

import requests

from routing.exceptions import UpstreamError

logger = logging.getLogger(__name__)

HEADERS = {"User-Agent": "weather-truck-routing-demo"}
RETRY_STATUSES = {429, 500, 502, 503, 504}


def request_json(
    method: str, url: str, *, service: str, attempts: int = 3, timeout: float = 25, **kwargs
) -> tuple[int, dict | list]:
    """Return (status, body). Raise UpstreamError once retries run out."""
    # Only the host: the rest of the URL has the user's places.
    host = urlsplit(url).hostname
    for attempt in range(attempts):
        if attempt:
            time.sleep(attempt)
        try:
            response = requests.request(method, url, headers=HEADERS, timeout=timeout, **kwargs)
            if response.status_code not in RETRY_STATUSES:
                body = response.json()
                if response.status_code >= 400:
                    logger.info("%s rejected: status %s", host, response.status_code)
                return response.status_code, body
            problem = f"status {response.status_code}"
        except (requests.RequestException, ValueError) as error:
            problem = type(error).__name__
        logger.warning("%s failed: %s (attempt %s of %s)", host, problem, attempt + 1, attempts)
    raise UpstreamError(f"The {service} service is not responding. Please try again in a minute.")
