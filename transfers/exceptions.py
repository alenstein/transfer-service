from django.http import JsonResponse
from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.views import exception_handler

# DRF's default codes mapped onto the small set of codes the API documents.
CODE_MAP = {
    "invalid": "invalid_input",
    "parse_error": "invalid_input",
    "unsupported_media_type": "invalid_input",
}


class Conflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "The request conflicts with the current state of the resource."
    default_code = "conflict"


class ServiceUnavailable(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "Service temporarily unavailable."
    default_code = "service_unavailable"


def error_body(code, message, fields=None):
    error = {"code": code, "message": message}
    if fields:
        error["fields"] = fields
    return {"error": error}


def error_envelope_handler(exc, context):
    """Wrap every DRF error in {"error": {"code", "message", "fields"}}."""
    response = exception_handler(exc, context)
    if response is None:
        return None

    if isinstance(exc, ValidationError):
        detail = exc.detail if isinstance(exc.detail, dict) else {"nonFieldErrors": exc.detail}
        response.data = error_body("invalid_input", "Invalid input.", detail)
    else:
        code = getattr(exc, "default_code", "error")
        response.data = error_body(CODE_MAP.get(code, code), str(exc.detail))
    return response


def not_found_view(request, exception=None):
    return JsonResponse(error_body("not_found", "Not found."), status=404)


def server_error_view(request):
    return JsonResponse(error_body("internal_error", "Internal server error."), status=500)
