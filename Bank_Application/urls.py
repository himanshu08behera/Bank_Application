"""
URL configuration for Bank_Application project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path,include
from django.views.generic import RedirectView, TemplateView  # TemplateView shows a simple HTML page, RedirectView sends the visitor to another address

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/', include('authentication.urls')),
    path('api/customers/', include('customers.urls')),  # customer profile (KYC details)
    path('api/accounts/', include('bank_accounts.urls')),  # bank account, PIN
    path('api/transactions/', include('transactions.urls')),  # deposit, withdraw, transfer, history

    # ---- HTML pages (they call the APIs above with JavaScript fetch) ----
    path('', RedirectView.as_view(url='/login/', permanent=False)),
    path('login/', TemplateView.as_view(template_name='login.html'), name='page-login'),
    path('register/', TemplateView.as_view(template_name='register.html'), name='page-register'),
    path('dashboard/', TemplateView.as_view(template_name='dashboard.html'), name='page-dashboard'),
    path('money/', TemplateView.as_view(template_name='money.html'), name='page-money'),
    path('history/', TemplateView.as_view(template_name='history.html'), name='page-history'),
]
