import pytest
import requests
from django.core.cache import cache


@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    """No test may reach the network, share a cache or really sleep."""

    def blocked(*args, **kwargs):
        raise AssertionError(f"Unexpected network call: {args}")

    monkeypatch.setattr(requests, "request", blocked)
    monkeypatch.setattr("routing.services.http.time.sleep", lambda _: None)
    cache.clear()
