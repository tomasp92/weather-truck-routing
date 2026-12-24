from django.shortcuts import get_object_or_404
from rest_framework import serializers, status
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response

from .models import RoutePlan
from .serializers import PlanRequestSerializer
from .services.heatmap import build_heatmap
from .services.places import search_places
from .services.planner import build_plan
from .throttles import HeatmapThrottle, PlaceThrottle, PlanThrottle


@api_view(["GET"])
def health(request):
    """For the host, and for the page to wake up a server that sleeps."""
    return Response({"status": "ok"})


@api_view(["GET"])
@throttle_classes([PlaceThrottle])
def geocode(request):
    query = request.query_params.get("q", "").strip()[:100]
    return Response(search_places(query) if len(query) >= 2 else [])


@api_view(["POST"])
@throttle_classes([PlanThrottle])
def plan(request):
    serializer = PlanRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    origin, destination = data["origin"], data["destination"]

    result = build_plan(
        (origin["lat"], origin["lon"]),
        (destination["lat"], destination["lon"]),
        data["departure"],
        data["load_lb"],
        data["interval_miles"],
    )
    RoutePlan.objects.delete_expired()
    saved = RoutePlan.objects.create(
        origin=origin,
        destination=destination,
        departure=data["departure"],
        load_lb=data["load_lb"],
        result=result,
    )
    body = {"id": str(saved.id), "origin": origin, "destination": destination, **result}
    return Response(body, status=status.HTTP_201_CREATED)


class HeatmapQuery(serializers.Serializer):
    plan_id = serializers.UUIDField()


@api_view(["GET"])
@throttle_classes([HeatmapThrottle])
def heatmap(request):
    query = HeatmapQuery(data=request.query_params)
    query.is_valid(raise_exception=True)
    saved = get_object_or_404(RoutePlan, id=query.validated_data["plan_id"])
    routes = [route["geometry"] for route in saved.result["routes"]]
    return Response(build_heatmap(routes, saved.departure, saved.load_lb))
