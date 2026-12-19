from datetime import date

from rest_framework import serializers

from customers.models import Customer


class CustomerSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)  # shown in the response, but cannot be sent by the client
    email = serializers.EmailField(source='user.email', read_only=True)

    class Meta:
        model = Customer
        fields = ['username', 'email', 'full_name', 'phone', 'address', 'date_of_birth', 'kyc_status', 'created_at']
        read_only_fields = ['kyc_status', 'created_at']  # the client can NEVER set these two, so nobody can verify his own KYC

    def validate_full_name(self, value):
        value = value.strip()
        if len(value) < 3:
            raise serializers.ValidationError('Full name must have at least 3 characters.')
        return value

    def validate_date_of_birth(self, value):
        today = date.today()
        age = today.year - value.year - ((today.month, today.day) < (value.month, value.day))
        # the small bracket part subtracts 1 year if the birthday of this year has not come yet
        if value > today:
            raise serializers.ValidationError('Date of birth cannot be in the future.')
        if age < 18:
            raise serializers.ValidationError('You must be at least 18 years old to open a bank account.')
        return value
