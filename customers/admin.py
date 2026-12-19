from django.contrib import admin

from customers.models import Customer


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'user', 'phone', 'kyc_status', 'created_at')
    list_filter = ('kyc_status',)
    search_fields = ('full_name', 'phone', 'user__username', 'user__email')
    # kyc_status is editable here: only the bank staff (admin) can verify a customer.
