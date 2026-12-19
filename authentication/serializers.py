from rest_framework import serializers
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
User = get_user_model()#Your model file is named models.py, and get_user_model() retrieves your configured custom User model.

class RegisterSerializer(serializers.ModelSerializer):
    password=serializers.CharField(write_only=True)
    re_password=serializers.CharField(write_only=True)

    class Meta:
        model=User
        fields=['username','email','password','re_password']

    def validate_email(self,value):
        value=value.lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError('this email is already registered.')
        return value

    def validate(self,data):
        if data['password'] !=data['re_password']:
            raise serializers.ValidationError({'re_password':'password do not match'})
        try:
            validate_password(data['password'], user=User(username=data['username'], email=data['email']))
        except ValidationError as error:
            raise serializers.ValidationError({'password': error.messages})
        #We use try-except to catch Django's password validation exception and convert it into a DRF validation error, so the API can return a meaningful response to the client.
        return data

    def create(self,validate_data):
        validate_data.pop('re_password')
        return User.objects.create_user(**validate_data)


# for Login
#_____________________________

class LoginSerializer(serializers.Serializer):

    identifier = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        identifier= data.get('identifier')
        password = data.get('password')

        user = authenticate(username=identifier, password=password)
        #authenticate() checks the credentials against Django's authentication backend.
        if user is None:
            raise serializers.ValidationError( "Invalid username/email or password")
        
        data['user'] = user

        return data
    
    
