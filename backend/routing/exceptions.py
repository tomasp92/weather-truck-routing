from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.views import exception_handler as drf_handler


class UpstreamError(APIException):
    """A third-party API failed or is rate limiting us."""

    status_code = status.HTTP_502_BAD_GATEWAY
    default_detail = "An external service is unavailable. Please try again."


class NoRouteFound(APIException):
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    default_detail = "No drivable route was found between those places."


class MissingForecast(APIException):
    status_code = status.HTTP_502_BAD_GATEWAY
    default_detail = "The forecast is incomplete for this trip. Try another departure time."


def exception_handler(exc, context):
    """Give every error the same shape: {"detail": str, "errors"?: {...}}."""
    response = drf_handler(exc, context)
    if response is not None and "detail" not in response.data:
        response.data = {"detail": "Please check the form.", "errors": response.data}
    return response
