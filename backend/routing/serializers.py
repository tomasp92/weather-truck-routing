from datetime import timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.utils import timezone
from rest_framework import serializers

from .services.geo import miles_between
from .services.planner import CHECKPOINT_INTERVALS_MILES

# Open-Meteo forecasts 16 days; this leaves room for the trip and the 48 h slider.
MAX_DAYS_AHEAD = 10
MAX_LOAD_LB = 80_000
MIN_TRIP_MILES = 5


class PlaceSerializer(serializers.Serializer):
    label = serializers.CharField(max_length=200)
    lat = serializers.FloatField(min_value=-90, max_value=90)
    lon = serializers.FloatField(min_value=-180, max_value=180)
    timezone = serializers.CharField(max_length=64)

    def validate_timezone(self, value):
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError, OSError) as error:
            raise serializers.ValidationError("Unknown time zone.") from error
        return value


class PlanRequestSerializer(serializers.Serializer):
    origin = PlaceSerializer()
    destination = PlaceSerializer()
    # Wall-clock time at the origin, without an offset: "2026-12-24T08:00".
    departure = serializers.RegexField(
        r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$", error_messages={"invalid": "Enter a date and time."}
    )
    load_lb = serializers.FloatField(min_value=0, max_value=MAX_LOAD_LB)
    interval_miles = serializers.ChoiceField(choices=CHECKPOINT_INTERVALS_MILES, default=25)

    def validate(self, data):
        origin, destination = data["origin"], data["destination"]
        try:
            naive = serializers.DateTimeField(default_timezone=ZoneInfo(origin["timezone"]))
            departure = naive.to_internal_value(data["departure"])
        except serializers.ValidationError as error:
            raise serializers.ValidationError({"departure": error.detail}) from error

        now = timezone.now()
        if departure < now - timedelta(hours=1):
            raise serializers.ValidationError({"departure": "The departure is in the past."})
        if departure > now + timedelta(days=MAX_DAYS_AHEAD):
            raise serializers.ValidationError(
                {"departure": f"Forecasts only cover the next {MAX_DAYS_AHEAD} days."}
            )
        start = (origin["lat"], origin["lon"])
        end = (destination["lat"], destination["lon"])
        if miles_between(start, end) < MIN_TRIP_MILES:
            raise serializers.ValidationError(
                {"destination": f"Choose a place at least {MIN_TRIP_MILES} miles away."}
            )
        data["departure"] = departure
        return data
