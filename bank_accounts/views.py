from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.services import get_client_ip
from bank_accounts import services
from bank_accounts.models import Account
from bank_accounts.permissions import IsAccountOwner
from bank_accounts.serializers import (AccountSerializer, ChangePinSerializer, OpenAccountSerializer, SetPinSerializer)


class OpenAccountView(APIView):
    permission_classes = [IsAuthenticated]
    audit_action = 'ACCOUNT_OPEN'

    def post(self, request):
        PO = OpenAccountSerializer(data=request.data)  # PO = serializer object
        if PO.is_valid():
            account = services.open_account(request.user, PO.validated_data['account_type'], ip=get_client_ip(request))
            return Response(AccountSerializer(account).data, status=status.HTTP_201_CREATED)
        return Response(PO.errors, status=status.HTTP_400_BAD_REQUEST)


class MyAccountView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        account = services.get_account_for_user(request.user)  # account of the logged in user only
        return Response(AccountSerializer(account).data, status=status.HTTP_200_OK)


class AccountDetailView(APIView):
    permission_classes = [IsAuthenticated, IsAccountOwner]

    def get(self, request, account_number):
        account = get_object_or_404(Account, account_number=account_number)
        self.check_object_permissions(request, account)  # this line runs IsAccountOwner. Without it, anyone could read any account (IDOR).
        return Response(AccountSerializer(account).data, status=status.HTTP_200_OK)


class SetPinView(APIView):
    permission_classes = [IsAuthenticated]
    audit_action = 'PIN_SET'

    def post(self, request):
        PO = SetPinSerializer(data=request.data)
        if PO.is_valid():
            services.set_pin(request.user, PO.validated_data['pin'], ip=get_client_ip(request))
            return Response({'message': 'Transaction PIN set successfully.'}, status=status.HTTP_200_OK)
        return Response(PO.errors, status=status.HTTP_400_BAD_REQUEST)


class ChangePinView(APIView):
    permission_classes = [IsAuthenticated]
    audit_action = 'PIN_CHANGE'

    def post(self, request):
        PO = ChangePinSerializer(data=request.data)
        if PO.is_valid():
            services.change_pin(request.user, PO.validated_data['old_pin'], PO.validated_data['new_pin'], ip=get_client_ip(request))
            return Response({'message': 'Transaction PIN changed successfully.'}, status=status.HTTP_200_OK)
        return Response(PO.errors, status=status.HTTP_400_BAD_REQUEST)
