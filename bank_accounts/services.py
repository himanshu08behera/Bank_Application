from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone

from audit.services import log_action
from bank_accounts.exceptions import BankingError
from bank_accounts.models import Account
from customers.models import Customer

MAX_PIN_ATTEMPTS = 3  # after 3 wrong PINs the PIN is locked
PIN_LOCK_MINUTES = 15


def get_account_for_user(user):
    # The account is found from the LOGGED IN user (token), never from an id sent by the client. This is what stops IDOR.
    account = Account.objects.filter(customer__user=user).first()
    if account is None:
        raise BankingError('You do not have a bank account yet. Please open one first.', 404)
    return account


def open_account(user, account_type, ip=None):
    customer = Customer.objects.filter(user=user).first()
    if customer is None:
        raise BankingError('Please complete your customer profile (KYC details) before opening an account.', 400)
    if Account.objects.filter(customer=customer).exists():
        raise BankingError('You already have a bank account.', 400)
    try:
        with transaction.atomic():
            account = Account.objects.create(customer=customer, account_type=account_type)
    except IntegrityError:
        # two clicks at the same time: the database OneToOne rule stops the second one
        raise BankingError('You already have a bank account.', 400)
    log_action('ACCOUNT_OPEN', user=user, ip=ip, details=f'Account {account.account_number}')
    return account


def set_pin(user, raw_pin, ip=None):
    account = get_account_for_user(user)
    if account.has_pin:
        raise BankingError('PIN is already set. Use change-pin to change it.', 400)
    account.set_pin(raw_pin)
    account.save(update_fields=['pin_hash', 'failed_pin_attempts', 'pin_locked_until'])
    log_action('PIN_SET', user=user, ip=ip)


def change_pin(user, old_pin, new_pin, ip=None):
    account = get_account_for_user(user)
    verify_pin(account.pk, old_pin)  # the old PIN must be correct (and wrong tries are counted)
    account = Account.objects.get(pk=account.pk)
    account.set_pin(new_pin)
    account.save(update_fields=['pin_hash', 'failed_pin_attempts', 'pin_locked_until'])
    log_action('PIN_CHANGE', user=user, ip=ip)


def verify_pin(account_id, raw_pin):
    # Checks the PIN and counts wrong tries.......... It runs in its OWN small transaction, so the wrong-try counter is saved
    # even though we raise an error afterwards if the error was raised inside a transaction, the counter would be rolled back.
    with transaction.atomic():
        account = Account.objects.select_for_update().get(pk=account_id)  # lock this row so two requests cannot cheat the counter
        if not account.has_pin:
            error = BankingError('Please set your transaction PIN first.', 400)
        elif account.is_pin_locked:
            minutes = int((account.pin_locked_until - timezone.now()).total_seconds() // 60) + 1
            error = BankingError(f'PIN is locked because of too many wrong attempts. Try again after {minutes} minute(s).', 403)
        elif account.check_pin(raw_pin):
            if account.failed_pin_attempts:
                account.failed_pin_attempts = 0
                account.save(update_fields=['failed_pin_attempts'])
            return  # PIN is correct
        else:
            account.failed_pin_attempts += 1
            if account.failed_pin_attempts >= MAX_PIN_ATTEMPTS:
                account.pin_locked_until = timezone.now() + timedelta(minutes=PIN_LOCK_MINUTES)
                account.failed_pin_attempts = 0
                error = BankingError(f'Wrong PIN. Your PIN is now locked for {PIN_LOCK_MINUTES} minutes.', 403)
            else:
                left = MAX_PIN_ATTEMPTS - account.failed_pin_attempts
                error = BankingError(f'Wrong PIN. {left} attempt(s) left.', 400)
            account.save(update_fields=['failed_pin_attempts', 'pin_locked_until'])
    raise error  # raised AFTER the "with" block, so the counter is already saved in the database
