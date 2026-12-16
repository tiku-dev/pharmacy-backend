from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

urlpatterns = [
    path('register/', views.RegisterView.as_view(), name='auth-register'),
    path('register-pharmacy/', views.RegisterPharmacyView.as_view(), name='auth-register-pharmacy'),
    path('login/', views.LoginView.as_view(), name='auth-login'),
    path('token/refresh/', TokenRefreshView.as_view(), name='auth-token-refresh'),
    path('me/', views.MeView.as_view(), name='auth-me'),
    path('demo-accounts/', views.DemoAccountsView.as_view(), name='auth-demo-accounts'),
]
