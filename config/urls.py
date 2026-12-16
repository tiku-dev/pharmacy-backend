"""
Root URL configuration for the Pharmacy Stock Locator API.

Each feature app owns its own clean URL prefix under /api/.
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/', include('accounts.urls')),
    path('api/pharmacies/', include('pharmacies.urls')),
    path('api/medications/', include('medications.urls')),
    path('api/', include('requests_engine.urls')),
    path('api/whatsapp/', include('whatsapp.urls')),
    path('api/admin/', include('admin_panel.urls')),
]

# Serve uploaded prescription files locally during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
