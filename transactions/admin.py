from django.contrib import admin

from transactions.models import Transaction


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('reference_id', 'transaction_type', 'from_account', 'to_account', 'amount', 'status', 'created_at')
    list_filter = ('transaction_type', 'status')
    search_fields = ('reference_id', 'from_account__account_number', 'to_account__account_number')

    # The ledger is read-only. Nobody (not even the admin) can add, edit or delete a transaction from the admin page.
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
