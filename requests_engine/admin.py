from django.contrib import admin
from .models import Reservation, StockRequest, StockResponse


@admin.register(StockRequest)
class StockRequestAdmin(admin.ModelAdmin):
    list_display = ('short_code', 'patient_name', 'patient_phone', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('short_code', 'patient_name', 'patient_phone')


@admin.register(StockResponse)
class StockResponseAdmin(admin.ModelAdmin):
    list_display = ('request', 'pharmacy', 'is_available', 'quoted_price_xaf', 'channel', 'responded_at')
    list_filter = ('is_available', 'channel')


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = (
        'pickup_code',
        'pharmacy',
        'patient_name',
        'payment_method',
        'entered_amount_xaf',
        'status',
        'held_until',
    )
    list_filter = ('status', 'payment_method')
    search_fields = ('pickup_code', 'patient_name', 'patient_phone')
