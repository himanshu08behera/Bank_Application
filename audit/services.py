from audit.models import AuditLog


def get_client_ip(request):
    
    if request is None:
        return None
    return request.META.get('REMOTE_ADDR')


def log_action(action, status='SUCCESS', user=None, username='', ip=None, details=''):
    # One small function so every app writes logs in ONE line:  log_action('DEPOSIT', user=request.user, ip=ip, details='...')
    if user is not None and not username:
        username = user.get_username()
    return AuditLog.objects.create(
        user=user if (user is not None and user.is_authenticated) else None,
        username=username[:150],
        action=action,
        status=status,
        ip_address=ip,
        details=details[:255],
    )


#[:255] and [:150], only to prevent the database crashes