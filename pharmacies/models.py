"""
Pharmacy model storing licensed Cameroonian pharmacies, their GPS coordinates,
ONPC verification badge, and live 'Pharmacie de Garde' (on-duty) schedule.
"""

import uuid
from django.conf import settings
from django.db import models
from django.utils import timezone


class Pharmacy(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pharmacies',
    )

    # Location & identity
    name = models.CharField(max_length=150)
    address_landmark = models.CharField(
        max_length=255,
        help_text='Local landmark (e.g. "Carrefour Bastos, face Total")',
    )
    neighborhood = models.CharField(max_length=100, default='Centre-Ville')
    city = models.CharField(max_length=80, default='Yaoundé', db_index=True)

    # GPS coordinates (structured cleanly so PostGIS PointField is an easy swap later)
    latitude = models.FloatField()
    longitude = models.FloatField()

    # ONPC license verification
    onpc_license_number = models.CharField(max_length=60, unique=True)
    is_verified = models.BooleanField(default=False)

    # Operational & Garde status
    is_open = models.BooleanField(default=True)
    is_on_garde = models.BooleanField(default=False, db_index=True)
    garde_valid_until = models.DateTimeField(null=True, blank=True)
    opening_hours = models.CharField(max_length=120, default='07:30 - 20:30')

    # Contact numbers (stored in international format, e.g. +237677000001)
    phone_number = models.CharField(max_length=25)
    whatsapp_number = models.CharField(max_length=25)
    email = models.EmailField(max_length=150, blank=True, default='')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = 'Pharmacies'
        ordering = ['-is_on_garde', '-is_open', 'name']

    @property
    def is_currently_on_garde(self):
        """True if marked on garde and the garde window has not expired."""
        if not self.is_on_garde:
            return False
        if self.garde_valid_until and self.garde_valid_until < timezone.now():
            return False
        return True

    @property
    def status_code(self):
        """Color-coding helper for map pins: GARDE (green), OPEN (blue), CLOSED (gray)."""
        if self.is_currently_on_garde:
            return 'GARDE'
        if self.is_open:
            return 'OPEN'
        return 'CLOSED'

    def __str__(self):
        return f'{self.name} ({self.neighborhood}, {self.city})'
