from django.test import TestCase

from Bank_Application.testing import client_for, make_user
from customers.models import Customer

VALID = {'full_name': 'Himanshu Behera', 'phone': '9876543210', 'address': 'Bengaluru, Karnataka', 'date_of_birth': '2000-05-20'}


class CustomerTests(TestCase):
    def setUp(self):
        self.user = make_user('Rahul')
        self.client = client_for(self.user)

    def test_profile_needs_login(self):
        from rest_framework.test import APIClient
        self.assertEqual(APIClient().get('/api/customers/profile/').status_code, 401)

    def test_create_and_read_profile(self):
        self.assertEqual(self.client.get('/api/customers/profile/').status_code, 404)  # not created yet
        response = self.client.post('/api/customers/profile/', VALID, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['kyc_status'], 'PENDING')
        self.assertEqual(self.client.get('/api/customers/profile/').data['full_name'], 'Himanshu Behera')

    def test_client_cannot_set_kyc_status(self):
        self.client.post('/api/customers/profile/', {**VALID, 'kyc_status': 'VERIFIED'}, format='json')
        self.assertEqual(Customer.objects.get(user=self.user).kyc_status, 'PENDING')

    def test_under_18_and_bad_phone_are_rejected(self):
        self.assertEqual(self.client.post('/api/customers/profile/', {**VALID, 'date_of_birth': '2015-01-01'}, format='json').status_code, 400)
        self.assertEqual(self.client.post('/api/customers/profile/', {**VALID, 'phone': 'abc'}, format='json').status_code, 400)

    def test_only_one_profile_and_unique_phone(self):
        self.client.post('/api/customers/profile/', VALID, format='json')
        self.assertEqual(self.client.post('/api/customers/profile/', VALID, format='json').status_code, 400)
        other = client_for(make_user('Sneha'))
        self.assertEqual(other.post('/api/customers/profile/', VALID, format='json').status_code, 400)  # same phone

    def test_update_profile(self):
        self.client.post('/api/customers/profile/', VALID, format='json')
        response = self.client.patch('/api/customers/profile/', {'address': 'Mumbai'}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['address'], 'Mumbai')

    def test_users_see_only_their_own_profile(self):
        self.client.post('/api/customers/profile/', VALID, format='json')
        other = client_for(make_user('Sneha'))
        self.assertEqual(other.get('/api/customers/profile/').status_code, 404)
