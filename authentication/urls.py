from django.urls import path
from authentication.views import *
from rest_framework_simplejwt.views import TokenRefreshView
#When the access token expires, the user shouldn't need to enter their username and password again.
#Instead, the frontend sends the refresh token to obtain a new access token.
from rest_framework_simplejwt.views import TokenBlacklistView
app_name='authentication'

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('profile/', ProfileView.as_view(), name='profile'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('logout/', TokenBlacklistView.as_view(), name='logout'),
]