from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from Bank_Application.testing import PASSWORD, User, client_for, make_user

# These tests check the EXISTING authentication code (register, login, profile, logout) and the throttle.


class AuthenticationTests(TestCase):
    def setUp(self):
        cache.clear()  # throttle counters are kept in the cache, so we clear them before every test
        self.client = APIClient()

    def register(self, username='Himanshu', email='himanshu@example.com', password=PASSWORD, re_password=None):
        return self.client.post('/api/auth/register/', {'username': username, 'email': email, 'password': password,
                                                        're_password': re_password or password}, format='json')

    def test_register_success_and_password_is_hashed(self):
        response = self.register()
        self.assertEqual(response.status_code, 201)
        user = User.objects.get(username='Himanshu')
        self.assertNotEqual(user.password, PASSWORD)  # never stored as plain text
        self.assertTrue(user.password.startswith(('pbkdf2_', 'md5$')))

    def test_usernames_are_case_sensitive(self):
        for number, name in enumerate(('Himanshu', 'himanshu', 'HIMANSHU')):
            # the emails must be different (an email in a different case is the same email), only the username case changes
            self.assertEqual(self.register(username=name, email=f'user{number}@example.com').status_code, 201)
        self.assertEqual(User.objects.count(), 3)

    def test_same_email_in_different_case_is_rejected(self):
        self.register()
        response = self.register(username='Other', email='HIMANSHU@EXAMPLE.COM')
        self.assertEqual(response.status_code, 400)
        self.assertIn('email', response.data)

    def test_password_mismatch_and_weak_password(self):
        self.assertEqual(self.register(re_password='Different@123').status_code, 400)
        weak = self.register(password='12345678', re_password='12345678')
        self.assertEqual(weak.status_code, 400)
        self.assertIn('password', weak.data)

    def test_username_with_digits_is_rejected(self):
        self.assertEqual(self.register(username='himanshu1').status_code, 400)

    def test_client_cannot_make_himself_admin(self):
        self.client.post('/api/auth/register/', {'username': 'Sneaky', 'email': 's@example.com', 'password': PASSWORD,
                                                 're_password': PASSWORD, 'is_superuser': True, 'is_staff': True}, format='json')
        user = User.objects.get(username='Sneaky')
        self.assertFalse(user.is_superuser or user.is_staff)

    def test_login_with_username_and_with_email(self):
        make_user('Rahul', 'rahul@example.com')
        for identifier in ('Rahul', 'rahul@example.com', 'RAHUL@EXAMPLE.COM'):
            response = self.client.post('/api/auth/login/', {'identifier': identifier, 'password': PASSWORD}, format='json')
            self.assertEqual(response.status_code, 200, identifier)
            self.assertIn('access', response.data)
            self.assertIn('refresh', response.data)

    def test_login_username_is_case_sensitive_but_wrong_password_fails(self):
        make_user('Rahul', 'rahul@example.com')
        self.assertEqual(self.client.post('/api/auth/login/', {'identifier': 'rahul', 'password': PASSWORD}, format='json').status_code, 400)
        self.assertEqual(self.client.post('/api/auth/login/', {'identifier': 'Rahul', 'password': 'wrong'}, format='json').status_code, 400)

    def test_profile_needs_token(self):
        user = make_user('Rahul')
        self.assertEqual(self.client.get('/api/auth/profile/').status_code, 401)
        response = client_for(user).get('/api/auth/profile/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['username'], 'Rahul')

    def test_logout_blacklists_refresh_token(self):
        make_user('Rahul')
        tokens = self.client.post('/api/auth/login/', {'identifier': 'Rahul', 'password': PASSWORD}, format='json').data
        self.assertEqual(self.client.post('/api/auth/logout/', {'refresh': tokens['refresh']}, format='json').status_code, 200)
        # the cancelled refresh token can not make a new access token any more
        self.assertEqual(self.client.post('/api/auth/token/refresh/', {'refresh': tokens['refresh']}, format='json').status_code, 401)

    def test_refresh_gives_new_tokens(self):
        make_user('Rahul')
        tokens = self.client.post('/api/auth/login/', {'identifier': 'Rahul', 'password': PASSWORD}, format='json').data
        response = self.client.post('/api/auth/token/refresh/', {'refresh': tokens['refresh']}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)  # rotation: a new refresh token is given

    def test_login_is_throttled_after_too_many_attempts(self):
        make_user('Rahul')
        codes = [self.client.post('/api/auth/login/', {'identifier': 'Rahul', 'password': 'wrong'}, format='json').status_code
                 for _ in range(12)]
        self.assertEqual(codes[:10], [400] * 10)
        self.assertEqual(codes[10], 429)  # the 11th try in one minute is blocked
