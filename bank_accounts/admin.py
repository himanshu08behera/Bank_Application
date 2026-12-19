from django.contrib import admin

from bank_accounts.models import Account


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ('account_number', 'customer', 'account_type', 'status', 'balance', 'created_at')
    list_filter = ('status', 'account_type')
    search_fields = ('account_number', 'customer__full_name', 'customer__user__username')
    # The balance and the PIN are read-only here. Money must change ONLY through deposit/withdraw/transfer, so every change has a transaction record.
    readonly_fields = ('account_number', 'balance', 'pin_hash', 'failed_pin_attempts', 'pin_locked_until', 'created_at')

    def has_delete_permission(self, request, obj=None):
        return False  # a bank never deletes accounts (set the status to CLOSED instead)
