from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models

username_validator = RegexValidator(regex=r'^[A-Za-z_]+$',message='Username can contain only English letters and underscores.')


class User(AbstractUser):   #This creates our own User model while retaining Django's existing authentication functionality.
    username = models.CharField(max_length=150,unique=True,validators=[username_validator],error_messages={'unique': 'This username is already taken.'})
    email = models.EmailField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.username
    #This controls how a User object is displayed in Django admin and other places.
#For example, instead of displaying an object reference, Django displays the username.