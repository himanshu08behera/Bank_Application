from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.services import get_client_ip, log_action
from customers.models import Customer
from customers.serializers import CustomerSerializer


class CustomerProfileView(APIView):
    permission_classes = [IsAuthenticated]
    audit_action = 'CUSTOMER_PROFILE'

    def get(self, request):
        customer = Customer.objects.filter(user=request.user).first()
        # We search with user=request.user, so a person can only ever see his OWN profile (no id is taken from the client).
        if customer is None:
            return Response({'detail': 'Customer profile is not created yet.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(CustomerSerializer(customer).data, status=status.HTTP_200_OK)

    def post(self, request):
        if Customer.objects.filter(user=request.user).exists():
            return Response({'detail': 'Customer profile already exists. Use PATCH to update it.'}, status=status.HTTP_400_BAD_REQUEST)
        PO = CustomerSerializer(data=request.data)  # PO = serializer object (same style as the other views)
        if PO.is_valid():
            PO.save(user=request.user)  # user is added by the server from the token, not from the client
            log_action('CUSTOMER_CREATE', user=request.user, ip=get_client_ip(request))
            return Response(PO.data, status=status.HTTP_201_CREATED)
        return Response(PO.errors, status=status.HTTP_400_BAD_REQUEST)

    def patch(self, request):
        customer = Customer.objects.filter(user=request.user).first()
        if customer is None:
            return Response({'detail': 'Customer profile is not created yet.'}, status=status.HTTP_404_NOT_FOUND)
        PO = CustomerSerializer(customer, data=request.data, partial=True)  # partial=True means "only the sent fields are updated"
        if PO.is_valid():
            PO.save()
            log_action('CUSTOMER_UPDATE', user=request.user, ip=get_client_ip(request))
            return Response(PO.data, status=status.HTTP_200_OK)
        return Response(PO.errors, status=status.HTTP_400_BAD_REQUEST)
