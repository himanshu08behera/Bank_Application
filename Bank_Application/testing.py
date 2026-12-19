from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from bank_accounts.models import Account
from customers.models import Customer

# Small helper functions used by the tests of all apps (so each test file stays short).
User = get_user_model()
PASSWORD = 'Str0ng@Pass123'


def make_user(username='alice', email=None):
    return User.objects.create_user(username=username, email=email or f'{username.lower()}@example.com', password=PASSWORD)


def client_for(user):
    # an API client that is already logged in (it sends the JWT access token in the header)
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {RefreshToken.for_user(user).access_token}')
    return client


def make_account(user, balance='0.00', pin='4829'):
    customer = Customer.objects.create(user=user, full_name=f'{user.username} Test', phone=f'98765{user.id:05d}',
                                       address='Test street', date_of_birth='1999-01-01')
    account = Account(customer=customer, balance=Decimal(balance))
    if pin:
        account.set_pin(pin)
    account.save()
    return account
