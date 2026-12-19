from django.conf import settings
from django.db import models

# AuditLog = a diary of "who did what and when". Every important action (login, deposit, transfer...) writes one row here.
# Rule: we NEVER store passwords, PINs or tokens in this table.


class AuditLog(models.Model):
    STATUS_CHOICES = [('SUCCESS', 'Success'), ('FAILED', 'Failed')]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='audit_logs')
    # SET_NULL: if a user is ever removed, the log row must stay (a log must never disappear).
    username = models.CharField(max_length=150, blank=True)  # a copy of the username text, useful for login attempts of unknown users
    action = models.CharField(max_length=50)  # example: LOGIN, DEPOSIT, TRANSFER
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='SUCCESS')
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    details = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-created_at']  # newest log first

    def __str__(self):
        return f'{self.created_at:%Y-%m-%d %H:%M} | {self.username or "-"} | {self.action} | {self.status}'
