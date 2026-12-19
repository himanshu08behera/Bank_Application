import json

from audit.services import get_client_ip, log_action

# A middleware is a small piece of code that sees EVERY request before the view and every response after the view.
# We use it to write audit logs for login, register and logout WITHOUT touching those existing views.

AUDITED_PATHS = {
    '/api/auth/login/': 'LOGIN',
    '/api/auth/register/': 'REGISTER',
    '/api/auth/logout/': 'LOGOUT',
}


class AuditMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response  # get_response = "the next step" (next middleware or the view)

    def __call__(self, request):
        action = AUDITED_PATHS.get(request.path) if request.method == 'POST' else None
        username = self.read_username(request) if action else ''  # read the body BEFORE the view uses it

        response = self.get_response(request)  # the view runs here

        if action:
            try:
                ok = response.status_code < 400
                log_action(action, 'SUCCESS' if ok else 'FAILED', username=username,
                           ip=get_client_ip(request), details=f'HTTP {response.status_code}')
            except Exception:
                pass  # a problem in logging must never break login or register for the user
        return response

    @staticmethod
    def read_username(request):
        # Only the username/email text is read. The password in the body is never read or saved.
        try:
            data = json.loads(request.body or b'{}')
            if isinstance(data, dict):
                return str(data.get('identifier') or data.get('username') or '')[:150]
        except Exception:
            pass
        return ''
