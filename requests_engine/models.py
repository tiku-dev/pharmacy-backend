"""
Models for the Hybrid Live Ping Engine & Simulated 2-Hour Reservations.

Flow:
1. Patient creates a StockRequest (drugs list and/or prescription photo).
2. System pings the 5-10 closest open/on-garde verified pharmacies.
3. Pharmacists reply via Dashboard or WhatsApp -> creates a StockResponse.
4. Patient clicks "Reserve (2h Hold)" and enters any XAF amount -> creates a Reservation.
"""

import random
import string
import uuid
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

from pharmacies.models import Pharmacy


def generate_short_code(prefix='REQ'):
    """Generate a short human-friendly code like REQ-4821 for WhatsApp replies."""
    digits = ''.join(random.choices(string.digits, k=4))
    return f'{prefix}-{digits}'


def generate_pickup_code():
    """Generate a pickup confirmation code like PHM-7392 for 2-hour holds."""
    return generate_short_code(prefix='PHM')


def default_request_expiry():
    return timezone.now() + timedelta(hours=3)


def default_hold_expiry():
    return timezone.now() + timedelta(hours=2)


class StockRequest(models.Model):
    class Status(models.TextChoices):
        OPEN = 'OPEN', 'Open'
        MATCHED = 'MATCHED', 'Matched'
        RESERVED = 'RESERVED', 'Reserved'
        EXPIRED = 'EXPIRED', 'Expired'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    short_code = models.CharField(max_length=16, unique=True, default=generate_short_code)
    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='stock_requests',
    )
    patient_name = models.CharField(max_length=120, blank=True, default='Patient')
    patient_phone = models.CharField(max_length=25, blank=True)

    # Optional uploaded prescription photo (FileField avoids hard Pillow dependency)
    prescription_image = models.FileField(upload_to='prescriptions/', null=True, blank=True)

    # Example: [{"name": "Coartem 80/480", "quantity": 1}]
    requested_meds = models.JSONField(default=list)
    notes = models.TextField(blank=True)

    # Patient's GPS coordinates at broadcast time
    patient_lat = models.FloatField(default=3.8480)
    patient_lng = models.FloatField(default=11.5021)
    radius_km = models.FloatField(default=8.0)

    status = models.CharField(max_length=15, choices=Status.choices, default=Status.OPEN)
    pinged_pharmacies = models.ManyToManyField(Pharmacy, related_name='received_requests', blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(default=default_request_expiry)

    class Meta:
        ordering = ['-created_at']

    def meds_summary(self):
        """Return a readable string of requested medications for WhatsApp messages."""
        if not self.requested_meds:
            return 'Prescription photo attached'
        parts = []
        for item in self.requested_meds:
            name = item.get('name', 'Medication')
            qty = item.get('quantity', 1)
            parts.append(f'{name} (x{qty})')
        return ', '.join(parts)

    def __str__(self):
        return f'{self.short_code} — {self.status}'


class StockResponse(models.Model):
    class Channel(models.TextChoices):
        DASHBOARD = 'DASHBOARD', 'Web Dashboard'
        WHATSAPP = 'WHATSAPP', 'WhatsApp'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    request = models.ForeignKey(StockRequest, on_delete=models.CASCADE, related_name='responses')
    pharmacy = models.ForeignKey(Pharmacy, on_delete=models.CASCADE, related_name='stock_responses')

    is_available = models.BooleanField(default=True)
    quoted_price_xaf = models.PositiveIntegerField(null=True, blank=True)
    pharmacist_note = models.CharField(max_length=255, blank=True)
    channel = models.CharField(max_length=15, choices=Channel.choices, default=Channel.DASHBOARD)

    responded_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('request', 'pharmacy')
        ordering = ['-is_available', 'quoted_price_xaf', '-responded_at']

    def __str__(self):
        label = f'{self.quoted_price_xaf} XAF' if self.is_available else 'Out of stock'
        return f'{self.pharmacy.name} -> {self.request.short_code}: {label}'


class Reservation(models.Model):
    """
    Simulated Click-and-Hold reservation.
    Patients enter any XAF amount (no live payment gateway) to lock stock for 2 hours.
    """

    class PaymentMethod(models.TextChoices):
        MTN_MOMO = 'MTN_MOMO', 'MTN Mobile Money'
        ORANGE_MONEY = 'ORANGE_MONEY', 'Orange Money'

    class Status(models.TextChoices):
        HELD = 'HELD', 'Held (2h Lock)'
        PICKED_UP = 'PICKED_UP', 'Picked Up'
        EXPIRED = 'EXPIRED', 'Expired'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    request = models.ForeignKey(StockRequest, on_delete=models.CASCADE, related_name='reservations')
    response = models.OneToOneField(StockResponse, on_delete=models.CASCADE, related_name='reservation')
    pharmacy = models.ForeignKey(Pharmacy, on_delete=models.CASCADE, related_name='reservations')

    patient_name = models.CharField(max_length=120, default='Patient')
    patient_phone = models.CharField(max_length=25)
    payment_method = models.CharField(
        max_length=20,
        choices=PaymentMethod.choices,
        default=PaymentMethod.MTN_MOMO,
    )
    entered_amount_xaf = models.PositiveIntegerField(
        help_text='Simulated amount entered by the patient in XAF',
    )
    pickup_code = models.CharField(max_length=16, unique=True, default=generate_pickup_code)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.HELD)

    held_until = models.DateTimeField(default=default_hold_expiry)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.pickup_code} at {self.pharmacy.name} ({self.entered_amount_xaf} XAF)'
