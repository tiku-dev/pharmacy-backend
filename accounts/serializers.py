"""
Serializers convert User database objects to and from JSON for our API.
"""

from rest_framework import serializers
from .models import User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'phone_number', 'full_name', 'role', 'language_pref', 'created_at']
        read_only_fields = ['id', 'created_at']


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=4)

    class Meta:
        model = User
        fields = ['phone_number', 'full_name', 'password', 'role', 'language_pref']

    def create(self, validated_data):
        password = validated_data.pop('password')
        # Only allow PATIENT or PHARMACIST via public signup
        if validated_data.get('role') == User.Role.ADMIN:
            validated_data['role'] = User.Role.PATIENT
        return User.objects.create_user(password=password, **validated_data)
