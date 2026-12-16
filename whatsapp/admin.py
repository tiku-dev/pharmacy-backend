from django.contrib import admin
from .models import WhatsAppMessageLog


@admin.register(WhatsAppMessageLog)
class WhatsAppMessageLogAdmin(admin.ModelAdmin):
    list_display = ('direction', 'phone_number', 'pharmacy', 'delivery_status', 'created_at')
    list_filter = ('direction', 'delivery_status')
    search_fields = ('phone_number', 'message_body')
