"""
Serializers for StockRequest, StockResponse, and Reservation API endpoints.
"""

from rest_framework import serializers
from pharmacies.geo import haversine_km
from pharmacies.serializers import PharmacySerializer
from .models import Reservation, StockRequest, StockResponse


class ReservationSerializer(serializers.ModelSerializer):
    pharmacy_name = serializers.CharField(source='pharmacy.name', read_only=True)
    pharmacy_phone = serializers.CharField(source='pharmacy.phone_number', read_only=True)
    pharmacy_landmark = serializers.CharField(source='pharmacy.address_landmark', read_only=True)
    pharmacy_lat = serializers.FloatField(source='pharmacy.latitude', read_only=True)
    pharmacy_lng = serializers.FloatField(source='pharmacy.longitude', read_only=True)
    request_short_code = serializers.CharField(source='request.short_code', read_only=True)
    meds_summary = serializers.SerializerMethodField()

    class Meta:
        model = Reservation
        fields = [
            'id',
            'request',
            'request_short_code',
            'response',
            'pharmacy',
            'pharmacy_name',
            'pharmacy_phone',
            'pharmacy_landmark',
            'pharmacy_lat',
            'pharmacy_lng',
            'patient_name',
            'patient_phone',
            'payment_method',
            'entered_amount_xaf',
            'pickup_code',
            'status',
            'held_until',
            'created_at',
            'meds_summary',
        ]
        read_only_fields = ['id', 'pickup_code', 'status', 'held_until', 'created_at']

    def get_meds_summary(self, obj):
        return obj.request.meds_summary()


class StockResponseSerializer(serializers.ModelSerializer):
    pharmacy_detail = PharmacySerializer(source='pharmacy', read_only=True)
    distance_km = serializers.SerializerMethodField()
    reservation = ReservationSerializer(read_only=True)

    class Meta:
        model = StockResponse
        fields = [
            'id',
            'request',
            'pharmacy',
            'pharmacy_detail',
            'is_available',
            'quoted_price_xaf',
            'pharmacist_note',
            'channel',
            'responded_at',
            'distance_km',
            'reservation',
        ]
        read_only_fields = ['id', 'responded_at']

    def get_distance_km(self, obj):
        return haversine_km(
            obj.request.patient_lat,
            obj.request.patient_lng,
            obj.pharmacy.latitude,
            obj.pharmacy.longitude,
        )


class StockRequestSerializer(serializers.ModelSerializer):
    responses = StockResponseSerializer(many=True, read_only=True)
    pinged_pharmacies_detail = PharmacySerializer(source='pinged_pharmacies', many=True, read_only=True)
    reservations = ReservationSerializer(many=True, read_only=True)
    meds_summary = serializers.SerializerMethodField()
    prescription_image_url = serializers.SerializerMethodField()

    class Meta:
        model = StockRequest
        fields = [
            'id',
            'short_code',
            'patient_name',
            'patient_phone',
            'prescription_image_url',
            'requested_meds',
            'meds_summary',
            'notes',
            'patient_lat',
            'patient_lng',
            'radius_km',
            'status',
            'pinged_pharmacies_detail',
            'responses',
            'reservations',
            'created_at',
            'expires_at',
        ]
        read_only_fields = ['id', 'short_code', 'status', 'created_at', 'expires_at']

    def get_meds_summary(self, obj):
        return obj.meds_summary()

    def get_prescription_image_url(self, obj):
        if not obj.prescription_image:
            return None
        request = self.context.get('request')
        url = obj.prescription_image.url
        return request.build_absolute_uri(url) if request else url
