from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

urlpatterns = [
    path('register/', views.register_view, name='auth-register'),
    path('register-pharmacy/', views.register_pharmacy_view, name='auth-register-pharmacy'),
    path('login/', views.login_view, name='auth-login'),
    path('token/refresh/', TokenRefreshView.as_view(), name='auth-token-refresh'),
    path('me/', views.me_view, name='auth-me'),
    path('demo-accounts/', views.demo_accounts_view, name='auth-demo-accounts'),
]
