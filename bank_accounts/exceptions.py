from rest_framework.exceptions import APIException
from rest_framework.views import exception_handler as drf_exception_handler

from audit.services import get_client_ip, log_action


class BankingError(APIException):
    # Our own error for banking rules, example:-.....Insufficient balance. Because it extends APIException,
    # DRF itself turns it into a JSON response like {"detail": "Insufficient balance."} with the right status code.
    # So the views do not need any try/except.
    status_code = 400
    default_detail = 'Banking operation failed.'
    default_code = 'banking_error'

    def __init__(self, detail=None, status_code=None):
        super().__init__(detail)
        if status_code is not None:
            self.status_code = status_code


def bank_exception_handler(exc, context):
    # DRF calls this function for every error. First we let DRF build the normal response.
    response = drf_exception_handler(exc, context)

    # Then, if a money rule failed (BankingError) inside a view that has "audit_action", we also write a FAILED audit log.
    view = context.get('view')
    request = context.get('request')
    action = getattr(view, 'audit_action', None)
    if isinstance(exc, BankingError) and action and request is not None and request.user.is_authenticated:
        log_action(action, 'FAILED', user=request.user, ip=get_client_ip(request), details=str(exc.detail))
    return response
