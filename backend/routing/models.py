import uuid
from datetime import timedelta

from django.db import models
from django.utils import timezone

PLAN_LIFETIME = timedelta(days=1)


class RoutePlanQuerySet(models.QuerySet):
    def delete_expired(self) -> None:
        self.filter(created_at__lt=timezone.now() - PLAN_LIFETIME).delete()


class RoutePlan(models.Model):
    """A computed plan, kept for a day so that its heatmap can be requested by id."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    origin = models.JSONField()
    destination = models.JSONField()
    departure = models.DateTimeField()
    load_lb = models.FloatField()
    result = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    objects = RoutePlanQuerySet.as_manager()
