from django.contrib import admin
from .models import Medication


@admin.register(Medication)
class MedicationAdmin(admin.ModelAdmin):
    list_display = (
        'brand_name',
        'generic_name_inn',
        'dosage_form',
        'reference_price_xaf',
        'requires_prescription',
    )
    list_filter = ('dosage_form', 'category', 'requires_prescription')
    search_fields = ('brand_name', 'generic_name_inn', 'category')
