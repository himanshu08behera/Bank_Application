import datetime

from django.db.models import Q
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from audit.services import get_client_ip
from bank_accounts.services import get_account_for_user
from transactions import services
from transactions.models import Transaction
from transactions.serializers import (DepositSerializer, TransactionSerializer, TransferSerializer, WithdrawSerializer)


def result(txn, message, balance):
    # the small JSON answer for deposit / withdraw / transfer
    return {'message': message, 'reference_id': txn.reference_id, 'amount': str(txn.amount), 'balance': str(balance)}


class DepositView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]  # limits how many money requests one user can send per minute
    throttle_scope = 'money'  # the rate is written in settings.py -> DEFAULT_THROTTLE_RATES['money']
    audit_action = 'DEPOSIT'  # used by the exception handler to write a FAILED log

    def post(self, request):
        PO = DepositSerializer(data=request.data)  # PO = serializer object
        if PO.is_valid():
            txn = services.deposit(request.user, PO.validated_data['amount'], PO.validated_data['remarks'], ip=get_client_ip(request))
            return Response(result(txn, 'Deposit successful.', txn.to_balance_after), status=status.HTTP_201_CREATED)
        return Response(PO.errors, status=status.HTTP_400_BAD_REQUEST)


class WithdrawView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'money'
    audit_action = 'WITHDRAW'

    def post(self, request):
        PO = WithdrawSerializer(data=request.data)
        if PO.is_valid():
            txn = services.withdraw(request.user, PO.validated_data['amount'], PO.validated_data['pin'],
                                    PO.validated_data['remarks'], ip=get_client_ip(request))
            return Response(result(txn, 'Withdrawal successful.', txn.from_balance_after), status=status.HTTP_201_CREATED)
        return Response(PO.errors, status=status.HTTP_400_BAD_REQUEST)


class TransferView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'money'
    audit_action = 'TRANSFER'

    def post(self, request):
        key = request.headers.get('Idempotency-Key', '')
        # The client sends a unique key (random text) in the header for every NEW transfer. Same key again = same transfer.
        if not services.IDEMPOTENCY_KEY_PATTERN.match(key):
            return Response({'detail': 'Idempotency-Key header is required (8 to 64 letters, digits, - or _).'},
                            status=status.HTTP_400_BAD_REQUEST)
        PO = TransferSerializer(data=request.data)
        if PO.is_valid():
            txn, created = services.transfer(request.user, PO.validated_data['to_account_number'], PO.validated_data['amount'],
                                             PO.validated_data['pin'], key, PO.validated_data['remarks'], ip=get_client_ip(request))
            if created:
                return Response(result(txn, 'Transfer successful.', txn.from_balance_after), status=status.HTTP_201_CREATED)
            return Response(result(txn, 'Duplicate request: this transfer was already done. Showing the original result.', txn.from_balance_after),
                            status=status.HTTP_200_OK)
        return Response(PO.errors, status=status.HTTP_400_BAD_REQUEST)


class TransactionHistoryView(ListAPIView):
    # GET /api/transactions/history/?type=TRANSFER&from=2026-12-01&to=2026-12-31&page=2
    # ListAPIView = ready made "list" view. It adds pagination (10 per page, from settings) for us.
    permission_classes = [IsAuthenticated]
    serializer_class = TransactionSerializer

    def get_account(self):
        return get_account_for_user(self.request.user)

    def get_queryset(self):
        account = self.get_account()
        # Only transactions where THIS user's account is the sender or the receiver. Nobody can see other people's transactions.
        qs = (Transaction.objects.filter(Q(from_account=account) | Q(to_account=account))
              .select_related('from_account', 'to_account'))

        txn_type = self.request.query_params.get('type')
        if txn_type:
            if txn_type.upper() not in ('DEPOSIT', 'WITHDRAW', 'TRANSFER'):
                raise ValidationError({'type': 'Use DEPOSIT, WITHDRAW or TRANSFER.'})
            qs = qs.filter(transaction_type=txn_type.upper())

        for param, lookup in (('from', 'created_at__date__gte'), ('to', 'created_at__date__lte')):
            value = self.request.query_params.get(param)
            if value:
                try:
                    qs = qs.filter(**{lookup: datetime.date.fromisoformat(value)})
                except ValueError:
                    raise ValidationError({param: 'Use the date format YYYY-MM-DD.'})
        return qs

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['account_id'] = self.get_account().pk  # the serializer needs it to decide DEBIT or CREDIT
        return context


class TransactionDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, reference_id):
        account = get_account_for_user(request.user)
        txn = (Transaction.objects.filter(reference_id=reference_id).filter(Q(from_account=account) | Q(to_account=account))
               .select_related('from_account', 'to_account').first())
        # The owner filter is inside the query itself. If the transaction belongs to someone else we answer 404 (not found),
        # so a stranger cannot even learn that this reference id exists.
        if txn is None:
            return Response({'detail': 'Transaction not found.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(TransactionSerializer(txn, context={'account_id': account.pk}).data, status=status.HTTP_200_OK)
