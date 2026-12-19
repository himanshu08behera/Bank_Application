from django.urls import path

from transactions.views import (DepositView, TransactionDetailView, TransactionHistoryView, TransferView, WithdrawView)

app_name = 'transactions'

urlpatterns = [
    path('deposit/', DepositView.as_view(), name='deposit'),
    path('withdraw/', WithdrawView.as_view(), name='withdraw'),
    path('transfer/', TransferView.as_view(), name='transfer'),
    path('history/', TransactionHistoryView.as_view(), name='history'),
    path('<str:reference_id>/', TransactionDetailView.as_view(), name='detail'),  # keep LAST
]
