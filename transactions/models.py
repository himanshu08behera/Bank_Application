import uuid
from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q

from bank_accounts.models import Account

# Transaction = one line in the bank's ledger (record book). It is APPEND ONLY:
# once written it is never edited or deleted. A wrong entry is corrected by a NEW reversing entry, like in real banks.


def new_reference_id():
    return 'TXN' + uuid.uuid4().hex[:14].upper()  # example: TXN3F9A1C7B2D4E5A


class Transaction(models.Model):
    TYPE_CHOICES = [('DEPOSIT', 'Deposit'), ('WITHDRAW', 'Withdraw'), ('TRANSFER', 'Transfer')]
    STATUS_CHOICES = [('SUCCESS', 'Success'), ('FAILED', 'Failed')]

    reference_id = models.CharField(max_length=20, unique=True, default=new_reference_id, editable=False)
    transaction_type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    from_account = models.ForeignKey(Account, null=True, blank=True, on_delete=models.PROTECT, related_name='sent_transactions')
    # money goes OUT of this account (empty for a deposit)
    to_account = models.ForeignKey(Account, null=True, blank=True, on_delete=models.PROTECT, related_name='received_transactions')
    # money goes INTO this account (empty for a withdraw)
    amount = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    from_balance_after = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)  # balance of the sender after this transaction
    to_balance_after = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)  # balance of the receiver after this transaction
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='SUCCESS')
    remarks = models.CharField(max_length=200, blank=True)
    idempotency_key = models.CharField(max_length=64, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(condition=Q(amount__gt=0), name='transaction_amount_positive'),
            # the same sender cannot use the same Idempotency-Key twice (this is what stops a double debit)
            models.UniqueConstraint(fields=['from_account', 'idempotency_key'], condition=Q(idempotency_key__isnull=False),
                                    name='unique_idempotency_key_per_sender'),
        ]

    def __str__(self):
        return f'{self.reference_id} {self.transaction_type} {self.amount}'

    # ---- append only protection ----
    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValueError('Transactions cannot be edited. Create a new reversing transaction instead.')
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError('Transactions cannot be deleted.')
