from rest_framework.throttling import SimpleRateThrottle

# Throttling = limit how many requests one client can make in a minute. It stops brute force attacks (guessing passwords again and again).
# We make this as a separate class so the existing LoginView and RegisterView do not need any change.


class AuthEndpointThrottle(SimpleRateThrottle):
    scope = 'auth'  # the rate for this scope is written in settings.py -> DEFAULT_THROTTLE_RATES['auth']

    def get_cache_key(self, request, view):
        # Only login and register are limited here. For every other view we return None = "no limit from this class".
        if view.__class__.__name__ not in ('LoginView', 'RegisterView'):
            return None
        # The key is the IP address of the caller, so one person cannot try 1000 passwords.
        return self.cache_format % {'scope': self.scope, 'ident': self.get_ident(request)}
