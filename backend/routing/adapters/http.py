"""HTTP with a timeout and simple retries, shared by the external API clients."""

import logging
import time
from collections.abc import Callable
from http.cookiejar import DefaultCookiePolicy
from threading import Lock
from typing import TypeVar
from urllib.parse import urlsplit
from xml.etree.ElementTree import Element, ParseError, fromstring

import requests

from routing.exceptions import UpstreamError

Body = TypeVar("Body")

logger = logging.getLogger(__name__)

HEADERS = {"User-Agent": "weather-truck-routing-demo"}
TOO_MANY_REQUESTS = 429
RETRY_STATUSES = {TOO_MANY_REQUESTS, 500, 502, 503, 504}

# Keeps connections open between requests: opening one takes about half a second.
# Threads share it, so it holds no state of its own, such as cookies.
session = requests.Session()
session.headers.update(HEADERS)
session.cookies.set_policy(DefaultCookiePolicy(allowed_domains=[]))

_turn_lock = Lock()
_next_turn: dict[str, float] = {}


def _wait_for_turn(host: str, min_seconds_between_requests: float) -> None:
    """Start requests to a host at least `min_seconds_between_requests` seconds apart."""
    with _turn_lock:
        now = time.monotonic()
        turn = max(now, _next_turn.get(host, 0))
        _next_turn[host] = turn + min_seconds_between_requests
    if turn > now:
        time.sleep(turn - now)


def request_json(method: str, url: str, **options) -> tuple[int, dict | list]:
    """Return (status, body). The options are those of _request()."""
    return _request(method, url, lambda response: response.json(), **options)


def request_xml(method: str, url: str, **options) -> Element:
    """Return the document. The options are those of _request()."""
    _, document = _request(method, url, lambda response: fromstring(response.content), **options)
    return document


def _request(
    method: str,
    url: str,
    read_body: Callable[[requests.Response], Body],
    *,
    service: str,
    attempts: int = 3,
    retry_if_too_many_requests: bool = True,
    timeout: float = 25,
    min_seconds_between_requests: float = 0,
    **kwargs,
) -> tuple[int, Body]:
    """Return (status, body). Raise UpstreamError once retries run out.

    `min_seconds_between_requests` is the shortest time the service allows between requests.
    """
    # Only the host: the rest of the URL has the user's places.
    host = urlsplit(url).hostname
    for attempt in range(attempts):
        if attempt:
            time.sleep(attempt)
        _wait_for_turn(host, min_seconds_between_requests)
        try:
            response = session.request(method, url, timeout=timeout, **kwargs)
            if response.status_code not in RETRY_STATUSES:
                body = read_body(response)
                if response.status_code >= 400:
                    logger.info("%s rejected: status %s", host, response.status_code)
                return response.status_code, body
            problem = f"status {response.status_code}"
        except (requests.RequestException, ValueError, ParseError) as error:
            problem = type(error).__name__
        logger.warning("%s failed: %s (attempt %s of %s)", host, problem, attempt + 1, attempts)
        if problem == f"status {TOO_MANY_REQUESTS}" and not retry_if_too_many_requests:
            break
    raise UpstreamError(f"The {service} service is not responding. Please try again in a minute.")
