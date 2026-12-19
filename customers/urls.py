from django.urls import path

from customers.views import CustomerProfileView

app_name = 'customers'

urlpatterns = [
    path('profile/', CustomerProfileView.as_view(), name='profile'),
]
