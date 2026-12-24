from django.apps import AppConfig


class RoutingConfig(AppConfig):
    name = "routing"

    def ready(self) -> None:
        # Loads the list of cities now, and not in the first request.
        from . import adapters  # noqa: F401
