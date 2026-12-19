from django.urls import path

from bank_accounts.views import AccountDetailView, ChangePinView, MyAccountView, OpenAccountView, SetPinView

app_name = 'bank_accounts'

urlpatterns = [
    path('open/', OpenAccountView.as_view(), name='open'),
    path('me/', MyAccountView.as_view(), name='me'),
    path('set-pin/', SetPinView.as_view(), name='set-pin'),
    path('change-pin/', ChangePinView.as_view(), name='change-pin'),
    path('<str:account_number>/', AccountDetailView.as_view(), name='detail'),  # keep this LAST, otherwise it would catch "me", "open"...
]
