import secrets

from django.contrib.auth.hashers import check_password, make_password
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone
from decimal import Decimal

from customers.models import Customer

# Account = the real bank account. It holds the balance and the (hashed) transaction PIN.


class Account(models.Model):
    TYPE_CHOICES = [('SAVINGS', 'Savings'), ('CURRENT', 'Current')]
    STATUS_CHOICES = [('ACTIVE', 'Active'), ('FROZEN', 'Frozen'), ('CLOSED', 'Closed')]

    customer = models.OneToOneField(Customer, on_delete=models.PROTECT, related_name='account')
    # one customer = one account (keeps the demo simple). PROTECT = an account can never disappear because a customer was deleted.
    account_number = models.CharField(max_length=12, unique=True, editable=False)
    account_type = models.CharField(max_length=10, choices=TYPE_CHOICES, default='SAVINGS')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='ACTIVE')
    balance = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'), validators=[MinValueValidator(Decimal('0.00'))])
    # DecimalField (NOT FloatField): money must be exact. Float gives errors like 0.1 + 0.2 = 0.30000000000000004

    pin_hash = models.CharField(max_length=128, blank=True)  # the PIN is stored only as a hash, like a password
    failed_pin_attempts = models.PositiveSmallIntegerField(default=0)
    pin_locked_until = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(balance__gte=0), name='account_balance_not_negative'),
            # A rule inside the DATABASE itself: even if some code has a bug, the balance can never go below zero.
        ]

    def __str__(self):
        return f'{self.account_number} ({self.customer.full_name})'

    @staticmethod
    def generate_account_number():
        # 12 random digits using "secrets" (safe random). Account numbers should not be guessable like 1, 2, 3...
        while True:
            number = f'{secrets.randbelow(10 ** 12):012d}'
            if not Account.objects.filter(account_number=number).exists():
                return number

    def save(self, *args, **kwargs):
        if not self.account_number:
            self.account_number = self.generate_account_number()
        super().save(*args, **kwargs)

    # ---- PIN helpers ----
    @property
    def has_pin(self):
        return bool(self.pin_hash)

    @property
    def is_pin_locked(self):
        return self.pin_locked_until is not None and self.pin_locked_until > timezone.now()

    def set_pin(self, raw_pin):
        self.pin_hash = make_password(raw_pin)  # same hashing as a password
        self.failed_pin_attempts = 0
        self.pin_locked_until = None

    def check_pin(self, raw_pin):
        return self.has_pin and check_password(raw_pin, self.pin_hash)
