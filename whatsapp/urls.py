from django.urls import path
from . import views

urlpatterns = [
    path('webhook/', views.WhatsAppWebhookView.as_view(), name='whatsapp-webhook'),
    path('simulate-reply/', views.SimulateWhatsAppReplyView.as_view(), name='whatsapp-simulate-reply'),
    path('logs/', views.WhatsAppLogsView.as_view(), name='whatsapp-logs'),
]
