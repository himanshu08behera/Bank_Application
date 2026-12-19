
from django.shortcuts import render

# Create your views here.
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated

from rest_framework_simplejwt.tokens import RefreshToken

from authentication.serializers import RegisterSerializer, LoginSerializer


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        PO = RegisterSerializer(data=request.data)

        if PO.is_valid():
            PO.save()
            return Response({'message': 'Registration successful'},status=status.HTTP_201_CREATED )
        else:
            return Response(PO.errors,status=status.HTTP_400_BAD_REQUEST) #we return PO.errors instead of a generic error message. This allows the frontend to know exactly why registration failed.

# permission_classes = [AllowAny] for both login and register Otherwise, new users won't be able to register or log in without an existing token.
class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        PO = LoginSerializer(data=request.data)

        if PO.is_valid():
            user = PO.validated_data['user'] # after validation in serializers.py data['user']=user then  it retrieves the authenticated Django User object from the validated data.

            refresh = RefreshToken.for_user(user) #"Generate a refresh token for this particular user."
            #for_user(user):-This is a method that generates a refresh token associated with the supplied Django user.

            return Response({'message': 'Login successful','refresh': str(refresh),'access': str(refresh.access_token)}, status=status.HTTP_200_OK)
            #SimpleJWT provides the access_token property to generate an access token from that refresh token.
            #This ensures both tokens belong to the same user.We don't need to call RefreshToken.for_user(user) again.

        else:
            return Response(PO.errors,status=status.HTTP_400_BAD_REQUEST)#we return PO.errors instead of a generic error message. This allows the frontend to know exactly why registration failed.


class ProfileView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        user = request.user

        return Response({'username': user.username,'email': user.email}, status=status.HTTP_200_OK)
#_________________________________________________________
'''- IsAuthenticated ensures only authenticated users can access this API.
- request.user retrieves the user identified by the JWT access token.
- We return that user's username and email.
'''
#______________________________________________________________
