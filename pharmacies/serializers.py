"""
Serializers for Pharmacy API responses and onboarding.
"""

from rest_framework import serializers
from .models import Pharmacy


class PharmacySerializer(serializers.ModelSerializer):
    status_code = serializers.ReadOnlyField()
    is_currently_on_garde = serializers.ReadOnlyField()
    distance_km = serializers.SerializerMethodField()
    whatsapp_link = serializers.SerializerMethodField()

    class Meta:
        model = Pharmacy
        fields = [
            'id',
            'name',
            'address_landmark',
            'neighborhood',
            'city',
            'latitude',
            'longitude',
            'onpc_license_number',
            'is_verified',
            'is_open',
            'is_on_garde',
            'is_currently_on_garde',
            'garde_valid_until',
            'opening_hours',
            'phone_number',
            'whatsapp_number',
            'email',
            'whatsapp_link',
            'status_code',
            'distance_km',
        ]
        read_only_fields = ['id', 'is_verified', 'status_code', 'is_currently_on_garde']

    def get_distance_km(self, obj):
        return getattr(obj, 'distance_km', None)

    def get_whatsapp_link(self, obj):
        digits = ''.join(ch for ch in (obj.whatsapp_number or '') if ch.isdigit())
        return f'https://wa.me/{digits}' if digits else ''
