"""
Admin-only serializers exposing full submitted pharmacy registration details
(including the linked pharmacist owner account and submission timestamps)
without altering the public patient-facing pharmacy API.
"""

from rest_framework import serializers
from pharmacies.serializers import PharmacySerializer


class AdminPharmacySerializer(PharmacySerializer):
    owner_detail = serializers.SerializerMethodField()

    class Meta(PharmacySerializer.Meta):
        fields = PharmacySerializer.Meta.fields + [
            'owner_detail',
            'created_at',
            'updated_at',
        ]
        read_only_fields = PharmacySerializer.Meta.read_only_fields + [
            'owner_detail',
            'created_at',
            'updated_at',
        ]

    def get_owner_detail(self, obj):
        owner = getattr(obj, 'owner', None)
        if owner is None:
            return None
        return {
            'id': str(owner.id),
            'full_name': owner.full_name,
            'phone_number': owner.phone_number,
            'role': owner.role,
            'language_pref': owner.language_pref,
            'is_active': owner.is_active,
            'created_at': owner.created_at.isoformat() if owner.created_at else None,
        }
