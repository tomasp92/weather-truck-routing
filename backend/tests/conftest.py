import pytest
from django.core.cache import cache

from routing.adapters.http import session


@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    """No test may reach the network, share a cache or really sleep."""

    def blocked(*args, **kwargs):
        raise AssertionError(f"Unexpected network call: {args}")

    monkeypatch.setattr(session, "request", blocked)
    monkeypatch.setattr("routing.adapters.http.time.sleep", lambda _: None)
    cache.clear()
