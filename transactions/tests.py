import threading
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

from django.core.cache import cache
from django.db import connection
from django.test import TestCase, TransactionTestCase, skipUnlessDBFeature
from rest_framework.test import APIClient

from Bank_Application.testing import client_for, make_account, make_user
from bank_accounts.exceptions import BankingError
from bank_accounts.models import Account
from transactions import services
from transactions.models import Transaction

KEY = 'unique-key-0001'


class MoneyApiTests(TestCase):
    def setUp(self):
        cache.clear()
        self.alice = make_user('Alice')
        self.bob = make_user('Bob')
        self.alice_account = make_account(self.alice, balance='1000.00', pin='4829')
        self.bob_account = make_account(self.bob, balance='50.00', pin='5930')
        self.alice_client = client_for(self.alice)
        self.bob_client = client_for(self.bob)

    def balance(self, account):
        return Account.objects.get(pk=account.pk).balance

    def transfer(self, amount='100.00', pin='4829', key=KEY, to=None, client=None):
        return (client or self.alice_client).post(
            '/api/transactions/transfer/', {'to_account_number': to or self.bob_account.account_number, 'amount': amount, 'pin': pin},
            format='json', HTTP_IDEMPOTENCY_KEY=key)

    # ---------- login needed ----------
    def test_all_money_apis_need_login(self):
        anonymous = APIClient()
        for url in ('deposit', 'withdraw', 'transfer'):
            self.assertEqual(anonymous.post(f'/api/transactions/{url}/', {}, format='json').status_code, 401)
        self.assertEqual(anonymous.get('/api/transactions/history/').status_code, 401)

    # ---------- deposit ----------
    def test_deposit(self):
        response = self.alice_client.post('/api/transactions/deposit/', {'amount': '250.50'}, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['balance'], '1250.50')
        self.assertEqual(self.balance(self.alice_account), Decimal('1250.50'))

    def test_invalid_amounts_are_rejected(self):
        for bad in ('0', '-5', '10.555', 'abc', ''):
            response = self.alice_client.post('/api/transactions/deposit/', {'amount': bad}, format='json')
            self.assertEqual(response.status_code, 400, bad)
        too_big = self.alice_client.post('/api/transactions/deposit/', {'amount': '200000.01'}, format='json')
        self.assertEqual(too_big.status_code, 400)
        self.assertEqual(self.balance(self.alice_account), Decimal('1000.00'))

    # ---------- withdraw ----------
    def test_withdraw_success_and_insufficient_balance(self):
        ok = self.alice_client.post('/api/transactions/withdraw/', {'amount': '300.00', 'pin': '4829'}, format='json')
        self.assertEqual(ok.status_code, 201)
        self.assertEqual(self.balance(self.alice_account), Decimal('700.00'))
        no = self.alice_client.post('/api/transactions/withdraw/', {'amount': '5000.00', 'pin': '4829'}, format='json')
        self.assertEqual(no.status_code, 400)
        self.assertEqual(no.data['detail'], 'Insufficient balance.')
        self.assertEqual(self.balance(self.alice_account), Decimal('700.00'))

    def test_withdraw_needs_correct_pin(self):
        response = self.alice_client.post('/api/transactions/withdraw/', {'amount': '10.00', 'pin': '0000'}, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.balance(self.alice_account), Decimal('1000.00'))

    def test_pin_locks_after_three_wrong_attempts(self):
        for _ in range(3):
            self.alice_client.post('/api/transactions/withdraw/', {'amount': '10.00', 'pin': '0000'}, format='json')
        # now even the CORRECT pin is refused, because the PIN is locked
        response = self.alice_client.post('/api/transactions/withdraw/', {'amount': '10.00', 'pin': '4829'}, format='json')
        self.assertEqual(response.status_code, 403)
        self.assertIn('locked', response.data['detail'])
        self.assertEqual(self.balance(self.alice_account), Decimal('1000.00'))

    def test_withdraw_without_pin_set(self):
        carol = make_user('Carol')
        make_account(carol, balance='100.00', pin=None)
        response = client_for(carol).post('/api/transactions/withdraw/', {'amount': '10.00', 'pin': '4829'}, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('set your transaction PIN', response.data['detail'])

    # ---------- transfer ----------
    def test_transfer_success(self):
        response = self.transfer('100.00')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(self.balance(self.alice_account), Decimal('900.00'))
        self.assertEqual(self.balance(self.bob_account), Decimal('150.00'))
        self.assertEqual(Transaction.objects.filter(transaction_type='TRANSFER').count(), 1)

    def test_transfer_rules(self):
        self.assertEqual(self.transfer(to=self.alice_account.account_number, key='key-self-0001').status_code, 400)  # to own account
        self.assertEqual(self.transfer(to='999999999999', key='key-nobody-01').status_code, 404)  # unknown receiver
        self.assertEqual(self.transfer(amount='5000.00', key='key-big-00001').status_code, 400)  # not enough balance
        self.assertEqual(self.transfer(pin='0000', key='key-pin-00001').status_code, 400)  # wrong PIN
        self.assertEqual(self.balance(self.alice_account), Decimal('1000.00'))
        self.assertEqual(self.balance(self.bob_account), Decimal('50.00'))
        self.assertEqual(Transaction.objects.count(), 0)  # nothing was written

    def test_transfer_needs_idempotency_key(self):
        response = self.alice_client.post('/api/transactions/transfer/', {'to_account_number': self.bob_account.account_number,
                                                                          'amount': '10.00', 'pin': '4829'}, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.balance(self.alice_account), Decimal('1000.00'))

    def test_same_idempotency_key_does_not_debit_twice(self):
        first = self.transfer('100.00')
        second = self.transfer('100.00')  # same key = a double click / network retry
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(first.data['reference_id'], second.data['reference_id'])  # the ORIGINAL result is returned
        self.assertEqual(self.balance(self.alice_account), Decimal('900.00'))  # debited only once
        self.assertEqual(Transaction.objects.count(), 1)

    def test_same_key_with_different_amount_is_rejected(self):
        self.transfer('100.00')
        response = self.transfer('200.00')
        self.assertEqual(response.status_code, 409)
        self.assertEqual(self.balance(self.alice_account), Decimal('900.00'))

    def test_frozen_account_cannot_move_money(self):
        Account.objects.filter(pk=self.alice_account.pk).update(status='FROZEN')
        self.assertEqual(self.alice_client.post('/api/transactions/deposit/', {'amount': '10.00'}, format='json').status_code, 403)
        self.assertEqual(self.transfer(key='key-frozen-01').status_code, 403)

    # ---------- history and IDOR ----------
    def test_history_shows_only_my_transactions_with_direction(self):
        self.transfer('100.00')
        self.alice_client.post('/api/transactions/deposit/', {'amount': '20.00'}, format='json')
        alice_history = self.alice_client.get('/api/transactions/history/').data
        self.assertEqual(alice_history['count'], 2)
        types = {row['transaction_type']: row for row in alice_history['results']}
        self.assertEqual(types['TRANSFER']['direction'], 'DEBIT')
        self.assertEqual(types['TRANSFER']['counterparty_account'], self.bob_account.account_number)
        bob_history = self.bob_client.get('/api/transactions/history/').data
        self.assertEqual(bob_history['count'], 1)  # Bob sees only the transfer he received, not Alice's deposit
        self.assertEqual(bob_history['results'][0]['direction'], 'CREDIT')
        self.assertEqual(bob_history['results'][0]['balance_after'], '150.00')

    def test_history_filter_and_pagination(self):
        for _ in range(12):
            self.alice_client.post('/api/transactions/deposit/', {'amount': '1.00'}, format='json')
        self.alice_client.post('/api/transactions/withdraw/', {'amount': '1.00', 'pin': '4829'}, format='json')
        page1 = self.alice_client.get('/api/transactions/history/').data
        self.assertEqual(len(page1['results']), 10)
        self.assertEqual(page1['count'], 13)
        self.assertIsNotNone(page1['next'])
        deposits = self.alice_client.get('/api/transactions/history/?type=DEPOSIT').data
        self.assertEqual(deposits['count'], 12)
        self.assertEqual(self.alice_client.get('/api/transactions/history/?type=BAD').status_code, 400)
        self.assertEqual(self.alice_client.get('/api/transactions/history/?from=not-a-date').status_code, 400)

    def test_cannot_open_someone_elses_transaction(self):
        reference = self.transfer('100.00').data['reference_id']
        eve = make_user('Eve')
        make_account(eve, balance='0.00')  # an unrelated customer who has an account
        stranger = client_for(eve)
        self.assertEqual(self.alice_client.get(f'/api/transactions/{reference}/').status_code, 200)
        self.assertEqual(self.bob_client.get(f'/api/transactions/{reference}/').status_code, 200)  # the receiver may see it
        self.assertEqual(stranger.get(f'/api/transactions/{reference}/').status_code, 404)  # a stranger gets "not found"

    # ---------- ledger rules ----------
    def test_transactions_cannot_be_edited_or_deleted(self):
        self.transfer('100.00')
        txn = Transaction.objects.get()
        txn.amount = Decimal('1.00')
        with self.assertRaises(ValueError):
            txn.save()
        with self.assertRaises(ValueError):
            txn.delete()

    def test_money_is_conserved(self):
        self.transfer('123.45')
        total = sum(a.balance for a in Account.objects.all())
        self.assertEqual(total, Decimal('1050.00'))  # 1000 + 50: a transfer only moves money, it never creates or destroys it


@skipUnlessDBFeature('has_select_for_update')
class ConcurrencyTests(TransactionTestCase):
    # These tests use many threads at the same time. They prove that select_for_update + atomic really protect the money.
    # (TransactionTestCase is used because real commits are needed, so every thread can see the other threads' work.)

    def setUp(self):
        self.alice = make_user('Alice')
        self.bob = make_user('Bob')
        self.alice_account = make_account(self.alice, balance='1000.00', pin='4829')
        self.bob_account = make_account(self.bob, balance='1000.00', pin='5930')

    def run_parallel(self, jobs):
        def wrapper(job):
            try:
                return job()
            except BankingError as error:
                return error
            finally:
                connection.close()  # every thread has its own database connection
        with ThreadPoolExecutor(max_workers=len(jobs)) as pool:
            return list(pool.map(wrapper, jobs))

    def test_parallel_withdrawals_never_overdraw(self):
        # balance 1000, ten requests of 300 at the same moment: exactly 3 can succeed and 100 must remain.
        results = self.run_parallel([lambda: services.withdraw(self.alice, Decimal('300.00'), '4829') for _ in range(10)])
        succeeded = [r for r in results if isinstance(r, Transaction)]
        self.assertEqual(len(succeeded), 3)
        self.assertEqual(Account.objects.get(pk=self.alice_account.pk).balance, Decimal('100.00'))

    def test_parallel_same_key_transfers_debit_only_once(self):
        results = self.run_parallel([lambda: services.transfer(self.alice, self.bob_account.account_number, Decimal('100.00'),
                                                               '4829', 'parallel-key-0001') for _ in range(8)])
        created = [r for r in results if not isinstance(r, BankingError) and r[1] is True]
        self.assertEqual(len(created), 1)  # only one request really moved the money
        self.assertEqual(Account.objects.get(pk=self.alice_account.pk).balance, Decimal('900.00'))
        self.assertEqual(Transaction.objects.filter(transaction_type='TRANSFER').count(), 1)

    def test_opposite_transfers_do_not_deadlock_and_total_is_constant(self):
        jobs = []
        for i in range(6):
            jobs.append(lambda i=i: services.transfer(self.alice, self.bob_account.account_number, Decimal('10.00'), '4829', f'a-to-b-key-{i:03d}'))
            jobs.append(lambda i=i: services.transfer(self.bob, self.alice_account.account_number, Decimal('10.00'), '5930', f'b-to-a-key-{i:03d}'))
        self.run_parallel(jobs)
        alice = Account.objects.get(pk=self.alice_account.pk).balance
        bob = Account.objects.get(pk=self.bob_account.pk).balance
        self.assertEqual(alice + bob, Decimal('2000.00'))
