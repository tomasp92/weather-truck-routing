import uuid

from django.db import models


class RoutePlan(models.Model):
    """A computed plan, kept so that its heatmap can be requested by id."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    origin = models.JSONField()
    destination = models.JSONField()
    departure = models.DateTimeField()
    load_lb = models.FloatField()
    result = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)
