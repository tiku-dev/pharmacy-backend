from django.urls import path
from . import views

urlpatterns = [
    path('webhook/', views.whatsapp_webhook, name='whatsapp-webhook'),
    path('simulate-reply/', views.simulate_whatsapp_reply, name='whatsapp-simulate-reply'),
    path('logs/', views.whatsapp_logs, name='whatsapp-logs'),
]
