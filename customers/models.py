from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models

# Customer = the personal (KYC) details of a person who uses the bank. KYC = Know Your Customer.
# User table keeps only login data. Customer table keeps the personal data. This is called "separation of concerns".

phone_validator = RegexValidator(regex=r'^\+?[0-9]{10,13}$', message='Enter a valid phone number (10 to 13 digits).')


class Customer(models.Model):
    KYC_CHOICES = [('PENDING', 'Pending'), ('VERIFIED', 'Verified'), ('REJECTED', 'Rejected')]

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='customer')
    # OneToOne = one user has only one customer profile. PROTECT = a user who has a profile cannot be deleted by mistake.
    full_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=14, unique=True, validators=[phone_validator])
    address = models.TextField()
    date_of_birth = models.DateField()
    kyc_status = models.CharField(max_length=10, choices=KYC_CHOICES, default='PENDING')
    # kyc_status can be changed only by the bank admin (from the admin page). The customer cannot verify himself.
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.full_name} ({self.user.username})'
