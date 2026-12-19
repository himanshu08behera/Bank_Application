from django.contrib import admin

from audit.models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'username', 'action', 'status', 'ip_address', 'details')
    list_filter = ('action', 'status')
    search_fields = ('username', 'details', 'ip_address')

    # Logs are read-only for everyone, even the admin. A log that can be edited is not a log.
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
