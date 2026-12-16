from django.contrib import admin
from .models import User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('phone_number', 'full_name', 'role', 'language_pref', 'is_active', 'created_at')
    list_filter = ('role', 'language_pref', 'is_active')
    search_fields = ('phone_number', 'full_name')
