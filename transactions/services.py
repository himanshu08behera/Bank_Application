import re
from decimal import Decimal

from django.db import IntegrityError, transaction

from audit.services import log_action
from bank_accounts.exceptions import BankingError
from bank_accounts.models import Account
from bank_accounts.services import get_account_for_user, verify_pin
from transactions.models import Transaction

# ALL the money logic is in this file (not in views). Views only take the request and give the response.
# Three safety tools are used for every money movement:
#   1. transaction.atomic()   -> all steps succeed together or all are cancelled
#   2. select_for_update()    -> locks the account row, so two requests at the same time cannot break the balance (race condition)
#   3. Decimal                -> exact money values

MAX_TRANSACTION_AMOUNT = Decimal('200000.00')  # per transaction limit
IDEMPOTENCY_KEY_PATTERN = re.compile(r'^[A-Za-z0-9_-]{8,64}$')


def check_amount(amount):
    if amount <= 0:
        raise BankingError('Amount must be greater than zero.', 400)
    if amount > MAX_TRANSACTION_AMOUNT:
        raise BankingError(f'Maximum allowed amount per transaction is {MAX_TRANSACTION_AMOUNT}.', 400)
    return amount


def check_active(account):
    if account.status != 'ACTIVE':
        raise BankingError('This account is not active, so the operation is not allowed.', 403)


def deposit(user, amount, remarks='', ip=None):
    amount = check_amount(amount)
    account_id = get_account_for_user(user).pk
    with transaction.atomic():
        account = Account.objects.select_for_update().get(pk=account_id)  # lock the row until the block ends
        check_active(account)
        account.balance += amount
        account.save(update_fields=['balance'])
        txn = Transaction.objects.create(transaction_type='DEPOSIT', to_account=account, amount=amount,
                                         to_balance_after=account.balance, remarks=remarks)
        log_action('DEPOSIT', user=user, ip=ip, details=f'{txn.reference_id} amount {amount}')  # the log is saved in the SAME transaction
    return txn


def withdraw(user, amount, pin, remarks='', ip=None):
    amount = check_amount(amount)
    account_id = get_account_for_user(user).pk
    verify_pin(account_id, pin)  # PIN first (this has its own small transaction)
    with transaction.atomic():
        account = Account.objects.select_for_update().get(pk=account_id)
        check_active(account)
        if account.balance < amount:  # the balance is checked AFTER the lock, so the value is fresh
            raise BankingError('Insufficient balance.', 400)
        account.balance -= amount
        account.save(update_fields=['balance'])
        txn = Transaction.objects.create(transaction_type='WITHDRAW', from_account=account, amount=amount,
                                         from_balance_after=account.balance, remarks=remarks)
        log_action('WITHDRAW', user=user, ip=ip, details=f'{txn.reference_id} amount {amount}')
    return txn


def transfer(user, to_account_number, amount, pin, idempotency_key, remarks='', ip=None):
    # returns (transaction, created). created=False means "this was a repeated request, the old result is returned".
    amount = check_amount(amount)
    sender = get_account_for_user(user)

    if sender.account_number == to_account_number:
        raise BankingError('You cannot transfer money to your own account.', 400)
    receiver = Account.objects.filter(account_number=to_account_number).first()
    if receiver is None:
        raise BankingError('Receiver account was not found.', 404)

    # Idempotency check 1: was this same request already done? Then return the old result and do NOT move money again.
    old = Transaction.objects.filter(from_account=sender, idempotency_key=idempotency_key).first()
    if old is not None:
        return same_request_or_error(old, receiver, amount), False

    verify_pin(sender.pk, pin)

    try:
        with transaction.atomic():
            # Lock BOTH accounts. We always lock in the same order (by id), so two opposite transfers (A to B and B to A)
            # at the same time can never wait for each other forever (deadlock).
            locked = {a.pk: a for a in Account.objects.select_for_update().filter(pk__in=[sender.pk, receiver.pk]).order_by('pk')}
            sender_locked = locked[sender.pk]
            receiver_locked = locked[receiver.pk]

            # Idempotency check 2: after getting the lock, check again. (Two identical requests at the same moment: the second one waits here.)
            old = Transaction.objects.filter(from_account=sender_locked, idempotency_key=idempotency_key).first()
            if old is not None:
                return same_request_or_error(old, receiver, amount), False

            check_active(sender_locked)
            if receiver_locked.status != 'ACTIVE':
                raise BankingError('Receiver account is not active.', 400)
            if sender_locked.balance < amount:
                raise BankingError('Insufficient balance.', 400)

            sender_locked.balance -= amount
            receiver_locked.balance += amount
            sender_locked.save(update_fields=['balance'])
            receiver_locked.save(update_fields=['balance'])

            txn = Transaction.objects.create(transaction_type='TRANSFER', from_account=sender_locked, to_account=receiver_locked,
                                             amount=amount, from_balance_after=sender_locked.balance,
                                             to_balance_after=receiver_locked.balance, remarks=remarks,
                                             idempotency_key=idempotency_key)
            log_action('TRANSFER', user=user, ip=ip, details=f'{txn.reference_id} amount {amount} to {receiver.account_number}')
    except IntegrityError:
        # The database unique rule caught a duplicate key in the last moment. Return the original transaction.
        old = Transaction.objects.get(from_account=sender, idempotency_key=idempotency_key)
        return same_request_or_error(old, receiver, amount), False
    return txn, True


def same_request_or_error(old, receiver, amount):
    # The same key must mean the same request. If the key is reused with different details, that is a client mistake.
    if old.to_account_id != receiver.pk or old.amount != amount:
        raise BankingError('This Idempotency-Key was already used for a different request.', 409)
    return old
