"""
Custom Exception Handler for IdeaForge.

WHY DO WE NEED THIS?
By default, DRF returns errors in its own format:
    {"detail": "Permission denied"}

But our spec requires the envelope format:
    {"status": "error", "data": null, "errors": [...], "meta": null}

This handler catches all DRF exceptions and reformats them
into the spec's envelope format.
"""

from rest_framework.views import exception_handler
from rest_framework.response import Response


def custom_exception_handler(exc, context):
    """
    Catch DRF exceptions and reformat to envelope format.

    Called automatically by DRF for any unhandled exception in views.
    """
    # Call DRF's default handler first to get the standard response
    response = exception_handler(exc, context)

    if response is not None:
        # Reformat into our envelope
        errors = []

        if isinstance(response.data, dict):
            for field, messages in response.data.items():
                if isinstance(messages, list):
                    for msg in messages:
                        errors.append({'field': field, 'message': str(msg)})
                else:
                    errors.append({'field': field, 'message': str(messages)})
        elif isinstance(response.data, list):
            for msg in response.data:
                errors.append({'field': 'non_field_errors', 'message': str(msg)})
        else:
            errors.append({'field': 'detail', 'message': str(response.data)})

        response.data = {
            'status': 'error',
            'data': None,
            'errors': errors,
            'meta': None,
        }

    return response
