import logging
import uuid

from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.views import exception_handler

logger = logging.getLogger("cutora")


def cutora_exception_handler(exc, context):
    request = context.get("request")
    request_id = getattr(request, "request_id", str(uuid.uuid4()))

    response = exception_handler(exc, context)

    if response is None:
        logger.exception("Unhandled exception", extra={"request_id": request_id})
        response_data = {
            "error": {
                "code": "internal_error",
                "message": "An unexpected error occurred.",
                "fields": {},
            },
            "request_id": request_id,
        }
        from rest_framework.response import Response

        return Response(response_data, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    if isinstance(exc, ValidationError):
        fields = {}
        if isinstance(exc.detail, dict):
            for field, errors in exc.detail.items():
                if isinstance(errors, list):
                    fields[field] = [str(e) for e in errors]
                else:
                    fields[field] = [str(errors)]
        error_data = {
            "error": {
                "code": "validation_error",
                "message": "Validation failed.",
                "fields": fields,
            },
            "request_id": request_id,
        }
    else:
        code = getattr(exc, "default_code", "error")
        if isinstance(exc.detail, str):
            message = exc.detail
        elif isinstance(exc.detail, dict):
            message = exc.detail.get("message", str(exc.detail))
        else:
            message = str(exc.detail)
        error_data = {
            "error": {
                "code": code,
                "message": message,
                "fields": {},
            },
            "request_id": request_id,
        }

    response.data = error_data
    return response


class SlotUnavailable(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "That time was just booked. Please pick another slot."
    default_code = "slot_unavailable"


class InvalidStatusTransition(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "This status transition is not allowed."
    default_code = "invalid_transition"
