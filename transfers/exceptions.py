from rest_framework.views import exception_handler


def error_envelope_handler(exc, context):
    return exception_handler(exc, context)
