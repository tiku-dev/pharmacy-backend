"""
Serializers convert User and Pharmacy registration payloads to and from JSON.
"""

from django.db import transaction
from rest_framework import serializers

from pharmacies.models import Pharmacy
from pharmacies.serializers import PharmacySerializer
from .models import User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'phone_number', 'full_name', 'role', 'language_pref', 'created_at']
        read_only_fields = ['id', 'created_at']


class RegisterSerializer(serializers.ModelSerializer):
    """Standard Patient (or Pharmacist) user registration serializer."""

    password = serializers.CharField(write_only=True, min_length=4)

    class Meta:
        model = User
        fields = ['phone_number', 'full_name', 'password', 'role', 'language_pref']

    def create(self, validated_data):
        password = validated_data.pop('password')
        # Never allow public signup to self-assign ADMIN
        if validated_data.get('role') == User.Role.ADMIN:
            validated_data['role'] = User.Role.PATIENT
        return User.objects.create_user(password=password, **validated_data)


class PharmacyRegisterSerializer(serializers.Serializer):
    """
    Registers a Pharmacist User AND their Pharmacy in one atomic database transaction.
    New pharmacies start with `is_verified=False` until an ONPC admin approves them.
    """

    # Pharmacist owner fields
    full_name = serializers.CharField(max_length=120)
    phone_number = serializers.CharField(max_length=25)
    password = serializers.CharField(write_only=True, min_length=4)
    language_pref = serializers.ChoiceField(choices=User.Language.choices, default=User.Language.FR)

    # Pharmacy profile fields
    pharmacy_name = serializers.CharField(max_length=150)
    onpc_license_number = serializers.CharField(max_length=60)
    city = serializers.CharField(max_length=80, default='Yaoundé')
    neighborhood = serializers.CharField(max_length=100)
    address_landmark = serializers.CharField(max_length=255)
    latitude = serializers.FloatField(default=3.8648)
    longitude = serializers.FloatField(default=11.5194)
    whatsapp_number = serializers.CharField(max_length=25, required=False, allow_blank=True)
    email = serializers.EmailField(max_length=150, required=False, allow_blank=True)
    opening_hours = serializers.CharField(max_length=120, default='07:30 - 20:30')

    def validate_phone_number(self, value):
        cleaned = value.strip()
        if User.objects.filter(phone_number=cleaned).exists():
            raise serializers.ValidationError('A user with this phone number already exists.')
        return cleaned

    def validate_onpc_license_number(self, value):
        cleaned = value.strip().upper()
        if Pharmacy.objects.filter(onpc_license_number=cleaned).exists():
            raise serializers.ValidationError('A pharmacy with this ONPC license number is already registered.')
        return cleaned

    @transaction.atomic
    def create(self, validated_data):
        user = User.objects.create_user(
            phone_number=validated_data['phone_number'],
            password=validated_data['password'],
            full_name=validated_data['full_name'].strip(),
            role=User.Role.PHARMACIST,
            language_pref=validated_data.get('language_pref', User.Language.FR),
        )

        wa_number = (validated_data.get('whatsapp_number') or '').strip() or user.phone_number

        pharmacy = Pharmacy.objects.create(
            owner=user,
            name=validated_data['pharmacy_name'].strip(),
            onpc_license_number=validated_data['onpc_license_number'],
            city=validated_data.get('city', 'Yaoundé').strip(),
            neighborhood=validated_data['neighborhood'].strip(),
            address_landmark=validated_data['address_landmark'].strip(),
            latitude=validated_data.get('latitude', 3.8648),
            longitude=validated_data.get('longitude', 11.5194),
            phone_number=user.phone_number,
            whatsapp_number=wa_number,
            email=(validated_data.get('email') or '').strip().lower(),
            opening_hours=validated_data.get('opening_hours', '07:30 - 20:30').strip(),
            is_verified=False,
            is_open=True,
        )

        return {'user': user, 'pharmacy': pharmacy}
