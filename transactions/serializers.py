from decimal import Decimal

from rest_framework import serializers

from transactions.models import Transaction

AMOUNT_FIELD = dict(max_digits=14, decimal_places=2, min_value=Decimal('0.01'))
# DecimalField with decimal_places=2 refuses 10.555 and min_value refuses 0 and negative numbers, before our code even runs.


class DepositSerializer(serializers.Serializer):
    amount = serializers.DecimalField(**AMOUNT_FIELD)
    remarks = serializers.CharField(max_length=200, required=False, allow_blank=True, default='')


class WithdrawSerializer(serializers.Serializer):
    amount = serializers.DecimalField(**AMOUNT_FIELD)
    pin = serializers.CharField(write_only=True)
    remarks = serializers.CharField(max_length=200, required=False, allow_blank=True, default='')


class TransferSerializer(serializers.Serializer):
    to_account_number = serializers.RegexField(regex=r'^[0-9]{12}$', error_messages={'invalid': 'Account number must be 12 digits.'})
    amount = serializers.DecimalField(**AMOUNT_FIELD)
    pin = serializers.CharField(write_only=True)
    remarks = serializers.CharField(max_length=200, required=False, allow_blank=True, default='')


class TransactionSerializer(serializers.ModelSerializer):
    # Shows a transaction from the point of view of the logged in user (money came IN = CREDIT, went OUT = DEBIT).
    direction = serializers.SerializerMethodField()
    balance_after = serializers.SerializerMethodField()
    counterparty_account = serializers.SerializerMethodField()

    class Meta:
        model = Transaction
        fields = ['reference_id', 'transaction_type', 'direction', 'amount', 'balance_after',
                  'counterparty_account', 'remarks', 'status', 'created_at']

    def is_sender(self, obj):
        return obj.from_account_id == self.context['account_id']

    def get_direction(self, obj):
        return 'DEBIT' if self.is_sender(obj) else 'CREDIT'

    def get_balance_after(self, obj):
        value = obj.from_balance_after if self.is_sender(obj) else obj.to_balance_after
        return str(value) if value is not None else None

    def get_counterparty_account(self, obj): # it will shpw who was on the other side
        if obj.transaction_type != 'TRANSFER':
            return None
        other = obj.to_account if self.is_sender(obj) else obj.from_account  # the account on the other side
        return other.account_number
