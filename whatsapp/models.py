"""
Stores every outbound WhatsApp stock ping and inbound pharmacist reply
so both admins and the Pharmacy Dashboard Console can inspect delivery logs.
"""

import uuid
from django.db import models
from pharmacies.models import Pharmacy
from requests_engine.models import StockRequest


class WhatsAppMessageLog(models.Model):
    class Direction(models.TextChoices):
        OUTBOUND = 'OUTBOUND', 'Outbound (Platform -> Pharmacy)'
        INBOUND = 'INBOUND', 'Inbound (Pharmacy -> Platform)'

    class DeliveryStatus(models.TextChoices):
        SENT = 'SENT', 'Sent (Live Cloud API)'
        SANDBOX = 'SANDBOX', 'Sandbox (Local Mode)'
        RECEIVED = 'RECEIVED', 'Received (Webhook)'
        FAILED = 'FAILED', 'Failed'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    direction = models.CharField(max_length=12, choices=Direction.choices)
    phone_number = models.CharField(max_length=25, db_index=True)
    pharmacy = models.ForeignKey(
        Pharmacy,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='whatsapp_logs',
    )
    stock_request = models.ForeignKey(
        StockRequest,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='whatsapp_logs',
    )
    message_body = models.TextField()
    wa_message_id = models.CharField(max_length=120, blank=True)
    delivery_status = models.CharField(
        max_length=15,
        choices=DeliveryStatus.choices,
        default=DeliveryStatus.SANDBOX,
    )
    raw_payload = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'[{self.direction}] {self.phone_number} ({self.delivery_status})'
