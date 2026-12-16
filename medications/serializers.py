from rest_framework import serializers
from .models import Medication


class MedicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Medication
        fields = [
            'id',
            'brand_name',
            'generic_name_inn',
            'dosage_form',
            'strength',
            'category',
            'reference_price_xaf',
            'requires_prescription',
        ]
