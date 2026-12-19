from rest_framework import serializers

from bank_accounts.models import Account


class OpenAccountSerializer(serializers.Serializer):
    account_type = serializers.ChoiceField(choices=['SAVINGS', 'CURRENT'], default='SAVINGS')


class AccountSerializer(serializers.ModelSerializer):
    holder_name = serializers.CharField(source='customer.full_name', read_only=True)
    has_pin = serializers.BooleanField(read_only=True)  # we show only True/False, never the PIN hash

    class Meta:
        model = Account
        fields = ['account_number', 'holder_name', 'account_type', 'status', 'balance', 'has_pin', 'created_at']
        read_only_fields = fields  # nothing in an account can be changed through this serializer


def validate_pin_digits(value):
    # A PIN must be only digits, 4 to 6 long, and not something silly like 1111 or 1234
    if not value.isdigit() or not 4 <= len(value) <= 6:
        raise serializers.ValidationError('PIN must be 4 to 6 digits.')
    if len(set(value)) == 1 or value in ('1234', '123456', '4321', '654321'):
        raise serializers.ValidationError('PIN is too easy to guess. Choose a different PIN.')
    return value


class SetPinSerializer(serializers.Serializer):
    pin = serializers.CharField(write_only=True)
    confirm_pin = serializers.CharField(write_only=True)

    def validate_pin(self, value):
        return validate_pin_digits(value)

    def validate(self, data):
        if data['pin'] != data['confirm_pin']:
            raise serializers.ValidationError({'confirm_pin': 'PINs do not match.'})
        return data


class ChangePinSerializer(serializers.Serializer):
    old_pin = serializers.CharField(write_only=True)
    new_pin = serializers.CharField(write_only=True)
    confirm_new_pin = serializers.CharField(write_only=True)

    def validate_new_pin(self, value):
        return validate_pin_digits(value)

    def validate(self, data):
        if data['new_pin'] != data['confirm_new_pin']:
            raise serializers.ValidationError({'confirm_new_pin': 'PINs do not match.'})
        return data
