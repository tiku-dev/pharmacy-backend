from django.contrib import admin
from .models import Pharmacy


@admin.register(Pharmacy)
class PharmacyAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'neighborhood',
        'city',
        'onpc_license_number',
        'is_verified',
        'is_open',
        'is_on_garde',
    )
    list_filter = ('city', 'is_verified', 'is_on_garde', 'is_open')
    search_fields = ('name', 'neighborhood', 'onpc_license_number', 'phone_number', 'email')
    list_editable = ('is_verified', 'is_on_garde', 'is_open')
